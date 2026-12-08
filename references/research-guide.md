# Stage 1: Topic Research & Fact-Checking Guide

Conduct structured topic research and source verification using Antigravity's built-in `search_web` tool and `research` subagent (no paid external research APIs).

## Deliverables

Write three clean markdown files in the active workspace:
1. `01-Research/Topics/<project_id>-topic-brief.md`
   - Core premise, audience takeaway, suggested 3-second hook angle, 4-to-6 key story/fact beats, and tone notes.
2. `01-Research/Sources/<project_id>-sources.md`
   - Primary & official reference URLs (with access notes and publication/attribution requirements if historical archives or CC-BY media are cited).
3. `01-Research/Fact-Checking/<project_id>-facts.md`
   - Verified numbers, dates, names, and explicitly flagged uncertainties or disputed historical interpretations so the script never hallucinates unverified claims.

## Rules

- Always verify dates, missions, names, and technical commands from primary documentation or reputable encyclopedias before drafting scripts.
- Distinguish verified facts from traditional legends or historical hypotheses (for example in `historical_epic` or `cinematic_documentary`).
- Update pipeline status when done:
  ```bash
  python scripts/pipeline_status.py --project-id <id> --stage research --status done --note "Research brief and verified facts complete"
  ```
