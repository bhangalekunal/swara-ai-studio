---
description: Phase 5 - Prakashak creates titles, metadata, descriptions, cover-art prompt and social hooks, then builds PACKAGE.md
argument-hint: <slug> [artist name / credits]
---
Run SWARA-AI phase 5 for: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/studio-conventions/SKILL.md`. If the user gave an artist name or credits, save them in `studio/artist-profile.json` (create it from `${CLAUDE_PLUGIN_ROOT}/templates/artist-profile.example.json` if missing). Delegate to `swara-ai:prakashak` with `SONG: songs/<slug>` and the user's words as USER FEEDBACK. Show the user the title options with the recommendation, the cover-art prompt in a code block, one social hook, and the paths to `PACKAGE.md` and `package.json`. Remind them that the studio never uploads or publishes: they release through their distributor.
