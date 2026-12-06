---
description: Phase 3 - Vadyavrinda maps the instrumentation (with the studio renderer's styles) and writes optional Suno/Udio prompts
argument-hint: <slug> [direction, e.g. "more dhol-tasha, less synth"]
---
Run SWARA-AI phase 3 for: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/studio-conventions/SKILL.md`. The lyrics should be approved (`song.json.approvals.lyrics`); if they are not, tell the user and ask whether to continue anyway.
Delegate to `swara-ai:vadyavrinda` with `SONG: songs/<slug>` and any direction as USER FEEDBACK. If it lists cue-tag changes, send them to `swara-ai:dhwani` with `JOB: phonetic`. Show the user the instrument map summary and the three short prompts in code blocks with character counts, plus the exclude styles. Suggest `/swara-ai:compose <slug>` next (composes and renders the audio).
