---
name: release-specs
description: Release-ready numbers and rules for Marathi songs made with AI help - mixing and mastering targets (LUFS, true peak, EQ, reverb by genre), export formats, cover-art specs and the cover-art prompt formula with Maharashtrian visual motifs, streaming metadata fields (Spotify, Apple Music, JioSaavn, YouTube Music, Gaana, Wynk), YouTube copy, ISRC, credits, AI disclosure and rights checks. Use when Dhwani writes the post-production guide or Prakashak builds the release package.
---
# Release specs

Platform rules change; tell the user to confirm on their distributor's help pages before release.

## 1. Mix and master targets
| Target | Value |
|---|---|
| Integrated loudness | **-14 LUFS** (Spotify, YouTube Music normalisation). Devotional/acoustic may sit at -16 to -18 LUFS for dynamics. |
| True peak | **-1.0 dBTP** (-2.0 if the master is louder than -10 LUFS) |
| Loudness range | Ballads/bhavgeet 6-10 LU; folk/dance 4-7 LU; EDM/trap 3-6 LU |
| Export | WAV 24-bit or 16-bit / 44.1 kHz stereo master; MP3 320 kbps for previews |
| Head/tail | ≤0.5 s silence before the first sound; natural reverb tail then 1-2 s fade |

### Vocal chain (AI-generated stems or a full mix)
1. Stem separation if needed (a stem splitter in the DAW or engine stem export).
2. HPF 80-100 Hz (male), 100-120 Hz (female).
3. Cut 200-400 Hz mud (-2 to -4 dB, wide), cut harsh 2.5-3.5 kHz if AI vocal sounds metallic.
4. Presence +1-3 dB at 3-5 kHz, air shelf +1-2 dB at 10-12 kHz.
5. De-ess 5-8 kHz (Marathi श/ष/स and च heavy lines).
6. Compression 3:1-4:1, 3-6 dB gain reduction; parallel compression for rap.
7. Fix AI artefacts: spectral repair or a gentle 6-9 kHz dynamic EQ for "shimmer"; crossfade over glitches.

### Reverb / space by genre
| Genre | Reverb | Delay |
|---|---|---|
| Bhavgeet / ballad | Plate 1.4-1.8 s, pre-delay 20-40 ms | 1/4 note, low mix |
| Abhang / devotional | Hall 2-2.5 s, temple feel | Light slapback |
| Lavani / Koli / folk | Small room 0.6-1.0 s, keep dholki dry and upfront | None or slapback |
| Lo-Fi | Short room + tape saturation, vinyl noise -30 dB | Dotted 1/8 |
| Hip-hop / rap | Very short room 0.4-0.7 s, dry lead | 1/4 throw delays on line ends |
| EDM fusion | Large hall on pads, plate on vocal, sidechain to kick | Ping-pong 1/8 |

### Master chain
Gentle EQ → glue bus compression (1-2 dB) → saturation (optional) → stereo width check (mono below 120 Hz) → limiter to -1 dBTP → loudness meter to target → check on phone speaker, earphones and car.

