---
name: marathi-lyric-craft
description: How to write original, singable Marathi song lyrics - song forms (Bhavgeet, Abhang, Lavani, Powada, Koli Geet, Gondhal, Bharud, Ovi, Natya Sangeet, film/pop, Pune/Mumbai rap), chhanda and syllable (matra) counting, yamak and anupras, hook design, imagery, register, structure tags and the file formats for 02_lyrics.md and 02_lyrics_devanagari.txt. Use when writing, revising or reviewing Marathi lyrics.
---
# Marathi lyric craft

## 1. Pick the form first
| Form | Feel | Typical structure | Meter / groove | Language notes |
|---|---|---|---|---|
| **Bhavgeet** (भावगीत) | Lyrical, intimate, poetic | Mukhda + 2-3 antaras, mukhda returns | Even lines, 14-16 matra; Dadra or slow Keherwa | Literary but simple; nature imagery (पाऊस, सांज, चांदणे) |
| **Abhang** (अभंग) | Devotional, Warkari | Short couplet stanzas, refrain of the deity's name | Bhajani theka (8 beats), builds with taal/mridang | Plain spoken Marathi, direct address to विठ्ठल/पांडुरंग; group chant |
| **Lavani** (लावणी) | Sensuous, witty, dance | Fast mukhda, verses with teasing dialogue, playful address ("राया", "सजणा") and vocables (हो, गं) | Dholki theka, fast 8-beat; Khamaj/Pilu colours | Playful double meaning kept tasteful; ornamented vowels on line ends |
| **Powada** (पोवाडा) | Heroic ballad | Narrative stanzas + "जी जी जी" chorus | Driving dafli/tuntuna, 8-beat | Storytelling, third person, historical pride |
| **Koli Geet** (कोळीगीत) | Fisherfolk, festive, sway | Short repetitive refrain, call-and-response | 6/8 sway (Dadra), dholki | Coastal words: होडी, दर्या, सागर, कोळीवाडा |
| **Gondhal** (गोंधळ) | Ritual, Goddess (Tulja Bhavani) | Invocation, story, refrain "उदो उदो" | Sambal, fast build | Devotional energy, call-and-response |
| **Bharud** (भारुड) | Allegorical, humorous moral | Character monologue + refrain | Folk 8-beat | Everyday metaphor carrying a spiritual point |
| **Ovi** (ओवी) | Women's work songs, grinding-stone songs | 3.5-foot lines, repetitive | Free/slow, gentle | Domestic and family images |
| **Film / pop** | Modern romantic or upbeat | Intro, Verse, Pre-Chorus, Chorus x2-3, Bridge, Outro | Keherwa / 4/4 at any BPM | Conversational Marathi, light English loanwords if natural |
| **Pune/Mumbai rap / hip-hop** | Urban, punchy | Hook + 16-bar verses | 4/4, 85-100 BPM (boom-bap) or 130-150 (trap half-time) | Street Marathi, internal rhyme, local references (कट्टा, लोकल, पेठ); English only where speakers really use it |

## 2. Meter (chhanda / vritta) for songs
- Count **matra** (syllable weight): short vowel (अ इ उ ऋ) = 1 (laghu), long vowel (आ ई ऊ ए ऐ ओ औ), anusvara or a syllable followed by a conjunct = 2 (guru). For songs a simple **akshara** (syllable) count is usually enough; keep lines in a section within ±1 syllable of each other and parallel lines identical.
- Classical meters you can echo: **Abhang** (6-6-6-4 akshara feet), **Ovi** (short folk lines), **Bhujangaprayat** (12 akshara, ya-gana pattern, lively). Do not force a classical meter on a pop song; consistency matters more.
- Stress falls on long syllables: put them on strong beats (sam, and beat 5 in an 8-beat cycle).
- Line endings that are held should end on an open vowel (आ, ओ, ए, ई) or a nasal (ं). Avoid heavy conjuncts (क्ष, त्र, ज्ञ, स्त्र) on long notes.

