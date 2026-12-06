"""Master the rendered SWARA-AI audio for streaming: 2-pass EBU R128 loudnorm, fades, WAV + MP3 320k.

usage: python master_audio.py songs/<slug> [--lufs -14] [--tp -1] [--fade-out 3]
                              [--vocal recordings/lead.wav [--offset 0.0] [--vocal-gain 0]]
Inputs (from render_audio.py) in songs/<slug>/audio/: <slug>_instrumental.wav, <slug>_guide.wav
Outputs in songs/<slug>/audio/ (old versions move to audio/_old/, nothing is deleted):
  <slug>_demo.mp3            guide-voice demo (tune + rhythm reference, vowels only)
  <slug>_instrumental.mp3    mastered backing track (karaoke / for a singer)
  <slug>_master.wav/.mp3     only with --vocal: a recorded human vocal mixed over the instrumental
  master_report.json         loudness before/after for every output
--offset: seconds to delay the vocal (negative = trim its start) so it lines up with the instrumental.
Needs ffmpeg: pip install -r requirements.txt (imageio-ffmpeg bundles one), or ffmpeg on PATH.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def ffmpeg_exe() -> str:
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        exe = shutil.which("ffmpeg")
        if exe:
            return exe
    sys.exit("ffmpeg not found. Run: pip install -r requirements.txt (in the plugin's scripts folder)")


def run_ffmpeg(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run([ffmpeg_exe(), "-hide_banner", "-nostdin", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if check and proc.returncode != 0:
        sys.exit("ffmpeg failed:\n" + "\n".join(proc.stderr.strip().splitlines()[-15:]))
    return proc


def duration(path: Path) -> float:
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", run_ffmpeg(["-i", str(path), "-f", "null", "-"], check=False).stderr)
    if not m:
        sys.exit(f"Could not read duration of {path}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def measure(path: Path, lufs: float, tp: float) -> dict:
    err = run_ffmpeg(["-i", str(path), "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"], check=False).stderr
    return json.loads(err[err.rfind("{"): err.rfind("}") + 1])


def master(src: Path, wav: Path, lufs: float, tp: float, fade: float) -> dict:
    """highpass + 2-pass loudnorm + fades -> 44.1 kHz 16-bit WAV. Returns before/after loudness."""
    with tempfile.TemporaryDirectory() as tmp:
        pre = Path(tmp) / "pre.wav"
        # gentle glue compression tames the synth voice's peaks so loudnorm can stay linear
        glue = "highpass=f=30,acompressor=threshold=-20dB:ratio=2:attack=15:release=250:knee=6"
        run_ffmpeg(["-y", "-i", str(src), "-af", glue, "-ar", "48000", "-c:a", "pcm_s24le", str(pre)])
        b = measure(pre, lufs, tp)
        dur = duration(pre)
        chain = [f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={b['input_i']}:measured_TP={b['input_tp']}:"
                 f"measured_LRA={b['input_lra']}:measured_thresh={b['input_thresh']}:offset={b['target_offset']}:linear=true"]
        if fade > 0 and dur > fade + 5:
            chain.append(f"afade=t=out:st={dur - fade:.2f}:d={fade}")
        limit = round(10 ** ((tp - 0.5) / 20), 4)  # sample-peak ceiling 0.5 dB under the true-peak target
        chain += [f"alimiter=limit={limit}:attack=2:release=60:level=false", "afade=t=in:d=0.03", "apad=pad_dur=0.5"]
        run_ffmpeg(["-y", "-i", str(pre), "-af", ",".join(chain), "-ar", "44100", "-c:a", "pcm_s16le", str(wav)])
    a = measure(wav, lufs, tp)
    return {"before_lufs": float(b["input_i"]), "after_lufs": float(a["input_i"]), "after_true_peak_db": float(a["input_tp"]),
            "duration_s": round(duration(wav), 1)}


def to_mp3(wav: Path, mp3: Path, tags: dict) -> None:
    meta = []
    for k, v in tags.items():
        if v:
            meta += ["-metadata", f"{k}={v}"]
    run_ffmpeg(["-y", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "320k", "-id3v2_version", "3", *meta, str(mp3)])


def mix_vocal(inst: Path, vocal: Path, out: Path, offset: float, gain_db: float) -> None:
    """Clean up a recorded vocal (highpass, gentle compression, short echo) and lay it over the instrumental."""
    pre = []
    if offset > 0:
        ms = int(offset * 1000)
        pre.append(f"adelay={ms}|{ms}")
    elif offset < 0:
        pre.append(f"atrim=start={-offset},asetpts=PTS-STARTPTS")
    vchain = ",".join(pre + [
        "aformat=channel_layouts=stereo", "highpass=f=90", "acompressor=threshold=-20dB:ratio=3:attack=10:release=120",
        "aecho=0.8:0.5:90|180:0.18|0.09", f"volume={gain_db}dB",
    ])
    fc = f"[1:a]{vchain}[v];[0:a][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[m]"
    run_ffmpeg(["-y", "-i", str(inst), "-i", str(vocal), "-filter_complex", fc, "-map", "[m]", "-c:a", "pcm_s24le", str(out)])


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("song")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--tp", type=float, default=-1.0)
    ap.add_argument("--fade-out", type=float, default=3.0)
    ap.add_argument("--vocal", help="a recorded human vocal (wav/mp3/m4a) to mix over the instrumental")
    ap.add_argument("--offset", type=float, default=0.0, help="vocal offset in seconds")
    ap.add_argument("--vocal-gain", type=float, default=0.0, help="vocal level change in dB")
    a = ap.parse_args()

    d = Path(a.song)
    if not (d / "song.json").exists() and (Path("songs") / a.song / "song.json").exists():
        d = Path("songs") / a.song
    if not (d / "song.json").exists():
        sys.exit(f"No song.json in {d}")
    song = json.loads((d / "song.json").read_text(encoding="utf-8"))
    slug = song.get("slug") or d.name
    au = d / "audio"
    inst, guide = au / f"{slug}_instrumental.wav", au / f"{slug}_guide.wav"
    if not inst.exists() or not guide.exists():
        sys.exit(f"Missing {inst.name} / {guide.name} - render first: python render_audio.py {d}")
    title = " | ".join(x for x in (song.get("title_marathi"), song.get("title_english")) if x) or slug
    base_tags = {"title": title, "artist": (song.get("release") or {}).get("artist") or "SWARA-AI Studio",
                 "genre": (song.get("blueprint") or {}).get("genre") or (song.get("concept") or {}).get("genre") or "Marathi",
                 "language": "mar", "comment": "Composed and synthesized by SWARA-AI (Claude). No AI audio generator or samples used."}

    jobs = [("demo", guide, " (guide demo)"), ("instrumental", inst, " (instrumental)")]
    vocal_src = None
    if a.vocal:
        vocal_src = Path(a.vocal) if Path(a.vocal).is_absolute() or Path(a.vocal).exists() else d / a.vocal
        if not vocal_src.exists():
            sys.exit(f"Vocal file not found: {a.vocal}")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    outs = [au / f"{slug}_{k}.mp3" for k, _, _ in jobs] + ([au / f"{slug}_master.wav", au / f"{slug}_master.mp3"] if vocal_src else [])
    for f in outs:
        if f.exists():
            (au / "_old").mkdir(exist_ok=True)
            shutil.move(str(f), au / "_old" / f"{f.stem}_{stamp}{f.suffix}")

    report = {"target": {"lufs": a.lufs, "true_peak_db": a.tp}, "outputs": {}}
    with tempfile.TemporaryDirectory() as tmp:
        for kind, src, suffix in jobs:
            wav = Path(tmp) / f"{kind}.wav"
            r = master(src, wav, a.lufs, a.tp, a.fade_out)
            mp3 = au / f"{slug}_{kind}.mp3"
            to_mp3(wav, mp3, {**base_tags, "title": title + suffix})
            report["outputs"][mp3.name] = r
        if vocal_src:
            mixed = Path(tmp) / "mix.wav"
            mix_vocal(inst, vocal_src, mixed, a.offset, a.vocal_gain)
            wav = au / f"{slug}_master.wav"
            r = master(mixed, wav, a.lufs, a.tp, a.fade_out)
            to_mp3(wav, au / f"{slug}_master.mp3", base_tags)
            report["outputs"][f"{slug}_master.wav"] = {**r, "vocal": str(vocal_src), "offset_s": a.offset}
    (au / "master_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    bad = [k for k, r in report["outputs"].items() if abs(r["after_lufs"] - a.lufs) > 1 or r["after_true_peak_db"] > a.tp + 0.3]
    if bad:
        print("WARNING: outside target loudness/peak: " + ", ".join(bad))


if __name__ == "__main__":
    main()
