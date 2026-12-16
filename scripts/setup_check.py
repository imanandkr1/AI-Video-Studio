"""Automatic first-run preflight, dependency classification, setup state memory, and permission-gated installer.

Uses ONLY Python standard library modules so preflight checks run cleanly even when
required third-party packages (Pillow, NumPy, edge-tts) are not yet installed.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import (  # noqa: E402
    ALLOWED_STYLE_IDS,
    REFERENCES_DIR,
    SKILL_ROOT,
    VOICE_PACKS_DIR,
    detect_workspace_root,
    ensure_utf8_stdio,
    resolve_executable,
)

MIN_PYTHON = (3, 11)
MIN_FREE_DISK_GB = 1.5
CRITICAL_FREE_DISK_GB = 0.25
STATE_REL_PATH = Path(".ai-video-studio") / "setup-state.json"
DEFAULT_INDIC_TINY_DIR = VOICE_PACKS_DIR / "indic-tiny-tts-hindi"
SKILL_VERSION = "1.0.3"

REQUIRED_FOLDERS = (
    "01-Research",
    "02-Copywriting",
    "03-Scripts",
    "04-Storyboards",
    "05-Visual-Assets",
    "06-Voiceover",
    "07-Audio",
    "08-Subtitles",
    "09-Video-Projects",
    "10-Thumbnails",
    "11-Final-Exports",
)

VIDEO_STYLES_SUMMARY = (
    (1, "cinematic_documentary", "Cinematic Documentary", "styles/cinematic-documentary/STYLE.md"),
    (2, "historical_epic", "Historical Epic", "styles/historical-epic/STYLE.md"),
    (3, "animated_storytelling", "Animated Storytelling", "styles/animated-storytelling/STYLE.md"),
    (4, "educational_tutorial", "Educational Tutorial", "styles/educational-tutorial/STYLE.md"),
)


def _sanitized_source_label(path: Path, env_key: str, workspace: Path) -> str:
    """Describe where a binary/interpreter was found without exposing user home usernames."""
    env_val = os.environ.get(env_key, "").strip()
    if env_val:
        try:
            if Path(env_val).expanduser().resolve() == path.resolve():
                return f"env:{env_key}"
        except OSError:
            pass
    try:
        if path.resolve().is_relative_to((SKILL_ROOT / "tools" / "rhubarb").resolve()):
            return "skill:tools/rhubarb"
        if path.resolve().is_relative_to((SKILL_ROOT / "tools").resolve()):
            return "skill:tools"
        if path.resolve().is_relative_to((SKILL_ROOT / "bin").resolve()):
            return "skill:bin"
        if path.resolve().is_relative_to((workspace / "tools").resolve()):
            return "workspace:tools"
        if path.resolve().is_relative_to(workspace.resolve()):
            return "workspace:venv"
    except (OSError, ValueError):
        pass
    if path.resolve() == Path(sys.executable).resolve():
        return "active_interpreter"
    return "PATH"


def _resolve_tool_with_os_dirs(env_key: str, names: tuple[str, ...]) -> Path | None:
    resolved = resolve_executable(env_key, names)
    return resolved if resolved.is_file() else None


def _run_probe(cmd: list[str], timeout: int = 8) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.SubprocessError) as exc:
        return -1, "", str(exc)


def _probe_binary_version(exe: Path | None, version_arg: str = "-version") -> tuple[bool, str | None, str | None]:
    if not exe or not exe.is_file():
        return False, None, "executable not found"
    rc, out, err = _run_probe([str(exe), version_arg])
    if rc != 0:
        return False, None, (err or out or f"exit code {rc}").strip().splitlines()[-1]
    first_line = (out or err).strip().splitlines()[0] if (out or err).strip() else "detected"
    m = re.search(r"\b(\d+\.\d+(?:\.\d+)?)\b", first_line)
    return True, (m.group(1) if m else first_line[:60]), None


def _probe_ffmpeg_encoders(ffmpeg_exe: Path) -> dict[str, object]:
    """Verify actual listed codecs plus real tiny test encodes for h264_qsv and libx264."""
    rc, out, err = _run_probe([str(ffmpeg_exe), "-hide_banner", "-encoders"], timeout=10)
    if rc != 0:
        return {"listed_h264": [], "h264_qsv": "FAILED", "libx264": "FAILED", "active_h264": None, "error": err.strip()}

    listed: list[str] = []
    for line in out.splitlines():
        m = re.match(r"^\s*V[A-Z\.]{5}\s+([a-zA-Z0-9_]+)\s+", line)
        if m:
            name = m.group(1)
            if "264" in name or name in {"libvpx-vp9", "hevc_qsv"}:
                listed.append(name)

    def test_encode(codec: str) -> bool:
        t_rc, _, _ = _run_probe(
            [
                str(ffmpeg_exe), "-v", "error", "-f", "lavfi", "-i", "color=black:s=64x64:r=30:d=0.1",
                "-frames:v", "2", "-c:v", codec, "-f", "null", "-",
            ],
            timeout=10,
        )
        return t_rc == 0

    qsv_ok = ("h264_qsv" in listed) and test_encode("h264_qsv")
    x264_ok = ("libx264" in listed) and test_encode("libx264")
    active = "h264_qsv" if qsv_ok else ("libx264" if x264_ok else None)
    return {
        "listed_h264": sorted(set(listed)),
        "h264_qsv": "READY" if qsv_ok else "OPTIONAL",
        "libx264": "READY" if x264_ok else ("MISSING" if "libx264" not in listed else "FAILED"),
        "active_h264": active,
    }


def _candidate_python_interpreters(workspace: Path) -> list[Path]:
    """Return deduplicated list of existing candidate Python interpreters."""
    raw: list[Path] = [Path(sys.executable)]
    for env_key in ("INDIC_TINY_ENV_PYTHON", "VOICE_ENV_PYTHON", "MITHI_ENV_PYTHON"):
        v = os.environ.get(env_key, "").strip()
        if v:
            raw.append(Path(v).expanduser())
    for base in (workspace, SKILL_ROOT):
        for venv_name in (".venv", "venv"):
            raw.append(base / venv_name / "Scripts" / "python.exe")
            raw.append(base / venv_name / "bin" / "python")

    seen: set[Path] = set()
    ordered: list[Path] = []
    for p in raw:
        try:
            res = p.resolve()
        except OSError:
            continue
        if res.is_file() and res not in seen:
            seen.add(res)
            ordered.append(res)
    return ordered


def _probe_python_packages(py_exe: Path) -> dict[str, object]:
    """Actually verify Python version and package importability/versions in target interpreter."""
    pkg_pairs = (
        ("PIL", "Pillow"),
        ("numpy", "numpy"),
        ("onnxruntime", "onnxruntime"),
        ("edge_tts", "edge-tts"),
        ("kokoro_onnx", "kokoro-onnx"),
        ("piper", "piper-tts"),
    )
    if py_exe.resolve() == Path(sys.executable).resolve():
        ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        ok_ver = (sys.version_info.major, sys.version_info.minor) >= MIN_PYTHON
        pkgs: dict[str, str | None] = {}
        for mod_name, dist_name in pkg_pairs:
            if importlib.util.find_spec(mod_name) is not None:
                try:
                    importlib.import_module(mod_name)
                    try:
                        pkgs[dist_name] = importlib.metadata.version(dist_name)
                    except importlib.metadata.PackageNotFoundError:
                        pkgs[dist_name] = "installed"
                except Exception:
                    pkgs[dist_name] = None
            else:
                pkgs[dist_name] = None
        return {"version": ver, "meets_minimum": ok_ver, "packages": pkgs}

    code = (
        "import importlib, importlib.metadata, json, sys;"
        "res={'version': f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}',"
        f"'meets_minimum': tuple(sys.version_info[:2]) >= {MIN_PYTHON}, 'packages': {{}} }};"
        "pairs=[('PIL','Pillow'),('numpy','numpy'),('onnxruntime','onnxruntime'),('edge_tts','edge-tts'),('kokoro_onnx','kokoro-onnx'),('piper','piper-tts')];\n"
        "for m,d in pairs:\n"
        "  try:\n"
        "    importlib.import_module(m)\n"
        "    try: res['packages'][d]=importlib.metadata.version(d)\n"
        "    except Exception: res['packages'][d]='installed'\n"
        "  except Exception: res['packages'][d]=None\n"
        "print(json.dumps(res))"
    )
    rc, out, _ = _run_probe([str(py_exe), "-B", "-c", code], timeout=12)
    if rc == 0 and out.strip():
        try:
            return json.loads(out.strip().splitlines()[-1])
        except json.JSONDecodeError:
            pass
    return {"version": None, "meets_minimum": False, "packages": {d: None for _, d in pkg_pairs}}


def _probe_indic_tiny_pack(profile: dict) -> dict[str, object]:
    raw = str(profile.get("indic_tiny_models_dir") or "").strip() or os.environ.get("INDIC_TINY_MODELS_DIR", "").strip()
    pack_dir = Path(raw).expanduser() if raw else DEFAULT_INDIC_TINY_DIR
    required = (
        "config.json",
        "onnx/onnx_manifest.json",
        "onnx/text_encoder.onnx",
        "onnx/flow_decoder.onnx",
        "onnx/vocoder.onnx",
        "indic_tiny_tts/export/onnx_infer.py",
        "indic_tiny_tts/textnorm/latin_v1.py",
    )
    missing = [rel for rel in required if not (pack_dir / rel).is_file()]
    romanised_excluded = not (pack_dir / "indic_tiny_tts" / "textnorm" / "_data" / "romanised").exists()
    uncertain_lexicons = (
        "indic_tiny_tts/textnorm/_translit/lexicon/hi.tsv.gz",
        "indic_tiny_tts/textnorm/_translit/lexicon/MANIFEST.json",
        "indic_tiny_tts/textnorm/_data/caps_words.tsv",
        "indic_tiny_tts/textnorm/_data/lexicon_tts_hi.tsv",
        "indic_tiny_tts/textnorm/latin.py",
        "indic_tiny_tts/textnorm/_lexsrc.py",
        "indic_tiny_tts/textnorm/_caps_words.py",
        "indic_tiny_tts/textnorm/en.py",
        "indic_tiny_tts/frontend/en_infer.py",
    )
    uncertain_lexicons_excluded = all(not (pack_dir / rel).exists() for rel in uncertain_lexicons)
    ready = pack_dir.is_dir() and not missing and romanised_excluded and uncertain_lexicons_excluded
    return {
        "pack_id": "indic-tiny-tts-hindi",
        "voices": ["hi_M", "hi_F"],
        "ready": ready,
        "status": "READY" if ready else "MISSING",
        "missing": missing,
        "romanised_excluded": romanised_excluded,
        "uncertain_lexicons_excluded": uncertain_lexicons_excluded,
    }


def _check_tts_engine_and_models(workspace: Path, profile: dict, voice_pkgs: dict[str, str | None], override_mode: str | None) -> dict[str, object]:
    engine = (override_mode or str(profile.get("engine") or "indic-tiny-tts")).strip().lower()
    approved = bool(profile.get("approved_by_user", False))
    default_voice = str(profile.get("default_voice") or "").strip()

    pack_info = _probe_indic_tiny_pack(profile)
    onnx_ready = bool(voice_pkgs.get("onnxruntime") and voice_pkgs.get("numpy"))
    bundled_status = str(pack_info["status"])
    runtime_status = "READY" if onnx_ready else "MISSING"
    offline_mode_status = "AVAILABLE" if (pack_info["ready"] and onnx_ready) else "UNAVAILABLE"

    def _dir_ready(env_key: str, profile_key: str, default_sub: Path, required_files: tuple[str, ...]) -> bool:
        raw = str(profile.get(profile_key) or "").strip() or os.environ.get(env_key, "").strip()
        base = Path(raw).expanduser() if raw else default_sub
        return base.is_dir() and all((base / f).exists() for f in required_files)

    engine_ok = False
    model_ok = False
    note = ""
    if engine == "indic-tiny-tts":
        engine_ok = onnx_ready
        model_ok = bool(pack_info["ready"])
        note = "Bundled offline Hindi ONNX (hi_M, hi_F; CC-BY-4.0 acoustic + MIT Vocos + MIT latin-v1 + Unicode-3.0 CLDR DAYPART)"
    elif engine == "edge-tts":
        engine_ok = bool(voice_pkgs.get("edge-tts"))
        model_ok = engine_ok
        note = "Online neural TTS (review Microsoft Edge service terms before commercial monetization)"
    elif engine == "mithi":
        model_ok = _dir_ready("MITHI_MODELS_DIR", "mithi_models_dir", REFERENCES_DIR / "models" / "mithi-v2-flash", ("run.py", "config.json"))
        py_cfg = str(profile.get("mithi_env_python") or "").strip() or os.environ.get("MITHI_ENV_PYTHON", "").strip()
        engine_ok = Path(py_cfg).expanduser().is_file() if py_cfg else True
        note = "Offline Indian Hindi/Hinglish (Apache 2.0 weights; requires local model dir)"
    elif engine == "kokoro":
        engine_ok = bool(voice_pkgs.get("kokoro-onnx"))
        kok_dir = Path(str(profile.get("kokoro_models_dir") or "").strip() or os.environ.get("KOKORO_MODELS_DIR", "").strip() or (REFERENCES_DIR / "models" / "kokoro"))
        model_ok = kok_dir.is_dir() and (kok_dir / "voices-v1.0.bin").is_file() and ((kok_dir / "kokoro-v1.0.onnx").is_file() or (kok_dir / "kokoro-v1.0.int8.onnx").is_file())
        note = "Offline Kokoro-82M (Apache 2.0 weights + MIT wrapper + espeak-ng G2P)"
    elif engine == "piper":
        engine_ok = bool(voice_pkgs.get("piper-tts")) or shutil.which("piper") is not None
        pip_dir = Path(str(profile.get("piper_models_dir") or "").strip() or os.environ.get("PIPER_MODELS_DIR", "").strip() or (REFERENCES_DIR / "models" / "piper"))
        model_ok = pip_dir.is_dir() and any(pip_dir.glob("*.onnx"))
        note = "Offline Piper (check individual MODEL_CARD: Hindi voices may be CC BY-NC-SA 4.0 non-commercial)"
    elif engine == "custom":
        engine_ok = True
        model_ok = True
        note = "Human microphone / custom WAV recordings (--mode custom)"

    if not engine_ok or not model_ok:
        status = "MISSING"
    elif not approved or not default_voice:
        status = "NEEDS USER APPROVAL"
    else:
        status = "READY"

    return {
        "configured_engine": engine,
        "engine_available": engine_ok,
        "model_ready": model_ok,
        "bundled_voice": pack_info["pack_id"],
        "bundled_voice_status": bundled_status,
        "bundled_romanised_excluded": pack_info["romanised_excluded"],
        "bundled_uncertain_lexicons_excluded": pack_info["uncertain_lexicons_excluded"],
        "runtime_dependency_status": runtime_status,
        "offline_mode_status": offline_mode_status,
        "voice_approved": approved and bool(default_voice),
        "approval_status": status,
        "note": note,
    }


def _check_workspace_permissions_and_disk(workspace: Path) -> dict[str, object]:
    workspace.mkdir(parents=True, exist_ok=True)
    probe_dir = workspace / ".ai-video-studio"
    writable = False
    missing_folders = [f for f in REQUIRED_FOLDERS if not (workspace / f).is_dir()]
    try:
        probe_dir.mkdir(parents=True, exist_ok=True)
        probe_file = probe_dir / ".write_probe.tmp"
        probe_file.write_text("ok", encoding="utf-8")
        probe_file.unlink()
        writable = True
    except OSError:
        writable = False

    usage = shutil.disk_usage(workspace)
    free_gb = round(usage.free / (1024**3), 2)
    disk_status = "READY" if free_gb >= MIN_FREE_DISK_GB else ("OPTIONAL" if free_gb >= CRITICAL_FREE_DISK_GB else "FAILED")
    return {
        "writable": writable,
        "free_gb": free_gb,
        "disk_status": disk_status,
        "missing_folders": missing_folders,
    }


def run_lightweight_check(workspace: Path, state: dict, style_id: str | None = None) -> dict | None:
    """Fast check against saved setup-state.json; returns updated report if valid, else None to force full check."""
    if not state.get("setup_completed") or state.get("skill_version") != SKILL_VERSION:
        return None

    py_now = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    cached_py = state.get("python", {}).get("version")
    py_matches_active = py_now == cached_py

    # Check active interpreter packages in-process first (sub-millisecond), else probe workspace/skill venvs
    pkgs_ok = (importlib.util.find_spec("PIL") is not None) and (importlib.util.find_spec("numpy") is not None)
    if not pkgs_ok:
        for cand in _candidate_python_interpreters(workspace):
            if cand.resolve() == Path(sys.executable).resolve():
                continue
            rc, _, _ = _run_probe([str(cand), "-B", "-c", "import PIL, numpy"], timeout=6)
            if rc == 0:
                pkgs_ok = True
                break
        if not pkgs_ok:
            return None
    elif not py_matches_active:
        return None

    ffmpeg_exe = _resolve_tool_with_os_dirs("FFMPEG_EXE", ("ffmpeg.exe", "ffmpeg"))
    ffprobe_exe = _resolve_tool_with_os_dirs("FFPROBE_EXE", ("ffprobe.exe", "ffprobe"))
    if not ffmpeg_exe or not ffprobe_exe:
        return None

    rhubarb_exe = _resolve_tool_with_os_dirs("RHUBARB_EXE", ("rhubarb.exe", "rhubarb"))
    rhubarb_needed = style_id == "animated_storytelling"
    if rhubarb_needed and not rhubarb_exe:
        return None

    profile_path = REFERENCES_DIR / "voice-profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8")) if profile_path.is_file() else {}
    pack_info = _probe_indic_tiny_pack(profile)
    onnx_ok = bool(state.get("packages", {}).get("onnxruntime")) or importlib.util.find_spec("onnxruntime") is not None
    if not onnx_ok:
        for cand in _candidate_python_interpreters(workspace):
            if cand.resolve() == Path(sys.executable).resolve():
                continue
            rc, _, _ = _run_probe([str(cand), "-B", "-c", "import onnxruntime, numpy"], timeout=6)
            if rc == 0:
                onnx_ok = True
                break
    voice_approved = bool(profile.get("approved_by_user", False)) and bool(str(profile.get("default_voice") or "").strip())

    ws_chk = _check_workspace_permissions_and_disk(workspace)
    if not ws_chk["writable"] or ws_chk["disk_status"] == "FAILED":
        return None

    refreshed = dict(state)
    refreshed["check_mode"] = "lightweight"
    refreshed["checked_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    refreshed["reused_existing"] = True
    refreshed["workspace_writable"] = ws_chk["writable"]
    refreshed["free_disk_gb"] = ws_chk["free_gb"]
    cfg_engine = str(profile.get("engine") or "indic-tiny-tts").strip().lower()
    if refreshed["tts"].get("configured_engine") != cfg_engine:
        return None
    cached_onnx = bool(state.get("packages", {}).get("onnxruntime"))
    if cfg_engine == "indic-tiny-tts" and onnx_ok != cached_onnx:
        return None
    if cfg_engine == "indic-tiny-tts":
        refreshed["tts"]["engine_available"] = onnx_ok
        refreshed["tts"]["model_ready"] = bool(pack_info["ready"])
    refreshed["tts"]["bundled_voice_status"] = pack_info["status"]
    refreshed["tts"]["bundled_romanised_excluded"] = pack_info["romanised_excluded"]
    refreshed["tts"]["bundled_uncertain_lexicons_excluded"] = pack_info["uncertain_lexicons_excluded"]
    refreshed["tts"]["runtime_dependency_status"] = "READY" if (onnx_ok and pkgs_ok) else "MISSING"
    refreshed["tts"]["offline_mode_status"] = "AVAILABLE" if (pack_info["ready"] and onnx_ok) else "UNAVAILABLE"
    refreshed["tts"]["voice_approved"] = voice_approved
    refreshed["tts"]["approval_status"] = (
        "READY" if (refreshed["tts"].get("engine_available") and refreshed["tts"].get("model_ready") and voice_approved)
        else ("NEEDS USER APPROVAL" if (refreshed["tts"].get("engine_available") and refreshed["tts"].get("model_ready")) else "MISSING")
    )
    if rhubarb_exe and refreshed["tools"]["rhubarb"]["status"] != "READY":
        refreshed["tools"]["rhubarb"]["status"] = "READY"
    refreshed["feature_style_ready"] = True if (not rhubarb_needed or rhubarb_exe) else False
    refreshed["overall_status"] = "READY"
    return refreshed


def run_full_check(workspace: Path, style_id: str | None = None, override_tts: str | None = None) -> dict:
    """Execute complete verified environment, binary, encoder, TTS, and disk preflight checks."""
    os_ver = {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
    }

    # Detect compatible existing Python interpreter first to avoid duplicate venv setup
    candidates = _candidate_python_interpreters(workspace)
    active_info = _probe_python_packages(candidates[0])
    chosen_py = candidates[0]
    chosen_info = active_info
    reused_venv = False

    if not (active_info["meets_minimum"] and active_info["packages"]["Pillow"] and active_info["packages"]["numpy"]):
        for alt in candidates[1:]:
            alt_info = _probe_python_packages(alt)
            if alt_info["meets_minimum"] and alt_info["packages"]["Pillow"] and alt_info["packages"]["numpy"]:
                chosen_py = alt
                chosen_info = alt_info
                reused_venv = True
                break

    pkgs = chosen_info["packages"]
    py_ok = bool(chosen_info["meets_minimum"])
    req_pkgs_ok = bool(pkgs.get("Pillow") and pkgs.get("numpy"))

    ffmpeg_exe = _resolve_tool_with_os_dirs("FFMPEG_EXE", ("ffmpeg.exe", "ffmpeg"))
    ffprobe_exe = _resolve_tool_with_os_dirs("FFPROBE_EXE", ("ffprobe.exe", "ffprobe"))
    ff_ok, ff_ver, ff_err = _probe_binary_version(ffmpeg_exe, "-version")
    fp_ok, fp_ver, fp_err = _probe_binary_version(ffprobe_exe, "-version")
    enc_info = _probe_ffmpeg_encoders(ffmpeg_exe) if ff_ok and ffmpeg_exe else {
        "listed_h264": [], "h264_qsv": "MISSING", "libx264": "MISSING", "active_h264": None,
    }
    encoder_ok = bool(enc_info.get("active_h264"))

    rhubarb_exe = _resolve_tool_with_os_dirs("RHUBARB_EXE", ("rhubarb.exe", "rhubarb"))
    rh_ok, rh_ver, _ = _probe_binary_version(rhubarb_exe, "--version")
    rhubarb_required_for_style = style_id == "animated_storytelling"
    rhubarb_status = "READY" if rh_ok else ("MISSING" if rhubarb_required_for_style else "OPTIONAL")

    shotcut_exe = _resolve_tool_with_os_dirs("SHOTCUT_EXE", ("shotcut.exe", "shotcut"))
    sc_ok = bool(shotcut_exe and shotcut_exe.is_file())

    # Check any dedicated voice interpreter too (e.g., VOICE_ENV_PYTHON) so split-venv setups reuse cleanly
    voice_pkgs = dict(pkgs)
    for alt in candidates:
        if alt.resolve() != chosen_py.resolve():
            alt_pkgs = _probe_python_packages(alt).get("packages", {})
            for k, v in alt_pkgs.items():
                if v and not voice_pkgs.get(k):
                    voice_pkgs[k] = v
                    reused_venv = True

    profile_path = REFERENCES_DIR / "voice-profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8")) if profile_path.is_file() else {}
    tts_info = _check_tts_engine_and_models(workspace, profile, voice_pkgs, override_tts)

    ws_chk = _check_workspace_permissions_and_disk(workspace)

    # Strict Required (Class A) gate for showing/running the 4 styles
    mandatory_ready = all([
        py_ok,
        req_pkgs_ok,
        ff_ok,
        fp_ok,
        encoder_ok,
        ws_chk["writable"],
        ws_chk["disk_status"] != "FAILED",
    ])
    overall = "READY" if mandatory_ready else "FAILED"

    optional_missing: list[str] = []
    if enc_info.get("h264_qsv") != "READY":
        optional_missing.append("h264_qsv")
    if not rh_ok:
        optional_missing.append("rhubarb")
    if not sc_ok:
        optional_missing.append("shotcut")
    if not tts_info["engine_available"]:
        optional_missing.append(f"tts:{tts_info['configured_engine']}")

    recommendations: list[dict[str, str]] = []
    if not py_ok:
        recommendations.append({
            "category": "REQUIRED",
            "item": "Python >= 3.11 (required by onnxruntime 1.32.0; verified on Windows Python 3.14.2 & 3.14.10; 3.11–3.13 untested)",
            "status": "FAILED",
            "fix": "Install Python 3.11–3.14 from https://www.python.org/downloads/ (check 'Add Python to PATH'; verified on Windows 3.14.2 & 3.14.10).",
        })
    if not req_pkgs_ok:
        missing_list = [k for k in ("Pillow", "numpy") if not pkgs.get(k)]
        recommendations.append({
            "category": "REQUIRED",
            "item": f"Python packages ({', '.join(missing_list)})",
            "status": "MISSING",
            "fix": "Ask viewer approval, then run: `python -m pip install -r requirements.txt` (or `setup_check.py --install-python-deps --confirm-install`).",
        })
    if not ff_ok or not fp_ok:
        recommendations.append({
            "category": "REQUIRED",
            "item": "FFmpeg & FFprobe",
            "status": "MISSING",
            "fix": "Download official builds from https://ffmpeg.org/download.html (or `winget install Gyan.FFmpeg`), add its `bin` folder to PATH, or set `FFMPEG_EXE` / `FFPROBE_EXE`.",
        })
    elif not encoder_ok:
        recommendations.append({
            "category": "REQUIRED",
            "item": "H.264 Video Encoder (h264_qsv or libx264)",
            "status": "FAILED",
            "fix": "Install a standard FFmpeg build including libx264 (or enable Intel Quick Sync GPU drivers).",
        })
    if not rh_ok:
        recommendations.append({
            "category": "FEATURE-SPECIFIC",
            "item": "Rhubarb Lip Sync (only for Animated Storytelling 2D mouth sync)",
            "status": rhubarb_status,
            "fix": "Download from https://github.com/DanielSWolf/rhubarb-lip-sync/releases and add to PATH or set `RHUBARB_EXE` (Styles 1, 2, 4 work without it).",
        })
    if tts_info["approval_status"] != "READY":
        if tts_info["configured_engine"] == "indic-tiny-tts" and not tts_info["model_ready"]:
            fix_tts = "Bundled voice pack voice-packs/indic-tiny-tts-hindi is incomplete; re-extract the release archive."
        elif tts_info["configured_engine"] == "indic-tiny-tts" and not tts_info["engine_available"]:
            fix_tts = (
                "Ask viewer approval, then install onnxruntime>=1.17.0 (MIT License; v1.32.0 requires Python >=3.11; verified on Windows 3.14.2 & 3.14.10): "
                "`python scripts/setup_check.py --tts-mode indic-tiny-tts --install-python-deps --confirm-install` "
                "(or use `--mode custom` WAV recordings)."
            )
        elif not tts_info["engine_available"]:
            fix_tts = (
                "Install TTS package (`python -m pip install edge-tts`) after user confirmation, or use bundled `indic-tiny-tts` / `--mode custom` WAVs."
            )
        else:
            fix_tts = "Stage 3 will run a voice audition and wait for explicit VOICE APPROVED."
        recommendations.append({
            "category": "FEATURE-SPECIFIC",
            "item": f"TTS Voice ({tts_info['configured_engine']})",
            "status": str(tts_info["approval_status"]),
            "fix": fix_tts,
        })

    state_payload = {
        "schema_version": SKILL_VERSION,
        "skill_version": SKILL_VERSION,
        "check_mode": "full",
        "setup_completed": mandatory_ready,
        "overall_status": overall,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "os": os_ver,
        "python": {
            "version": chosen_info["version"],
            "executable_name": chosen_py.name,
            "source": _sanitized_source_label(chosen_py, "VOICE_ENV_PYTHON", workspace),
            "meets_minimum": py_ok,
            "reused_existing_env": reused_venv,
        },
        "packages": voice_pkgs,
        "required_packages_status": "READY" if req_pkgs_ok else "MISSING",
        "requested_style": style_id,
        "feature_style_ready": (True if (not rhubarb_required_for_style or rh_ok) else False),
        "tools": {
            "ffmpeg": {
                "status": "READY" if ff_ok else "MISSING",
                "version": ff_ver,
                "source": _sanitized_source_label(ffmpeg_exe, "FFMPEG_EXE", workspace) if ffmpeg_exe else "not_found",
                "error": ff_err,
            },
            "ffprobe": {
                "status": "READY" if fp_ok else "MISSING",
                "version": fp_ver,
                "source": _sanitized_source_label(ffprobe_exe, "FFPROBE_EXE", workspace) if ffprobe_exe else "not_found",
                "error": fp_err,
            },
            "encoders": enc_info,
            "rhubarb": {
                "status": rhubarb_status,
                "version": rh_ver,
                "source": _sanitized_source_label(rhubarb_exe, "RHUBARB_EXE", workspace) if rhubarb_exe else "not_found",
            },
            "shotcut": {
                "status": "READY" if sc_ok else "OPTIONAL",
                "version": None,
                "source": _sanitized_source_label(shotcut_exe, "SHOTCUT_EXE", workspace) if shotcut_exe else "not_found",
            },
        },
        "tts": tts_info,
        "workspace_writable": ws_chk["writable"],
        "free_disk_gb": ws_chk["free_gb"],
        "disk_status": ws_chk["disk_status"],
        "missing_folders": ws_chk["missing_folders"],
        "optional_missing": optional_missing,
        "recommendations": recommendations,
        "reused_existing": reused_venv or ff_ok or fp_ok or rh_ok or sc_ok,
    }
    return state_payload


def save_setup_state(workspace: Path, payload: dict) -> Path:
    """Persist non-sensitive setup state outside the Skill installation folder."""
    state_path = workspace / STATE_REL_PATH
    state_path.parent.mkdir(parents=True, exist_ok=True)
    # Persist compact non-sensitive state only (never store secrets, keys, or personal paths)
    allowed_keys = (
        "schema_version",
        "skill_version",
        "check_mode",
        "setup_completed",
        "overall_status",
        "checked_at_utc",
        "os",
        "python",
        "packages",
        "required_packages_status",
        "tools",
        "tts",
        "optional_missing",
        "workspace_writable",
        "free_disk_gb",
        "disk_status",
        "reused_existing",
    )
    compact = {k: payload[k] for k in allowed_keys if k in payload}
    state_path.write_text(json.dumps(compact, indent=2), encoding="utf-8")
    return state_path


def install_python_deps(workspace: Path, tts_mode: str | None = None) -> tuple[bool, str]:
    """Permission-gated installer for missing Python deps using pip, reusing existing compatible envs."""
    candidates = _candidate_python_interpreters(workspace)
    py_exe = candidates[0]
    merged_pkgs: dict[str, str | None] = {}
    for cand in candidates:
        c_pkgs = _probe_python_packages(cand).get("packages", {})
        for k, v in c_pkgs.items():
            if v and not merged_pkgs.get(k):
                merged_pkgs[k] = v
        if cand.resolve() != Path(sys.executable).resolve():
            try:
                if cand.resolve().is_relative_to(workspace.resolve()):
                    py_exe = cand
            except (OSError, ValueError):
                pass

    profile_path = REFERENCES_DIR / "voice-profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8")) if profile_path.is_file() else {}
    target_tts = (tts_mode or str(profile.get("engine") or "indic-tiny-tts")).strip().lower()

    needed: list[str] = []
    if not merged_pkgs.get("Pillow"):
        needed.append("pillow>=10.0.0")
    if not merged_pkgs.get("numpy"):
        needed.append("numpy>=1.24.0")
    if target_tts == "indic-tiny-tts" and not merged_pkgs.get("onnxruntime"):
        needed.append("onnxruntime>=1.17.0")
    if target_tts == "edge-tts" and not merged_pkgs.get("edge-tts"):
        needed.append("edge-tts>=6.1.0")

    if not needed:
        return True, f"Compatible Python packages already installed ({py_exe.name} / existing env); skipped duplicate install."

    cmd = [str(py_exe), "-m", "pip", "install", *needed]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        return False, f"pip install failed (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()[-500:]}"

    post = _probe_python_packages(py_exe)["packages"]
    required_post = ["Pillow", "numpy"]
    if target_tts == "indic-tiny-tts":
        required_post.append("onnxruntime")
    elif target_tts == "edge-tts":
        required_post.append("edge-tts")
    still_missing = [pkg for pkg in required_post if not post.get(pkg)]
    if still_missing:
        return False, f"Verification failed after install; still cannot import: {still_missing}"
    return True, f"Installed and verified packages: {', '.join(needed)}"


def print_viewer_report(report: dict, state_path: Path, show_styles: bool = True) -> None:
    os_i = report["os"]
    py_i = report["python"]
    tools = report["tools"]
    enc = tools["encoders"]
    tts = report["tts"]

    print(f"=== AI Video Studio v{SKILL_VERSION} - System Check ({report['check_mode'].upper()}) ===")
    print(f"OS / Platform   : {os_i['system']} {os_i['release']} ({os_i['machine']})")
    print(f"Python          : [{('READY' if py_i['meets_minimum'] else 'FAILED')}] Python {py_i['version']} ({py_i['source']})")
    print(f"Core Packages   : [{report['required_packages_status']}] Pillow={report['packages'].get('Pillow') or 'MISSING'} | numpy={report['packages'].get('numpy') or 'MISSING'}")
    print(f"FFmpeg          : [{tools['ffmpeg']['status']}] version={tools['ffmpeg']['version'] or 'N/A'} ({tools['ffmpeg']['source']})")
    print(f"FFprobe         : [{tools['ffprobe']['status']}] version={tools['ffprobe']['version'] or 'N/A'} ({tools['ffprobe']['source']})")
    print(f"Encoders (H264) : h264_qsv=[{enc.get('h264_qsv')}] | libx264=[{enc.get('libx264')}] -> active={enc.get('active_h264') or 'NONE'}")
    rh_desc = f"version={tools['rhubarb']['version']} ({tools['rhubarb']['source']})" if tools["rhubarb"].get("version") else "Animated Storytelling character lip sync"
    print(f"Rhubarb LipSync : [{tools['rhubarb']['status']}] ({rh_desc})")
    print(f"Shotcut Editor  : [{tools['shotcut']['status']}] (.mlt timeline review)")
    print(f"Bundled Voice   : [{tts.get('bundled_voice_status', 'MISSING')}] indic-tiny-tts-hindi (hi_M, hi_F | rev 0ec94473)")
    print(f"Voice Runtime   : [{tts.get('runtime_dependency_status', 'MISSING')}] onnxruntime={report['packages'].get('onnxruntime') or 'MISSING'} | numpy={report['packages'].get('numpy') or 'MISSING'}")
    print(f"Offline Mode    : [{tts.get('offline_mode_status', 'UNAVAILABLE')}]")
    print(f"Voice / TTS     : [{tts['approval_status']}] engine={tts['configured_engine']} | edge-tts={report['packages'].get('edge-tts') or 'optional'}")
    print(f"Workspace Disk  : [{report['disk_status']}] writable={report['workspace_writable']} | free={report['free_disk_gb']} GB")
    print(f"Setup State     : {state_path}")
    print(f"\nOVERALL SETUP STATUS: [{report['overall_status']}]")

    if report["recommendations"]:
        print("\nAction Items & Official Fix Instructions:")
        for rec in report["recommendations"]:
            print(f"  - [{rec['status']}] ({rec['category']}) {rec['item']}\n      Fix: {rec['fix']}")

    if report["overall_status"] == "READY" and show_styles:
        if not report.get("feature_style_ready", True):
            print("\n[NEEDS USER APPROVAL] Feature-Specific Dependency Missing for Animated Storytelling:")
            print("  Rhubarb Lip Sync is [MISSING]. Without it, 2D character mouth lip-sync cannot run.")
            print("  Options: 1) Download Rhubarb from https://github.com/DanielSWolf/rhubarb-lip-sync/releases")
            print("           2) Or choose Styles 1, 2, or 4 (ready now without Rhubarb).")
        print("\nApproved Video Styles Ready (1-4):")
        for num, pid, title, rel_doc in VIDEO_STYLES_SUMMARY:
            extra = ""
            if pid == "animated_storytelling" and tools["rhubarb"]["status"] != "READY":
                extra = " [Rhubarb MISSING - install for 2D lip sync]"
            print(f"  {num}. {title} [{pid}] -> {rel_doc}{extra}")
    elif report["overall_status"] != "READY":
        print("\n[BLOCKED] Resolve [MISSING] / [FAILED] REQUIRED items above before selecting a video style.")


def main() -> int:
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="AI Video Studio first-run system check & setup verification.")
    parser.add_argument("--workspace", type=Path, default=None, help="Target user project workspace (outside Skill folder)")
    parser.add_argument("--style", default=None, choices=list(ALLOWED_STYLE_IDS), help="Optional target style check (e.g. animated_storytelling)")
    parser.add_argument("--tts-mode", default=None, choices=["indic-tiny-tts", "edge-tts", "mithi", "kokoro", "piper", "custom"], help="Check specific TTS engine")
    parser.add_argument("--check-setup", "--force", dest="force", action="store_true", help="Force full check ignoring cached setup-state.json (/check-setup)")
    parser.add_argument("--install-python-deps", action="store_true", help="Install missing Python packages (requires --confirm-install or interactive approval)")
    parser.add_argument("--confirm-install", action="store_true", help="Explicit user approval to install missing Python dependencies")
    parser.add_argument("--no-prompt", action="store_true", help="Do not block on interactive terminal input")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    args = parser.parse_args()

    workspace = detect_workspace_root(args.workspace)
    state_path = workspace / STATE_REL_PATH

    if args.install_python_deps:
        approved = args.confirm_install
        if not approved and not args.no_prompt and sys.stdin.isatty():
            reply = input("[NEEDS USER APPROVAL] Install missing Python packages via pip now? [y/N]: ").strip().lower()
            approved = reply in {"y", "yes"}
        if not approved:
            msg = "[NEEDS USER APPROVAL] Installation skipped. Pass --confirm-install after user approves pip install."
            if args.json:
                print(json.dumps({"status": "NEEDS USER APPROVAL", "message": msg}, indent=2))
            else:
                print(msg)
            return 2
        ok, msg = install_python_deps(workspace, tts_mode=args.tts_mode)
        if not ok:
            print(f"[FAILED] {msg}")
            return 1
        print(f"[READY] {msg}")
        args.force = True

    report = None
    if not args.force and not args.tts_mode and state_path.is_file():
        try:
            cached = json.loads(state_path.read_text(encoding="utf-8"))
            report = run_lightweight_check(workspace, cached, style_id=args.style)
        except (OSError, json.JSONDecodeError):
            report = None

    if report is None:
        report = run_full_check(workspace, style_id=args.style, override_tts=args.tts_mode)

    save_setup_state(workspace, report)

    if args.json:
        out = dict(report)
        out["setup_state_file"] = str(state_path)
        if report["overall_status"] == "READY":
            out["available_styles"] = [
                {"number": n, "preset_id": p, "name": t, "style_doc": d}
                for n, p, t, d in VIDEO_STYLES_SUMMARY
            ]
        print(json.dumps(out, indent=2))
    else:
        print_viewer_report(report, state_path, show_styles=True)

    return 0 if report["overall_status"] == "READY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
