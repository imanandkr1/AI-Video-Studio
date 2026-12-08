# Stage 7: Thumbnail & YouTube SEO Package Guide

Create high-click `1280x720` YouTube thumbnail artwork (with readable left scrim + badge + bold typography) and synced SEO metadata + source credits.

## Thumbnail Generation

1. Generate clean hero artwork via `image-generator` (saved to `10-Thumbnails/<project_id>-bg.png`) **or** run `create_thumbnail.py` with its crisp built-in studio gradient.
2. Composite bold readable typography under `2 MB`:
   ```bash
   python scripts/create_thumbnail.py \
     --project-id <project_id> \
     --headline "SHORT HOOK HEADLINE" \
     --badge "SHORTS" \
     --bg-image 10-Thumbnails/<project_id>-bg.png \
     --out 10-Thumbnails/<project_id>-thumbnail.png
   ```

## YouTube SEO & Provenance Package

Write `02-Copywriting/<project_id>-seo.md` containing:
- **3 Catchy Titles** (high CTR, accurate, zero clickbait)
- **Shorts / Video Description** (Hinglish summary + key takeaways)
- **Timestamps / Chapters** derived directly from `09-Video-Projects/<project_id>/scene_timings.json`
- **Source & Media Credits:** Cite `01-Research/Sources/<project_id>-sources.md` plus `05-Visual-Assets/B-Roll/<project_id>/stock_metadata.json` for any `CC-BY` / Public Domain / archival clips or AI-recreated scenes clearly labeled as illustrative recreations.
- **Tags & Hashtags** (`#Shorts`, topic keywords)
