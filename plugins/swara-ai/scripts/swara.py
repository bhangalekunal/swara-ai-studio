#!/usr/bin/env python3
"""SWARA-AI studio helper (standard library only).

Usage (run from the workspace folder):
  python swara.py new <slug> [--idea "concept"]   create songs/<slug>/ with song.json
  python swara.py check songs/<slug>              validate lyrics, score, prompts, pronunciation table, metadata, audio
  python swara.py package songs/<slug> [--force]  build PACKAGE.md and package.json
  python swara.py meter songs/<slug>              syllables (aksharas) per lyric line, per section
  python swara.py status                          list songs with phase and next step
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_tools  # noqa: E402  (standard library only)

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = PLUGIN_ROOT / "templates" / "song.example.json"
SHORT_PROMPT_LIMIT = 200

FILES = {
    "blueprint": "01_blueprint.md",
    "lyrics_md": "02_lyrics.md",
    "lyrics_dev": "02_lyrics_devanagari.txt",
    "lyrics_ph": "02_lyrics_phonetic.txt",
    "arrangement": "03_arrangement.md",
    "prompts": "03_prompts.json",
    "score": "03_score.json",
    "vocal": "04_vocal_production.md",
    "release": "05_release.md",
    "metadata": "05_metadata.json",
}

NEXT_STEP = {
    "planning": "blueprint (sangeetkar)",
    "blueprint": "write-lyrics (geetkar)",
    "lyrics-draft": "approve lyrics (write-lyrics)",
    "lyrics-approved": "phonetic sheet (dhwani)",
    "phonetic-ready": "arrange (vadyavrinda)",
    "arranged": "compose score + render audio (sangeetkar)",
    "scored": "listen to the demo, then vocal guide + master (dhwani)",
    "mastered": "release-pack (prakashak)",
    "vocal-guide": "release-pack (prakashak)",  # songs made before audio rendering existed
    "release-ready": "package",
    "packaged": "record a real vocal over the instrumental and run master --vocal (or try the optional Suno prompts)",
}
LATE_STATUSES = ("phonetic-ready", "arranged", "scored", "mastered", "vocal-guide", "release-ready", "packaged")
AUDIO_STATUSES = ("scored", "mastered", "release-ready", "packaged")

DEVANAGARI = re.compile(r"[ऀ-ॿ]")
DEV_WORD = re.compile(r"[ऀ-ॣ॰-ॿ]+")
VIRAMA = "्"
ANUSVARA_BEFORE_CONSONANT = re.compile("ं[क-ह]")
# common English words that phonetic Marathi spellings fall into (engines then sing English)
ENGLISH_TRAPS = {"gone", "pony", "me", "ja", "fool", "sample", "tay", "bye"}

# order matters: longer names first
SECTION_TYPES = [
    ("pre-chorus", "pre-chorus"), ("pre chorus", "pre-chorus"), ("prechorus", "pre-chorus"),
    ("post-chorus", "post-chorus"), ("post chorus", "post-chorus"),
    ("final chorus", "chorus"), ("chorus", "chorus"), ("mukhda", "chorus"), ("hook", "chorus"), ("refrain", "chorus"),
    ("verse", "verse"), ("antara", "verse"),
    ("intro", "intro"), ("bridge", "bridge"), ("outro", "outro"),
    ("interlude", "interlude"), ("instrumental", "instrumental"), ("breakdown", "break"), ("break", "break"),
    ("drop", "drop"), ("end", "end"),
]


def section_type(tag: str) -> str | None:
    """Return the canonical section type of a bracket tag, or None for a cue tag."""
    name = tag.strip()[1:-1].strip().lower()
    for prefix, kind in SECTION_TYPES:
        if name.startswith(prefix):
            rest = name[len(prefix):]
            if not rest or not rest[0].isalpha():
                return kind
    return None


def parse_lyrics(text: str) -> list[dict]:
    """Split an engine lyric file into sections: [{tag, type, cues, lines}]."""
    sections: list[dict] = []
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            kind = section_type(line)
            if kind:
                current = {"tag": line, "type": kind, "cues": [], "lines": []}
                sections.append(current)
                continue
            if current is None:
                current = {"tag": "(untagged)", "type": None, "cues": [], "lines": []}
                sections.append(current)
            current["cues"].append(line)
            continue
        if current is None:
            current = {"tag": "(untagged)", "type": None, "cues": [], "lines": []}
            sections.append(current)
        current["lines"].append(line)
    return sections


INDEPENDENT_VOWEL = re.compile("[ऄ-औॠॡॲ-ॷ]")
CONSONANT = re.compile("[क-हक़-य़ॹ-ॿ]")
METER_SECTIONS = {"verse", "chorus", "pre-chorus", "post-chorus", "bridge"}
METER_SPREAD_LIMIT = 3  # Geetkar aims for +/-1; warn only when a section clearly wanders


BACKING_VOCALS = re.compile(r"\([^)]*\)")


def aksharas(line: str) -> int:
    """Count written Devanagari syllables (aksharas) of the lead line: each independent vowel,
    and each consonant not joined to the next one by a virama (a conjunct counts once).
    Backing-vocal answers in parentheses are not part of the lead line's meter."""
    line = BACKING_VOCALS.sub("", line)
    count = 0
    for i, ch in enumerate(line):
        if INDEPENDENT_VOWEL.match(ch):
            count += 1
        elif CONSONANT.match(ch):
            nxt = line[i + 1] if i + 1 < len(line) else ""
            if nxt != VIRAMA:
                count += 1
    return count


