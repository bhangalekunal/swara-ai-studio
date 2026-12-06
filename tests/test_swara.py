"""Tests for plugins/swara-ai/scripts/swara.py.  Run: python -m unittest discover -s tests"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "plugins" / "swara-ai" / "scripts" / "swara.py"

DEV = """[Intro]
आ आ आ
[Verse 1]
सांज झाली आभाळ भरले
काळजात पाऊस उतरले
[Chorus / Mukhda]
ज्ञानाचा दिवा क्षणभर जळला
तुझ्या आठवणीत पाऊस ढळला
[Verse 2]
अंगणात तुळस हसली
पाणी झरता सावली दिसली
[Chorus / Mukhda]
ज्ञानाचा दिवा क्षणभर जळला
तुझ्या आठवणीत पाऊस ढळला
[Bridge]
ऋतू बदलला मन थांबले
[Outro]
आ आ आ
[End]
"""

PH = """[Intro]
[Alaap]
aa aa aa
[Verse 1]
[Soft, breathy]
saaanj zaalee aabhaal bharle
kaaljaat paaus utarle
[Chorus / Mukhda]
dnyaanaachaa divaa kshanbhar jalalaa
tuzyaa aathvaneet paaus dhalalaa
[Verse 2]
anganaat tulas hasalee
paani zartaa saawlee disalee
[Chorus / Mukhda]
dnyaanaachaa divaa kshanbhar jalalaa
tuzyaa aathvaneet paaus dhalalaa
[Bridge]
rutoo badalalaa man thaambale
[Outro]
aa aa aa
[End]
"""

TRICKY = ["सांज", "आभाळ", "काळजात", "ज्ञानाचा", "क्षणभर", "जळला", "आठवणीत", "ढळला",
          "अंगणात", "तुळस", "पाणी", "ऋतू", "थांबले"]

PROMPTS = {
    "short": [
        "Marathi bhavgeet, raag Yaman, 76 BPM dadra 6/8, harmonium, bansuri, santoor, soft tabla, warm female vocal",
        "Marathi indie folk fusion, raag Yaman colour, 76 BPM 6/8, acoustic guitar, bansuri, light dholak, warm female vocal",
        "Marathi bhavgeet, 76 BPM, solo harmonium and soft tabla, intimate female vocal with clear Marathi diction",
    ],
    "detailed": "Marathi bhavgeet in raag Yaman ...",
    "exclude": "english vocals, hindi pronunciation",
    "udio_tags": "marathi, bhavgeet",
    "variants_purpose": ["faithful", "fusion", "vocal-forward"],
}

META = {"title": "Pahila Paaus", "title_marathi": "पहिला पाऊस", "language": "Marathi",
        "primary_genre": "Indian", "ai_disclosure": "AI-assisted", "isrc": "assigned by distributor"}


class SwaraTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        self.run_cmd("new", "test-song", "--idea", "monsoon bhavgeet")
        self.song = self.ws / "songs" / "test-song"

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.ws,
                              capture_output=True, text=True, encoding="utf-8")

    def write(self, name, content):
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False)
        (self.song / name).write_text(content, encoding="utf-8")

    def full_song(self):
        self.write("01_blueprint.md", "# Blueprint\n```\n# not a heading\n```\n")
        self.write("02_lyrics.md", "# पहिला पाऊस\n")
        self.write("02_lyrics_devanagari.txt", DEV)
        self.write("02_lyrics_phonetic.txt", PH)
        self.write("03_arrangement.md", "# Arrangement\n")
        self.write("03_prompts.json", PROMPTS)
        table = "\n".join(f"| {w} | x | | |" for w in TRICKY)
        self.write("04_vocal_production.md", f"# Vocal\nTarget -14 LUFS\n{table}\n")
        self.write("05_release.md", "# Release\n")
        self.write("05_metadata.json", META)
        song = json.loads((self.song / "song.json").read_text(encoding="utf-8"))
        song["status"] = "release-ready"
        self.write("song.json", song)

    def test_new_refuses_existing_and_bad_slug(self):
        self.assertNotEqual(self.run_cmd("new", "test-song").returncode, 0)
        self.assertNotEqual(self.run_cmd("new", "Bad Slug").returncode, 0)

    def test_full_song_passes_and_packages(self):
        self.full_song()
        r = self.run_cmd("check", "songs/test-song")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("0 error(s), 0 warning(s)", r.stdout)
        r = self.run_cmd("package", "songs/test-song")
        self.assertEqual(r.returncode, 0, r.stdout)
        md = (self.song / "PACKAGE.md").read_text(encoding="utf-8")
        self.assertIn("| Status | packaged |", md)
        self.assertIn("\n# not a heading", md)  # headings inside code fences are not demoted
        pkg = json.loads((self.song / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["song"]["status"], "packaged")

    def test_missing_structure_is_an_error(self):
        self.write("02_lyrics_devanagari.txt", "[Verse 1]\nसांज झाली\n[Chorus]\nपाऊस\n[End]\n")
        r = self.run_cmd("check", "songs/test-song")
        self.assertEqual(r.returncode, 1)
        self.assertIn("needs at least 2 verse", r.stdout)
        self.assertIn("bridge", r.stdout)

    def test_jingle_skips_structure_minimum(self):
        song = json.loads((self.song / "song.json").read_text(encoding="utf-8"))
        song["concept"]["jingle"] = True
        self.write("song.json", song)
        self.write("02_lyrics_devanagari.txt", "[Chorus]\nपाऊस आला\n[End]\n")
        self.assertEqual(self.run_cmd("check", "songs/test-song").returncode, 0)

    def test_phonetic_mismatch_and_devanagari(self):
        self.full_song()
        self.write("02_lyrics_phonetic.txt", PH.replace("[Bridge]\nrutoo badalalaa man thaambale\n", "") + "पाऊस\n")
        r = self.run_cmd("check", "songs/test-song")
        self.assertEqual(r.returncode, 1)
        self.assertIn("section order differs", r.stdout)
        self.assertIn("contains Devanagari", r.stdout)

    def test_phonetic_spelling_warnings(self):
        self.full_song()
        self.write("02_lyrics_phonetic.txt", PH.replace("paani", "pony").replace("tuzyaa", "tuzhyaa"))
        r = self.run_cmd("check", "songs/test-song")
        self.assertIn("read as English words: pony", r.stdout)
        self.assertIn("'zh' found", r.stdout)

    def test_stale_phonetic_sheet_warns(self):
        self.full_song()
        song = json.loads((self.song / "song.json").read_text(encoding="utf-8"))
        song["lyrics"].update(version=3, phonetic_version=2)
        self.write("song.json", song)
        self.assertIn("phonetic sheet is from lyrics v2 but lyrics are v3", self.run_cmd("check", "songs/test-song").stdout)
        song["lyrics"]["phonetic_version"] = 3
        self.write("song.json", song)
        self.assertNotIn("phonetic sheet is from", self.run_cmd("check", "songs/test-song").stdout)

    def test_meter_counts_aksharas(self):
        self.write("02_lyrics_devanagari.txt", "[Verse 1]\nसांज झाली आभाळ भरले\nक्षण ज्ञान स्त्री कृष्ण\n[End]\n")
        out = self.run_cmd("meter", "songs/test-song").stdout
        self.assertIn(" 10  सांज झाली आभाळ भरले", out)
        self.assertIn("  7  क्षण ज्ञान स्त्री कृष्ण", out)

    def test_meter_ignores_backing_vocals(self):
        self.write("02_lyrics_devanagari.txt", "[Chorus]\nसांज झाली (हो हो हो)\n[End]\n")
        self.assertIn("  4  सांज झाली (हो हो हो)", self.run_cmd("meter", "songs/test-song").stdout)

    def test_blueprint_targets(self):
        self.full_song()
        song = json.loads((self.song / "song.json").read_text(encoding="utf-8"))
        song["blueprint"] = {"structure": [
            {"section": "Verse", "lines": 2, "syllables": "10-11"},
            {"section": "Chorus", "lines": 4, "syllables": 12},
        ]}
        self.write("song.json", song)
        out = self.run_cmd("check", "songs/test-song").stdout
        self.assertNotIn("[Verse 1] lines", out)  # 10 and 11 syllables are on target
        self.assertIn("[Chorus / Mukhda] has 2 lines, blueprint asks for 4", out)
        self.assertNotIn("[Chorus / Mukhda] lines", out)  # 12 and 13 are within +/-1 of 12
        song["blueprint"]["structure"][0]["syllables"] = "6"
        self.write("song.json", song)
        out = self.run_cmd("check", "songs/test-song").stdout
        self.assertIn("[Verse 1] lines [1, 2] miss the blueprint target of 6-6", out)
        self.assertIn("target 6-6", self.run_cmd("meter", "songs/test-song").stdout)

    def test_rap_skips_syllable_checks_but_keeps_line_counts(self):
        self.full_song()
        song = json.loads((self.song / "song.json").read_text(encoding="utf-8"))
        song["blueprint"] = {"form": "Pune rap", "structure": [
            {"section": "Verse", "lines": 3, "syllables": "6"}]}
        self.write("song.json", song)
        uneven = DEV.replace("काळजात पाऊस उतरले", "पाऊस")
        self.write("02_lyrics_devanagari.txt", uneven)
        self.write("02_lyrics_phonetic.txt", PH.replace("kaaljaat paaus utarle", "paaus"))
        out = self.run_cmd("check", "songs/test-song").stdout
        self.assertNotIn("uneven meter", out)
        self.assertNotIn("miss the blueprint target", out)
        self.assertIn("[Verse 1] has 2 lines, blueprint asks for 3", out)
        self.assertIn("free meter", self.run_cmd("meter", "songs/test-song").stdout)
        song["blueprint"]["form"] = "trap-influenced bhavgeet"  # "trap" is not "rap"
        self.write("song.json", song)
        self.assertIn("uneven meter", self.run_cmd("check", "songs/test-song").stdout)

    def test_final_chorus_may_be_longer(self):
        self.full_song()
        song = json.loads((self.song / "song.json").read_text(encoding="utf-8"))
        song["blueprint"] = {"structure": [{"section": "Chorus", "lines": 2}]}
        self.write("song.json", song)
        hook = "ज्ञानाचा दिवा क्षणभर जळला\nतुझ्या आठवणीत पाऊस ढळला\n"
        dev = DEV.replace("[Outro]", "[Final Chorus]\n" + hook + hook + "[Outro]")
        ph_hook = "dnyaanaachaa divaa kshanbhar jalalaa\ntuzyaa aathvaneet paaus dhalalaa\n"
        self.write("02_lyrics_devanagari.txt", dev)
        self.write("02_lyrics_phonetic.txt", PH.replace("[Outro]", "[Final Chorus]\n" + ph_hook + ph_hook + "[Outro]"))
        self.assertNotIn("blueprint asks for", self.run_cmd("check", "songs/test-song").stdout)

    def test_package_heading_depth_capped(self):
        self.full_song()
        self.write("03_arrangement.md", "##### Deep heading\n")
        self.run_cmd("package", "songs/test-song")
        md = (self.song / "PACKAGE.md").read_text(encoding="utf-8")
        self.assertIn("\n###### Deep heading", md)
        self.assertNotIn("####### Deep", md)

    def test_uneven_meter_warns(self):
        self.full_song()
        self.write("02_lyrics_devanagari.txt", DEV.replace("काळजात पाऊस उतरले", "पाऊस"))
        self.write("02_lyrics_phonetic.txt", PH.replace("kaaljaat paaus utarle", "paaus"))
        self.assertIn("uneven meter in [Verse 1]", self.run_cmd("check", "songs/test-song").stdout)

    def test_prompt_rules(self):
        self.full_song()
        bad = dict(PROMPTS, short=[PROMPTS["short"][0], "Bhavgeet in the style of someone", "x" * 201])
        self.write("03_prompts.json", bad)
        r = self.run_cmd("check", "songs/test-song")
        self.assertEqual(r.returncode, 1)
        self.assertIn("short[2] is 201 chars", r.stdout)
        self.assertIn("never reference real artists", r.stdout)
        self.assertIn("does not say 'Marathi'", r.stdout)
        self.assertIn("short[1] has no BPM number", r.stdout)
        ok = dict(PROMPTS, short=["Marathi bhavgeet, BPM 76, harmonium"] + PROMPTS["short"][1:])
        self.write("03_prompts.json", ok)
        self.assertNotIn("short[0] has no BPM number", self.run_cmd("check", "songs/test-song").stdout)

    def test_missing_pronunciation_words_warn(self):
        self.full_song()
        self.write("04_vocal_production.md", "# Vocal\n-14 LUFS\n| सांज | saanj |\n")
        r = self.run_cmd("check", "songs/test-song")
        self.assertIn("missing from the pronunciation table", r.stdout)
        self.assertIn("क्षणभर", r.stdout)

    def test_package_refuses_errors_and_force_survives_bad_json(self):
        self.full_song()
        self.write("03_prompts.json", "{not json")
        self.assertEqual(self.run_cmd("package", "songs/test-song").returncode, 1)
        r = self.run_cmd("package", "songs/test-song", "--force")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.song / "PACKAGE.md").exists())
        song = json.loads((self.song / "song.json").read_text(encoding="utf-8"))
        self.assertEqual(song["status"], "release-ready")  # forced package does not advance status

    def test_status_lists_songs(self):
        r = self.run_cmd("status")
        self.assertIn("test-song", r.stdout)
        self.assertIn("planning", r.stdout)


if __name__ == "__main__":
    unittest.main()
