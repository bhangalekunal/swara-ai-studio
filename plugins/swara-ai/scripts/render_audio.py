"""Render a SWARA-AI score (songs/<slug>/03_score.json) to audio - pure numpy synthesis, no AI service, no samples.

usage: python render_audio.py songs/<slug> [--no-reverb] [--section "Chorus"]
Outputs in songs/<slug>/audio/ (old versions move to audio/_old/, nothing is deleted):
  <slug>_instrumental.wav   the backing track (no guide voice) - for a singer to record over
  <slug>_guide.wav          instrumental + synthesized guide voice that sings the VOWELS of each lyric
                            syllable on the composed melody (it shows tune, rhythm and flow; it cannot say words)
  <slug>.mid                multitrack MIDI - open in BandLab / LMMS / FL Studio to swap in better instrument sounds
  timeline.json             section start/end times
--section renders only that section (quick preview, written as <slug>_preview_*.wav).
Then run master_audio.py to make the -14 LUFS MP3s.
"""
from __future__ import annotations

import argparse
import json
import shutil
import struct
import sys
import time
import wave
from functools import lru_cache
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover
    sys.exit("numpy is needed for audio: pip install -r requirements.txt (in the plugin's scripts folder)")

from score_tools import TAALS, check, load_score, parse_notes, sa_midi, sung_syllables

SR = 44100
RNG = np.random.default_rng(7)