def parse_target(value) -> tuple[int, int] | None:
    """Blueprint syllable target: 12, "12", "12-13" or "12 to 13" -> (lo, hi)."""
    nums = [int(n) for n in re.findall(r"\d+", str(value))][:2]
    if not nums:
        return None
    return (min(nums), max(nums))


def blueprint_targets(song: dict) -> dict[str, dict]:
    """Map canonical section type -> {"lines": int|None, "syllables": (lo, hi)|None} from blueprint.structure."""
    bp = song.get("blueprint") if isinstance(song.get("blueprint"), dict) else {}
    targets: dict[str, dict] = {}
    for entry in bp.get("structure") or []:
        if not isinstance(entry, dict):
            continue
        kind = section_type("[" + str(entry.get("section", "")).strip() + "]")
        if kind and kind not in targets:
            lines = parse_target(entry.get("lines"))
            targets[kind] = {"lines": lines[0] if lines else None, "syllables": parse_target(entry.get("syllables"))}
    return targets


FREE_METER_WORDS = ("rap", "hip-hop", "hip hop", "hiphop", "spoken word")


def is_free_meter(song: dict) -> bool:
    """Rap and spoken word ride on flow, not equal syllable counts. True when the blueprint
    says so (meter_check: false) or the form/genre names one of these styles."""
    bp = song.get("blueprint") if isinstance(song.get("blueprint"), dict) else {}
    if bp.get("meter_check") is False:
        return True
    concept = song.get("concept") if isinstance(song.get("concept"), dict) else {}
    text = " ".join(str(x) for x in (bp.get("form"), bp.get("genre"), bp.get("sub_genre"), concept.get("genre"))).lower()
    return any(re.search(r"\b" + re.escape(w) + r"\b", text) for w in FREE_METER_WORDS)


def meter_report(sections: list[dict]) -> list[tuple[str, list[tuple[int, str]]]]:
    return [(s["tag"], [(aksharas(line), line) for line in s["lines"]]) for s in sections if s["type"]]


def tricky_words(text: str) -> list[str]:
    """Devanagari words with ळ, ज्ञ, क्ष, ण, ऋ/ृ or anusvara before a consonant."""
    found: list[str] = []
    for word in DEV_WORD.findall(text):
        if (
            "ळ" in word  # ळ
            or "ज" + VIRAMA + "ञ" in word  # ज्ञ
            or "क" + VIRAMA + "ष" in word  # क्ष
            or "ण" in word  # ण
            or "ऋ" in word or "ृ" in word  # ऋ / ृ
            or ANUSVARA_BEFORE_CONSONANT.search(word)
        ):
            if word not in found:
                found.append(word)
    return found


