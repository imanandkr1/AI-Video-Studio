"""Unified Shotcut 26.x MLT XML timeline exporter."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from .ffmpeg_pipeline import FPS


def write_shotcut_mlt(
    mlt_path: Path,
    project_id: str,
    width: int,
    height: int,
    scene_entries: list[tuple[Path, float]],
    voiceover_wav: Path,
    total_dur: float,
    music_wav: Path | None = None,
) -> None:
    """Export an editable Shotcut MLT XML file preserving video, voiceover, and optional BGM tracks."""
    mlt_path.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, int(round(total_dur * FPS)))
    producers_xml: list[str] = []
    playlist_v_xml: list[str] = []

    for idx, (asset_path, dur) in enumerate(scene_entries):
        frames = max(1, int(round(dur * FPS)))
        pid = f"producer_{idx}"
        out_f = frames - 1
        producers_xml.append(
            f'  <producer id="{pid}" in="0" out="{out_f}">\n'
            f'    <property name="resource">{escape(str(asset_path))}</property>\n'
            f'    <property name="length">{frames}</property>\n'
            f'  </producer>'
        )
        playlist_v_xml.append(f'    <entry producer="{pid}" in="0" out="{out_f}"/>')

    vo_out = total_frames - 1
    producers_xml.append(
        f'  <producer id="producer_vo" in="0" out="{vo_out}">\n'
        f'    <property name="resource">{escape(str(voiceover_wav))}</property>\n'
        f'    <property name="length">{total_frames}</property>\n'
        f'  </producer>'
    )

    music_track_xml = ""
    music_playlist_xml = ""
    if music_wav and music_wav.is_file():
        producers_xml.append(
            f'  <producer id="producer_bgm" in="0" out="{vo_out}">\n'
            f'    <property name="resource">{escape(str(music_wav))}</property>\n'
            f'    <property name="length">{total_frames}</property>\n'
            f'  </producer>'
        )
        music_playlist_xml = f'  <playlist id="playlist_a2">\n    <entry producer="producer_bgm" in="0" out="{vo_out}"/>\n  </playlist>\n'
        music_track_xml = '    <track producer="playlist_a2" hide="video"/>\n'

    xml_text = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<mlt LC_NUMERIC="C" version="7.0.0" title="{escape(project_id)}" producer="main_bin">\n'
        f'  <profile description="HD {width}x{height} {FPS}fps" width="{width}" height="{height}" '
        f'progressive="1" sample_aspect_num="1" sample_aspect_den="1" '
        f'display_aspect_num="{width}" display_aspect_den="{height}" '
        f'frame_rate_num="{FPS}" frame_rate_den="1" colorspace="709"/>\n'
        + "\n".join(producers_xml)
        + "\n"
        + '  <playlist id="main_bin"><property name="xml_retain">1</property></playlist>\n'
        + '  <playlist id="playlist_v1">\n'
        + "\n".join(playlist_v_xml)
        + "\n  </playlist>\n"
        + '  <playlist id="playlist_a1">\n'
        + f'    <entry producer="producer_vo" in="0" out="{vo_out}"/>\n'
        + '  </playlist>\n'
        + music_playlist_xml
        + f'  <tractor id="tractor0" in="0" out="{vo_out}">\n'
        + '    <track producer="playlist_v1"/>\n'
        + '    <track producer="playlist_a1" hide="video"/>\n'
        + music_track_xml
        + '  </tractor>\n'
        + '</mlt>\n'
    )
    mlt_path.write_text(xml_text, encoding="utf-8")
