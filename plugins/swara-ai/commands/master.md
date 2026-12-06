---
description: Master the studio audio to -14 LUFS MP3s, or mix a vocal you recorded over the instrumental into a final master
argument-hint: <slug> [path to your recorded vocal] [offset/level notes, e.g. "starts 0.3 s late, vocal a bit loud"]
---
Master SWARA-AI audio for: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/studio-conventions/SKILL.md`. The song needs `audio/<slug>_instrumental.wav` from `/swara-ai:compose`; if it is missing, say so and suggest that command.
- **No vocal file given:** delegate to `swara-ai:dhwani` with `SONG: songs/<slug>` and `JOB: vocal-guide` if `04_vocal_production.md` is missing, otherwise run `python "${CLAUDE_PLUGIN_ROOT}/scripts/master_audio.py" songs/<slug>` yourself and show the loudness from `audio/master_report.json`.
- **Vocal file given:** check the file exists (never move or change it), then delegate to `swara-ai:dhwani` with `JOB: mix-vocal` and the user's words verbatim as USER FEEDBACK. Show the master paths and loudness, and ask the user to listen for timing and level; loop with their notes.
Nothing is uploaded or published.
