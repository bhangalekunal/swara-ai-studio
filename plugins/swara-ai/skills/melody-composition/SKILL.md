---
name: melody-composition
description: How SWARA-AI composes a Marathi song as a playable score (03_score.json) and renders it to real audio with no AI audio service - the sargam note format, taal and tempo math, setting Devanagari syllables to notes (one note per syllable, long vowels on strong beats), raga-true melodies, hook design, section lengths, instrument parts, chords, bass roots, renderer styles and instruments, and the render / preview / master commands. Use when Sangeetkar composes or revises a score, or anyone renders or masters SWARA-AI audio.
---
# Composing and rendering a SWARA-AI song

The studio makes its own audio. Sangeetkar (Claude Opus 5.5) composes every note in `songs/<slug>/03_score.json`; local Python scripts synthesize it (pure numpy, no samples, no AI audio service, no internet):

| Script (in `${CLAUDE_PLUGIN_ROOT}/scripts/`) | Does | Output in `songs/<slug>/audio/` |
|---|---|---|
| `score_tools.py songs/<slug>` | validates the score, prints timing, vocal range and the syllable split of every line | - |
| `render_audio.py songs/<slug>` | synthesizes instruments, percussion, tanpura and a guide voice | `<slug>_instrumental.wav`, `<slug>_guide.wav`, `<slug>.mid`, `timeline.json` |
| `render_audio.py songs/<slug> --section "Chorus"` | quick preview of one section | `<slug>_preview_Chorus.wav` |
| `master_audio.py songs/<slug>` | 2-pass loudness to -14 LUFS / -1 dBTP, fades, MP3 320k | `<slug>_demo.mp3`, `<slug>_instrumental.mp3`, `master_report.json` |
| `master_audio.py songs/<slug> --vocal <file> [--offset s]` | mixes a recorded human vocal over the instrumental | `<slug>_master.wav`, `<slug>_master.mp3` |

Audio scripts need `numpy` and `imageio-ffmpeg`: `pip install -r "${CLAUDE_PLUGIN_ROOT}/scripts/requirements.txt"` (run it once if an import fails, after telling the director). `swara.py` and `score_tools.py` need only the standard library. Old renders move to `audio/_old/`; nothing is deleted.

**Be honest about the voice.** The guide voice is a formant synthesizer: it sings the melody on each syllable's vowel (आ, ई, ऊ, ए, ओ...) with a hint of its consonant, so the listener hears the tune, rhythm and phrasing, not words. A real Marathi vocal comes from a singer recording over `<slug>_instrumental.mp3` (Dhwani mixes it with `--vocal`), or from the optional Suno/Udio prompts. Never claim the demo pronounces lyrics.

## 1. Score format
```json
{
  "bpm": 96, "taal": "keherwa", "sa": "A3", "voice": "female",
  "sections": [
    {"name": "Intro", "tag": "[Intro]", "cycles": 2, "style": "none", "energy": 2, "drone": true,
     "parts": [{"instrument": "bansuri", "notes": "P:1 D:1 S':2 D:1 P:1 G:2 | R:1 G:1 P:2 G:2 R:1 S:1"}]},
    {"name": "Chorus 1", "tag": "[Chorus / Mukhda]", "cycles": 4, "style": "bhavgeet", "energy": 4, "fill": true,
     "roots": "S:8 m:8 P:8 S:8",
     "lines": [{"singer": "lead", "lyric": "<exact line from 02_lyrics_devanagari.txt>", "notes": "S:1 R:1 G:2 ..."}],
     "parts": [{"instrument": "santoor", "notes": "S:0.5 G:0.5 P:0.5 S':0.5", "loop": true, "gain": 0.4},
               {"instrument": "strings", "notes": "S+G+P:8 m+D+S':8 P+N+R':8 S+G+P:8"}]}
  ]
}
```
- **Top level:** `bpm` = matras (taal beats) per minute, `taal`, `sa` = pitch of Sa (`C3`..`B3`, sharps as `C#3`), `voice` = `female` | `male` (guide-voice timbre).
- **Section:** `name` (unique), `tag` (the lyric tag it sets), `cycles` (whole taal cycles), `style`, `energy` 1-5, optional `drone` (tanpura, default on for Indian styles), `fill` (drum fill into the next section), `roots` (bass notes, played an octave below Sa), `lines`, `parts`.
- **Line:** `singer` = `lead` | `female` | `male` | `group` | `duet` | `chorus` (group/duet/chorus add an octave double and a second voice), `lyric` (copied exactly from the engine lyric file, one line per entry), `notes`.
- **Part:** `instrument`, `notes`, optional `loop: true` (repeat to fill the section), `gain` (default 1.0; 0.3-0.6 for accompaniment under a voice).
- **Note tokens** `degree[:duration]`, duration in matras (default 1; `0.5`, `1.5`, `1/3` allowed):
  `S r R g G m M P d D n N` (lowercase r g d n = komal, `M` = tivra Ma). `.N` = lower octave, `S'` = upper octave, `-:2` = rest, `|` = a bar line for readability (ignored). Chords: `S+G+P:4` (parts only, never in sung lines).