# ---------------------------------------------------------------- helpers
def mtof(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def adsr(n: int, a: float, d: float, s: float, r: float) -> np.ndarray:
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    env = np.full(n, s, dtype=np.float32)
    a_n = min(a_n, n)
    if a_n:
        env[:a_n] = np.linspace(0, 1, a_n, endpoint=False)
    dd = min(d_n, max(n - a_n, 0))
    if dd:
        env[a_n:a_n + dd] = np.linspace(1, s, dd, endpoint=False)
    rr = min(r_n, n)
    if rr:
        env[n - rr:] *= np.linspace(1, 0, rr)
    return env


def smooth(x: np.ndarray, k: int) -> np.ndarray:
    if k <= 1:
        return x
    return np.convolve(x, np.ones(k) / k, mode="same")


def band_noise(n: int, lo_k: int, hi_k: int) -> np.ndarray:
    """Crude band-pass noise: difference of two moving averages."""
    w = RNG.standard_normal(n).astype(np.float32)
    return smooth(w, hi_k) - smooth(w, lo_k)


def _decay(n: int, tau: float) -> np.ndarray:
    return np.exp(-np.arange(n) / (tau * SR)).astype(np.float32)


@lru_cache(maxsize=1024)
def karplus(freq: float, dur: float, decay: float = 0.996, bright: float = 0.5) -> np.ndarray:
    n = int(dur * SR)
    N = max(2, int(SR / freq))
    y = np.zeros(n + N + 1, dtype=np.float32)
    burst = RNG.uniform(-1, 1, N).astype(np.float32)
    y[:N] = smooth(burst, 1 + int((1 - bright) * 4))
    pos = N
    while pos < len(y):
        end = min(pos + N, len(y))
        k = end - pos
        if pos - N - 1 >= 0:
            y[pos:end] = decay * 0.5 * (y[pos - N:pos - N + k] + y[pos - N - 1:pos - N - 1 + k])
        else:
            y[pos:end] = decay * y[pos - N:pos - N + k]
        pos = end
    return y[:n]


# ---------------------------------------------------------------- melodic instruments
OCTAVE_UP = {"bansuri", "shehnai", "santoor", "sitar", "tuntuna", "synth"}
OCTAVE_DOWN = {"bass", "sub808"}


# loudness calibration: brings every instrument to about the same RMS (-15 dB for a 1 s A3/A4 note)
LEVEL = {"banjo": 1.78, "bansuri": 0.68, "bass": 0.63, "guitar": 1.88, "harmonium": 0.9, "pad": 3.35, "piano": 0.95,
         "rhodes": 0.95, "santoor": 3.0, "sarangi": 1.05, "shehnai": 0.95, "sitar": 1.41, "strings": 2.48,
         "sub808": 0.6, "synth": 1.46, "tuntuna": 3.5}


@lru_cache(maxsize=4096)
def note(inst: str, midi: int, dur_ms: int) -> np.ndarray:
    return (_note(inst, midi, dur_ms) * LEVEL.get(inst, 1.0)).astype(np.float32)


def _note(inst: str, midi: int, dur_ms: int) -> np.ndarray:
    dur = dur_ms / 1000.0
    f = mtof(midi)
    if inst in ("banjo", "tuntuna"):
        return (karplus(f, min(dur + 0.4, 1.6), 0.992, 0.9) * (0.9 if inst == "banjo" else 0.7)).astype(np.float32)
    if inst == "santoor":  # hammered strings: two slightly detuned bright plucks
        d = min(dur + 0.8, 2.2)
        return ((karplus(f, d, 0.997, 0.95) + karplus(f * 1.003, d, 0.997, 0.95)) * 0.45).astype(np.float32)
    if inst == "sitar":
        d = min(dur + 0.6, 2.0)
        s = karplus(f, d, 0.997, 0.98)
        n = len(s)
        buzz = np.tanh(s * 3.0) * 0.35
        return ((s + buzz) * 0.6 * adsr(n, 0.002, 0.05, 0.9, 0.05)).astype(np.float32)
    if inst == "guitar":
        return (karplus(f, min(dur + 0.5, 2.5), 0.996, 0.55) * 0.8).astype(np.float32)
    rel = {"shehnai": 0.06, "bansuri": 0.12, "harmonium": 0.08, "bass": 0.05, "sarangi": 0.15, "pad": 0.6,
           "strings": 0.4, "piano": 0.3, "rhodes": 0.35, "synth": 0.08, "sub808": 0.2}.get(inst, 0.08)
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    vib_depth = {"shehnai": 0.006, "bansuri": 0.004, "sarangi": 0.008, "strings": 0.003}.get(inst, 0.0)
    vib = 1 + vib_depth * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - 0.15) * 4, 0, 1)
    if inst == "sub808":
        f_t = f * (1 + 1.0 * np.exp(-t / 0.03))
        phase = 2 * np.pi * np.cumsum(f_t) / SR
        sig = np.tanh(1.6 * np.sin(phase)) * 0.7
        env = adsr(n, 0.003, 0.3, 0.75, rel) * np.exp(-t / max(dur * 1.2, 0.4))
        return (sig * env).astype(np.float32)
    phase = 2 * np.pi * np.cumsum(f * vib) / SR
    if inst == "shehnai":
        sig = sum((1 / k ** 0.7) * np.sin(k * phase) * (1.6 if k in (3, 4, 5) else 1) for k in range(1, 14)) * 0.18
        env = adsr(n, 0.04, 0.1, 0.85, rel)
    elif inst == "sarangi":  # bowed, nasal, slow attack
        sig = sum((1 / k ** 0.8) * np.sin(k * phase) * (1.5 if k in (2, 3, 6) else 1) for k in range(1, 16)) * 0.15
        sig = sig + 0.02 * band_noise(n, 20, 2)
        env = adsr(n, 0.12, 0.1, 0.9, rel)
    elif inst == "bansuri":
        sig = (np.sin(phase) + 0.18 * np.sin(2 * phase) + 0.05 * np.sin(3 * phase)) + 0.04 * band_noise(n, 30, 3)
        sig = sig * 0.45
        env = adsr(n, 0.06, 0.1, 0.8, rel)
    elif inst == "harmonium":
        sig = sum((1 / k ** 0.9) * (np.sin(k * phase) + np.sin(k * phase * 1.0012)) for k in range(1, 10)) * 0.12
        env = adsr(n, 0.03, 0.05, 0.9, rel)
    elif inst == "bass":
        sig = (np.sin(phase) + 0.3 * np.sin(2 * phase)) * 0.6
        env = adsr(n, 0.005, 0.15, 0.6, rel)
    elif inst in ("piano", "rhodes"):
        parts = range(1, 9) if inst == "piano" else range(1, 5)
        sig = np.zeros(n)
        for k in parts:
            sig += (1 / k ** 1.3) * np.sin(k * phase * (1 + 0.0004 * k * k)) * np.exp(-t * (0.8 + 0.9 * k))
        if inst == "rhodes":
            sig = sig + 0.25 * np.sin(phase * 7) * np.exp(-t * 12)
        sig = sig * 0.45
        env = adsr(n, 0.004, 0.1, 1.0, rel)
    elif inst in ("pad", "strings"):
        det = (1.0, 1.004, 0.996)
        sig = sum(sum((1 / k) * np.sin(k * phase * d) for k in range(1, 9 if inst == "pad" else 12)) for d in det)
        sig = smooth(sig, 6 if inst == "pad" else 3) * (0.06 if inst == "pad" else 0.07)
        env = adsr(n, 0.35 if inst == "pad" else 0.18, 0.2, 0.85, rel)
    elif inst == "synth":
        sig = sum((1 / k) * np.sin(k * phase) for k in range(1, 12, 2)) * 0.22
        env = adsr(n, 0.01, 0.1, 0.7, rel)
    else:
        sig = np.sin(phase) * 0.4
        env = adsr(n, 0.01, 0.1, 0.8, rel)
    return (sig * env).astype(np.float32)