## 2. Cover art
- **Spec:** 3000 × 3000 px square, JPG or PNG, RGB, ≤ 10 MB (distributor limits vary; 3000 px is the safe standard). No blurriness, no URLs, no social handles, no streaming-service logos, no explicit content, no real people without consent.
- Generate the art **without text**, then add the title in Marathi + English with a design tool (image models misspell Devanagari).
- **Prompt formula:** `<subject/scene>, <Maharashtrian setting>, <cultural motifs>, <art style>, <colour palette>, <light/mood>, <composition: centred square album cover, space for title at top/bottom>, no text, no watermark`
- **Per generator:** give the same scene three ways. **Midjourney**: comma-separated phrases ending in `--ar 1:1 --no text, letters, watermark`. **DALL-E / ChatGPT images**: 2-4 plain descriptive sentences, square format, "no text or lettering anywhere". **Imagen / Gemini**: one rich paragraph, photographic or art-style terms first, "square 1:1, no text". Never ask for the title inside the image.
- **Motifs:** Sahyadri ranges and forts (Raigad, Sinhagad), monsoon clouds, Konkan coast and Koli boats, Wari palkhi and saffron flags (पताका), Pandharpur temple silhouette, Ganesh idol and dhol-tasha pathak, nauvari saree and nath, Paithani peacock borders, Warli art, rangoli, tulsi vrindavan, Pune wada courtyard, Mumbai local and chawl balconies, Marine Drive at night, lanterns (आकाशकंदील) at Diwali, gudhi at Gudi Padwa.
- **Styles:** cinematic photo-real, Warli line art, Indian miniature, Raja Ravi Varma-inspired oil (describe, do not imitate a specific living artist), retro 70s Marathi film poster, minimal flat vector, lo-fi anime-inspired illustration, neon synthwave Mumbai.

## 3. Streaming metadata (05_metadata.json)
```json
{
  "title": "English or transliterated title",
  "title_marathi": "देवनागरी शीर्षक",
  "version": "Original Mix | Lo-Fi Version | Unplugged ...",
  "primary_artist": "",
  "featured_artists": [],
  "language": "Marathi",
  "lyrics_language": "mar",
  "primary_genre": "World | Indian | Pop | Hip-Hop/Rap | Devotional & Spiritual | Electronic",
  "secondary_genre": "",
  "sub_genre_tags": [],
  "mood_tags": [],
  "bpm": 0,
  "key": "",
  "duration_target": "3:30",
  "explicit": false,
  "credits": {"lyricist": "", "composer": "", "producer": "", "vocals": "", "arranger": "", "mixing": "", "mastering": ""},
  "ai_disclosure": "Lyrics, melody and arrangement composed with AI assistance (SWARA-AI on Claude); instrumental synthesized by the SWARA-AI renderer; vocals by <singer> | or: audio generated with <engine>; human-curated and edited.",
  "isrc": "assigned by distributor",
  "upc": "assigned by distributor",
  "copyright_line": "℗ <release year> <owner>",
  "release_date": "YYYY-MM-DD",
  "territories": "Worldwide",
  "keywords": []
}
```
- **ISRC/UPC:** the distributor assigns them (or the user's own ISRC registrant code). Never invent a real-looking ISRC; leave "assigned by distributor".
- **Genre picks for Marathi:** Spotify/Apple use broad genres; put "Marathi", the form (Bhavgeet, Lavani, Abhang) and mood in tags/keywords and descriptions. JioSaavn, Gaana and Wynk have a "Marathi" language filter: language metadata must say Marathi.
- **Credits:** use the user's real names; list AI tools honestly in the disclosure, not as human credits.

## 4. YouTube copy
- Title: `<Marathi title> | <English title> | <form/genre> Marathi Song <year>` (≤ 100 chars, the important part in the first 60).
- Description: 2-line hook, credits, full Devanagari lyrics, then reader-friendly romanized lyrics (plain spellings, not the engine-tuned phonetic sheet), then 3-5 hashtags (#MarathiSong #<Form> #<Theme>), AI disclosure line.
- Tags: Marathi song, Marathi <form>, <theme> song, new Marathi song <release year>, <mood>, <festival if any>.
- YouTube's altered/synthetic content setting: disclose when the voice or visuals are AI-generated and realistic.

## 5. Rights and honesty checklist
- [ ] Lyrics and melody are original (no borrowed lines or tunes)
- [ ] Engine plan allows commercial release (check current terms)
- [ ] No real artist names in prompts or metadata; no "sounds like X" marketing
- [ ] Cover art has no copyrighted characters, logos or real people without consent
- [ ] AI disclosure filled wherever the distributor or platform asks
- [ ] Devotional content reviewed for respect
