---
description: Phase 1 only - Sangeetkar creates (or revises) the sonic blueprint for a Marathi song
argument-hint: <slug or new concept> [changes]
---
Run SWARA-AI phase 1 for: **$ARGUMENTS**

Read `${CLAUDE_PLUGIN_ROOT}/skills/studio-conventions/SKILL.md`. If the argument names an existing `songs/<slug>`, this is a revision: pass the requested changes as USER FEEDBACK. Otherwise create the song with `python "${CLAUDE_PLUGIN_ROOT}/scripts/swara.py" new <slug> --idea "<concept>"` first. Delegate to the `swara-ai:sangeetkar` agent, handle `NEEDS USER`, then show the user a short summary of the blueprint and the path to `01_blueprint.md`. Suggest `/swara-ai:write-lyrics <slug>` next.