# ---------------------------------------------------------------- guide voice: sings the lyric's vowels
FORMANTS = {  # vowel: (F1, F2, F3) for a male voice; female voice scales them up
    "a": (600, 1250, 2500), "aa": (760, 1180, 2600), "i": (320, 2200, 2900), "ee": (290, 2300, 3000),
    "u": (350, 900, 2400), "oo": (320, 820, 2400), "e": (440, 1950, 2650), "ai": (560, 1750, 2600),
    "o": (480, 900, 2500), "au": (620, 1000, 2500),
}


@lru_cache(maxsize=4096)
def voice_note(vowel: str, nasal: bool, onset: str, midi: int, dur_ms: int, female: bool) -> np.ndarray:
    dur = dur_ms / 1000.0
    f = mtof(midi)
    rel = 0.09
    n = int((dur + rel) * SR)
    t = np.arange(n) / SR
    # small scoop into the note (meend-like) + delayed vibrato
    glide = 1 - 0.018 * np.exp(-t / 0.05)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.4 * t) * np.clip((t - 0.2) * 3, 0, 1)
    phase = 2 * np.pi * np.cumsum(f * glide * vib) / SR
    F1, F2, F3 = FORMANTS.get(vowel, FORMANTS["aa"])
    scale = 1.17 if female else 1.0
    forms = [(F1 * scale, 1.0 * (0.7 if nasal else 1.0), 110), (F2 * scale, 0.55, 150), (F3 * scale, 0.22, 230)]
    if nasal:
        forms.append((260, 0.55, 80))
    sig = np.zeros(n)
    for k in range(1, 60):
        fk = k * f
        if fk > 5500:
            break
        w = sum(a * np.exp(-((fk - F) / bw) ** 2) for F, a, bw in forms) + 0.015
        sig += w * np.sin(k * phase)
    sig = sig * 0.32
    env = adsr(n, 0.04, 0.1, 0.9, rel)
    # consonant onsets make syllables audible
    if onset == "stop":
        gap = int(0.022 * SR)
        env[:gap] = 0
        b = int(0.008 * SR)
        sig[gap:gap + b] += band_noise(b, 6, 1) * 1.2
        env[gap:gap + int(0.02 * SR)] = np.linspace(0.3, 1, int(0.02 * SR))
    elif onset in ("s", "sh", "f", "h"):
        m = int(0.065 * SR)
        env[:m] = 0
        noise = band_noise(m, {"s": 2, "sh": 4, "f": 3, "h": 30}[onset], 1) * (0.5 if onset != "h" else 0.25)
        sig[:m] = noise / 0.32
        env[:m] = np.linspace(0.2, 1, m) if onset == "h" else 1.0
        ramp = int(0.03 * SR)
        env[m:m + ramp] = np.minimum(env[m:m + ramp], np.linspace(0, 1, ramp))
    elif onset == "son":
        a = int(0.045 * SR)
        env[:a] = np.minimum(env[:a], np.linspace(0.25, 1, a))
    return (sig * env).astype(np.float32)


