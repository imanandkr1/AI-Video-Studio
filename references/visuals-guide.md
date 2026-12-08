# Stage 4: Multi-Style Visual Preparation Guide

Prepare crisp `9:16` (`1080x1920`) visual assets matching the selected style cleanly without flat static slideshows.

## Asset Acquisition Paths

1. **Automated CC0 / Public Domain / CC-BY Moving B-Roll (`scripts/stock_fetcher.py`):**
   ```bash
   python scripts/stock_fetcher.py \
     --query "space rocket launch" \
     --out-dir 05-Visual-Assets/B-Roll/<project_id> \
     --limit 4
   ```
   - Logs provenance (`title`, `license`, `author`, `source_url`) inside `stock_metadata.json` so attribution is preserved for SEO descriptions.
2. **Custom AI Artwork / Foreground Cutouts / Character Sprites (`image-generator` subagent):**
   - For **`historical_epic`:** Generate painterly scenes + isolated chroma/clean foreground hero sprites (`fg_character`). Keep scenes cleanly framed for `9:16`.
   - For **`animated_storytelling`:**
     - **Single-Narrator Mode:** Use your own front-facing 2D cartoon narrator portrait (`default_narrator_2d.png` bundled cleanly in `styles/animated-storytelling/assets/` as starter fallback) + rich character-free background scenes.
     - **Multi-Character Puppet Mode:** Generate **character-free** background worlds + separate isolated full-body character sprites on flat solid green `#00FF00` or pure `#FFFFFF` studio backdrops (mouth **CLOSED neutral**, eyes **OPEN** looking forward so Rhubarb lip sync & blink overlay attach cleanly without artifacts).
3. **Real UI Screenshots & Terminal Cards (`educational_tutorial`):**
   - Capture real application/IDE screenshots or pair starter backdrops (`styles/educational-tutorial/assets/`) with `ui_focus_highlight` / `code_terminal` overlays.
4. **Fallback Branded Visual Cards & Asset Normalization (`scripts/generate_visual_cards.py`):**
   ```bash
   python scripts/generate_visual_cards.py --storyboard 04-Storyboards/<project_id>-storyboard.json
   ```
   - Produces `09-Video-Projects/<project_id>/visual_manifest.json`.
