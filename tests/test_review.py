import json, sys, unittest, subprocess, tempfile
from pathlib import Path
import guitarpro as gp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from calibrate import calibrate


class Review(unittest.TestCase):
    def test_calibration(self):
        observations = [
            dict(finger="1", time=i, fret_float=6, string_float=2.25, inliers=10)
            for i in range(4)
        ]
        labels = [dict(finger="1", time=i, fret=7, string=2) for i in range(4)]
        self.assertTrue(calibrate(observations, labels, 1)["accepted"])
        labels[-1]["fret"] = 6
        self.assertFalse(calibrate(observations, labels, 1)["accepted"])

    def test_audio_and_gp(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "run"
            src = ROOT / "demo/Creek.wav"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/pipeline.py"),
                    str(src),
                    str(dest),
                    "--csv",
                    str(ROOT / "demo/demo.csv"),
                    "--bpm",
                    "120",
                    "--audit",
                ],
                check=True,
            )
            doc = json.loads((dest / "qa/report.json").read_text(encoding="utf8"))
            self.assertEqual(
                (doc["events"], doc["gp_attacks"], doc["blockers"]), (64, 64, 0)
            )
            self.assertTrue(
                any(i["time"] == 5.25 and i["kind"] == "音高" for i in doc["issues"])
            )
            path = dest / "draft.gp5"
            song = gp.parse(str(path))
            next(
                n
                for m in song.tracks[0].measures
                for v in m.voices
                for b in v.beats
                for n in b.notes
                if n.type == gp.models.NoteType.normal
            ).value += 1
            gp.write(song, str(path))
            code = subprocess.call(
                [
                    sys.executable,
                    str(ROOT / "scripts/verify_draft.py"),
                    str(dest),
                    str(src),
                    "--out",
                    str(dest / "qa2"),
                ]
            )
            self.assertEqual(code, 2)
            report = json.loads((dest / "qa2/report.json").read_text(encoding="utf8"))
            self.assertGreater(report["blockers"], 0)
