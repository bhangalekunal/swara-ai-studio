---
description: Phase 4 - Dhwani writes the vocal persona, recording guide, pronunciation table and mix guide, and masters the studio audio to -14 LUFS
argument-hint: <slug>
---
Run SWARA-AI phase 4 for: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/studio-conventions/SKILL.md`. Delegate to `swara-ai:dhwani` with `SONG: songs/<slug>` and `JOB: vocal-guide` (add `JOB: phonetic` too if `02_lyrics_phonetic.txt` is missing). Show the user the vocal persona line, the pronunciation table, the LUFS target and (if the song has audio) the masters' loudness from `audio/master_report.json`, with the path to `04_vocal_production.md`. Suggest `/swara-ai:release-pack <slug>` next.
