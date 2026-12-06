---
description: Phase 3b - Sangeetkar composes the song note by note (03_score.json) and renders real audio - instrumental, guide-voice demo and MIDI - with the studio's own synthesizer
argument-hint: <slug> [direction, e.g. "chorus higher, slower verse, more santoor"]
---
Compose and render SWARA-AI audio for: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/studio-conventions/SKILL.md`. The lyrics should be approved and `03_arrangement.md` should exist; if the arrangement is missing, run `swara-ai:vadyavrinda` first (or ask the user whether to compose without it).
Delegate to `swara-ai:sangeetkar` with `SONG: songs/<slug>`, `JOB: score` and any direction as USER FEEDBACK (a revision if `03_score.json` exists). Handle `NEEDS USER` (for example numpy/ffmpeg not installed: show the user the `pip install -r requirements.txt` command and ask before running it).
Show the user: the section timeline and total length, the vocal range, the hook in sargam, and the files `songs/<slug>/audio/<slug>_demo.mp3` (melody demo), `<slug>_instrumental.mp3` (backing track) and `<slug>.mid` (for a DAW). Say plainly that the guide voice sings the melody on the lyric's vowels, not words. Ask the user to listen and give notes (tune, tempo, key, instruments, energy per section); loop sangeetkar with their words verbatim. Suggest `/swara-ai:vocal-guide <slug>` next.