# ---------------------------------------------------------------- percussion
@lru_cache(maxsize=64)
def drum(name: str) -> np.ndarray:
    if name == "tabla_ge":  # bayan: low with a falling pitch
        n = int(0.5 * SR)
        f = 70 + 50 * np.exp(-np.arange(n) / (0.06 * SR))
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _decay(n, 0.18) * 0.8).astype(np.float32)
    if name in ("tabla_na", "tabla_tin"):
        n = int(0.35 * SR)
        t = np.arange(n) / SR
        f0 = 620 if name == "tabla_na" else 560
        s = np.sin(2 * np.pi * f0 * t) + 0.5 * np.sin(2 * np.pi * f0 * 2.01 * t) + 0.25 * np.sin(2 * np.pi * f0 * 3.0 * t)
        s = s * _decay(n, 0.12 if name == "tabla_na" else 0.06) + 0.3 * band_noise(n, 8, 1) * _decay(n, 0.006)
        return (s * (0.32 if name == "tabla_na" else 0.2)).astype(np.float32)
    if name == "dhol_low":
        n = int(0.45 * SR)
        f = 55 + 70 * np.exp(-np.arange(n) / (0.04 * SR))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * _decay(n, 0.16) + 0.25 * band_noise(n, 40, 8) * _decay(n, 0.02)
        return (s * 0.9).astype(np.float32)
    if name == "dhol_high":
        n = int(0.18 * SR)
        s = 0.6 * np.sin(2 * np.pi * 340 * np.arange(n) / SR) * _decay(n, 0.05) + 0.5 * band_noise(n, 12, 2) * _decay(n, 0.02)
        return (s * 0.6).astype(np.float32)
    if name == "tasha":
        n = int(0.12 * SR)
        return (band_noise(n, 6, 1) * _decay(n, 0.025) * 0.7 + 0.2 * np.sin(2 * np.pi * 900 * np.arange(n) / SR) * _decay(n, 0.02)).astype(np.float32)
    if name == "dholki_low":
        n = int(0.35 * SR)
        f = 85 + 60 * np.exp(-np.arange(n) / (0.03 * SR))
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _decay(n, 0.12) * 0.7).astype(np.float32)
    if name == "dholki_high":
        n = int(0.2 * SR)
        t = np.arange(n) / SR
        s = (np.sin(2 * np.pi * 520 * t) + 0.5 * np.sin(2 * np.pi * 1040 * t)) * _decay(n, 0.07) + 0.2 * band_noise(n, 10, 2) * _decay(n, 0.01)
        return (s * 0.45).astype(np.float32)
    if name == "manjira":
        n = int(0.6 * SR)
        t = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * fr * t) / (i + 1) for i, fr in enumerate((3150, 4720, 6210, 7930)))
        return (s * _decay(n, 0.12) * 0.12).astype(np.float32)
    if name == "ghungroo":
        n = int(0.15 * SR)
        return (band_noise(n, 4, 1) * _decay(n, 0.04) * 0.25).astype(np.float32)
    if name == "kick":
        n = int(0.4 * SR)
        f = 45 + 110 * np.exp(-np.arange(n) / (0.025 * SR))
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _decay(n, 0.13)).astype(np.float32)
    if name == "snare":
        n = int(0.22 * SR)
        t = np.arange(n) / SR
        s = 0.5 * np.sin(2 * np.pi * 190 * t) * _decay(n, 0.04) + 0.7 * band_noise(n, 8, 1) * _decay(n, 0.06)
        return (s * 0.55).astype(np.float32)
    if name == "clap":
        n = int(0.25 * SR)
        s = np.zeros(n, dtype=np.float32)
        for off in (0, int(0.011 * SR), int(0.022 * SR)):
            m = n - off
            s[off:] += band_noise(m, 20, 3) * _decay(m, 0.03)
        return (s * 0.6).astype(np.float32)
    if name == "hat":
        n = int(0.06 * SR)
        return (band_noise(n, 3, 1) * _decay(n, 0.012) * 0.3).astype(np.float32)
    if name == "shaker":
        n = int(0.09 * SR)
        return (band_noise(n, 2, 1) * adsr(n, 0.02, 0.02, 0.6, 0.05) * 0.16).astype(np.float32)
    if name == "daf":
        n = int(0.3 * SR)
        f = 110 + 40 * np.exp(-np.arange(n) / (0.03 * SR))
        return ((np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.6 + 0.3 * band_noise(n, 25, 4)) * _decay(n, 0.08) * 0.6).astype(np.float32)
    raise KeyError(name)


