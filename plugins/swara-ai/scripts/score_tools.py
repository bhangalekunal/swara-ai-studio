"""Parse and validate a SWARA-AI song score (songs/<slug>/03_score.json) written in sargam.

Standard library only, so swara.py can import it without numpy.

Score format (full guide: skills/melody-composition/SKILL.md):
{
  "bpm": 152,                 # MATRAS (taal beats) per minute - see the skill for 6/8 and slow songs
  "taal": "dadra",            # keherwa 8 | dadra 6 | bhajani 8 | dhumali 8 | rupak 7 | jhaptal 10 | deepchandi 14 | teentaal 16
  "sa": "A3",                 # pitch of Sa (female lead ~G3-A#3, male ~C3-D#3)
  "voice": "female",          # guide-voice timbre: female | male
  "sections": [
    {"name": "Chorus", "tag": "[Chorus / Mukhda]", "cycles": 4, "style": "bhavgeet", "energy": 4,
     "drone": true, "fill": true,
     "roots": "S:6 m:6 P:6 S:6",                       # bass root notes (optional)
     "lines": [{"singer": "lead", "lyric": "पहिला पाऊस...", "notes": "S:1 R:1 G:2 | ..."}],
     "parts": [{"instrument": "bansuri", "notes": "P:0.5 D:0.5 ...", "loop": true, "gain": 0.6},
               {"instrument": "pad", "notes": "S+G+P:6 m+D+S':6"}]}          # "+" joins chord notes
  ]
}
Note tokens: degree[:duration-in-matras]. Degrees S r R g G m M P d D n N (lowercase r g d n = komal,
M = tivra Ma); "." prefix = lower octave (.N), "'" suffix = upper octave (S'); "-" = rest; "|" is ignored.
Chords: degrees joined by "+" (S+G+P:4).

usage: python score_tools.py songs/<slug>     # validates, prints timing and the syllable split of every line
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DEG = {"S": 0, "r": 1, "R": 2, "g": 3, "G": 4, "m": 5, "M": 6, "P": 7, "d": 8, "D": 9, "n": 10, "N": 11}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
TAALS = {"keherwa": 8, "dadra": 6, "bhajani": 8, "dhumali": 8, "rupak": 7, "jhaptal": 10, "deepchandi": 14, "teentaal": 16}
STYLES = {
    "none", "bhavgeet", "pop", "lofi", "trap", "edm", "dhol_tasha", "lavani", "koli",
    "bhajani", "folk", "powada", "gondhal", "ballad",
}
INSTRUMENTS = {
    "bansuri", "shehnai", "sarangi", "harmonium", "santoor", "sitar", "guitar", "piano", "rhodes",
    "pad", "strings", "synth", "tuntuna", "banjo", "bass", "sub808", "voice",
}
SINGERS = {"lead", "female", "male", "group", "duet", "chorus"}
ONE = r"(\.*)([SrRgGmMPdDnN])('*)"
TOKEN = re.compile(rf"^(-|{ONE}(?:\+{ONE})*)(?::(\d+(?:\.\d+)?|\d*\.\d+|\d+/\d+))?$")
SINGLE = re.compile(ONE)


def sa_midi(sa: str) -> int:
    m = re.match(r"^([A-G]#?)(-?\d)$", str(sa).strip())
    if not m:
        raise ValueError(f"sa must look like A3 or C#3, got {sa!r}")
    return NAMES.index(m.group(1)) + 12 * (int(m.group(2)) + 1)


def midi_name(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def parse_notes(text: str) -> list[tuple[tuple[int, ...] | None, float]]:
    """Return [(semitones from Sa - a tuple, several for a chord - or None for a rest, duration in matras)]."""
    out = []
    for tok in str(text).replace("|", " ").split():
        m = TOKEN.match(tok)
        if not m:
            raise ValueError(f"bad note token {tok!r} (use e.g. S:1, .N:0.5, S':2, S+G+P:4, -:1)")
        body = m.group(1)
        dur = tok.rsplit(":", 1)[1] if ":" in tok else None
        if dur is None:
            d = 1.0
        elif "/" in dur:
            a, b = dur.split("/")
            d = float(a) / float(b)
        else:
            d = float(dur)
        if d <= 0:
            raise ValueError(f"duration must be positive in {tok!r}")
        if body == "-":
            out.append((None, d))
            continue
        semis = []
        for part in body.split("+"):
            lower, deg, upper = SINGLE.fullmatch(part).groups()
            semis.append(DEG[deg] - 12 * len(lower) + 12 * len(upper))
        out.append((tuple(semis), d))
    return out


# ----------------------------------------------------------------- lyric syllables (for the guide voice)
VIRAMA = "्"
VOWEL_SIGNS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "u",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॅ": "e", "ॉ": "o", "ॆ": "e", "ॊ": "o",
}
INDEPENDENT = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "u",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऍ": "e", "ऑ": "o", "ॲ": "e",
}
NASAL_MARKS = {"ं", "ँ"}
STOPS = set("कखगघचछजझटठडढतथदधपफबभ")
FRICATIVES = {"स": "s", "श": "sh", "ष": "sh", "ह": "h", "फ़": "f", "ज़": "s"}
SONORANTS = set("मनणङञलळरवय")


def _onset(cons: str) -> str:
    if cons in FRICATIVES:
        return FRICATIVES[cons]
    if cons in STOPS:
        return "stop"
    if cons in SONORANTS:
        return "son"
    return "none"


def sung_syllables(line: str) -> list[dict]:
    """Split a Devanagari lyric line into sung syllables: [{"text", "vowel", "onset", "nasal"}].

    Backing vocals in ( ) are skipped. Marathi drops the inherent schwa at the end of a word and in
    the middle of a word between a vowel and a consonant, so such a consonant becomes the coda of the
    syllable before it: सांज = 1 syllable, आभाळ = आ-भाळ, भरले = भर-ले, खिडकी = खिड-की, उमलले = उ-मल-ले.
    """
    line = re.sub(r"\([^)]*\)", " ", line)
    sylls: list[dict] = []
    for word in re.findall(r"[ऀ-ॣ॰-ॿ]+", line):
        word_sylls: list[dict] = []
        i, n = 0, len(word)
        while i < n:
            ch = word[i]
            if ch in INDEPENDENT:
                cur = {"text": ch, "vowel": INDEPENDENT[ch], "onset": "none", "nasal": False, "bare": False, "cons": False}
                i += 1
            elif "क" <= ch <= "ह" or "क़" <= ch <= "य़":
                start = i
                first = ch
                # consume a conjunct: consonant (+ nukta) + virama + consonant ...
                while i < n:
                    i += 1
                    if i < n and word[i] == "़":
                        i += 1
                    if i < n and word[i] == VIRAMA and i + 1 < n and ("क" <= word[i + 1] <= "ह"):
                        i += 1
                        continue
                    break
                vowel, bare = "a", True
                if i < n and word[i] in VOWEL_SIGNS:
                    vowel, bare = VOWEL_SIGNS[word[i]], False
                    i += 1
                elif i < n and word[i] == VIRAMA:
                    i += 1
                cur = {"text": word[start:i], "vowel": vowel, "onset": _onset(first), "nasal": False, "bare": bare, "cons": True}
            else:
                if word_sylls and ch in NASAL_MARKS:
                    word_sylls[-1]["nasal"] = True
                    word_sylls[-1]["text"] += ch
                elif word_sylls:
                    word_sylls[-1]["text"] += ch
                i += 1
                continue
            while i < n and word[i] in NASAL_MARKS | {"ः"}:
                cur["nasal"] = cur["nasal"] or word[i] in NASAL_MARKS
                cur["text"] += word[i]
                i += 1
            word_sylls.append(cur)
        if len(word_sylls) > 1 and word_sylls[-1]["bare"]:
            coda = word_sylls.pop()
            word_sylls[-1]["text"] += coda["text"]
            word_sylls[-1]["bare"] = False
        # medial schwa deletion, right to left: V C(a) C V -> VC.CV (भरले = bhar-le, खिडकी = khid-kee)
        k = len(word_sylls) - 2
        while k >= 1:
            cur, nxt = word_sylls[k], word_sylls[k + 1]
            if cur["bare"] and not cur["nasal"] and nxt["cons"]:
                prev = word_sylls[k - 1]
                prev["text"] += cur["text"]
                prev["bare"] = False
                del word_sylls[k]
            k -= 1
        for s in word_sylls:
            s.pop("bare", None)
            s.pop("cons", None)
        sylls.extend(word_sylls)
    return sylls


# ----------------------------------------------------------------- loading and validation
def score_path(song_dir: Path) -> Path:
    return song_dir / "03_score.json"


def load_score(song_dir: Path) -> dict:
    p = score_path(song_dir)
    if not p.exists():
        raise SystemExit(f"Missing {p} - Sangeetkar composes it (/swara-ai:compose)")
    return json.loads(p.read_text(encoding="utf-8"))


def check(score: dict) -> tuple[list[str], list[str], list[dict]]:
    """Validate a score. Returns (problems, notes, timeline). Problems block rendering; notes are advice."""
    probs: list[str] = []
    notes: list[str] = []
    taal = score.get("taal", "keherwa")
    if taal not in TAALS:
        probs.append(f"unknown taal {taal!r} (use {', '.join(TAALS)})")
        taal = "keherwa"
    mpc = TAALS[taal]
    try:
        bpm = float(score.get("bpm", 100))
    except (TypeError, ValueError):
        probs.append("bpm must be a number (matras per minute)")
        bpm = 100.0
    if not 40 <= bpm <= 320:
        probs.append(f"bpm {bpm:g} looks wrong: it counts matras per minute (40-320)")
    try:
        base = sa_midi(score.get("sa", "C#3"))
    except ValueError as e:
        probs.append(str(e))
        base = 49
    if score.get("voice", "female") not in ("female", "male"):
        probs.append("voice must be 'female' or 'male'")
    sec_len = 60.0 / bpm
    t = 0.0
    timeline = []
    lo, hi = 999, -999
    sections = score.get("sections") or []
    if not sections:
        probs.append("no sections")
    for i, s in enumerate(sections):
        name = s.get("name", f"section {i + 1}")
        cyc = s.get("cycles", 1)
        if not isinstance(cyc, int) or cyc < 1:
            probs.append(f"{name}: cycles must be a whole number >= 1")
            cyc = 1
        beats = cyc * mpc
        if s.get("style", "bhavgeet") not in STYLES:
            probs.append(f"{name}: unknown style {s.get('style')!r} (use {', '.join(sorted(STYLES))})")
        e = s.get("energy", 3)
        if not isinstance(e, int) or not 1 <= e <= 5:
            probs.append(f"{name}: energy must be 1-5")
        vocal = 0.0
        for j, ln in enumerate(s.get("lines", [])):
            if ln.get("singer", "lead") not in SINGERS:
                probs.append(f"{name} line {j + 1}: singer must be one of {', '.join(sorted(SINGERS))}")
            try:
                ns = parse_notes(ln.get("notes", ""))
            except ValueError as err:
                probs.append(f"{name} line {j + 1}: {err}")
                continue
            vocal += sum(d for _, d in ns)
            pitched = [semi for semi, _ in ns if semi is not None]
            for semi in pitched:
                if len(semi) > 1:
                    probs.append(f"{name} line {j + 1}: a sung line cannot contain chords")
                lo, hi = min(lo, min(semi)), max(hi, max(semi))
            sy = sung_syllables(ln.get("lyric", ""))
            if sy and len(pitched) < len(sy):
                notes.append(f"{name} line {j + 1}: {len(sy)} sung syllables but only {len(pitched)} notes - give each syllable a note (see the split below)")
        if vocal > beats + 1e-6:
            probs.append(f"{name}: vocal lines last {vocal:g} matras but the section has {beats} ({cyc} x {mpc}) - add cycles or shorten notes")
        for k, part in enumerate(s.get("parts", [])):
            if part.get("instrument") not in INSTRUMENTS:
                probs.append(f"{name} part {k + 1}: instrument must be one of {', '.join(sorted(INSTRUMENTS))}")
            try:
                pl = sum(d for _, d in parse_notes(part.get("notes", "")))
            except ValueError as err:
                probs.append(f"{name} part {k + 1}: {err}")
                continue
            if pl > beats + 1e-6:
                probs.append(f"{name} part {k + 1}: {pl:g} matras > section {beats}")
        if s.get("roots"):
            try:
                parse_notes(s["roots"])
            except ValueError as err:
                probs.append(f"{name} roots: {err}")
        dur = beats * sec_len
        timeline.append({"name": name, "tag": s.get("tag", ""), "start_s": round(t, 2), "end_s": round(t + dur, 2),
                         "matras": beats, "vocal_matras": vocal})
        t += dur
    if hi > -999:
        span = hi - lo
        if span > 17:
            probs.append(f"vocal range {span} semitones - keep a sung melody within about an octave and a half")
        elif span > 14:
            notes.append(f"vocal range {span} semitones is wide; check the hook's top note is comfortable")
        timeline.append({"vocal_low": midi_name(base + lo), "vocal_high": midi_name(base + hi)})
    if t > 420:
        notes.append(f"song is {t / 60:.1f} min long - most releases are 3-5 min")
    return probs, notes, timeline


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    d = Path(sys.argv[1])
    if not (d / "song.json").exists() and (Path("songs") / sys.argv[1]).exists():
        d = Path("songs") / sys.argv[1]
    score = load_score(d)
    probs, notes, tl = check(score)
    print("| section | start | end | matras | vocal matras |")
    print("|---|---|---|---|---|")
    total = 0.0
    for row in tl:
        if "name" in row:
            print(f"| {row['name']} | {row['start_s']:.1f}s | {row['end_s']:.1f}s | {row['matras']} | {row['vocal_matras']:g} |")
            total = row["end_s"]
        else:
            print(f"\nVocal range: {row['vocal_low']} - {row['vocal_high']}")
    m, s = divmod(int(total), 60)
    print(f"Total length: {m}:{s:02d}")
    print("\nSyllable split used by the guide voice (one note per syllable):")
    for sec in score.get("sections", []):
        for ln in sec.get("lines", []):
            sy = sung_syllables(ln.get("lyric", ""))
            if sy:
                print(f"  {sec.get('name', '')}: " + " - ".join(x["text"] for x in sy) + f"  ({len(sy)})")
    if notes:
        print("\nNOTES:")
        for n in notes:
            print(f"- {n}")
    if probs:
        print("\nPROBLEMS:")
        for p in probs:
            print(f"- {p}")
        sys.exit(1)
    print("\nScore OK")


if __name__ == "__main__":
    main()