## 3. Rhyme and sound
- **Yamak** (यमक): repeated syllable groups or end rhymes. Use AABB or ABAB end rhyme; Marathi rhymes on the last 2 syllables (जाणे / गाणे, सावली / बावली).
- **Anupras** (अनुप्रास): alliteration within a line ("झिम्माड झिम्माड झरती धारा"). Use it in the hook.
- Internal rhyme in rap: 2-3 rhymes per bar; multisyllabic rhymes land better.
- Vocables and fillers (गं, रे, हो, जी, ओ) fill beats and add folk colour; keep them consistent.

## 4. Hook (mukhda / chorus)
- One feeling, one image, 1-2 lines, 6-12 syllables, easy to sing back after one hearing.
- Identical every time it returns (the AI engine also likes this). Small variation only in the final chorus.
- Title usually comes from the hook.
- Write 3 hook candidates, pick one, record the other two in `02_lyrics.md`.

## 5. Imagery and register - avoid "translated English"
- Use concrete Maharashtrian images: सह्याद्री, किल्ला, वारी, पालखी, तुळस, अंगण, वाडा, चाळ, कट्टा, मुंबई लोकल, पावसाळा, भात-शेती, कोकणाचा किनारा, गुढी, मोदक, नऊवारी, पैठणी, चंद्रकोर, चांदणे.
- Write emotions the way Marathi speakers say them: "जीव भांड्यात पडला" for relief, "जीव लागेना" for restlessness, "मन हलकं झालं" for a lighter heart. Use real Marathi idioms instead of translating English ones: "डाव्या हाताचा मळ" for "a piece of cake", not "केकचा तुकडा".
- Forbidden: literal English idioms ("तू माझ्या डोळ्याचं सफरचंद"), calques, random English words for rhyme, Hindi words where a Marathi word exists (unless the song is deliberately Hinglish/Minglish and the user wants that).
- Spoken vs literary: Bhavgeet/abhang may use literary forms (येई, जाई); pop and rap use spoken forms (येतो, गेलं, आलंय). Stay consistent within a song.

## 6. Structure tags
Use these tags (the same set in both engine files):
`[Intro]`, `[Verse 1]`, `[Pre-Chorus]`, `[Chorus]`, `[Verse 2]`, `[Bridge]`, `[Final Chorus]`, `[Outro]`, plus `[Instrumental]`, `[Interlude]`, `[Hook]`, `[Break]`, `[End]`. Marathi names may follow a slash: `[Chorus / Mukhda]`, `[Verse 1 / Antara 1]`. The full chorus text is written out every time it repeats (engines do not expand "repeat chorus").

Minimum (unless a jingle was requested): Verse 1, Chorus, Verse 2, Chorus, Bridge, (Final) Chorus, Outro.

## 7. File formats
### 02_lyrics.md (official, publishing copy)
```
# <Marathi title> (<English title>)
Form: <form> | Language: Marathi | Version: <n>
Hook: <hook line>   Alternatives: <hook 2> / <hook 3>

## [Verse 1 / Antara 1]
<Devanagari lines>

> Meaning: <English meaning of the section, 1-3 lines>
> Meter: <syllable counts per line, e.g. 12/12/12/12>, rhyme: AABB
...
## Notes
- Cultural references explained, open questions marked (?)
```
### 02_lyrics_devanagari.txt (engine copy)
Section tags + Devanagari lines only. No meanings, no notes. End with `[End]`.

## 8. Self-check before handing over
- [ ] Every line original; no famous line borrowed
- [ ] Hook identical on every return; title is in the hook
- [ ] Section line counts and syllable counts parallel
- [ ] Each verse adds a new image and moves the story forward
- [ ] No literal English idioms; register consistent
- [ ] Minimum structure present; `[End]` at the end of the engine copy