# 4 steps per matra; 'x' = hit, 'o' = soft hit.
PATTERNS = {
    # keherwa family (8 matras)
    ("bhavgeet", 8): {"tabla_ge": "x---x-------------------x-------", "tabla_na": "x-------x-------x-----------x---", "tabla_tin": "------------o-o-----o---o-----o-"},
    ("ballad", 8): {"kick": "x---------------x---------o-----", "snare": "--------o---------------o-------", "shaker": "o-o-o-o-o-o-o-o-o-o-o-o-o-o-o-o-"},
    ("pop", 8): {"kick": "x-------x-x-----x-------x-x-----", "snare": "----x-------x-------x-------x---", "hat": "o-o-o-o-o-o-o-o-o-o-o-o-o-o-o-o-", "tabla_tin": "------o-------o-------o-------o-"},
    ("lofi", 8): {"kick": "x-----x---x-----x-----x---x-----", "snare": "----x-------x-------x-------x---", "hat": "o-o-o-o-o-o-o-o-o-o-o-o-o-o-o-o-"},
    ("trap", 8): {"kick": "x-----x---------x-----x---x-----", "clap": "--------x---------------x-------", "hat": "oooooooooooooooooooooooooooooooo"},
    ("edm", 8): {"kick": "x---x---x---x---x---x---x---x---", "clap": "----x-------x-------x-------x---", "hat": "--x---x---x---x---x---x---x---x-", "dhol_low": "x-----x---x-----x-----x---x--x--"},
    ("dhol_tasha", 8): {"dhol_low": "x--x--x-x--x--x-x--x--x-x--x-xx-", "tasha": "xoxoxxoxxoxoxxoxxoxoxxoxxoxoxxox", "manjira": "x---x---x---x---x---x---x---x---"},
    ("lavani", 8): {"dholki_low": "x--o--x-o-x-----x--o--x-o-x--o--", "dholki_high": "-xx-xx-x-xx-xx-x-xx-xx-x-xx-x-xx", "ghungroo": "x-o-x-o-x-o-x-o-x-o-x-o-x-o-x-o-"},
    ("bhajani", 8): {"dholki_low": "x-------x---o---x-------x---o---", "dholki_high": "--x-x-x---x---x---x-x-x---x---x-", "manjira": "x-o-x-o-x-o-x-o-x-o-x-o-x-o-x-o-"},
    ("folk", 8): {"dholki_low": "x-----o-----x---x-----o---o-----", "dholki_high": "--x-x---x-x---x---x-x---x---x-xo", "manjira": "x---x---x---x---x---x---x---x---"},
    ("powada", 8): {"daf": "x---o-x-x---o-x-x---o-x-x---o-x-", "dholki_high": "--o-----o-o---o---o-----o-o---o-"},
    ("gondhal", 8): {"dholki_low": "x--x--x-x--x--x-x--x--x-x--x--x-", "dholki_high": "-xx-xx-x-xx-xx-x-xx-xx-x-xx-xx-x", "manjira": "x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-x-"},
    ("koli", 8): {"dholki_low": "x-----o-----x---x-----o-----x---", "dholki_high": "--x-x---x-x---x---x-x---x-x---x-", "clap": "----x-------x-------x-------x---"},
    # dadra family (6 matras)
    ("bhavgeet", 6): {"tabla_ge": "x---x-------o-----------", "tabla_na": "x-------x---x-------x---", "tabla_tin": "----------------o-----o-"},
    ("ballad", 6): {"kick": "x-----------o-----------", "snare": "------------o-----------", "shaker": "o---o---o---o---o---o---"},
    ("koli", 6): {"dholki_low": "x-----------o-----------", "dholki_high": "----x---x-------x---x-x-", "clap": "------------x-----------"},
    ("pop", 6): {"kick": "x-----------o-----------", "snare": "------------x-----------", "hat": "o---o---o---o---o---o---"},
    ("lofi", 6): {"kick": "x-------o---x-----------", "snare": "------------x-----------", "hat": "o---o---o---o---o---o---"},
    ("folk", 6): {"dholki_low": "x-------o---x-----------", "dholki_high": "----x---x-------x---x-x-", "manjira": "x-----------x-----------"},
    ("lavani", 6): {"dholki_low": "x-----o-----x-----o-----", "dholki_high": "-xx-xx-xx-xx-xx-xx-xx-xx", "ghungroo": "x-o-x-o-x-o-x-o-x-o-x-o-"},
    ("bhajani", 6): {"dholki_low": "x-------o---x-----------", "dholki_high": "----x---x-------x---x---", "manjira": "x---o---o---x---o---o---"},
}
FAMILY = {"edm": "pop", "trap": "pop", "dhol_tasha": "folk", "gondhal": "lavani", "powada": "folk"}
QUIET_DROPS = {"kick", "snare", "clap", "dhol_low", "tasha", "tabla_ge", "dholki_low"}
SWING = {"lofi": 0.08, "koli": 0.05}
DRONE_DEFAULT = {"bhavgeet", "ballad", "lavani", "koli", "bhajani", "folk", "powada", "gondhal"}
FILL_SOUND = {"pop": "snare", "lofi": "snare", "trap": "hat", "ballad": "snare", "edm": "snare",
              "bhavgeet": "tabla_na", "bhajani": "dholki_high", "koli": "dholki_high"}
BASS_STEP = {"edm": 1.0, "pop": 2.0, "lofi": 2.0, "dhol_tasha": 2.0, "lavani": 2.0}


