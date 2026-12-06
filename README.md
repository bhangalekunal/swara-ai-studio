# SWARA-AI Studio (स्वर-AI)

A Claude Code plugin marketplace with **`swara-ai`**: a five-agent Marathi music studio. Every agent runs on **Claude Opus 5.5**. Give it a song concept and it delivers a complete song: blueprint, original Marathi lyrics, arrangement, **a composed score rendered to real audio** (instrumental, melody demo, MIDI, -14 LUFS MP3s), vocal and mastering guide, metadata, cover-art prompt and social hooks.

**The studio makes its own audio.** No Suno, no Udio, no AI audio service, no samples, no internet: Sangeetkar (Claude Opus 5.5) composes every note in sargam, and the plugin's Python scripts synthesize it locally - tabla, dholki, dhol-tasha, ghungroo, manjira, tanpura, bansuri, shehnai, sarangi, santoor, sitar, harmonium, tuntuna, guitar, piano, strings, pads, bass and 808, in 14 styles from bhavgeet and lavani to lo-fi, trap and EDM.

## Studio agents
| Agent | Role | Phase | Output |
|---|---|---|---|
| `sangeetkar` (संगीतकार) | Music director & composer | 1, 3b | `01_blueprint.md` (raga, key, BPM, taal, arc, structure + syllable targets); `03_score.json` (every note) rendered to `audio/` |
| `geetkar` (गीतकार) | Lyricist & poet | 2 | `02_lyrics.md` (official Devanagari + meaning), `02_lyrics_devanagari.txt` (engine copy) |
| `dhwani` (ध्वनी) | Vocal director & mix/master engineer | 2b, 4 | `02_lyrics_phonetic.txt`, `04_vocal_production.md` (persona, recording guide, pronunciation table, mix), mastered MP3s, mixes your recorded vocal |
| `vadyavrinda` (वाद्यवृंद) | Arranger & sound designer | 3 | `03_arrangement.md` (instrument map + renderer styles), optional `03_prompts.json` for Suno/Udio |
| `prakashak` (प्रकाशक) | A&R, metadata & distribution | 5 | `05_release.md`, `05_metadata.json`, then `PACKAGE.md` + `package.json` |

## Commands
- `/swara-ai:make-song <concept>`: the full pipeline with checkpoints (blueprint, lyrics approval, listening to the demo)
- `/swara-ai:blueprint`, `/swara-ai:write-lyrics`, `/swara-ai:arrange`, `/swara-ai:compose`, `/swara-ai:vocal-guide`, `/swara-ai:release-pack`: single phases
- `/swara-ai:compose <slug> [notes]`: compose (or revise) the score and render the audio
- `/swara-ai:master <slug> [your-vocal.wav]`: master to -14 LUFS, or mix a vocal you recorded over the instrumental
- `/swara-ai:fix-take <slug> <what you heard>`: fix the tune, the mix, spellings, prompts or lines from your listening notes
- `/swara-ai:studio-status`: every song, its phase and next step

## Knowledge skills
`studio-conventions` (pipeline, files, ownership, handoff rule, guardrails), `melody-composition` (score format, taal math, setting Marathi syllables to notes, raga-true melodies, renderer styles and instruments), `marathi-lyric-craft` (forms, chhanda, yamak/anupras, hooks, avoiding "translated English"), `raga-taal-reference` (ragas, taals, BPMs, genre recipes, instruments), `ai-audio-prompting` (Suno/Udio fields, prompt formula, metatags), `marathi-pronunciation` (ळ, ज्ञ, क्ष, ण, ऋ, anusvara, च/ज, accidental-English check), `release-specs` (LUFS, cover art, metadata, YouTube copy, rights).

## Install
```bash
/plugin marketplace add bhangalekunal/swara-ai-studio
/plugin install swara-ai@swara-ai-studio
# update later
/plugin marketplace update swara-ai-studio
```
To try local changes, add the cloned folder instead: `/plugin marketplace add <path-to>/swara-ai-studio`.
Python 3.9+ is needed. `swara.py` and `score_tools.py` use only the standard library. Audio needs two packages (ffmpeg comes bundled with `imageio-ffmpeg`):
```bash
pip install -r plugins/swara-ai/scripts/requirements.txt   # numpy, imageio-ffmpeg
```

## Workspace layout
```
studio/artist-profile.json   studio/catalog.md
songs/<slug>/song.json
             01_blueprint.md
             02_lyrics.md  02_lyrics_devanagari.txt  02_lyrics_phonetic.txt
             03_arrangement.md  03_prompts.json  03_score.json
             audio/  <slug>_demo.mp3  <slug>_instrumental.mp3  <slug>.mid  timeline.json
                     <slug>_master.wav/.mp3   (after mixing your recorded vocal)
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
python plugins/swara-ai/scripts/score_tools.py songs/pahila-paaus     # validate the score, timing, syllable split
python plugins/swara-ai/scripts/render_audio.py songs/pahila-paaus    # instrumental + guide demo + MIDI
python plugins/swara-ai/scripts/render_audio.py songs/pahila-paaus --section "Chorus 1"   # quick preview
python plugins/swara-ai/scripts/master_audio.py songs/pahila-paaus    # -14 LUFS MP3s
python plugins/swara-ai/scripts/master_audio.py songs/pahila-paaus --vocal my-vocal.wav --offset 0.2
```
A complete example song (lyrics + full score of "पहिला पाऊस", raga Desh, 3:39) is in `plugins/swara-ai/templates/example-song/`: copy it to `songs/pahila-paaus/` and render it to hear the studio.
`check` verifies the minimum song structure (2 verses, 2 choruses, bridge, outro), flags sections whose syllable counts wander or miss Sangeetkar's line and syllable targets, that the Devanagari and phonetic sheets match section by section, that the phonetic sheet has no Devanagari, that every tricky word (ळ, ज्ञ, क्ष, ण, ऋ, anusvara) is in the pronunciation table, that the phonetic sheet avoids spellings that read as English words and is not older than the lyrics, that short prompts are under 200 characters, give a BPM, say "Marathi" and avoid artist references, that the metadata is valid, and that `03_score.json` is playable (taal, notes, ranges, section lengths), uses the exact lyric lines and is not newer than the rendered audio.

Tests: `python -m unittest discover -s tests`

## Honest limits
- **The guide voice sings the melody, not the words.** It is a formant synthesizer that sings each syllable's vowel with a hint of its consonant, so you hear the tune, rhythm and phrasing. For real sung Marathi, a singer records over `<slug>_instrumental.mp3` (the recording guide gives key, range and section times) and `/swara-ai:master <slug> <vocal file>` mixes and masters it. Or try the optional Suno/Udio prompts.
- The instruments are synthesized (physical-model plucks, additive tones, synthesized drums): a convincing demo and backing track, not a studio session recording. The MIDI file lets you swap in better sounds in any DAW (BandLab, LMMS, FL Studio).
- The agents compose by music theory and measure the audio with scripts, but cannot hear it. Your listening notes drive revisions.
- The studio never logs in to Suno/Udio or any other service. If you use the optional prompts there, check the engine's current limits and whether your plan allows commercial release.

## Safety
Nothing is deleted (old versions go to `_old/`, old renders to `audio/_old/`; your recorded vocal file is never changed). The studio never uploads or publishes. No real artist names in prompts, no copied lyrics, honest AI disclosure in metadata.

License: MIT
