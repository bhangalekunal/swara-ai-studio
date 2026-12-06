"""Tests for the SWARA-AI audio pipeline: score_tools.py, the score checks in swara.py, render_audio.py and
master_audio.py.  Run: python -m unittest discover -s tests   (render/master tests skip without numpy / ffmpeg)"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins" / "swara-ai" / "scripts"
EXAMPLE = SCRIPTS.parent / "templates" / "example-song"
sys.path.insert(0, str(SCRIPTS))
import score_tools as st  # noqa: E402

HAS_NUMPY = importlib.util.find_spec("numpy") is not None
HAS_FFMPEG = importlib.util.find_spec("imageio_ffmpeg") is not None or shutil.which("ffmpeg") is not None

TINY = {
    "bpm": 120, "taal": "dadra", "sa": "A3", "voice": "female",
    "sections": [
        {"name": "Intro", "cycles": 1, "style": "none", "energy": 2,
         "parts": [{"instrument": "bansuri", "notes": "P:1 D:1 S':2 P:2"}]},
        {"name": "Chorus", "cycles": 2, "style": "koli", "energy": 4, "fill": True, "roots": "S:6 P:6",
         "lines": [{"singer": "group", "lyric": "पहिला पाऊस आला रे", "notes": "P:0.5 P:0.5 n:1 S':2 n:1 D:1 P:1 G:1 R:1 S:3"}],
         "parts": [{"instrument": "pad", "notes": "S+G+P:6 m+D+S':6", "gain": 0.6},
                   {"instrument": "santoor", "notes": "S:0.5 G:0.5 P:0.5", "loop": True, "gain": 0.4}]},
    ],
}


def syl(text):
    return [s["text"] for s in st.sung_syllables(text)]


class ScoreToolsTest(unittest.TestCase):
    def test_parse_notes(self):
        self.assertEqual(st.parse_notes("S .N:0.5 S':2 -:1 | r:1/2"),
                         [((0,), 1.0), ((-1,), 0.5), ((12,), 2.0), (None, 1.0), ((1,), 0.5)])
        self.assertEqual(st.parse_notes("S+G+P:4")[0], ((0, 4, 7), 4.0))
        for bad in ("X:1", "S:0", "S:-1", "S::2", "S+:1"):
            with self.assertRaises(ValueError, msg=bad):
                st.parse_notes(bad)

    def test_sa_midi(self):
        self.assertEqual(st.sa_midi("A3"), 57)
        self.assertEqual(st.sa_midi("C#3"), 49)
        with self.assertRaises(ValueError):
            st.sa_midi("H3")

    def test_syllables_follow_marathi_schwa_deletion(self):
        self.assertEqual(syl("सांज झाली आभाळ भरले"), ["सांज", "झा", "ली", "आ", "भाळ", "भर", "ले"])
        self.assertEqual(syl("खिडकीपाशी"), ["खिड", "की", "पा", "शी"])
        self.assertEqual(syl("उमलले"), ["उ", "मल", "ले"])
        self.assertEqual(syl("पहिला पाऊस"), ["प", "हि", "ला", "पा", "ऊस"])
        self.assertEqual(syl("मन (हो हो) ज्ञान"), ["मन", "ज्ञान"])  # backing vocals skipped, conjunct kept
        first = st.sung_syllables("चांदणे")[0]
        self.assertEqual((first["vowel"], first["nasal"], first["onset"]), ("aa", True, "stop"))

    def test_check_accepts_tiny_score(self):
        probs, notes, timeline = st.check(TINY)
        self.assertEqual(probs, [])
        self.assertEqual([t["name"] for t in timeline if "name" in t], ["Intro", "Chorus"])
        self.assertEqual(timeline[-1], {"vocal_low": "A3", "vocal_high": "A4"})

    def test_check_finds_problems(self):
        bad = json.loads(json.dumps(TINY))
        bad["taal"] = "waltz"
        bad["sections"][1]["style"] = "disco"
        bad["sections"][1]["lines"][0]["notes"] = "S+G:2 " + "S:1 " * 20
        bad["sections"][1]["parts"][0]["instrument"] = "kazoo"
        probs, _, _ = st.check(bad)
        text = "\n".join(probs)
        for part in ("unknown taal", "unknown style", "cannot contain chords", "instrument must be", "vocal lines last"):
            self.assertIn(part, text)

    def test_check_notes_missing_syllable_notes_and_wide_range(self):
        s = json.loads(json.dumps(TINY))
        s["sections"][1]["lines"][0]["notes"] = "S:1 R:1"
        _, notes, _ = st.check(s)
        self.assertTrue(any("only 2 notes" in n for n in notes))
        s["sections"][1]["lines"][0]["notes"] = "S:1 S'':1"
        probs, _, _ = st.check(s)
        self.assertTrue(any("vocal range" in p for p in probs))

    def test_example_song_score_is_valid(self):
        score = json.loads((EXAMPLE / "03_score.json").read_text(encoding="utf-8"))
        probs, notes, _ = st.check(score)
        self.assertEqual(probs, [])
        self.assertEqual(notes, [])


class SwaraScoreCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        self.song = self.ws / "songs" / "pahila-paaus"
        shutil.copytree(EXAMPLE, self.song)

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / name), *args], cwd=self.ws,
                              capture_output=True, text=True, encoding="utf-8")

    def test_example_checks_clean(self):
        r = self.run_script("swara.py", "check", "songs/pahila-paaus")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("0 error(s), 0 warning(s)", r.stdout)
        self.assertIn("score: 9 sections", r.stdout)

    def test_score_lyric_must_match_lyrics_and_errors_surface(self):
        p = self.song / "03_score.json"
        score = json.loads(p.read_text(encoding="utf-8"))
        score["sections"][1]["lines"][0]["lyric"] = "सांज झाली आकाश भरले"
        score["sections"][1]["style"] = "disco"
        p.write_text(json.dumps(score, ensure_ascii=False), encoding="utf-8")
        r = self.run_script("swara.py", "check", "songs/pahila-paaus")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("is not a line of 02_lyrics_devanagari.txt", r.stdout)
        self.assertIn("unknown style", r.stdout)

    def test_scored_status_wants_audio(self):
        song = json.loads((self.song / "song.json").read_text(encoding="utf-8"))
        song["status"] = "scored"
        (self.song / "song.json").write_text(json.dumps(song, ensure_ascii=False), encoding="utf-8")
        (self.song / "02_lyrics_phonetic.txt").write_text("[Intro]\n", encoding="utf-8")
        r = self.run_script("swara.py", "check", "songs/pahila-paaus")
        self.assertIn("render the score", r.stdout)
        r = self.run_script("swara.py", "status")
        self.assertIn("vocal guide + master (dhwani)", r.stdout)

    def test_score_tools_cli(self):
        r = self.run_script("score_tools.py", "songs/pahila-paaus")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Total length: 3:39", r.stdout)
        self.assertIn("Score OK", r.stdout)


@unittest.skipUnless(HAS_NUMPY, "numpy not installed")
class RenderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.song = Path(self.tmp.name) / "tiny"
        self.song.mkdir()
        (self.song / "song.json").write_text(json.dumps({"slug": "tiny", "title_marathi": "छोटे गाणे"}), encoding="utf-8")
        (self.song / "03_score.json").write_text(json.dumps(TINY, ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / name), str(self.song), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def test_render_outputs_and_versioning(self):
        r = self.run_script("render_audio.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        audio = self.song / "audio"
        for name in ("tiny_instrumental.wav", "tiny_guide.wav", "tiny.mid", "timeline.json"):
            self.assertTrue((audio / name).exists(), name)
        with wave.open(str(audio / "tiny_guide.wav")) as w:
            self.assertEqual((w.getnchannels(), w.getframerate()), (2, 44100))
            self.assertGreater(w.getnframes() / 44100, 8.0)  # 3 cycles of dadra at 120 = 9 s
        self.assertEqual((audio / "tiny.mid").read_bytes()[:4], b"MThd")
        r = self.run_script("render_audio.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(list((audio / "_old").glob("tiny_guide_*.wav"))), 1)  # moved, not overwritten

    def test_section_preview_and_bad_score(self):
        r = self.run_script("render_audio.py", "--section", "Chorus", "--no-reverb")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.song / "audio" / "tiny_preview_Chorus.wav").exists())
        bad = json.loads(json.dumps(TINY))
        bad["bpm"] = 5
        (self.song / "03_score.json").write_text(json.dumps(bad), encoding="utf-8")
        r = self.run_script("render_audio.py")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("bpm", r.stderr)

    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg not available")
    def test_master_hits_loudness_and_mixes_vocal(self):
        self.assertEqual(self.run_script("render_audio.py").returncode, 0)
        vocal = self.song / "audio" / "tiny_guide.wav"
        r = self.run_script("master_audio.py", "--vocal", str(vocal), "--offset", "0.2")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        report = json.loads((self.song / "audio" / "master_report.json").read_text(encoding="utf-8"))
        self.assertEqual(set(report["outputs"]), {"tiny_demo.mp3", "tiny_instrumental.mp3", "tiny_master.wav"})
        for name, out in report["outputs"].items():
            self.assertAlmostEqual(out["after_lufs"], -14.0, delta=1.0, msg=name)
            self.assertLessEqual(out["after_true_peak_db"], -0.7, msg=name)
        self.assertTrue((self.song / "audio" / "tiny_master.mp3").exists())


if __name__ == "__main__":
    unittest.main()
