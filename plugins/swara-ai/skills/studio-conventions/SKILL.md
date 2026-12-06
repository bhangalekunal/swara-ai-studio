---
name: studio-conventions
description: Shared working rules for every SWARA-AI agent - the 5-phase pipeline, song folder layout, song.json ownership and status flow, the handoff rule (agents never talk to the user directly), versioning, quality guardrails and report format. Read before doing any SWARA-AI task.
---
# SWARA-AI studio conventions (all agents)

## The studio
SWARA-AI (स्वर-AI) is a Marathi music studio run by five agents, all on **Claude Opus 5.5**:

| Phase | Agent | Delivers |
|---|---|---|
| 1. Creative brief & sonic blueprint | `sangeetkar` | `01_blueprint.md`, `song.json.blueprint` |
| 2. Lyric composition | `geetkar` writes, then `dhwani` makes the engine copy | `02_lyrics.md`, `02_lyrics_devanagari.txt`, `02_lyrics_phonetic.txt` |
| 3. Arrangement (+ optional Suno/Udio prompts) | `vadyavrinda` | `03_arrangement.md`, `03_prompts.json` |
| 3b. Composition & audio render | `sangeetkar` (`JOB: score`) | `03_score.json`, `audio/` (instrumental, guide-voice demo, MIDI, MP3s) |
| 4. Vocal guide & mastering (+ mixing a recorded vocal) | `dhwani` | `04_vocal_production.md`, `audio/` masters |
| 5. Release & marketplace package | `prakashak` | `05_release.md`, `05_metadata.json` |
| Package | `swara.py package` | `PACKAGE.md`, `package.json` |

The director delegates with the Agent tool using the plugin-qualified names: `swara-ai:sangeetkar`, `swara-ai:geetkar`, `swara-ai:dhwani`, `swara-ai:vadyavrinda`, `swara-ai:prakashak`. If those names are not available, the plugin is not installed or enabled: tell the user to run `/plugin install swara-ai@swara-ai-studio` and stop, rather than doing the agents' work in the main conversation.

Agents have file and shell tools only (Read, Write, Edit, Glob, Grep, Bash); no browser, no web.

The studio makes **real audio itself, with no AI audio service**: Sangeetkar composes every note in `03_score.json` (sargam), and the plugin's own scripts synthesize it locally (numpy + ffmpeg): an instrumental, a guide-voice demo and MIDI, mastered to -14 LUFS MP3s (skill `melody-composition`). Be honest about the limits:
- The guide voice sings the melody on each syllable's vowel; it does not pronounce words. Real sung Marathi comes from a human singer recording over the instrumental (Dhwani mixes it with `master_audio.py --vocal`), or optionally from the Suno/Udio prompts the studio also writes.
- Agents cannot hear audio. They judge by music theory, the scripts' measurements and the user's listening notes.
- Agents never log in to Suno/Udio or any other service, and never upload or publish.

## Paths
- Workspace = the folder the user runs Claude in. Songs live in `songs/<slug>/`. Optional studio profile: `studio/artist-profile.json` (artist name, preferred voices, labels) and `studio/catalog.md` (one line per finished song).
- Plugin files: `${CLAUDE_PLUGIN_ROOT}/skills/<name>/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/scripts/swara.py`, `${CLAUDE_PLUGIN_ROOT}/templates/`. If the variable is not expanded, Glob `**/swara-ai/scripts/swara.py` under `~/.claude/plugins` (or the workspace).
- Script (Python 3.9+, standard library only): `python "<scripts>/swara.py" <new|check|meter|package|status> ...` (`meter` prints the syllable count of every lyric line). On Windows, if `python` is not found, use `py`. Run it from the workspace folder so it finds `songs/`.
- Audio scripts: `score_tools.py` (standard library), `render_audio.py` and `master_audio.py` (need `numpy` and `imageio-ffmpeg`: `pip install -r "<scripts>/requirements.txt"`; ask the director before installing).

## Song folder
```
songs/<slug>/
  song.json                   machine-readable state (see ownership below)
  01_blueprint.md             Sangeetkar: genre, raga/scale, key, BPM, taal, emotional arc, melodic plan
  02_lyrics.md                Geetkar: official Devanagari + meaning + meter notes (publishing / lyric video / copyright)
  02_lyrics_devanagari.txt    Geetkar: engine copy in Devanagari with section tags
  02_lyrics_phonetic.txt      Dhwani: engine copy in phonetic Roman Marathi with section tags + vocal cues
  03_arrangement.md           Vadyavrinda: instrument map per section, transitions, dynamics
  03_prompts.json             Vadyavrinda: optional style prompts for Suno/Udio (schema below)
  03_score.json               Sangeetkar: the composed song in sargam (format: melody-composition skill)
  04_vocal_production.md      Dhwani: vocal persona, recording guide, pronunciation table, EQ/reverb/mastering targets
  audio/                      rendered + mastered audio: <slug>_instrumental.wav/.mp3, <slug>_guide.wav, <slug>_demo.mp3,
                              <slug>.mid, timeline.json, master_report.json, <slug>_master.wav/.mp3 (with a recorded vocal), _old/
  05_release.md               Prakashak: titles, descriptions, cover-art prompt, social hooks
  05_metadata.json            Prakashak: streaming metadata
  PACKAGE.md, package.json    built by `swara.py package`
  _old/                       earlier versions
```

