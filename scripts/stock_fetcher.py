"""Automated zero-API-key CC0 / Public Domain / CC-BY stock video fetcher via Wikimedia Commons."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.parse
import urllib.request

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _studio_paths import resolve_executable  # noqa: E402

DEFAULT_FFPROBE = resolve_executable("FFPROBE_EXE", ("ffprobe.exe", "ffprobe"))
USER_AGENT = "AIVideoStudio/1.0 (https://localhost; educational-video-pipeline)"
PD_LICENSES = {"CC0", "Public domain", "CC-PD-Mark", "PD"}
CCBY_LICENSES = {"CC BY 4.0", "CC BY 3.0", "CC BY 2.0"}


def strip_html(raw: str) -> str:
    return re.sub(r"<[^>]+>", "", raw or "").strip()


def search_wikimedia_videos(query: str, limit: int = 12, allow_ccby: bool = True, min_width: int = 720) -> list[dict]:
    """Query Wikimedia Commons API for verified commercial-permitted video clips."""
    allowed = set(PD_LICENSES) | (set(CCBY_LICENSES) if allow_ccby else set())
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": f"filetype:video {query}",
            "gsrlimit": max(10, limit * 4),
            "prop": "videoinfo",
            "viprop": "url|size|mime|extmetadata",
            "format": "json",
        }
    )
    req = urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{params}", headers={"User-Agent": USER_AGENT})
    data = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})

    results: list[dict] = []
    for page in pages.values():
        vi = (page.get("videoinfo") or [{}])[0]
        mime = str(vi.get("mime") or "")
        extmeta = vi.get("extmetadata") or {}
        lic = str((extmeta.get("LicenseShortName") or {}).get("value") or "").strip()
        width = int(vi.get("width") or 0)
        height = int(vi.get("height") or 0)
        dur = float(vi.get("duration") or 0.0)
        size_mb = round(float(vi.get("size") or 0) / 1_048_576, 2)
        url = str(vi.get("url") or "")

        if not mime.startswith("video/") or not url:
            continue
        if lic not in allowed or "nc" in lic.lower():
            continue
        if width < min_width or dur < 5.0 or dur > 90.0 or size_mb > 60.0:
            continue

        artist = strip_html(str((extmeta.get("Artist") or {}).get("value") or "Wikimedia Commons Contributor"))
        results.append(
            {
                "title": str(page.get("title") or ""),
                "url": url,
                "mime": mime,
                "width": width,
                "height": height,
                "duration_sec": round(dur, 2),
                "size_mb": size_mb,
                "license": lic,
                "attribution_required": lic not in PD_LICENSES,
                "author": artist[:120],
            }
        )

    results.sort(key=lambda r: (0 if r["license"] in PD_LICENSES else 1, -r["width"], r["size_mb"]))
    return results


def download_and_probe(candidates: list[dict], out_dir: Path, max_clips: int, ffprobe: Path) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[dict] = []
    seen_titles: set[str] = set()

    for cand in candidates:
        if len(saved) >= max_clips:
            break
        if cand["title"] in seen_titles:
            continue
        seen_titles.add(cand["title"])

        ext = ".ogv" if "ogg" in cand["mime"] else ".webm"
        dest = out_dir / f"stock_{len(saved) + 1:02d}{ext}"
        req = urllib.request.Request(cand["url"], headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as fp:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                fp.write(chunk)

        if ffprobe.is_file():
            raw = subprocess.check_output(
                [str(ffprobe), "-v", "error", "-show_entries", "format=duration:stream=width,height,codec_name", "-of", "json", str(dest)],
                text=True,
            )
            info = json.loads(raw)
            vstream = next((s for s in info.get("streams", []) if s.get("width")), None)
            if not vstream:
                dest.unlink(missing_ok=True)
                continue
            cand["verified_width"] = int(vstream["width"])
            cand["verified_height"] = int(vstream["height"])
            cand["verified_duration_sec"] = round(float(info["format"]["duration"]), 2)

        cand["local_path"] = str(dest)
        saved.append(cand)
        print(f"[OK] {dest.name}: {cand['title']} | {cand['width']}x{cand['height']} | {cand['duration_sec']}s | {cand['license']}")

    return saved


def main() -> int:
    parser = argparse.ArgumentParser(description="Automatically fetch commercial-safe stock videos from Wikimedia Commons.")
    parser.add_argument("--queries", nargs="+", required=True, help="Search phrases (e.g. 'temple' 'sunset clouds')")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--min-width", type=int, default=1080)
    parser.add_argument("--pd-only", action="store_true", help="Restrict strictly to CC0 / Public domain")
    parser.add_argument("--ffprobe", type=Path, default=DEFAULT_FFPROBE)
    args = parser.parse_args()

    pool: list[dict] = []
    for q in args.queries:
        pool.extend(search_wikimedia_videos(q, limit=args.limit, allow_ccby=not args.pd_only, min_width=args.min_width))

    out_dir = args.out_dir.expanduser().resolve()
    saved = download_and_probe(pool, out_dir, args.limit, args.ffprobe)
    manifest = out_dir / "stock_manifest.json"
    manifest.write_text(json.dumps({"queries": args.queries, "clips": saved}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Saved {len(saved)} verified stock clip(s) -> {manifest}")
    return 0 if saved else 1


if __name__ == "__main__":
    sys.exit(main())