## 2. Taal and tempo math
| Feel | taal (matras/cycle) | bpm means | Example |
|---|---|---|---|
| 4/4 pop, film, lo-fi, EDM, trap | `keherwa` (8 = two 4/4 bars) | quarter notes per minute = the song BPM | 4/4 at 96 BPM -> `keherwa`, `bpm: 96` |
| 6/8 sway: koli, bhavgeet waltz, lullaby | `dadra` (6 = one 6/8 bar) | eighth notes per minute = 3 x dotted-quarter tempo | 6/8 at 60 -> `dadra`, `bpm: 180` |
| Abhang / bhajan | `bhajani` (8) | matras per minute | slow 70, building to 130 |
| Lavani | `keherwa` with style `lavani` | matras per minute (often 150-180) | fast dholki 160 |
| Classical-light | `rupak` 7, `jhaptal` 10, `deepchandi` 14, `teentaal` 16 | matras per minute | rupak 140 |

Section length = `cycles x matras`. Duration in seconds = `cycles x matras x 60 / bpm`. Aim for 3:00-4:30 total; `score_tools.py` prints the timing table. Matras that the lines do not fill are silent for the voice (instruments keep playing), so sung lines must total **at most** the section's matras; plan the rests deliberately (a 1-2 matra breath between lines, a longer gap before the hook returns).

