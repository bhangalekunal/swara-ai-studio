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
- Before a consonant, write the nasal that matches the next sound: संग → sang, अंबर → ambar, चंद्र → chandra, पंख → pankh, गंध → gandh, झुंज → zunj.
- Long vowel + anusvara (nasalised vowel): सांज → saanj, कांदा → kaandaa.
- Word-final ं in spoken neuter forms (आलं, गेलं, माझं, तुझं) is only a light nasal. Default to the plain vowel (**aala, gela, maaza, tuza**); if the take sounds flat, try `maazan`. Never use brackets like `(n)`, which engines sing as backing vocals. Record the choice in the table.
- Use `m` for ं only before p/b/m (अंबर → ambar, संपले → sampale) and check that the result is not an English word (not "sample").

## 3. Consonants that need care
| Sound | Rule | Examples |
|---|---|---|
| **ळ** (retroflex L) | Engines have no ḷ. Default **l**. If the word turns into an English word or sounds thin, try **ll**, or open the ending (**la**) on a held note. | काळजी → kaaljee, कमळ → kamal, ओळख → olakh, पिवळा → pivlaa, सावळा → saawlaa |
| **ण** (retroflex N) | Default **n**; **nn** on a held ending can help. | पाणी → paani, गाणे → gaane, कोण → kon, प्राण → praann |
| ट ठ ड ढ (retroflex) vs त थ द ध (dental) | Engines rarely separate them; write t, th, d, dh for both and rely on context. | ठेवा → thevaa, थांब → thaamb, डोळे → dole |
| **ज्ञ** | Marathi says **dny**, never gy or gn. | ज्ञान → dnyaan, आज्ञा → aadnyaa, यज्ञ → yadnya |
| **क्ष** | **ksh**. If the engine sings "kuh-shan" at a line start, try **kshhan**, or ask Geetkar for another word. | क्षण → kshan, लक्ष → laksh, मोक्ष → moksh |
| श / ष | **sh** | शब्द → shabd, ऋषी → rushee |
| **ऋ** / ृ | Marathi says **ru**. | ऋतू → rutoo, कृष्ण → krushna, मृदंग → mrudang |
| Other clusters (त्र, द्र, श्र, स्त) | Keep the cluster; add a vowel only if the engine drops a sound. | पत्र → patra, श्री → shree, रस्ता → rastaa |
| ङ, ञ | Follow the nasal rule in section 2. | पंख → pankh |
| व | **v** normally; **w** between vowels when it sounds softer. | वारा → vaaraa, सावली → saawlee |
| Aspirates | Keep the h: bh, gh, dh, th, kh, ph. Marathi फ is often f; prefer **ph**, and avoid spellings that form English words. | भरले → bharle, घर → ghar, फूल → phool |
| **च / ज** (Marathi split) | Two sounds. **ts / dz** in many native words before a, aa, u, o; **ch / j** before i, ee, e, y and in Sanskrit loans. Engines sing ch/j well enough: default **ch / j**, and use ts/dz only for a strongly rural accent, testing one take each way. | चार → chaar (tsaar), जाणे → jaane (dzaane); चिमणी → chimnee, जीव → jeev, चंद्र → chandra |
| **झ** | Native words (before a, aa, u, o) are said "dzh", which engines approximate best with **z**; before i/e and in loans use **jh**. Never write zh. | झाली → zaalee, माझा → maazaa, तुझ्या → tuzyaa, झुंज → zunj; झिम्माड → jhimmaad |

## 4. Avoid accidental English
Check every phonetic word: if it spells a common English word, the engine sings it the English way. Change the spelling (double the vowel, add an h) until it no longer reads as English.

| Marathi | Write | Not |
|---|---|---|
| गाणे | gaane | gone |
| पाणी | paani | pony |
| मी | mee | me |
| जा | jaa | ja |
| ते | te | tay |
| फूल | phool | fool |
| संपले | sampale | sample |

Usually fine as they are: मन → man, तू → too, रंग → rang.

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
tuzyaa aathvaneet paaus sarlaa
```

## 6. Pronunciation table (in 04_vocal_production.md)
List **every** lyric word containing ळ, ज्ञ, क्ष, ण, ऋ, and words with ं before a consonant, plus anything you changed for the engine:
| Word | Phonetic used | Why / risk | Fallback if sung wrong |
|---|---|---|---|
| काळजी | kaaljee | ळ → l; long aa and ee | kaal-jee |
`swara.py check` warns when such a lyric word is missing from this table.