def pattern_for(style: str, mpc: int) -> dict[str, str]:
    if style == "none":
        return {}
    for st in (style, FAMILY.get(style)):
        if st and (st, mpc) in PATTERNS:
            return PATTERNS[(st, mpc)]
    if (style, 8) in PATTERNS and mpc == 16:  # teentaal: two keherwa cycles
        return {k: v * 2 for k, v in PATTERNS[(style, 8)].items()}
    # generic theka for other taals: bayan on sam, ring on every matra, soft tin between
    steps = mpc * 4
    ge, na, tin = ["-"] * steps, ["-"] * steps, ["-"] * steps
    ge[0] = "x"
    for m in range(mpc):
        na[m * 4] = "x" if m in (0, mpc // 2) else "o"
        tin[m * 4 + 2] = "o"
    return {"tabla_ge": "".join(ge), "tabla_na": "".join(na), "tabla_tin": "".join(tin)}


# ---------------------------------------------------------------- MIDI
GM = {"voice": 53, "bansuri": 73, "shehnai": 111, "sarangi": 110, "harmonium": 20, "santoor": 15, "sitar": 104,
      "guitar": 24, "piano": 0, "rhodes": 4, "pad": 89, "strings": 48, "synth": 81, "tuntuna": 105, "banjo": 105,
      "bass": 33, "sub808": 38, "drone": 104}
GM_DRUM = {"tabla_ge": 41, "tabla_na": 60, "tabla_tin": 61, "dhol_low": 41, "dhol_high": 50, "tasha": 38, "dholki_low": 45,
           "dholki_high": 48, "manjira": 81, "ghungroo": 69, "kick": 36, "snare": 38, "clap": 39, "hat": 42,
           "shaker": 70, "daf": 43}
TPQ = 480


def vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def write_midi(path: Path, bpm: float, tracks: dict[str, list[tuple[float, float, int, int]]]) -> None:
    chunks = [b"\x00\xff\x51\x03" + int(60_000_000 / bpm).to_bytes(3, "big") + b"\x00\xff\x2f\x00"]
    channels = [c for c in range(16) if c != 9]
    ci = 0
    for name, notes in tracks.items():
        if not notes:
            continue
        is_drum = name == "drums"
        c = 9 if is_drum else channels[ci % len(channels)]
        if not is_drum:
            ci += 1
        ev = []
        for st, du, nn, vel in notes:
            a, b = int(st * TPQ), int((st + du) * TPQ)
            ev.append((a, 1, bytes([0x90 | c, nn & 0x7F, max(1, min(127, vel))])))
            ev.append((max(b, a + 1), 0, bytes([0x80 | c, nn & 0x7F, 0])))
        ev.sort(key=lambda e: (e[0], e[1]))
        data = bytearray(b"\x00\xff\x03" + vlq(len(name)) + name.encode())
        if not is_drum:
            data += b"\x00" + bytes([0xC0 | c, GM.get(name, 0)])
        last = 0
        for tick, _, msg in ev:
            data += vlq(tick - last) + msg
            last = tick
        data += b"\x00\xff\x2f\x00"
        chunks.append(bytes(data))
    with open(path, "wb") as fh:
        fh.write(b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQ))
        for ch in chunks:
            fh.write(b"MTrk" + struct.pack(">I", len(ch)) + ch)


# ---------------------------------------------------------------- render
def add(buf: np.ndarray, sig: np.ndarray, pos: int, gain: float) -> None:
    if pos >= len(buf) or pos < 0:
        return
    end = min(len(buf), pos + len(sig))
    buf[pos:end] += sig[: end - pos] * gain


