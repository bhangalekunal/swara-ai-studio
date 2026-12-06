---
name: ai-audio-prompting
description: How to write Suno and Udio inputs for Marathi songs - style-prompt formula, the 200-character short prompt, detailed prompt, exclude styles, Udio tags, structure and cue metatags, Devanagari vs phonetic lyric input, artist-name ban, and how to iterate on takes. Use when Vadyavrinda writes 03_prompts.json or Dhwani tags the phonetic lyrics.
---
# AI audio prompting (Suno / Udio) for Marathi songs

Engines change often. Field limits below are typical; tell the user to check the current limits in their engine and plan. The studio never logs in to an engine; it writes text the user pastes. These prompts are optional: the studio renders its own audio from `03_score.json` (melody-composition skill); engines are for users who also want a version with sung words.

## 1. Inputs in Suno (Custom mode)
| Field | What goes in | Source file |
|---|---|---|
| Lyrics | Engine copy with section tags | `02_lyrics_devanagari.txt` (try first) or `02_lyrics_phonetic.txt` |
| Style of music | One short prompt (≤200 chars to be safe on every plan/version) or the detailed one where longer style text is allowed | `03_prompts.json` `short[i]` / `detailed` |
| Exclude styles | Negative styles | `03_prompts.json` `exclude` |
| Title | Working title | `song.json.title_english` or Marathi |

**Udio:** paste lyrics the same way (custom lyrics), tags from `udio_tags` into the prompt box; generate, then extend or regenerate sections as the engine allows.

## 2. Devanagari or phonetic?
Current engines usually sing Devanagari Marathi better than romanized text, because romanization gets read with English vowel rules. Recommend: **generate 2 takes with Devanagari first; if words are mispronounced, switch the problem lines (or the whole song) to the phonetic copy.** Mixing is allowed: keep Devanagari but replace one problem word with its phonetic spelling.

## 3. Style-prompt formula
`<language + genre/sub-genre>, <raga/scale colour>, <tempo BPM>, <taal/groove>, <key instruments 3-5>, <vocal persona>, <mood/texture>, <production era/quality>`

Example (≤200 chars):
`Marathi bhavgeet, raag Yaman, 76 BPM dadra 6/8, harmonium, bansuri, santoor, soft tabla, warm female vocal with gentle harkat, monsoon nostalgia, intimate`

Rules:
- Start with **"Marathi"** and the genre. Write the raga as "raag Yaman" plus a plain-English mood, since engines know moods better than raga grammar.
- Give BPM as a number. Name the taal and also its Western feel ("dadra 6/8 sway", "keherwa 4/4").
- 3-5 instruments maximum in a short prompt; the most important first.
- One vocal persona phrase: gender, timbre, register, ornament ("husky male baritone", "bright female playback voice, fast harkat", "group chorus of men and women").
- **Never use real artist, band or film names** (engines block or distort them and it raises rights problems). Describe the sound instead: "1960s Marathi radio bhavgeet", "Pune street rap".
- No lyrics, no Devanagari in the style field.
- Count characters including spaces. `swara.py check` verifies the 200 limit.

### The three short prompts
Each tries a different angle on the same blueprint so the user can A/B:
1. **Faithful**: exactly the blueprint (traditional core).
2. **Modern fusion**: same raga/tempo, more contemporary production.
3. **Vocal-forward / stripped**: fewer instruments, stronger vocal persona; useful when pronunciation struggles.

### Detailed prompt
Full sentence-style direction, 400-1000 chars: genre, raga movement, BPM and taal, section-by-section energy ("sparse bansuri intro, dholki enters on pre-chorus, full dholki-halgi chorus with sub-bass"), vocal persona, ornament, mix texture. Use where the engine accepts long style text, or as a reference for regenerating sections.

### Exclude styles
Typical: `english vocals, hindi pronunciation, autotune, heavy metal, screaming, country twang, spoken word` (adjust: drop "autotune" for trap; drop "spoken word" for rap).

## 4. Metatags inside lyrics
- **Structure:** `[Intro]`, `[Verse 1]`, `[Pre-Chorus]`, `[Chorus]`, `[Verse 2]`, `[Bridge]`, `[Final Chorus]`, `[Outro]`, `[Instrumental]`, `[Interlude]`, `[Break]`, `[End]`.
- **Cues** (a separate bracket line right after the structure tag, or before a line): `[Soft, breathy]`, `[Alaap]`, `[Harkat]`, `[High energy chorus]`, `[Group chorus]`, `[Call and response]`, `[Male vocal]`, `[Female vocal]`, `[Duet]`, `[Whispered]`, `[Dholki solo]`, `[Bansuri solo]`, `[Build up]`, `[Drop]`, `[Fade out]`.
- Vocables for alaap are written out: `aa aa aa...`, `आ आ आ...`, `ho o o`.
- Keep cue tags short (1-4 words); long descriptions get sung.
- Parentheses `( )` are often sung as backing vocals: use them for call-and-response answers.
- Write the full chorus every time; end with `[End]` to reduce rambling tails.

## 5. Iterating on takes (advice for the user)
- Generate 2-4 takes per prompt; keep the best by hook strength, pronunciation and groove.
- Change **one** thing at a time: prompt variant, BPM, vocal persona, or lyric input (Devanagari ↔ phonetic).
- Fix a bad line with the engine's section replace / edit feature rather than regenerating the whole song.
- Extend from the best take to add the bridge/outro if the take ended early.
- Rights: commercial use of engine output depends on the engine's terms and the user's plan (paid plans usually grant commercial rights; free plans often do not). Tell the user to check before release.