## 3. Setting Marathi words to notes
1. Run `python score_tools.py songs/<slug>` early: it prints how each lyric line splits into **sung syllables** (word-final consonants are merged, as Marathi drops the final schwa: सांज = 1, पाऊस = पा-ऊस = 2, आभाळ = आ-भाळ = 2). The guide voice gives **one pitched note to each syllable in order**; a rest does not use up a syllable.
2. Give every syllable a note. **Extra notes** after the last syllable hold its vowel (a melisma / harkat), useful for line endings: `... S:1 R:0.5 S:0.5` on the final syllable.
3. **Long syllables** (आ ई ऊ ए ऐ ओ औ, anusvara, or before a conjunct) get longer notes or strong beats; short ones (अ इ उ) pass quickly. Never stretch a short vowel over a long held note at a line end.
4. **Stress on the beat:** the first long syllable of the line lands on beat 1 (sam) or beat 5 of keherwa / beat 1 or 4 of dadra. Start lines on an upbeat pickup only when the word starts with a short syllable.
5. **Line endings** hold 2-4 matras on a stable note (S, P, or the raga's vadi) - the lyric was written to end on open vowels for this.
6. Parallel lines (verse 1 line 1 and verse 2 line 1) use the same rhythm and contour, so listeners learn the tune. The chorus is **note-for-note identical** every time it returns; the final chorus may lift the last line up a step or end on S'.

## 4. Melody craft
- **Use only the raga / scale notes from 01_blueprint.md.** Common sets: Yaman `S R G M P D N`, Bhoopali `S R G P D`, Khamaj `S R G m P D n N`, Bhairavi `S r g m P d n`, Desh `S R m P N` up / `S' n D P m G R S` down, Kafi `S R g m P D n`, Pahadi `S R G P D` with m and n touches, Durga `S R m P D`, major `S R G m P D N`, natural minor `S R g m P d n`. Use the raga's characteristic phrase (pakad) in the hook and the intro motif.
- **Contour by section:** verse in the lower-middle register (around .D to P), conversational, steps more than leaps; pre-chorus climbs; the hook peaks (often P to S' or R') once, on its most important word, then resolves down to S or G. Bridge: a new register or a new note of the raga, or an alaap (vowel melisma on one syllable over several notes).
- **Range:** keep sung notes within about 14 semitones (score_tools warns beyond 14, refuses beyond 17). Female lead Sa ~ G3-A#3, male ~ C3-D#3, keep the top note at or below Sa' + 4.
- **Rhythm:** mix 0.5 and 1 matra notes with held notes; a fully even rhythm sounds robotic. Syncopate one spot in the hook. Leave space - the voice does not need to sing every matra.
- **Originality:** compose new melodies. Do not reproduce a known song's tune, a film hook or a famous bandish.

## 5. Arrangement in the score
- **Styles (percussion patterns):** `bhavgeet` (tabla theka), `ballad` (soft kick/snare/shaker), `pop`, `lofi` (swing + vinyl crackle), `trap` (808 + hats; bass becomes sub808), `edm` (four on the floor + dhol), `dhol_tasha` (Ganpati procession), `lavani` (dholki + ghungroo), `koli` (6/8 dholki sway + claps), `bhajani` (dholki + manjira/zanj), `folk`, `powada` (daf/dafli drive), `gondhal` (fast dholki + manjira), `none` (no percussion). Low energy (1-2) drops the heavy drums in loud styles.
- **Instruments:** `bansuri`, `shehnai` (also stands in for tutari/sanai), `sarangi`, `harmonium`, `santoor`, `sitar`, `guitar`, `piano`, `rhodes`, `pad`, `strings`, `synth`, `tuntuna`/`banjo` (plucked folk), `bass`, `sub808`. Bansuri, shehnai, santoor, sitar, tuntuna and synth sound an octave above the written notes; bass/sub808 an octave below.
- **Folk instruments the renderer does not have:** dholki -> `lavani`/`folk`/`koli`/`bhajani` styles; halgi/dhol -> `dhol_tasha` or `edm`; sambal -> `gondhal`; tabla -> `bhavgeet`; pakhawaj + taal -> `bhajani`; zanj/manjira -> in `bhajani`, `folk`, `gondhal`, `dhol_tasha`; daf/dafli -> `powada`. Name the real instrument in 03_arrangement.md and the closest style in the score.
- **Parts:** a signature motif (2-4 matras, `loop: true`) under the chorus at gain 0.3-0.5; a melodic answer (bansuri / sarangi / shehnai) in the gaps between sung lines (put rests where the voice sings); chords on `pad`, `strings`, `piano`, `rhodes`, `guitar` or `harmonium`, one chord per 4-8 matras, built from scale notes (`S+G+P`, `m+D+S'`, `P+N+R'`, `R+m+D`). Intro and outro state the signature motif without voice.
- **Energy and contrast:** follow the blueprint's arc. Verse 1 sparse (energy 2-3, drone + one instrument), chorus full (4-5, fill into it), bridge different (style `none` or a half-time feel with alaap), final chorus biggest, outro winds down (energy 1-2). Use `fill: true` on the section before each chorus.
- **Bass roots:** follow the chord changes (`roots: "S:8 m:8 P:8 S:8"`); omit for sparse folk sections.

## 6. Workflow (Sangeetkar)
1. Read 01_blueprint.md (raga, key, BPM, taal, arc, melodic plan), the approved `02_lyrics_devanagari.txt`, `03_arrangement.md`.
2. Map every lyric section, in order, to score sections (instrumental intro / interludes / outro too). Copy lyric lines exactly; skip backing-vocal parentheses only if you want them silent (the splitter already ignores `( )`).
3. Compose the hook first, then verses, pre-chorus, bridge; then the intro motif and parts.
4. `python score_tools.py songs/<slug>` -> fix every PROBLEM and every "fewer notes than syllables" note.
5. Preview the chorus: `python render_audio.py songs/<slug> --section "<chorus name>"`; then render the full song; read `timeline.json`.
6. `python master_audio.py songs/<slug>` for the MP3s. Report the files, length, loudness and the vocal range.
7. On feedback ("chorus too low", "verse 2 drags", "more dhol"), change the score, re-render, re-master. Copy the old score to `_old/03_score_v<N>.json` first.
