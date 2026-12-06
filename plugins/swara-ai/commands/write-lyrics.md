---
description: Phase 2 - Geetkar writes or revises the Marathi lyrics, then Dhwani builds the phonetic engine sheet
argument-hint: <slug> [notes for the lyricist]
---
Run SWARA-AI phase 2 for: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/studio-conventions/SKILL.md`. The song must have a blueprint (`01_blueprint.md`); if not, run the `swara-ai:sangeetkar` agent first.
1. Delegate to `swara-ai:geetkar` with `SONG: songs/<slug>` and any notes as USER FEEDBACK.
2. Run `swara.py check` and `swara.py meter`; send unexplained lyric errors or meter warnings back to `swara-ai:geetkar` once as `STUDIO CHECK:` lines. Then show the user the hook, the alternatives and the full Devanagari lyrics; ask them to approve or give notes. Loop geetkar with their notes (max 3 rounds).
3. On approval set `song.json.approvals.lyrics = true`, status `lyrics-approved`, then delegate to `swara-ai:dhwani` with `JOB: phonetic`.
4. Report the paths of `02_lyrics.md`, `02_lyrics_devanagari.txt` and `02_lyrics_phonetic.txt`. Suggest `/swara-ai:arrange <slug>` next.
