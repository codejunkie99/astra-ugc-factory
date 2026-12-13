"""Local-only input probing and a small cut/silence study for every video."""

import json
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from .project import HERE, uid

FONT = HERE / "static/fonts/Manrope.ttf"
MONO = HERE / "static/fonts/PlexMono.ttf"
ALLOWED = {
    ".mov",
    ".mp4",
    ".webm",
    ".m4v",
    ".mkv",
    ".mp3",
    ".m4a",
    ".wav",
    ".aac",
    ".ogg",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
}
LOCAL = [
    "-protocol_whitelist",
    "file,pipe",
    "-format_whitelist",
    "mov,matroska,webm,wav,mp3,aac,ogg,image2,png_pipe,jpeg_pipe,webp_pipe,flac",
]
BASE = [
    "ffmpeg",
    "-y",
    "-nostdin",
    "-loglevel",
    "error",
    "-filter_threads",
    "2",
    "-filter_complex_threads",
    "2",
]


def run(args, timeout=150):
    try:
        result = subprocess.run(
            [str(x) for x in args], check=True, capture_output=True, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        raise ValueError(
            "Media step timed out. Try a shorter, lower-resolution take."
        ) from None
    except subprocess.CalledProcessError as e:
        raise ValueError(
            "Media processing failed. " + e.stderr.decode(errors="replace")[-500:]
        ) from None
    return result


def probe(path):
    r = run(
        [
            "ffprobe",
            "-v",
            "error",
            *LOCAL,
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            path,
        ],
        30,
    )
    d = json.loads(r.stdout)
    video = next(
        (
            v
            for v in d["streams"]
            if v["codec_type"] == "video"
            and not v.get("disposition", {}).get("attached_pic")
        ),
        {},
    )
    audio = next((v for v in d["streams"] if v["codec_type"] == "audio"), {})
    duration = (
        video.get("duration") or d["format"].get("duration") or audio.get("duration")
    )
    if not duration and (video or audio):
        # Some MediaRecorder WebM blobs omit container duration.
        log = run(
            [
                *BASE,
                "-progress",
                "pipe:1",
                *LOCAL,
                "-i",
                path,
                "-t",
                "1801",
                "-map",
                "0",
                "-c",
                "copy",
                "-f",
                "null",
                "-",
            ]
        ).stdout.decode()
        times = re.findall(r"out_time_us=(\d+)", log)
        duration = max(map(int, times), default=0) / 1e6
    return video, audio, round(float(duration or 0), 3)


def study(path, thumb, sheet, seconds, audio):
    # Small proxy, sampled four times a second. Motion peaks are candidates for review.
    length = min(60, seconds)
    r = run(
        [
            *BASE,
            *LOCAL,
            "-i",
            path,
            "-t",
            str(length),
            "-vf",
            "fps=4,scale=96:144,format=gray",
            "-an",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    size = 96 * 144
    frames = [r.stdout[i : i + size] for i in range(0, len(r.stdout), size)]
    scores = []
    for i, (x, y) in enumerate(zip(frames, frames[1:]), 1):
        scores.append((sum(abs(a - b) for a, b in zip(x, y)) / size, i / 4))
    peaks = []
    for score, stamp in sorted(scores, reverse=True):
        if score >= 12 and all(abs(stamp - t) >= 0.75 for t in peaks):
            peaks.append(stamp)
            if len(peaks) == 10:
                break
    quiet = []
    if audio:
        err = run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostdin",
                *LOCAL,
                "-i",
                path,
                "-t",
                str(length),
                "-vn",
                "-af",
                "silencedetect=n=-38dB:d=0.32",
                "-f",
                "null",
                "-",
            ]
        ).stderr.decode(errors="replace")
        starts = re.findall(r"silence_start: ([0-9.]+)", err)
        ends = re.findall(r"silence_end: ([0-9.]+)", err)
        quiet = [[round(float(s), 2), round(float(e), 2)] for s, e in zip(starts, ends)]
    run(
        [
            *BASE,
            "-ss",
            f"{min(seconds * 0.24, 0.8):.3f}",
            *LOCAL,
            "-i",
            path,
            "-vf",
            "scale=360:640:force_original_aspect_ratio=increase,crop=360:640,setsar=1",
            "-frames:v",
            "1",
            "-q:v",
            "3",
            thumb,
        ]
    )
    if not thumb.exists():
        raise ValueError("No preview frame could be decoded.")
    run(
        [
            *BASE,
            *LOCAL,
            "-i",
            path,
            "-t",
            str(length),
            "-vf",
            f"fps=6/{length}:round=up,scale=216:384:force_original_aspect_ratio=decrease,"
            "pad=216:384:(ow-iw)/2:(oh-ih)/2:color=0x161616,setsar=1,tile=6x1",
            "-frames:v",
            "1",
            "-q:v",
            "3",
            sheet,
        ]
    )
    if not sheet.exists():
        Image.open(thumb).save(sheet)
    return dict(peaks=sorted(peaks), quiet=quiet, sampled=length)


def ingest(root, source, label, reference=False):
    key = uid()
    folder = root / "media"
    folder.mkdir(exist_ok=True)
    suffix = Path(label).suffix.lower()
    if suffix not in ALLOWED:
        raise ValueError(
            "Use MP4, MOV, WebM, MKV, JPG, PNG, WebP, WAV, M4A, AAC, OGG or MP3."
        )
    path = folder / (key + suffix)
    thumb, sheet = folder / (key + "-thumb.jpg"), folder / (key + "-study.jpg")
    meta = dict(
        id=key,
        name=label[:180],
        file=path.name,
        seconds=0,
        audio=False,
        peaks=[],
        quiet=[],
        sampled=0,
    )
    try:
        if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
            path = folder / (key + ".jpg")
            with Image.open(source) as raw:
                if raw.width * raw.height > 32_000_000:
                    raise ValueError("Use a photo below 32 megapixels.")
                pic = ImageOps.exif_transpose(raw).convert("RGB")
                pic.thumbnail((3840, 3840), Image.Resampling.LANCZOS)
                pic.save(path, quality=95)
                ImageOps.fit(pic, (360, 640)).save(thumb, quality=88)
                pic.thumbnail((1100, 740))
                pic.save(sheet, quality=86)
            meta.update(file=path.name, kind="image")
        else:
            shutil.move(source, path)
            v, a, t = probe(path)
            if (
                not 0.5 <= t <= 1800
                or not (v or a)
                or v.get("width", 0) * v.get("height", 0) > 16_800_000
            ):
                raise ValueError(
                    "Use a decodable take from 0.5 seconds to 30 minutes, up to 16 megapixels."
                )
            meta.update(kind="video" if v else "audio", seconds=t, audio=bool(a))
            if v:
                meta.update(study(path, thumb, sheet, t, a))
            elif reference:
                raise ValueError("An ad reference needs a picture.")
        if reference:
            meta.update(original=meta["kind"], kind="ref")
        return meta
    except Exception:
        for f in (path, thumb, sheet):
            f.unlink(missing_ok=True)
        raise


def face(size, mono=False):
    f = ImageFont.truetype(str(MONO if mono else FONT), int(size))
    if not mono:
        f.set_variation_by_axes([800])
    return f


def wrap(line, width, size):
    """Reflow long words as well as ordinary Latin copy. Limit to four lines."""
    for pt in range(size, int(size * 0.51), -2):
        f = face(pt)
        lines, row = [], ""
        for word in line.split():
            if row and f.getlength(row + " " + word) > width:
                lines.append(row)
                row = ""
            for c in word:
                if f.getlength(word) <= width:
                    row = (row + " " + word).strip()
                    break
                if f.getlength(row + c) > width:
                    lines.append(row)
                    row = ""
                row += c
        if row:
            lines.append(row)
        if len(lines) <= 4:
            return f, lines
    raise ValueError("This caption is too long to read. Split it across beats.")


def overlay(target, plan, beat):
    w, h = plan["width"], plan["width"] * 16 // 9
    card = not beat["asset"]
    dark = beat["key"] in ("A", "demo", "result", "2")
    bg = ("#171716" if dark else "#ffda48") if card else (0, 0, 0, 0)
    pic = Image.new("RGBA", (w, h), bg)
    pen = ImageDraw.Draw(pic)
    if card:
        # A consciously typeset animatic, usable before the first take.
        for i in range(15):
            r = w * (0.19 + i * 0.036)
            pen.ellipse(
                (w * 0.89 - r, h * 0.8 - r, w * 0.89 + r, h * 0.8 + r),
                outline="#454338" if dark else "#e6b724",
                width=2,
            )
    disclosure = plan["disclosure"]
    if disclosure:
        f = face(w * 0.024, True)
        x, y = w * 0.067, h * 0.1
        pen.rounded_rectangle(
            (x - 10, y - 9, x + f.getlength(disclosure) + 10, y + f.size + 10),
            7,
            fill=(0, 0, 0, 192),
        )
        pen.text((x, y), disclosure, font=f, fill="white", anchor="lt")
    if beat["line"] and (card or plan["style"] != "off"):
        style = plan["style"]
        ink, tile = {
            "paper": ("#141414", "white"),
            "sun": ("#151514", "#ffda48"),
            "ink": ("white", "#151515"),
            "clean": ("white", None),
            "off": ("white", None),
        }[style]
        if card:
            ink, tile = ("#fffdf6" if dark else "#121213"), None
        f, lines = wrap(beat["line"], w * 0.76, int(w * (0.095 if card else 0.065)))
        spacing = int(f.size * 1.35)
        y = h * (
            0.45
            if card
            else {"lower": 0.685, "center": 0.48, "upper": 0.24}[plan["position"]]
        )
        for i, line in enumerate(lines):
            cx, cy = int(w * 0.484), int(y + (i - (len(lines) - 1) / 2) * spacing)
            if tile:
                bw = f.getlength(line) / 2 + 0.29 * f.size
                pen.rounded_rectangle(
                    (cx - bw, cy - spacing * 0.484, cx + bw, cy + spacing * 0.484),
                    int(f.size * 0.2),
                    fill=tile,
                )
            pen.text(
                (cx, cy),
                line,
                font=f,
                fill=ink,
                anchor="mm",
                stroke_width=0 if tile or card else int(w * 0.005),
                stroke_fill="#111111",
            )
    pic.save(target)
