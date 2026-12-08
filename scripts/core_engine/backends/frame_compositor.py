"""Full frame-by-frame compositing backend (2D Rhubarb avatar, 2.5D cutouts, LUTs, FX, themed overlays)."""

from __future__ import annotations

from bisect import bisect_right
import json
import os
from pathlib import Path
import subprocess
import time

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

import numpy as np
from PIL import Image

from ..core.audio_engine import DEFAULT_SFX_DIR, build_audio_inputs_and_filter, compute_audio_envelope, ensure_sfx_bank
from ..core.ffmpeg_pipeline import (
    DEFAULT_FFMPEG,
    DEFAULT_FFPROBE,
    FPS,
    encode_pipe_stream,
    measure_ebur128,
    probe_media,
    resolve_executable,
)
from ..core.media_source import LazyMediaManager
from ..core.mlt_exporter import write_shotcut_mlt
from ..core.timeline import (
    collect_sfx_events,
    flatten_shots,
    load_character_rig_config,
    resolve_asset_path,
    resolve_dimensions,
)
from ..modules.character_2d import CharacterRig, compute_presenter_blend, paste_presenter_2d
from ..modules.character_timeline import CharacterDialogueTimeline
from ..modules.cinematic_fx import AtmosphereLayer, ColorGradeEngine, apply_transition
from ..modules.cutout_25d import Cutout25DRig
from ..modules.multi_character import MultiCharacterStage
from ..modules.overlays import render_themed_overlay

DEFAULT_RHUBARB_EXE = resolve_executable("RHUBARB_EXE", ("rhubarb.exe", "rhubarb"))


if os.name == "nt":
    class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]


def get_peak_ram_mb() -> float | None:
    """Measure peak working-set RAM (MB) of current Python process on Windows."""
    if os.name != "nt":
        return None
    try:
        psapi = ctypes.WinDLL("psapi")
        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        handle = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
            return round(pmc.PeakWorkingSetSize / 1_048_576, 2)
    except OSError:
        return None
    return None


