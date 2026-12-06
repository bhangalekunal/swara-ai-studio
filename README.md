# SWARA-AI Studio (स्वर-AI)

A Claude Code plugin marketplace with **`swara-ai`**: a five-agent Marathi music studio. Every agent runs on **Claude Opus 5.5**. Give it a song concept and it delivers a release-ready **Song Production Package**: blueprint, original Marathi lyrics (Devanagari + engine-optimised phonetic Roman), arrangement, Suno/Udio prompts, vocal and mastering guide, metadata, cover-art prompt and social hooks.

## Studio agents
| Agent | Role | Phase | Output |
|---|---|---|---|
| `sangeetkar` (संगीतकार) | Music director & composer | 1 | `01_blueprint.md`: genre, raga/scale, key, BPM, taal, emotional arc, melodic plan, structure + syllable targets |
| `geetkar` (गीतकार) | Lyricist & poet | 2 | `02_lyrics.md` (official Devanagari + meaning), `02_lyrics_devanagari.txt` (engine copy) |
| `dhwani` (ध्वनी) | Vocal director & mix/master engineer | 2b, 4 | `02_lyrics_phonetic.txt` (phonetic sheet with vocal cues), `04_vocal_production.md` (persona, pronunciation table, EQ/reverb, -14 LUFS) |
| `vadyavrinda` (वाद्यवृंद) | Arranger & sound designer | 3 | `03_arrangement.md` (instrument map), `03_prompts.json` (3 short prompts under 200 chars, 1 detailed, exclude styles, Udio tags) |
| `prakashak` (प्रकाशक) | A&R, metadata & distribution | 5 | `05_release.md`, `05_metadata.json`, then `PACKAGE.md` + `package.json` |

## Commands
- `/swara-ai:make-song <concept>`: the full 5-phase pipeline with checkpoints (blueprint, lyrics approval)
- `/swara-ai:blueprint`, `/swara-ai:write-lyrics`, `/swara-ai:arrange`, `/swara-ai:vocal-guide`, `/swara-ai:release-pack`: single phases
- `/swara-ai:fix-take <slug> <what you heard>`: after generating in Suno/Udio, fix mispronounced words, prompts or lines
- `/swara-ai:studio-status`: every song, its phase and next step

## Knowledge skills
`studio-conventions` (pipeline, files, ownership, handoff rule, guardrails), `marathi-lyric-craft` (forms, chhanda, yamak/anupras, hooks, avoiding "translated English"), `raga-taal-reference` (ragas, taals, BPMs, genre recipes, instruments), `ai-audio-prompting` (Suno/Udio fields, prompt formula, metatags), `marathi-pronunciation` (ळ, ज्ञ, क्ष, ण, ऋ, anusvara, च/ज, accidental-English check), `release-specs` (LUFS, cover art, metadata, YouTube copy, rights).

## Install
```bash
/plugin marketplace add bhangalekunal/swara-ai-studio
/plugin install swara-ai@swara-ai-studio
# update later
/plugin marketplace update swara-ai-studio
```
To try local changes, add the cloned folder instead: `/plugin marketplace add <path-to>/swara-ai-studio`.
Python 3.9+ is needed for `scripts/swara.py` (standard library only, nothing to install).

## Workspace layout
```
studio/artist-profile.json   studio/catalog.md
songs/<slug>/song.json
             01_blueprint.md
             02_lyrics.md  02_lyrics_devanagari.txt  02_lyrics_phonetic.txt
             03_arrangement.md  03_prompts.json
             04_vocal_production.md
             05_release.md  05_metadata.json
             PACKAGE.md  package.json      (built by swara.py package)
             _old/                          (earlier versions)
```

## Script
```bash
python plugins/swara-ai/scripts/swara.py new pahila-paaus --idea "monsoon first-love bhavgeet"
python plugins/swara-ai/scripts/swara.py check songs/pahila-paaus
python plugins/swara-ai/scripts/swara.py meter songs/pahila-paaus     # syllables per lyric line
python plugins/swara-ai/scripts/swara.py package songs/pahila-paaus
python plugins/swara-ai/scripts/swara.py status
```
`check` verifies the minimum song structure (2 verses, 2 choruses, bridge, outro), flags sections whose syllable counts wander or miss Sangeetkar's line and syllable targets, that the Devanagari and phonetic sheets match section by section, that the phonetic sheet has no Devanagari, that every tricky word (ळ, ज्ञ, क्ष, ण, ऋ, anusvara) is in the pronunciation table, that the phonetic sheet avoids spellings that read as English words and is not older than the lyrics, that short prompts are under 200 characters, give a BPM, say "Marathi" and avoid artist references, and that the metadata is valid.

Tests: `python -m unittest discover -s tests`

## Honest limits
- The studio writes text. It does not log in to Suno/Udio, generate audio, or hear takes. You paste the prompts and lyrics, generate, listen and report back with `fix-take`.
- Engine field limits and terms change. Check the current style-prompt length and whether your plan allows commercial release.
- AI singers still slip on some Marathi sounds (ळ is usually sung as l). The pronunciation table gives fallbacks for each tricky word.

## Safety
Nothing is deleted (old versions go to `_old/`). The studio never uploads or publishes. No real artist names in prompts, no copied lyrics, honest AI disclosure in metadata.

License: MIT
