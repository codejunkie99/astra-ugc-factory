"""A campaign is a validated edit decision list plus an append-only media bin."""

import hashlib
import json
import math
import os
import secrets
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOTS = ("A", "B", "C", "demo", "proof", "result", "1", "2")
CUTS = [h + a for a in "12" for h in "ABC"]
MIDDLE = SLOTS[3:6]
COPY = (
    "title",
    "product",
    "audience",
    "problem",
    "evidence",
    "action",
    "look",
    "disclosure",
)
DEFAULTS = dict(style="paper", music="", voice="", bed=16, position="lower")
STYLES = ("paper", "ink", "sun", "clean", "off")


def uid():
    return secrets.token_hex(8)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    tmp = path.with_suffix(".new")
    tmp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def text(value, size=200):
    if not isinstance(value, str) or len(value) > size or "\x00" in value:
        raise ValueError(f"Expected text of at most {size} characters.")
    return value.strip()


def number(value, low, high):
    if (
        type(value) not in (float, int)
        or not math.isfinite(value)
        or not low <= value <= high
    ):
        raise ValueError(f"Use a number between {low} and {high}.")
    return round(value, 3)


def blank(title):
    name = text(title, 80)
    if not name:
        raise ValueError("Give the campaign a name.")
    beats = {
        k: dict(line="", shot="", asset="", start=0, seconds=3, mute=False, fit="fill")
        for k in SLOTS
    }
    return {
        **dict.fromkeys(COPY, ""),
        **DEFAULTS,
        "id": uid(),
        "rev": 1,
        "title": name,
        "beats": beats,
        "media": {},
        "references": [],
        "history": [],
        "results": {},
    }


def update(p, data):
    """Only editable fields cross this boundary. Paths and past renders are server-owned."""
    if not isinstance(data, dict) or not isinstance(data.get("beats"), dict):
        raise ValueError("Invalid campaign.")
    for k in COPY:
        p[k] = text(
            data.get(k), 80 if k == "title" else 48 if k == "disclosure" else 1500
        )
    if not p["title"]:
        raise ValueError("Give the campaign a name.")
    if data.get("style") not in STYLES or data.get("position") not in (
        "upper",
        "lower",
        "center",
    ):
        raise ValueError("Choose a caption style and position.")
    p.update(
        style=data["style"],
        position=data["position"],
        bed=number(data.get("bed"), 0, 100),
    )
    for k in ("voice", "music"):
        ref = text(data.get(k), 32)
        if ref and p["media"].get(ref, {}).get("kind") != "audio":
            raise ValueError("Choose audio from this campaign.")
        p[k] = ref
    for k in SLOTS:
        beat = data["beats"].get(k)
        if not isinstance(beat, dict):
            raise ValueError("Missing beat " + k)
        asset = text(beat.get("asset"), 32)
        media = p["media"].get(asset, {})
        if asset and media.get("kind") not in ("image", "video"):
            raise ValueError("Only your own takes and stills can go in a cut.")
        fit = beat.get("fit")
        if fit not in ("fill", "fit"):
            raise ValueError("Choose fill or fit.")
        start = number(beat.get("start"), 0, 1800)
        seconds = number(beat.get("seconds"), 0.5, 20)
        if media.get("kind") == "video" and start + seconds > media["seconds"] + 0.045:
            raise ValueError(
                f"Beat {k} runs past its take. Shorten it or pick a longer clip."
            )
        p["beats"][k] = dict(
            line=text(beat.get("line"), 120),
            shot=text(beat.get("shot"), 600),
            asset=asset,
            start=start,
            seconds=seconds,
            fit=fit,
            mute=beat.get("mute") is True,
        )
    refs = data.get("references", [])
    if not isinstance(refs, list) or len(refs) > 100:
        raise ValueError("Keep at most 100 references per campaign.")
    p["references"] = []
    for item in refs:
        if not isinstance(item, dict):
            raise ValueError("Invalid reference.")
        key = text(item.get("asset", ""), 32)
        if key and p["media"].get(key, {}).get("kind") != "ref":
            raise ValueError("Unknown study clip.")
        p["references"].append(
            dict(
                asset=key,
                label=text(item.get("label"), 300),
                note=text(item.get("note"), 1600),
            )
        )
    return p


def plan(p, variant, width):
    if variant not in CUTS or width not in (720, 1080):
        raise ValueError("Unknown cut or size.")
    order = (variant[0], *MIDDLE, variant[1])
    beats = []
    for k in order:
        b = p["beats"][k]
        frames = round(b["seconds"] * 30)
        if not b["asset"] and not b["line"]:
            raise ValueError(f"Beat {k} needs footage or a line for a type card.")
        beats.append({**b, "key": k, "frames": frames})
    seconds = sum(b["frames"] for b in beats) / 30
    if p["voice"] and abs(p["media"][p["voice"]]["seconds"] - seconds) > 0.35:
        raise ValueError(
            f"Voice must match the cut ({seconds:.2f}s) within 0.35s. Trim it or adjust the edit."
        )
    return dict(
        variant=variant,
        width=width,
        beats=beats,
        product=p["product"],
        disclosure=p["disclosure"],
        **{k: p[k] for k in DEFAULTS},
    )


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()[:20]


def shot_list(p):
    lines = [
        f"# {p['title']}",
        "",
        f"Subject — {p['product']}",
        f"Audience — {p['audience']}",
        f"Evidence — {p['evidence']}",
        f"Continuity — {p['look']}",
        f"Disclosure — {p['disclosure']}",
        "",
    ]
    for k in SLOTS:
        b = p["beats"][k]
        lines += [
            f"## {k} · {b['seconds']} seconds",
            b["line"],
            "",
            f"Vertical 9:16. {p['look']} {b['shot']}",
            "Preserve the product markings. Leave space for captions. Record clean room tone.",
            "",
        ]
    return "\n".join(lines)