def reverb(x: np.ndarray, seconds: float = 1.4, mix: float = 0.2) -> np.ndarray:
    n = int(seconds * SR)
    ir = RNG.standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / (0.3 * SR)).astype(np.float32)
    ir[: int(0.02 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n
    nfft = 1 << (L - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[: len(x)]
    return (x * (1 - mix) + wet.astype(np.float32) * mix * 0.6).astype(np.float32)


def write_wav(path: Path, left: np.ndarray, right: np.ndarray) -> None:
    st = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(st))) or 1.0
    st = st / peak * 0.89  # -1 dBFS peak; master_audio.py sets loudness
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


def render(score: dict, only: str | None = None, use_reverb: bool = True):
    bpm = float(score["bpm"])
    mpc = TAALS[score.get("taal", "keherwa")]
    base = sa_midi(score.get("sa", "A3"))
    female = score.get("voice", "female") == "female"
    spm = 60.0 / bpm
    sections = [s for s in score["sections"] if not only or s.get("name") == only]
    if not sections:
        raise SystemExit(f"No section named {only!r}")
    total_m = sum(s.get("cycles", 1) * mpc for s in sections)
    n_total = int((total_m * spm + 3.5) * SR)
    keys = ("drums", "drone", "bass", "melody", "chords", "voice", "voice_group", "texture")
    buses = {k: np.zeros(n_total, dtype=np.float32) for k in keys}
    midi: dict[str, list] = {}

    def mid(track: str, *ev):
        midi.setdefault(track, []).append(ev)

    m0 = 0.0
    for s in sections:
        cycles = s.get("cycles", 1)
        beats = cycles * mpc
        energy = int(s.get("energy", 3))
        e_gain = 0.55 + 0.12 * energy
        style = s.get("style", "bhavgeet")
        pat = pattern_for(style, mpc)
        swing = SWING.get(style, 0.0)
        # percussion
        for cyc in range(cycles):
            for inst, p in pat.items():
                if energy <= 2 and inst in QUIET_DROPS and style not in ("lofi", "ballad", "bhavgeet"):
                    continue
                for i, ch in enumerate(p):
                    if ch == "-":
                        continue
                    if s.get("fill") and cyc == cycles - 1 and i >= len(p) - 8:
                        continue
                    vel = 1.0 if ch == "x" else 0.5
                    pos_m = m0 + cyc * mpc + i / 4.0 + (swing if i % 4 == 2 else 0.0)
                    jitter = RNG.normal(0, 0.004)
                    add(buses["drums"], drum(inst), int((pos_m * spm + jitter) * SR), vel * e_gain * RNG.uniform(0.85, 1.0))
                    mid("drums", pos_m, 0.25, GM_DRUM[inst], int(100 * vel))
        if style == "lofi":  # vinyl crackle bed
            n = int(beats * spm * SR)
            crackle = (RNG.random(n) > 0.9993).astype(np.float32) * RNG.uniform(-0.5, 0.5, n).astype(np.float32)
            add(buses["texture"], smooth(crackle, 3) + band_noise(n, 60, 20) * 0.01, int(m0 * spm * SR), 0.6)
        if s.get("fill") and style != "none":
            snd = FILL_SOUND.get(style, "tasha")
            start = m0 + beats - 2.0
            for k in range(8):
                add(buses["drums"], drum(snd), int((start + k / 4) * spm * SR), 0.35 + 0.08 * k)
                mid("drums", start + k / 4, 0.25, GM_DRUM[snd], int(60 + 8 * k))
            if snd == "tasha":
                for off in (1.5, 1.75):
                    add(buses["drums"], drum("dhol_low"), int((start + off) * spm * SR), 1.0)
        # drone (tanpura): Pa, Sa', Sa', Sa
        if s.get("drone", style in DRONE_DEFAULT):
            seq = [base - 5, base + 12, base + 12, base]
            t = m0 * spm
            k = 0
            while t < (m0 + beats) * spm:
                mm_ = seq[k % 4]
                add(buses["drone"], karplus(round(mtof(mm_), 3), 2.6, 0.9995, 0.7), int(t * SR), 0.2)
                mid("drone", t / spm, 0.6 / spm, mm_, 50)
                t += 0.65
                k += 1
        # bass roots
        if s.get("roots") or style in ("edm", "trap"):
            roots = parse_notes(s.get("roots", f"S:{beats}"))
            inst = "sub808" if style == "trap" else "bass"
            step_default = BASS_STEP.get(style)
            mm = 0.0
            guard = 0
            while mm < beats - 1e-6 and guard < 10000:
                guard += 1
                for semi, dd in roots:
                    if mm >= beats - 1e-6:
                        break
                    if semi is not None:
                        step = step_default or min(dd, 4.0)
                        x = 0.0
                        while x < dd - 1e-6 and mm + x < beats:
                            nn = base - 12 + semi[0]
                            length = min(step, dd - x)
                            add(buses["bass"], note(inst, nn, int(length * spm * 950)), int((m0 + mm + x) * spm * SR), 0.5 * e_gain)
                            mid(inst, m0 + mm + x, length * 0.95, nn, 90)
                            x += step
                    mm += dd
        # instrument parts (chords allowed)
        for part in s.get("parts", []):
            inst = part["instrument"]
            if inst == "voice":
                inst = "harmonium"
            notes = parse_notes(part["notes"])
            pl = sum(dd for _, dd in notes)
            bus = "chords" if inst in ("pad", "strings", "harmonium", "piano", "rhodes", "guitar") else "melody"
            shift = 12 if inst in OCTAVE_UP else (-12 if inst in OCTAVE_DOWN else 0)
            mm = 0.0
            while mm < beats - 1e-6:
                for semi, dd in notes:
                    if mm >= beats - 1e-6:
                        break
                    if semi is not None:
                        g = 0.5 * e_gain * float(part.get("gain", 1.0)) / (len(semi) ** 0.5)
                        for sm in semi:
                            nn = base + shift + sm
                            add(buses[bus], note(inst, nn, int(dd * spm * 1000)), int((m0 + mm) * spm * SR), g)
                            mid(inst, m0 + mm, dd, nn, 90)
                    mm += dd
                if not part.get("loop") or pl <= 0:
                    break
        # guide voice: one note per sung syllable, singing that syllable's vowel
        mm = 0.0
        for ln in s.get("lines", []):
            singer = ln.get("singer", "lead")
            sylls = sung_syllables(ln.get("lyric", "")) or [{"vowel": "aa", "onset": "none", "nasal": False}]
            si = 0
            for semi, dd in parse_notes(ln["notes"]):
                if semi is not None:
                    if si < len(sylls):
                        sy = sylls[si]
                        vowel, onset, nasal = sy["vowel"], sy["onset"], sy["nasal"]
                    else:  # melisma: hold the last vowel without a new consonant
                        vowel, onset, nasal = sylls[-1]["vowel"], "none", sylls[-1]["nasal"]
                    si += 1
                    nn = base + semi[0]
                    is_female = female
                    if singer == "male" and female:
                        nn, is_female = nn - 12, False
                    elif singer == "female" and not female:
                        nn, is_female = nn + 12, True
                    sig = voice_note(vowel, nasal, onset, nn, int(dd * spm * 1000), is_female)
                    pos = int((m0 + mm) * spm * SR)
                    if singer in ("group", "duet", "chorus"):
                        add(buses["voice_group"], sig, pos, 0.55)
                        add(buses["voice_group"], voice_note(vowel, nasal, onset, nn - 12, int(dd * spm * 1000), False), pos + 300, 0.35)
                        add(buses["voice_group"], voice_note(vowel, nasal, onset, nn, int(dd * spm * 1000), not is_female), pos + 600, 0.25)
                    else:
                        add(buses["voice"], sig, pos, 0.75)
                    mid("voice", m0 + mm, dd, nn, 100)
                mm += dd
        m0 += beats

    if use_reverb:
        for k in ("drone", "melody", "chords", "voice", "voice_group"):
            buses[k] = reverb(buses[k], mix=0.3 if k == "drone" else 0.22)
        buses["drums"] = reverb(buses["drums"], seconds=0.6, mix=0.08)
    return buses, midi, n_total


GAINS = {"drums": 0.6, "drone": 1.0, "bass": 0.8, "melody": 1.1, "chords": 0.78, "voice": 1.2, "voice_group": 1.0, "texture": 0.5}
PAN = {"drums": 0.0, "drone": -0.3, "bass": 0.0, "melody": 0.25, "chords": -0.2, "voice": 0.0, "voice_group": 0.0, "texture": 0.0}


def mixdown(buses: dict, keys, n_total: int):
    L = np.zeros(n_total, dtype=np.float32)
    R = np.zeros(n_total, dtype=np.float32)
    for k in keys:
        p = PAN[k]
        L += buses[k] * GAINS[k] * (1 - max(p, 0))
        R += buses[k] * GAINS[k] * (1 + min(p, 0))
    nz = np.nonzero(np.abs(L) + np.abs(R) > 1e-4)[0]
    end = (nz[-1] + int(0.3 * SR)) if len(nz) else n_total
    return L[:end], R[:end]


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("song")
    ap.add_argument("--no-reverb", action="store_true")
    ap.add_argument("--section", help="render only this section (preview)")
    a = ap.parse_args()
    d = Path(a.song)
    if not (d / "song.json").exists() and (Path("songs") / a.song).exists():
        d = Path("songs") / a.song
    score = load_score(d)
    probs, _notes, timeline = check(score)
    if probs:
        raise SystemExit("Score has problems - run score_tools.py and fix them first:\n- " + "\n- ".join(probs))
    slug = json.loads((d / "song.json").read_text(encoding="utf-8")).get("slug") or d.name

    t0 = time.time()
    buses, midi, n_total = render(score, a.section, not a.no_reverb)
    out = d / "audio"
    out.mkdir(exist_ok=True)
    inst_keys = ["drums", "drone", "bass", "melody", "chords", "texture"]
    if a.section:
        tag = "".join(c if c.isalnum() else "_" for c in a.section)
        p = out / f"{slug}_preview_{tag}.wav"
        write_wav(p, *mixdown(buses, inst_keys + ["voice", "voice_group"], n_total))
        print(f"Wrote preview {p} ({time.time() - t0:.0f}s)")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    targets = [out / f"{slug}_instrumental.wav", out / f"{slug}_guide.wav", out / f"{slug}.mid"]
    for f in targets:
        if f.exists():
            (out / "_old").mkdir(exist_ok=True)
            shutil.move(str(f), out / "_old" / f"{f.stem}_{stamp}{f.suffix}")
    write_wav(targets[0], *mixdown(buses, inst_keys, n_total))
    write_wav(targets[1], *mixdown(buses, inst_keys + ["voice", "voice_group"], n_total))
    write_midi(targets[2], float(score["bpm"]), midi)
    (out / "timeline.json").write_text(json.dumps({"bpm": score["bpm"], "taal": score.get("taal"), "sa": score.get("sa"),
                                                   "sections": timeline}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Rendered in {time.time() - t0:.0f}s:")
    for f in targets + [out / "timeline.json"]:
        print(f"  {f}")
    print("Next: python master_audio.py songs/<slug>  (makes -14 LUFS MP3s)")


if __name__ == "__main__":
    main()
