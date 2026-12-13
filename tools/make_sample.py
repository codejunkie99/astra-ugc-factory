"""Build the included portrait study from the owner's original Astra Motion film."""

import shutil
import sys
import tempfile
from pathlib import Path
from studio.project import blank, save
from studio.media import run, BASE, ingest
from studio.render import export


def build(source, root, horizontal):
    root.mkdir(parents=True, exist_ok=False)
    p = blank("The circle trick")
    p.update(
        id="studio",
        product="Astra Motion",
        audience="Designers curious about creative coding",
        problem="A blank timeline makes a complicated animation feel impossible.",
        evidence="The source draws 48 projected rings in orbit.mjs. The complete animation is 15 seconds.",
        action="Try the starter or save this technique for a project.",
        look="A screen recording of the actual animation. Warm paper, a red point and black ink. Cut on the turn. Keep the ring centered.",
        disclosure="",
        style="paper",
        bed=85,
    )
    shots = [
        (
            "A",
            8.7,
            2.4,
            "This started as one circle.",
            "Open on the finished loop. Let it turn before the cut.",
        ),
        (
            "B",
            3.03,
            2.4,
            "Guess how many rings.",
            "Hold on the paper version while the overlap changes.",
        ),
        (
            "C",
            5.7,
            2.4,
            "That twist is a tiny rotation.",
            "Begin in close-up on the instant the figure twists.",
        ),
        (
            "demo",
            0,
            2.7,
            "First, draw one ring.",
            "Follow the red point around its center.",
        ),
        (
            "proof",
            2.7,
            2.8,
            "Now make 48 of them.",
            "Keep the same center as the copies fan apart.",
        ),
        (
            "result",
            5.5,
            3.6,
            "Turn each copy a little.",
            "Show the open fan turning into a closed loop.",
        ),
        (
            "1",
            12,
            3,
            "Try the Astra Motion starter.",
            "Land on the wordmark and leave a beat.",
        ),
    ]
    with tempfile.TemporaryDirectory() as tmp:

        def add(name, args, ref=False):
            path = Path(tmp) / name
            run([*BASE, "-i", horizontal if ref else source, *args, path])
            m = ingest(root, path, name, ref)
            p["media"][m["id"]] = m
            return m["id"]

        ref = add(
            "Original motion study.mp4",
            ["-vf", "scale=768:-2", "-crf", "22", "-c:v", "libx264", "-c:a", "aac"],
            True,
        )
        p["references"] = [
            dict(
                asset=ref,
                label="Original 15-second cut",
                note="Follow the circle across the palette change at 5.5 seconds. Try a close crop of the final pattern before revealing its construction.",
            )
        ]
        for slot, start, length, line, shot in shots:
            key = add(
                "Take " + slot + ".mp4",
                [
                    "-ss",
                    start,
                    "-t",
                    length,
                    "-map",
                    "0:v",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "17",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                ],
            )
            p["beats"][slot].update(line=line, shot=shot, asset=key, seconds=length)
        p["beats"]["2"] = {**p["beats"]["1"], "line": "Save this for your next loop."}
        p["music"] = add("Original score.m4a", ["-vn", "-c:a", "aac", "-b:a", "192k"])
    save(root / "campaign.json", p)
    for ver in ("A1", "B1", "C1"):
        report = export(root, p, ver, 720, lambda x: print(x, flush=True))
        print(report, flush=True)
        p["history"].append(report)
        save(root / "campaign.json", p)
    shutil.rmtree(root / "cache", ignore_errors=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
