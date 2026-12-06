---
description: Describe what went wrong in a take (the studio demo, your recording, or a Suno/Udio take) - SWARA-AI fixes the score, the mix, spellings, prompts or lyric lines
argument-hint: <slug> <what you heard, e.g. "ज्ञान sung as gyaan, chorus too Bollywood, drums weak">
---
The user listened to a take of a SWARA-AI song and reports: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/studio-conventions/SKILL.md`. You cannot hear the audio: work only from the user's description, and ask for details if it is vague (which section, which word, what it sounded like).
Sort each problem and delegate with the user's words verbatim as USER FEEDBACK:
- **Studio demo: tune, key, tempo, rhythm, instruments, energy, length** → `swara-ai:sangeetkar` with `JOB: score` (revises `03_score.json`, re-renders, re-masters).
- **Your recorded vocal: timing, level, harshness in the mix** → `swara-ai:dhwani` with `JOB: mix-vocal`.
- **Mispronounced word / accent** → `swara-ai:dhwani` (alternative spellings, update the phonetic sheet and table). If no spelling can fix it → `swara-ai:geetkar` to replace the word, then `swara-ai:dhwani` again.
- **Wrong style, energy, instruments, tempo, vocal type** → `swara-ai:vadyavrinda` (new prompt variants, one change each, old prompts kept in history).
- **Line too long / rushed / awkward to sing** → `swara-ai:geetkar` (change only those lines), then `swara-ai:dhwani` (`JOB: phonetic`).
If Geetkar changed any Devanagari line, show the user the changed lines and get their OK before packaging (it updates `approvals.lyrics`).
Then run `python "${CLAUDE_PLUGIN_ROOT}/scripts/swara.py" package songs/<slug>` to rebuild the package, and show the user exactly what to paste into the engine next (changed lines or the new prompt in code blocks), plus a tip such as using the engine's section replace for a single line.