def load_or_generate_rhubarb_cues(
    vo_path: Path,
    rhubarb_json: Path | None,
    tmp_dir: Path,
    rhubarb_exe: Path = DEFAULT_RHUBARB_EXE,
) -> tuple[list[dict], float]:
    """Load precomputed Rhubarb mouth cues JSON or run Rhubarb phonetic extractor cleanly."""
    if rhubarb_json and rhubarb_json.is_file():
        data = json.loads(rhubarb_json.read_text(encoding="utf-8"))
        return list(data.get("mouthCues", [])), 0.0

    if not rhubarb_exe.is_file():
        raise FileNotFoundError(f"Rhubarb executable not found and --rhubarb-json not supplied: {rhubarb_exe}")

    tmp_dir.mkdir(parents=True, exist_ok=True)
    out_json = tmp_dir / "rhubarb_cues.json"
    t0 = time.perf_counter()
    subprocess.run(
        [str(rhubarb_exe), "-r", "phonetic", "-f", "json", "-o", str(out_json), str(vo_path)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    elapsed = round(time.perf_counter() - t0, 2)
    data = json.loads(out_json.read_text(encoding="utf-8"))
    return list(data.get("mouthCues", [])), elapsed


def _build_scene_windows(timed_scenes: list[dict], sb_by_id: dict[str, dict], total_dur: float) -> tuple[list[dict], dict[str, int]]:
    windows: list[dict] = []
    id_to_idx: dict[str, int] = {}
    for sc in timed_scenes:
        s0, s1 = float(sc["start_sec"]), float(sc["end_sec"])
        if s0 >= total_dur - 0.05:
            break
        s1 = min(s1, total_dur)
        sid = str(sc["scene_id"])
        sb_sc = sb_by_id.get(sid, {})
        id_to_idx[sid] = len(windows)
        windows.append({"scene_id": sid, "start": s0, "end": s1, "presenter_mode": sb_sc.get("presenter_mode", "none")})
    return windows, id_to_idx


def _find_shot_index(shot_starts: list[float], shots: list[dict], t: float) -> int:
    idx = bisect_right(shot_starts, t) - 1
    return max(0, min(len(shots) - 1, idx))


def _viseme_at(cue_starts: list[float], cues: list[dict], t: float) -> str:
    if not cues:
        return "X"
    idx = bisect_right(cue_starts, t) - 1
    if 0 <= idx < len(cues) and float(cues[idx]["start"]) <= t <= float(cues[idx]["end"]):
        return str(cues[idx]["value"])
    return "X"


def render_composited(
    storyboard: dict,
    timings: dict,
    out_mp4: Path,
    tmp_dir: Path,
    preset: dict,
    manifest_scenes: list[dict] | None = None,
    character_base: Path | None = None,
    rhubarb_json: Path | None = None,
    voiceover: Path | None = None,
    music: Path | None = None,
    subtitles: Path | None = None,
    sfx_dir: Path = DEFAULT_SFX_DIR,
    mlt_out: Path | None = None,
    no_burn_subtitles: bool = False,
    encoder_choice: str = "auto",
    max_sec: float | None = None,
    workspace: Path | None = None,
    ffmpeg: Path = DEFAULT_FFMPEG,
    ffprobe: Path = DEFAULT_FFPROBE,
    rhubarb_exe: Path = DEFAULT_RHUBARB_EXE,
) -> dict:
    """Render full style-directed composited video (2D Rhubarb, 2.5D cutouts, LUTs, FX, themed overlays)."""
    t_start = time.perf_counter()
    cpu_start = time.process_time()
    t_prep0 = time.perf_counter()

    width, height = resolve_dimensions(storyboard)
    vo_path = resolve_asset_path(voiceover or timings.get("master_voiceover"), workspace)
    if not vo_path or not vo_path.is_file():
        raise FileNotFoundError(f"Master voiceover WAV not found: {vo_path}")

    total_dur = float(timings["total_duration_sec"])
    if max_sec is not None:
        total_dur = min(total_dur, max_sec)
    total_frames = max(1, int(round(total_dur * FPS)))

    cam_cfg = preset.get("camera_rig", {})
    dolly_pct = float(cam_cfg.get("dolly_push_pct", 0.06))
    handheld_amp = float(cam_cfg.get("handheld_amp_px", 4.0))
    dof_radius = float(cam_cfg.get("dof_blur_radius", 2.0))

    trans_cfg = preset.get("transition", {})
    default_trans = str(trans_cfg.get("type", "smooth_slide_blend"))
    trans_sec = max(0.05, float(trans_cfg.get("duration_sec", 0.42)))

    ov_cfg = preset.get("overlay_style", {"mode": "story_diagram"})
    accent_rgb = ov_cfg.get("accent_rgb", [245, 191, 66])
    card_bg_rgb = tuple(ov_cfg.get("card_bg_rgb", [18, 22, 38]))
    ov_mode = str(ov_cfg.get("mode", "story_diagram")).lower()

    fx_cfg = preset.get("atmosphere_fx", {})
    is_tech = "tech" in str(preset.get("id", "")).lower() or bool(fx_cfg.get("hud_grid", False))

    sfx_prof = preset.get("sfx_profile", {})
    music_gain = float(sfx_prof.get("music_gain", 0.14))

    sb_by_id = {s["scene_id"]: s for s in storyboard["scenes"]}
    manifest_map = {m["scene_id"]: m for m in manifest_scenes} if manifest_scenes else None
    shots = flatten_shots(timings["scenes"], sb_by_id, max_sec, default_trans, workspace, manifest_map)
    if not shots:
        raise RuntimeError("No shots generated from scene timings and storyboard.")
    shot_starts = [float(s["start"]) for s in shots]

    scene_windows, sid_to_win = _build_scene_windows(timings["scenes"], sb_by_id, total_dur)

    # Optional multi-character 2D puppet animation stage vs legacy single-presenter rig
    has_multi_char = bool(storyboard.get("characters") and any(sc.get("stage_cast") or sc.get("dialogue") for sc in storyboard.get("scenes", [])))
    char_engine = str(preset.get("character_engine", "none"))
    char_base_path = None
    if character_base:
        char_base_path = resolve_asset_path(character_base, workspace)
    any_presenter = any(w["presenter_mode"] in ("center", "pip") for w in scene_windows)
    needs_2d_char = bool(
        char_base_path
        and char_base_path.is_file()
        and (any_presenter or ((not has_multi_char) and ("2d" in char_engine or char_engine == "optional_pip_or_none")))
    )

    rig_2d: CharacterRig | None = None
    cues: list[dict] = []
    cue_starts: list[float] = []
    rhubarb_sec = 0.0
    env_arr: np.ndarray | None = None

    if needs_2d_char and char_base_path is not None:
        rig_override = load_character_rig_config(char_base_path)
        rig_2d = CharacterRig(char_base_path, rig_override=rig_override or None)
        cues, rhubarb_sec = load_or_generate_rhubarb_cues(vo_path, rhubarb_json, tmp_dir, rhubarb_exe=rhubarb_exe)
        cue_starts = [float(c["start"]) for c in cues]
        env_arr = compute_audio_envelope(vo_path, total_frames, FPS)

    multi_stage: MultiCharacterStage | None = None
    multi_timeline: CharacterDialogueTimeline | None = None
    if has_multi_char:
        multi_stage = MultiCharacterStage(storyboard, workspace, tuple(accent_rgb))
        multi_timeline = CharacterDialogueTimeline(storyboard, timings, workspace, total_dur, rhubarb_exe, tmp_dir)

    # Lazy-loaded 2.5D cutouts (cached cleanly by resolved file path)
    cutout_cache: dict[Path, Cutout25DRig] = {}
    for sh in shots:
        fg = sh.get("fg_character")
        if fg and fg.is_file():
            key = fg.resolve()
            if key not in cutout_cache:
                cutout_cache[key] = Cutout25DRig(fg, rig_override=load_character_rig_config(fg) or None)

    grader = ColorGradeEngine(preset.get("color_grade", {}), width, height)
    atmo = AtmosphereLayer(fx_cfg, accent_rgb, width, height)

    media_mgr = LazyMediaManager(
        ffmpeg,
        shots,
        width,
        height,
        use_dof_fn=lambda sh: dof_radius if (sh.get("fg_character") and sh["fg_character"].is_file()) else 0.0,
    )

    sfx_bank = ensure_sfx_bank(sfx_dir)
    sfx_events = collect_sfx_events(shots, sfx_prof, sfx_bank)
    audio_inputs, audio_fc, audio_map = build_audio_inputs_and_filter(vo_path, music, music_gain, sfx_events, total_dur, input_offset=1)

    t_prep_done = round(time.perf_counter() - t_prep0, 2)
    t_compose0 = time.perf_counter()

    last_released_min = -1

    def render_frame_bytes(fi: int) -> bytes:
        nonlocal last_released_min
        t = fi / float(FPS)
        cur_idx = _find_shot_index(shot_starts, shots, t)
        sh = shots[cur_idx]

        min_keep = max(0, cur_idx - 1)
        if min_keep > last_released_min:
            media_mgr.release_before(min_keep)
            last_released_min = min_keep

        sh_dur = max(0.25, float(sh["end"]) - float(sh["start"]))
        local_t = max(0.0, t - float(sh["start"]))
        sh_prog = min(1.0, local_t / sh_dur)
        cam_mode = str(sh.get("camera_motion", "dolly_in"))

        bg_rgb = media_mgr.get_frame(cur_idx, local_t, sh_prog, cam_mode, dolly_pct, handheld_amp)

        # Smooth cinema transition from previous shot during opening trans_sec window
        trans_type = str(sh.get("transition_in", "none"))
        if cur_idx > 0 and local_t < trans_sec and trans_type != "none":
            prev_sh = shots[cur_idx - 1]
            prev_dur = max(0.25, float(prev_sh["end"]) - float(prev_sh["start"]))
            prev_local = min(prev_dur, prev_dur - (trans_sec - local_t) * 0.25)
            prev_rgb = media_mgr.get_frame(cur_idx - 1, prev_local, 1.0, str(prev_sh.get("camera_motion", "dolly_in")), dolly_pct, handheld_amp)
            bg_rgb = apply_transition(prev_rgb, bg_rgb, local_t / trans_sec, trans_type, width)

        frame = grader.process_image(bg_rgb, fi)

        fg = sh.get("fg_character")
        if fg and fg.is_file():
            cutout = cutout_cache.get(fg.resolve())
            if cutout:
                cutout.composite(frame, t, width, height)

        atmo.composite(frame, t, is_tech=is_tech)

        # Render multi-character animated stage + animated scene props & per-speaker lip sync
        if multi_stage is not None and multi_timeline is not None:
            sc_spec = sb_by_id.get(sh["scene_id"], {})
            multi_stage.render_scene_stage(
                frame=frame,
                sc_spec=sc_spec,
                t=t,
                fi=fi,
                sc_start=float(sh.get("scene_start", sh["start"])),
                sc_end=float(sh.get("scene_end", sh["end"])),
                timeline=multi_timeline,
                width=width,
                height=height,
            )

        # Composite style-themed diagram / lower-third / crest / HUD overlay
        ov_spec = sh.get("overlay")
        if ov_spec and ov_mode != "none":
            sc_start = float(sh.get("scene_start", sh["start"]))
            sc_end = float(sh.get("scene_end", sh["end"]))
            sc_prog = min(1.0, max(0.0, (t - sc_start) / max(0.25, sc_end - sc_start)))
            ov_img, ov_pos = render_themed_overlay(ov_spec, sc_prog, t, ov_cfg, width, height)
            frame.paste(ov_img, ov_pos, ov_img)

        # Composite animated 2D presenter when rig is loaded & active in current scene
        if rig_2d is not None and env_arr is not None:
            sc_idx = sid_to_win.get(sh["scene_id"], 0)
            pmode = scene_windows[sc_idx]["presenter_mode"]
            adj_pip = any(
                0 <= sc_idx + delta < len(scene_windows) and scene_windows[sc_idx + delta]["presenter_mode"] in ("center", "pip")
                for delta in (-1, 1)
            )
            if pmode in ("center", "pip") or adj_pip:
                blend = compute_presenter_blend(scene_windows, sc_idx, t)
                viseme = _viseme_at(cue_starts, cues, t)
                energy = float(env_arr[min(fi, len(env_arr) - 1)])
                paste_presenter_2d(frame, rig_2d, viseme, t, energy, blend, width, height, card_bg_rgb, tuple(accent_rgb))

        return frame.tobytes()

    sub_arg = None if no_burn_subtitles else subtitles
    try:
        used_enc = encode_pipe_stream(
            ffmpeg=ffmpeg,
            tmp_dir=tmp_dir,
            out_mp4=out_mp4,
            width=width,
            height=height,
            fps=FPS,
            total_frames=total_frames,
            total_dur=total_dur,
            audio_inputs=audio_inputs,
            audio_fc=audio_fc,
            audio_map=audio_map,
            subtitles_path=sub_arg,
            encoder_choice=encoder_choice,
            frame_fn=render_frame_bytes,
            progress_tag=str(preset.get("id", "COMPOSITOR")).upper(),
        )
    finally:
        media_mgr.close_all()

    compose_encode_sec = round(time.perf_counter() - t_compose0, 2)

    if mlt_out:
        mlt_entries = [(sh["asset_path"], max(0.25, float(sh["end"]) - float(sh["start"]))) for sh in shots]
        write_shotcut_mlt(mlt_out, storyboard["project_id"], width, height, mlt_entries, vo_path, total_dur, music_wav=music)

    probe = probe_media(ffprobe, out_mp4)
    audio_qc = measure_ebur128(ffmpeg, out_mp4)
    total_sec = round(time.perf_counter() - t_start, 2)
    cpu_sec = round(time.process_time() - cpu_start, 2)
    cue_total = len(cues) if cues else (sum(len(v) for v in multi_timeline._char_cues.values()) if multi_timeline else 0)
    return {
        "backend": "frame_compositor",
        "project_id": storyboard["project_id"],
        "visual_style": preset.get("id", preset.get("name", "custom")),
        "encoder": used_enc,
        "frames": total_frames,
        "fps": probe["fps"],
        "duration_sec": probe["duration_sec"],
        "size_mb": probe["size_mb"],
        "width": probe["width"],
        "height": probe["height"],
        "audio_codec": probe["audio_codec"],
        "sample_rate": probe["sample_rate"],
        "integrated_lufs": audio_qc["integrated_lufs"],
        "true_peak_dbfs": audio_qc["true_peak_dbfs"],
        "rhubarb_sec": rhubarb_sec,
        "rhubarb_cue_count": cue_total,
        "prep_sec": t_prep_done,
        "compose_and_encode_sec": compose_encode_sec,
        "total_sec": total_sec,
        "cpu_sec": cpu_sec,
        "realtime_factor": round(total_sec / max(0.1, probe["duration_sec"]), 2),
        "peak_ram_mb": get_peak_ram_mb(),
    }