def load_json(path: Path, problems: list[str], label: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        problems.append(f"{label}: invalid JSON ({exc})")
    except OSError as exc:
        problems.append(f"{label}: cannot read ({exc})")
    return None


def song_dir(arg: str) -> Path:
    p = Path(arg)
    if not p.exists() and (Path("songs") / arg).exists():
        p = Path("songs") / arg
    return p


def check_song(folder: Path) -> tuple[list[str], list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []

    song_path = folder / "song.json"
    if not song_path.exists():
        return [f"{song_path} not found"], [], [], {}
    song = load_json(song_path, errors, "song.json") or {}
    concept = song.get("concept") if isinstance(song.get("concept"), dict) else {}
    jingle = bool(concept.get("jingle"))
    free_meter = is_free_meter(song)

    def present(key: str) -> Path | None:
        p = folder / FILES[key]
        return p if p.exists() else None

    # --- lyrics ---
    dev_sections = ph_sections = None
    dev_text = ""
    if (p := present("lyrics_dev")):
        dev_text = p.read_text(encoding="utf-8")
        dev_sections = parse_lyrics(dev_text)
        counts: dict[str, int] = {}
        for s in dev_sections:
            if s["type"]:
                counts[s["type"]] = counts.get(s["type"], 0) + 1
        if any(s["tag"] == "(untagged)" for s in dev_sections):
            errors.append(f"{FILES['lyrics_dev']}: lyric lines before the first section tag")
        if not jingle:
            for kind, need in (("verse", 2), ("chorus", 2), ("bridge", 1), ("outro", 1)):
                if counts.get(kind, 0) < need:
                    errors.append(f"{FILES['lyrics_dev']}: needs at least {need} {kind} section(s), found {counts.get(kind, 0)}")
        if not dev_sections or dev_sections[-1]["type"] != "end":
            warnings.append(f"{FILES['lyrics_dev']}: last tag should be [End]")
        for s in dev_sections:
            for line in s["lines"]:
                if not DEVANAGARI.search(line) and not re.fullmatch(r"[\(\)\s,.!?'\-~…]*", line):
                    warnings.append(f"{FILES['lyrics_dev']}: line without Devanagari in {s['tag']}: {line[:50]}")
        choruses = [tuple(s["lines"]) for s in dev_sections if s["type"] == "chorus" and "final" not in s["tag"].lower()]
        if len(set(choruses)) > 1:
            warnings.append(f"{FILES['lyrics_dev']}: chorus text differs between repeats (fine only if intended)")
        for s in dev_sections:
            if s["type"] in METER_SECTIONS and len(s["lines"]) >= 2 and not free_meter:
                counts_line = [aksharas(line) for line in s["lines"]]
                if max(counts_line) - min(counts_line) > METER_SPREAD_LIMIT:
                    warnings.append(f"{FILES['lyrics_dev']}: uneven meter in {s['tag']}: syllables per line {counts_line} (run `swara.py meter`)")
        targets = blueprint_targets(song)
        for s in dev_sections:
            target = targets.get(s["type"]) if s["type"] in METER_SECTIONS else None
            if not target:
                continue
            # a final chorus may repeat the hook, so only an earlier chorus is held to the line count
            if target["lines"] and len(s["lines"]) != target["lines"] and "final" not in s["tag"].lower():
                warnings.append(f"{FILES['lyrics_dev']}: {s['tag']} has {len(s['lines'])} lines, blueprint asks for {target['lines']}")
            if target["syllables"] and not free_meter:
                lo, hi = target["syllables"]
                off = [i + 1 for i, line in enumerate(s["lines"]) if not lo - 1 <= aksharas(line) <= hi + 1]
                if off:
                    warnings.append(f"{FILES['lyrics_dev']}: {s['tag']} lines {off} miss the blueprint target of {lo}-{hi} syllables (+/-1)")
        info.append("lyrics: " + ", ".join(f"{k} x{v}" for k, v in counts.items()) + f"; {sum(len(s['lines']) for s in dev_sections)} lines")

    if (p := present("lyrics_ph")):
        ph_text = p.read_text(encoding="utf-8")
        ph_sections = parse_lyrics(ph_text)
        if DEVANAGARI.search(ph_text):
            errors.append(f"{FILES['lyrics_ph']}: contains Devanagari characters (phonetic sheet must be Roman only)")
        if re.search(r"[āīūṇḷṭḍṣśṛṃ]", ph_text):
            warnings.append(f"{FILES['lyrics_ph']}: diacritics found; engines ignore them, use plain letters")
        lyr = song.get("lyrics", {}) if isinstance(song.get("lyrics"), dict) else {}
        try:
            lv, pv = int(lyr.get("version") or 0), int(lyr.get("phonetic_version") or 0)
        except (TypeError, ValueError):
            lv = pv = 0
        if lv and pv and pv < lv:
            warnings.append(f"{FILES['lyrics_ph']}: phonetic sheet is from lyrics v{pv} but lyrics are v{lv}; ask Dhwani to update it")
        if dev_sections is not None:
            dev_seq = [s["type"] for s in dev_sections if s["type"]]
            ph_seq = [s["type"] for s in ph_sections if s["type"]]
            if dev_seq != ph_seq:
                errors.append(f"section order differs between {FILES['lyrics_dev']} {dev_seq} and {FILES['lyrics_ph']} {ph_seq}")
            else:
                d_typed = [s for s in dev_sections if s["type"]]
                p_typed = [s for s in ph_sections if s["type"]]
                for d, ph in zip(d_typed, p_typed):
                    if len(d["lines"]) != len(ph["lines"]):
                        warnings.append(f"line count differs in {d['tag']}: devanagari {len(d['lines'])} vs phonetic {len(ph['lines'])}")
        ph_words = {w for s in ph_sections for line in s["lines"] for w in re.findall(r"[a-z]+", line.lower())}
        traps = sorted(ph_words & ENGLISH_TRAPS)
        if traps:
            warnings.append(f"{FILES['lyrics_ph']}: spellings that read as English words: {', '.join(traps)} (see marathi-pronunciation section 4)")
        if any("zh" in w for w in ph_words):
            warnings.append(f"{FILES['lyrics_ph']}: 'zh' found; write झ as z (native words) or jh (loans)")
        long_cues = [c for s in ph_sections for c in s["cues"] if len(c.split()) > 5]
        for c in long_cues:
            warnings.append(f"{FILES['lyrics_ph']}: long cue tag may get sung: {c}")
    elif dev_sections is not None and song.get("status") in LATE_STATUSES:
        errors.append(f"{FILES['lyrics_ph']} missing but status is {song.get('status')}")

    # --- pronunciation table ---
    if dev_text and (p := present("vocal")):
        vocal_text = p.read_text(encoding="utf-8")
        missing = [w for w in tricky_words(dev_text) if w not in vocal_text]
        if missing:
            warnings.append(f"{FILES['vocal']}: tricky words missing from the pronunciation table: " + ", ".join(missing))
        if "LUFS" not in vocal_text:
            warnings.append(f"{FILES['vocal']}: no LUFS target found")
    elif dev_text:
        tw = tricky_words(dev_text)
        if tw:
            info.append("tricky words for Dhwani: " + ", ".join(tw))

    # --- prompts ---
    if (p := present("prompts")):
        prompts = load_json(p, errors, FILES["prompts"])
        if isinstance(prompts, dict):
            short = prompts.get("short")
            if not isinstance(short, list) or len(short) < 3:
                errors.append(f"{FILES['prompts']}: 'short' must be a list of 3 prompts")
                short = short if isinstance(short, list) else []
            for i, s in enumerate(short):
                if not isinstance(s, str) or not s.strip():
                    errors.append(f"{FILES['prompts']}: short[{i}] is empty")
                    continue
                n = len(s)
                if n > SHORT_PROMPT_LIMIT:
                    errors.append(f"{FILES['prompts']}: short[{i}] is {n} chars (limit {SHORT_PROMPT_LIMIT})")
                else:
                    info.append(f"short[{i}]: {n} chars")
                if DEVANAGARI.search(s):
                    warnings.append(f"{FILES['prompts']}: short[{i}] contains Devanagari; style fields work best in English")
                if not re.search(r"\d{2,3}\s*bpm|bpm\s*:?\s*\d{2,3}", s, re.I):
                    warnings.append(f"{FILES['prompts']}: short[{i}] has no BPM number")
                if "marathi" not in s.lower():
                    warnings.append(f"{FILES['prompts']}: short[{i}] does not say 'Marathi'; engines may drift to Hindi")
            if not str(prompts.get("detailed", "")).strip():
                warnings.append(f"{FILES['prompts']}: 'detailed' prompt is empty")
            if not str(prompts.get("exclude", "")).strip():
                warnings.append(f"{FILES['prompts']}: 'exclude' styles are empty")
            all_prompt_text = " ".join(str(x) for x in short) + " " + str(prompts.get("detailed", ""))
            if re.search(r"\b(style of|sounds like|in the manner of)\b", all_prompt_text, re.I):
                warnings.append(f"{FILES['prompts']}: avoid 'style of / sounds like' - never reference real artists")
        elif prompts is not None:
            errors.append(f"{FILES['prompts']}: must be a JSON object")

    # --- score and audio ---
    if (p := present("score")):
        score = load_json(p, errors, FILES["score"])
        if isinstance(score, dict):
            s_probs, s_notes, timeline = score_tools.check(score)
            errors += [f"{FILES['score']}: {x}" for x in s_probs]
            warnings += [f"{FILES['score']}: {x}" for x in s_notes]
            if dev_text:
                dev_lines = {re.sub(r"\s+", " ", l).strip() for s in (dev_sections or []) for l in s["lines"]}
                for sec in score.get("sections", []):
                    for ln in sec.get("lines", []):
                        lyric = re.sub(r"\s+", " ", str(ln.get("lyric", ""))).strip()
                        if lyric and DEVANAGARI.search(lyric) and lyric not in dev_lines:
                            warnings.append(f"{FILES['score']}: lyric in {sec.get('name', '?')} is not a line of {FILES['lyrics_dev']}: {lyric[:40]}")
            secs = [t for t in timeline if "name" in t]
            if secs:
                m, sec_ = divmod(int(secs[-1]["end_s"]), 60)
                info.append(f"score: {len(secs)} sections, {m}:{sec_:02d}")
        elif score is not None:
            errors.append(f"{FILES['score']}: must be a JSON object")
    elif song.get("status") in AUDIO_STATUSES and song.get("audio"):
        errors.append(f"{FILES['score']} missing but song.json has audio")
    slug = song.get("slug") or folder.name
    audio_dir = folder / "audio"
    if song.get("status") in AUDIO_STATUSES and present("score"):
        if not (audio_dir / f"{slug}_guide.wav").exists():
            warnings.append(f"audio/{slug}_guide.wav missing - render the score (render_audio.py)")
        elif (audio_dir / f"{slug}_guide.wav").stat().st_mtime < (folder / FILES["score"]).stat().st_mtime:
            warnings.append(f"audio is older than {FILES['score']} - re-render (render_audio.py) and re-master")
    if song.get("status") in ("mastered", "release-ready", "packaged") and present("score") and not (audio_dir / f"{slug}_demo.mp3").exists():
        warnings.append(f"audio/{slug}_demo.mp3 missing - run master_audio.py")

    # --- metadata ---
    if (p := present("metadata")):
        meta = load_json(p, errors, FILES["metadata"])
        if isinstance(meta, dict):
            if str(meta.get("language", "")).lower() != "marathi":
                warnings.append(f"{FILES['metadata']}: language should be 'Marathi'")
            for key in ("title", "title_marathi", "primary_genre", "ai_disclosure"):
                if not str(meta.get(key, "")).strip():
                    warnings.append(f"{FILES['metadata']}: '{key}' is empty")
            isrc = str(meta.get("isrc", ""))
            if re.fullmatch(r"[A-Z]{2}-?[A-Z0-9]{3}-?\d{2}-?\d{5}", isrc):
                warnings.append(f"{FILES['metadata']}: ISRC looks like a real code; only use one your distributor assigned")

    for key in FILES:
        if not (folder / FILES[key]).exists():
            info.append(f"pending: {FILES[key]}")
    return errors, warnings, info, song


def cmd_meter(args) -> int:
    folder = song_dir(args.song)
    path = folder / FILES["lyrics_dev"]
    if not path.exists():
        print(f"{path} not found")
        return 1
    song = {}
    if (folder / "song.json").exists():
        song = load_json(folder / "song.json", [], "song.json") or {}
    targets = blueprint_targets(song)
    if is_free_meter(song):
        print("(free meter: rap / spoken word - counts are for reference; check flow and rhyme by ear)")
    for tag, rows in meter_report(parse_lyrics(path.read_text(encoding="utf-8"))):
        nums = [n for n, _ in rows]
        spread = f"  (spread {max(nums) - min(nums)})" if nums else ""
        target = targets.get(section_type(tag) or "")
        goal = f"  target {target['syllables'][0]}-{target['syllables'][1]}" if target and target["syllables"] else ""
        print(f"{tag}{spread}{goal}")
        for n, line in rows:
            print(f"  {n:>3}  {line}")
    return 0


def cmd_new(args) -> int:
    slug = args.slug.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", slug):
        print("Slug must be lowercase ASCII letters, digits and hyphens (e.g. pahila-paaus).")
        return 2
    folder = Path("songs") / slug
    if folder.exists():
        print(f"{folder} already exists; nothing changed.")
        return 1
    (folder / "_old").mkdir(parents=True)
    song = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    song["slug"] = slug
    song["idea"] = args.idea or ""
    song["created"] = dt.date.today().isoformat()
    (folder / "song.json").write_text(json.dumps(song, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Created {folder}/song.json")
    return 0


def cmd_check(args) -> int:
    folder = song_dir(args.song)
    errors, warnings, info, song = check_song(folder)
    print(f"SWARA-AI check: {folder}  (status: {song.get('status', '?')})")
    for e in errors:
        print(f"  ERROR   {e}")
    for w in warnings:
        print(f"  WARN    {w}")
    for i in info:
        print(f"  info    {i}")
    print(f"Result: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


def demote(md: str, levels: int = 2) -> str:
    out, fence = [], False
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        m = re.match(r"(#{1,6})(\s.*)", line)
        if not fence and m:
            line = "#" * min(6, len(m.group(1)) + levels) + m.group(2)
        out.append(line)
    return "\n".join(out)


def code_block(text: str, lang: str = "text") -> str:
    fence = "````" if "```" in text else "```"
    return f"{fence}{lang}\n{text.rstrip()}\n{fence}"


AUDIO_ROLES = {
    "_master.mp3": "final master with the recorded vocal", "_master.wav": "final master with the recorded vocal (WAV)",
    "_demo.mp3": "demo: melody sung by the guide voice", "_instrumental.mp3": "mastered instrumental / karaoke",
    "_guide.wav": "unmastered render with guide voice", "_instrumental.wav": "unmastered instrumental",
    ".mid": "multitrack MIDI for a DAW",
}


def audio_listing(folder: Path) -> list[dict]:
    d = folder / "audio"
    if not d.is_dir():
        return []
    report = {}
    try:
        report = json.loads((d / "master_report.json").read_text(encoding="utf-8")).get("outputs", {})
    except (OSError, json.JSONDecodeError, AttributeError):
        pass
    out = []
    for f in sorted(d.iterdir()):
        role = next((v for k, v in AUDIO_ROLES.items() if f.name.endswith(k)), None)
        if not f.is_file() or not role:
            continue
        r = report.get(f.name) or report.get(f.with_suffix(".wav").name) or {}
        detail = f"{r['duration_s']:.0f} s, {r['after_lufs']:.1f} LUFS" if r.get("duration_s") else f"{f.stat().st_size // 1024} KB"
        out.append({"file": f.name, "what": role, "detail": detail})
    return out


def cmd_package(args) -> int:
    folder = song_dir(args.song)
    errors, warnings, _info, song = check_song(folder)
    if errors and not args.force:
        print("Package not built; fix these errors first (or use --force):")
        for e in errors:
            print(f"  ERROR   {e}")
        return 1

    def read(key: str) -> str:
        p = folder / FILES[key]
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def read_json(key: str) -> dict:
        try:
            data = json.loads(read(key)) if read(key) else {}
        except json.JSONDecodeError:
            return {}
        return data if isinstance(data, dict) else {}

    prompts, meta = read_json("prompts"), read_json("metadata")
    if not errors and song.get("status") == "release-ready":
        song["status"] = "packaged"
        (folder / "song.json").write_text(json.dumps(song, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bp = song.get("blueprint", {}) or {}
    title_m = song.get("title_marathi") or meta.get("title_marathi") or song.get("slug", "")
    title_e = song.get("title_english") or meta.get("title") or ""
    today = dt.date.today().isoformat()

    parts = [
        f"# {title_m}" + (f" ({title_e})" if title_e else ""),
        "*SWARA-AI Song Production Package*",
        "",
        "| Field | Value |",
        "|---|---|",
    ]
    for label, key in (("Form", "form"), ("Genre", "genre"), ("Raga / scale", "raga"), ("Key", "key"),
                       ("BPM", "bpm"), ("Time signature", "time_signature"), ("Taal / groove", "taal"),
                       ("Duration target", "duration_target")):
        if bp.get(key) not in (None, ""):
            parts.append(f"| {label} | {bp[key]} |")
    parts += [f"| Status | {song.get('status', '')} |", f"| Packaged | {today} |", ""]
    if warnings:
        parts += ["> Open warnings: " + "; ".join(warnings), ""]

    def section(title: str, body: str):
        if body.strip():
            parts.extend([f"## {title}", "", body.strip(), ""])

    section("Phase 1 - Sonic Blueprint (Sangeetkar)", demote(read("blueprint")))
    section("Phase 2 - Lyrics, official Devanagari (Geetkar)", demote(read("lyrics_md")))
    if read("lyrics_dev"):
        section("Engine lyrics - Devanagari (paste into the lyrics box, try first)", code_block(read("lyrics_dev")))
    if read("lyrics_ph"):
        section("Engine lyrics - phonetic Roman Marathi (Dhwani)", code_block(read("lyrics_ph")))
    section("Phase 3 - Arrangement (Vadyavrinda)", demote(read("arrangement")))
    if prompts:
        body = []
        purposes = prompts.get("variants_purpose", [])
        shorts = prompts.get("short", [])
        for i, s in enumerate(shorts if isinstance(shorts, list) else []):
            s = str(s)
            purpose = f" - {purposes[i]}" if i < len(purposes) else ""
            body += [f"**Short prompt {i + 1}** ({len(s)} chars){purpose}", code_block(s), ""]
        if prompts.get("detailed"):
            body += ["**Detailed prompt**", code_block(prompts["detailed"]), ""]
        if prompts.get("exclude"):
            body += ["**Exclude styles**", code_block(prompts["exclude"]), ""]
        if prompts.get("udio_tags"):
            body += ["**Udio tags**", code_block(prompts["udio_tags"]), ""]
        if prompts.get("engine_notes"):
            body += [f"*Engine notes:* {prompts['engine_notes']}"]
        section("AI audio prompts (Suno / Udio)", "\n".join(body))
    audio_files = audio_listing(folder)
    if audio_files:
        rows = ["| File | What it is | Length / loudness |", "|---|---|---|"]
        rows += [f"| `audio/{a['file']}` | {a['what']} | {a['detail']} |" for a in audio_files]
        rows += ["", "The guide voice sings the melody on the lyric's vowels; it cannot pronounce words. "
                 "For real sung words, a singer records over the instrumental and Dhwani mixes it in "
                 "(`/swara-ai:master <slug> <vocal file>`), or try the optional Suno/Udio prompts in `03_prompts.json`."]
        section("Audio (composed by Sangeetkar, rendered locally - no AI audio service)", "\n".join(rows))
    section("Phase 4 - Vocal & Post-Production (Dhwani)", demote(read("vocal")))
    section("Phase 5 - Release & Marketplace (Prakashak)", demote(read("release")))
    if meta:
        section("Streaming metadata", code_block(json.dumps(meta, ensure_ascii=False, indent=2), "json"))

    (folder / "PACKAGE.md").write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")
    package = {
        "generator": "SWARA-AI",
        "packaged": today,
        "song": song,
        "lyrics": {"devanagari": read("lyrics_dev"), "phonetic": read("lyrics_ph")},
        "prompts": prompts,
        "metadata": meta,
        "score": read_json("score"),
        "audio": audio_files,
        "documents": {key: read(key) for key in ("blueprint", "lyrics_md", "arrangement", "vocal", "release")},
        "warnings": warnings,
    }
    (folder / "package.json").write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Built {folder / 'PACKAGE.md'} and {folder / 'package.json'} ({len(warnings)} warning(s))")
    return 0


def cmd_status(_args) -> int:
    root = Path("songs")
    songs = sorted(root.glob("*/song.json")) if root.exists() else []
    if not songs:
        print("No songs yet. Start one with /swara-ai:make-song <concept>.")
        return 0
    rows = [("slug", "title", "status", "err", "warn", "next")]
    for sj in songs:
        errors, warnings, _i, song = check_song(sj.parent)
        title = song.get("title_marathi") or song.get("title_english") or ""
        status = song.get("status", "?")
        rows.append((sj.parent.name, title, status, str(len(errors)), str(len(warnings)), NEXT_STEP.get(status, "?")))
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    for n, r in enumerate(rows):
        print("  ".join(c.ljust(widths[i]) for i, c in enumerate(r)))
        if n == 0:
            print("  ".join("-" * w for w in widths))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="SWARA-AI studio helper")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("slug")
    p.add_argument("--idea", default="")
    p.set_defaults(func=cmd_new)
    p = sub.add_parser("check")
    p.add_argument("song")
    p.set_defaults(func=cmd_check)
    p = sub.add_parser("package")
    p.add_argument("song")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_package)
    p = sub.add_parser("meter")
    p.add_argument("song")
    p.set_defaults(func=cmd_meter)
    p = sub.add_parser("status")
    p.set_defaults(func=cmd_status)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