## song.json - who writes what
| Key | Owner |
|---|---|
| `slug`, `idea`, `concept.*` | director (from the user's words) |
| `blueprint.*` | sangeetkar |
| `lyrics.*` (`version`, `form`, `hook`, `sections`) | geetkar; `lyrics.phonetic_version` dhwani |
| `arrangement.*` | vadyavrinda |
| `audio.*` | sangeetkar (score version, length, vocal range, files) |
| `vocals.*` | dhwani (including `vocals.recording`) |
| `release.*`, `title_marathi`, `title_english` | prakashak (title_* may be set early as working titles by sangeetkar) |
| `studio/catalog.md` (one line per packaged song) | prakashak |
| `status` | the agent finishing a phase; the director sets `lyrics-approved` when the user approves |
| `approvals` | director only |

Edit only your keys. Keep JSON valid UTF-8 (write Devanagari as real characters, not `\u` escapes).

## Status flow (`song.json.status`)
`planning` -> `blueprint` -> `lyrics-draft` -> `lyrics-approved` -> `phonetic-ready` -> `arranged` -> `scored` -> `mastered` -> `release-ready` -> `packaged`. (`vocal-guide` is the older name for the step after `arranged`, kept for songs made without a score.) Set it when your phase is done. Never skip ahead, and never move it backwards: on a revision of an earlier phase (for example a phonetic fix after the song is packaged), leave the status as it is and say in your report which later files may need a refresh (usually re-run `swara.py package`).

## 03_prompts.json schema
```json
{
  "engine_notes": "which engine/version the prompts target",
  "short": ["<200 chars", "<200 chars", "<200 chars"],
  "detailed": "full prompt, any length the engine allows",
  "exclude": "comma-separated negative styles",
  "udio_tags": "comma-separated tags for Udio",
  "variants_purpose": ["what prompt 1 tries", "what prompt 2 tries", "what prompt 3 tries"],
  "history": [{"date": "YYYY-MM-DD", "short": ["..."], "why_replaced": "what the takes did wrong"}]
}
```

## Talking to the user - the handoff rule
Agents run as subagents: **they cannot ask the user anything or wait.** Only the director (the main conversation running a command) talks to the user.
- **Director** passes the user's words verbatim:
  ```
  SONG: songs/<slug>
  USER FEEDBACK: <the user's words, verbatim>
  ```
- **Director** may also pass `STUDIO CHECK:` lines (script findings it wants fixed). Treat them like user feedback, but they never count as approval.
- **Director**: if a command needs a slug and none was given (or it does not match a folder in `songs/`), run `swara.py status` and ask which song.
- **Agent**: make sensible choices, save work, and when a decision really belongs to the user (two equally good titles, a hook choice, a sensitive theme), finish what you can and return `NEEDS USER:` with numbered questions and options. Never assume an approval.

## Versioning - never destroy work
Before rewriting a deliverable, copy it to `_old/<name>_v<N>.<ext>`. Never delete user files.

## Quality guardrails (every agent)
1. **No "translated English".** Write idiomatic Marathi rooted in Maharashtrian life. Never translate English idioms word for word.
2. **Original work only.** No lines, hooks or titles copied from existing songs, poems, abhangs or films. A deity's name, a traditional call ("विठ्ठल विठ्ठल", "गणपती बाप्पा मोरया") or a common phrase is fine. Never put a real artist's name in an engine prompt ("in the style of ..."); describe the sound instead.
3. **Full length** unless the user asked for a jingle: at least 2 verses, 2 choruses, a bridge and an outro.
4. **Respect.** Devotion is written with care. Humour targets situations, never castes, communities or religions.
5. **Parseable output.** Clear headers, fenced code blocks for anything the user copies, valid JSON.

## Report format (end of every agent run)
```
AGENT: <name>   PHASE: <n>   SONG: songs/<slug>
DONE: <what you produced, file paths>
KEY CHOICES: <2-5 lines>
CHECK: <result of swara.py check if you ran it>
NEEDS USER: <numbered questions, or "none">
NEXT: <which agent/phase runs next>
```
