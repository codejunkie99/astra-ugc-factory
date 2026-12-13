import io
import subprocess
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from studio.project import HERE, SLOTS, plan, read, save, update
from studio.render import timecode, export
from studio.server import create_app
from studio.writer import draft, MODEL, SCHEMA

SAMPLE = HERE.parent / "sample"
HEADERS = {"X-Astra-Studio": "1"}


class Workspace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.tmp.name)
        cls.app = create_app(cls.base)
        cls.app.testing = True
        cls.c = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def new(self):
        r = self.c.post("/api/projects", json={"title": "Trial"}, headers=HEADERS)
        self.assertEqual(r.status_code, 201)
        return r.json

    def test_local_only(self):
        self.assertEqual(self.c.post("/api/projects", json={}).status_code, 403)
        r = self.c.post(
            "/api/projects",
            json={},
            headers={**HEADERS, "Origin": "https://foreign.invalid"},
        )
        self.assertEqual(r.status_code, 403)
        self.assertEqual(
            self.c.get(
                "/api/projects", headers={"Host": "foreign.invalid"}
            ).status_code,
            400,
        )
        self.assertEqual(self.c.get("/api/not-a-project").status_code, 404)
        self.assertEqual(
            self.c.get("/files/studio/exports/unlisted/ad.mp4").status_code, 404
        )

    def test_revision_conflict(self):
        p = self.new()
        path = "/api/" + p["id"]
        p["title"] = "Working"
        self.assertEqual(self.c.put(path, json=p, headers=HEADERS).status_code, 200)
        self.assertEqual(self.c.put(path, json=p, headers=HEADERS).status_code, 409)
        self.assertEqual(self.c.get(path).json["title"], "Working")

    def test_ref_isolation(self):
        p = read(SAMPLE / "campaign.json")
        p["beats"]["A"]["asset"] = p["references"][0]["asset"]
        with self.assertRaisesRegex(ValueError, "takes"):
            update(p, p.copy())

    def test_overrun(self):
        p = read(SAMPLE / "campaign.json")
        p["beats"]["proof"]["seconds"] = 19
        with self.assertRaisesRegex(ValueError, "past"):
            update(p, p.copy())

    def test_all_combinations(self):
        p = read(SAMPLE / "campaign.json")
        cuts = [plan(p, k, 720) for k in ("A1", "B1", "C1", "A2", "B2", "C2")]
        self.assertTrue(all(s["beats"][1:4] == cuts[0]["beats"][1:4] for s in cuts))
        self.assertEqual(timecode(435), "00:00:14,500")
        self.assertEqual(
            len(set((s["beats"][0]["line"], s["beats"][-1]["line"]) for s in cuts)), 6
        )

    def test_proposal_contract(self):
        p = read(SAMPLE / "campaign.json")
        p["evidence"] = "one ring"

        def stub(cmd, **kwargs):
            self.assertEqual(cmd[cmd.index("--model") + 1], MODEL)
            self.assertIn("read-only", cmd)
            self.assertEqual(cmd.count("--image"), 1)
            self.assertIn("one ring", kwargs["input"])
            self.assertEqual(read(Path(cmd[cmd.index("--output-schema") + 1])), SCHEMA)
            save(
                Path(kwargs["cwd"]) / "draft.json",
                {k: {"line": "Try it", "shot": "Pan"} for k in SLOTS},
            )
            return subprocess.CompletedProcess(cmd, 0)

        with (
            patch("studio.writer.shutil.which", return_value="codex"),
            patch("studio.writer.subprocess.run", side_effect=stub),
        ):
            self.assertEqual(draft(SAMPLE, p, True)["A"]["shot"], "Pan")
        self.assertNotEqual(p["beats"]["A"]["line"], "Try it")

    def test_sample_files(self):
        p = self.c.get("/api/studio").json
        for cut in p["history"]:
            self.assertIn(cut["id"], p["active"])
            r = self.c.get(
                "/files/studio/exports/" + cut["id"] + "/ad.mp4",
                headers={"Range": "bytes=0-11"},
            )
            self.assertEqual(r.status_code, 206)
            self.assertIn(b"ftyp", r.data)
            r.close()
        r = self.c.get("/files/studio/exports/" + p["history"][0]["id"] + "/bundle.zip")
        with zipfile.ZipFile(io.BytesIO(r.data)) as z:
            self.assertIsNone(z.testzip())
            self.assertIn("captions.srt", z.namelist())
        r.close()

    def test_compare_both_openings(self):
        p = read(SAMPLE / "campaign.json")
        a, b, c = [x["id"] for x in p["history"]]
        for key in (b, c):
            r = self.c.get("/api/studio/compare/" + a + "/" + key)
            self.assertTrue(r.json["same_middle"])
            self.assertGreater(r.json["beats"][0]["mean"], 0.5)
            self.assertTrue(all(x["mean"] < 1 for x in r.json["beats"][1:4]))

    def test_brief(self):
        d = self.c.get("/api/studio/brief").json
        self.assertIn("JSON schema", d["prompt"])
        self.assertIn("Vertical 9:16", d["shoot"])
        self.assertIn("The circle trick", d["shoot"])

    def test_results(self):
        p = self.c.get("/api/studio").json
        code = p["history"][0]["id"]
        path = "/api/studio/metrics/" + code
        self.assertEqual(
            self.c.post(
                path, json=dict(views=5, held=6, clicks=0), headers=HEADERS
            ).status_code,
            400,
        )
        r = self.c.post(path, json=dict(views=50, held=20, clicks=0), headers=HEADERS)
        self.assertIn(code, r.json["active"])
        self.assertEqual(r.json["results"][code]["held"], 20)

    def test_real_upload_and_render(self):
        p = self.new()
        base = "/api/" + p["id"]
        fp = io.BytesIO()
        Image.new("RGB", (510, 380), "#155584").save(fp, "PNG")
        r = self.c.post(
            base + "/upload?name=test.png", data=fp.getvalue(), headers=HEADERS
        )
        self.assertEqual(r.status_code, 200, r.data)
        p = r.json["project"]
        for k in SLOTS:
            p["beats"][k].update(seconds=0.5, line="A short line")
        p["beats"]["proof"].update(asset=r.json["asset"]["id"], fit="fit")
        p["style"] = "sun"
        p["disclosure"] = "Product demo"
        p = self.c.put(base, json=p, headers=HEADERS).json
        r = self.c.post(
            base + "/render",
            json=dict(variants=["A1", "B2"], width=1080, rev=p["rev"]),
            headers=HEADERS,
        )
        self.assertEqual(r.status_code, 202, r.data)
        for _ in range(500):
            j = self.c.get("/api/jobs/" + r.json["id"]).json
            if j["done"]:
                break
            time.sleep(0.3)
        self.assertTrue(j["done"])
        self.assertNotIn("error", j, j)
        self.assertEqual(len(j["files"]), 2)
        self.assertEqual(j["files"][0]["frames"], 75)
        self.assertTrue(all(j["files"][1]["checks"].values()))

    def test_camera_audio_and_voice(self):
        p = self.new()
        path = self.base / p["id"]
        # A streamed WebM with an initial pause models a fresh MediaRecorder take.
        data = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=216x384:r=30",
                "-f",
                "lavfi",
                "-i",
                "sine=f=600:r=48000",
                "-af",
                "adelay=450",
                "-t",
                "1.5",
                "-c:v",
                "libvpx",
                "-threads",
                "2",
                "-c:a",
                "libopus",
                "-f",
                "webm",
                "pipe:1",
            ]
        )
        endpoint = "/api/" + p["id"] + "/upload?name="
        r = self.c.post(endpoint + "camera.webm", data=data, headers=HEADERS)
        self.assertEqual(r.status_code, 200, r.data)
        p, clip = r.json["project"], r.json["asset"]
        self.assertTrue(clip["audio"])
        self.assertTrue(clip["quiet"])
        for k in SLOTS:
            p["beats"][k].update(asset=clip["id"], start=0.48, seconds=0.5, line="Hi")
        p = update(p, p.copy())
        first = export(path, p, "A1")
        self.assertGreater(first["peak_db"], -55)
        voice = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=f=230:r=48000",
                "-t",
                "2.5",
                "-f",
                "wav",
                "pipe:1",
            ]
        )
        v = self.c.post(endpoint + "voice.wav", data=voice, headers=HEADERS).json[
            "asset"
        ]
        p["media"][v["id"]] = v
        p.update(voice=v["id"], music=v["id"])
        voiced = export(path, p, "A1")
        self.assertNotEqual(first["id"], voiced["id"])
        self.assertGreater(voiced["peak_db"], -55)
        self.assertEqual(voiced["duration"], 2.5)

    def test_mismatch(self):
        p = read(SAMPLE / "campaign.json")
        p["voice"] = p["music"]
        p["media"][p["music"]]["seconds"] = 2
        with self.assertRaisesRegex(ValueError, "Voice"):
            plan(p, "A1", 720)


if __name__ == "__main__":
    unittest.main()
