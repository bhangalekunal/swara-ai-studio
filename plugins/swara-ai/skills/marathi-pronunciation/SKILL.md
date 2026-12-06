---
name: marathi-pronunciation
description: Phonetic Roman spelling rules that make AI singers (Suno, Udio) pronounce Marathi correctly - vowels and length, anusvara and nasals, retroflex consonants (ळ ण ट ड), ज्ञ, क्ष, श/ष, the Marathi च/ज (ts/dz) split, schwa deletion, aspirates, conjuncts, the pronunciation table format and the format of 02_lyrics_phonetic.txt. Use when Dhwani builds the phonetic lyric sheet or the vocal guide.
---
# Marathi pronunciation for AI vocal engines

AI engines read romanized text with English habits. The goal is a spelling an engine sings like a Marathi speaker, not a scholarly transliteration (no diacritics such as ā, ṇ, ḷ: engines ignore or garble them).

## 1. Vowels
| Devanagari | Spell | Example |
|---|---|---|
| अ (short) | a | मन → man |
| आ (long) | aa (aaa for a held note) | आभाळ → aabhaal, सांज (held) → saaanj |
| इ / ई | i / ee | दिवा → divaa, जीव → jeev |
| उ / ऊ | u / oo | सुख → sukh, दूर → door |
| ए | e (ay only if engine says "eh" wrongly) | वेळ → vel |
| ऐ | ai | पैसा → paisaa |
| ओ | o | मोर → mor |
| औ | au | औषध → aushadh |
| ऍ / ऑ (English loans) | e / aw | बॉल → bawl |
- Final long आ must be written `aa` or the engine shortens it: राधा → raadhaa, गेला → gelaa.
- Do not end a word in a bare `a` when Marathi drops it: कमळ → kamal (not kamala). Marathi deletes the final inherent vowel, and often a medial one: बसला → baslaa, करतो → karto.

## 2. Anusvara (ं) and nasals
- Before a consonant, write the nasal that matches the next sound: संग → sang, अंबर → ambar, चंद्र → chandra, पंख → pankh, गंध → gandh, झुंज → zhunj.
- Long vowel + anusvara (nasalised vowel): सांज → saanj, कांदा → kaandaa.
- Word-final ं in spoken neuter forms (आलं, गेलं, माझं, तुझं) is only a light nasal. Default to the plain vowel (**aala, gela, maazha, tuzha**); if the take sounds flat, try `maazhan`. Never use brackets like `(n)`, which engines sing as backing vocals. Record the choice in the table.
- Use `m` for ं only before p/b/m (अंबर → ambar, संपले → sampale) and check that the result is not an English word (not "sample").

## 3. Consonants that need care
| Sound | Rule | Examples |
|---|---|---|
| **ळ** (retroflex L) | Engines have no ḷ. Default **l**. If the word turns into an English word or sounds thin, try **ll** or **la** at a held ending. | काळजी → kaaljee, कमळ → kamal, ओळख → olakh, पिवळा → pivlaa, सावळा → saawlaa |
| **ण** (retroflex N) | Default **n**. In held endings **nn** can help: पाणी → paani, गाणे → gaane, कोण → kon, प्राण → praann | |
| ट ठ ड ढ (retroflex) | t, th, d, dh. Dental त थ द ध also t/th/d/dh: engines rarely separate them; if a word is ambiguous prefer meaning-preserving context. Write ठ as **th**, थ as **th**. | ठेवा → thevaa, थांब → thaamb |
| **ज्ञ** | Marathi says **dny**, not gy/gn: ज्ञान → dnyaan, आज्ञा → aadnyaa, यज्ञ → yadnya | |
| **क्ष** | **ksh**: क्षण → kshan, लक्ष → laksh, मोक्ष → moksh. At line start, if the engine sings "kuh-shan", try **kshhan** or replace the word in lyrics (tell Geetkar). | |
| श / ष | **sh**: शब्द → shabd, ऋषी → rushee | |
| **ऋ** | Marathi says **ru**: ऋतू → rutoo, कृष्ण → krushna, मृदंग → mrudang | |
| ज्ञ, त्र, द्र, श्र | Keep clusters: पत्र → patra, श्री → shree | |
| ङ, ञ | Follow the nasal rule above | |
| व | **v** normally; **w** after a vowel at the end or before a vowel when the engine makes it too hard: सावली → saawlee | |
| ह | Keep h, also in aspirates: भ bh, घ gh, झ zh/jh, ध dh, फ ph/f (Marathi फ is often f: फूल → phool or fool; prefer **phool**, as fool is an English word) | |
| **च / ज / झ (Marathi split)** | Marathi has two sounds. **ts / dz / dzh** in many native words before a, aa, u, o (चार tsaar, चांदणे tsaandane, जग dzag, जाणे dzaane, झाड dzhaad). **ch / j / jh** before i, ee, e, y and in Sanskrit loans (चिमणी chimnee, जीव jeev, चंद्र chandra). Engines usually sing ch/j; use ts/dz only when the user wants a very rural or strongly Marathi accent, and test one take each way. | |

## 4. Avoid accidental English
Check every phonetic word: if it spells a common English word, the engine sings English. Examples: मन "man" (usually fine), गाणे "gaane" not "gone", पाणी "paani" not "pony", मी "mee" not "me", तू "too" (ok) , ते "te" (write "te" not "tay"), रंग "rang" (ok), जा "jaa" not "ja". Change spelling (double the vowel, add h) until it no longer reads as English.

## 5. Line formatting of 02_lyrics_phonetic.txt
- Same section tags, same order, same number of lyric lines as `02_lyrics_devanagari.txt`.
- Cue tags on their own line after the section tag: `[Soft, breathy]`, `[Alaap]`, `[High energy chorus]`.
- Hyphenate syllables only where the engine rushes a word: `dnyaa-n`, `saa-wlee`.
- Lengthen vowels for held notes: `saaanj`, `aabhaaal`.
- Lowercase, no diacritics, no Devanagari. Parentheses only for backing-vocal answers.
- End with `[End]`.

Example:
```
[Chorus / Mukhda]
[High energy chorus]
saaanj zaalee, aabhaal bharlaa
tuzhyaa aathvaneet paaus sarlaa
```

## 6. Pronunciation table (in 04_vocal_production.md)
List **every** lyric word containing ळ, ज्ञ, क्ष, ण, ऋ, and words with ं before a consonant, plus anything you changed for the engine:
| Word | Phonetic used | Why / risk | Fallback if sung wrong |
|---|---|---|---|
| काळजी | kaaljee | ळ → l; long aa and ee | kaal-jee |
`swara.py check` warns when such a lyric word is missing from this table.
