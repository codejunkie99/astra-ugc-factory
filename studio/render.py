"""Frame-based assembly. Each job renders an immutable snapshot of the edit."""

import re
import tempfile
from pathlib import Path

from .project import digest, plan, read, save, shot_list
from .media import BASE, LOCAL, run, overlay, probe


def timecode(n):
    total = round(n * 1000 / 30)
    return f"{total // 3600000:02}:{total // 60000 % 60:02}:{total // 1000 % 60:02},{total % 1000:03}"


def segment(root, p, edit, b, work):
    settings = {k: edit[k] for k in ("style", "position", "disclosure", "width")}
    code = digest([2, settings, b])
    cache = root / "cache"
    cache.mkdir(exist_ok=True)
    dst = cache / (code + ".mov")
    if dst.exists():
        return dst
    temp = work / (code + ".mov")
    mask = work / (code + ".png")
    overlay(mask, edit, b)
    w, h = edit["width"], edit["width"] * 16 // 9
    frames = b["frames"]
    seconds = frames / 30
    src = p["media"].get(b["asset"])
    args = [*BASE]
    if src and src["kind"] == "video":
        args += ["-ss", b["start"], *LOCAL, "-i", root / "media" / src["file"]]
    elif src:
        args += ["-loop", "1", "-framerate", "30", "-i", root / "media" / src["file"]]
    else:
        args += ["-f", "lavfi", "-i", f"color=black:s={w}x{h}:r=30"]
    args += ["-i", mask]
    if b["fit"] == "fit":
        sizing = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x111111"
    else:
        sizing = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    chain = (
        f"[0:v]setpts=PTS-STARTPTS,fps=30,{sizing},setsar=1,tpad=stop_mode=clone:stop_duration=0.2,"
        f"trim=end_frame={frames}[base];[base][1:v]overlay=0:0:format=auto,format=yuv420p[v];"
    )
    if src and src["audio"] and not b["mute"]:
        chain += "[0:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,apad,"
    else:
        chain += "anullsrc=r=48000:cl=stereo,"
    chain += f"atrim=end_sample={frames * 1600},afade=in:d=0.012,afade=out:st={seconds - 0.025}:d=0.025[a]"
    run(
        [
            *args,
            "-filter_complex",
            chain,
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-t",
            f"{seconds:.8f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "3",
            "-crf",
            "16",
            "-c:a",
            "pcm_s16le",
            temp,
        ]
    )
    temp.replace(dst)
    return dst


def assemble(root, p, edit, parts, dst):
    n = sum(b["frames"] for b in edit["beats"])
    args = [*BASE]
    for f in parts:
        args += ["-i", f]
    joins = "".join(f"[{i}:v][{i}:a]" for i in range(len(parts)))
    chain = f"{joins}concat=n={len(parts)}:v=1:a=1[frames][nat];[frames]setpts=N/(30*TB)[v];"
    layers = ["[nat]"]
    i = len(parts)
    for key in ("voice", "music"):
        if not edit[key]:
            continue
        if key == "music":
            args += ["-stream_loop", "-1"]
        args += [*LOCAL, "-i", root / "media" / p["media"][edit[key]]["file"]]
        gain = 1 if key == "voice" else edit["bed"] / 100
        chain += (
            f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=end_sample={n * 1600},"
            f"asetpts=PTS-STARTPTS,volume={gain},afade=out:st={n / 30 - 0.25}:d=0.25[{key}];"
        )
        layers.append(f"[{key}]")
        if key == "voice":
            chain += "[nat]anullsink;"
            layers.remove("[nat]")
        i += 1
    chain += (
        "".join(layers) + f"amix=inputs={len(layers)}:duration=first:normalize=0,"
        f"loudnorm=I=-16:TP=-1.8:LRA=9,aresample=48000,apad,atrim=end_sample={n * 1600}[a]"
    )
    run(
        [
            *args,
            "-filter_complex",
            chain,
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            "17",
            "-preset",
            "veryfast",
            "-r",
            "30",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-b:a",
            "192k",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            "-map_metadata",
            "-1",
            dst,
        ],
        600,
    )
    return n


def verify(path, n, w):
    v, a, duration = probe(path)
    sound = float(a.get("duration", 0))
    checks = dict(
        size=[v.get("width"), v.get("height")] == [w, w * 16 // 9],
        frames=int(v.get("nb_frames", 0)) == n,
        rate=v.get("avg_frame_rate") == "30/1",
        time=abs(duration - n / 30) < 0.04,
        sync=abs(sound - n / 30) < 0.055,
        codecs=v.get("codec_name") == "h264" and a.get("codec_name") == "aac",
        audio=a.get("channels") == 2 and a.get("sample_rate") == "48000",
    )
    if not all(checks.values()):
        raise ValueError(
            "Failed export checks — " + ", ".join(k for k, v in checks.items() if not v)
        )
    log = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-xerror",
            "-i",
            path,
            "-af",
            "volumedetect",
            "-f",
            "null",
            "-",
        ],
        300,
    ).stderr.decode(errors="ignore")
    peak = re.findall(r"max_volume: ([-.\d]+) dB", log)
    return dict(
        frames=n,
        duration=duration,
        audio_seconds=sound,
        checks=checks,
        peak_db=float(peak[-1]) if peak else None,
    )


def export_id(p, edit):
    return digest([2, edit, p["look"], p["evidence"], p["title"]])


def export(root, p, version, width=720, progress=lambda message: None):
    edit = plan(p, version, width)
    code = export_id(p, edit)
    final = root / "exports" / code
    if (final / "report.json").exists():
        return read(final / "report.json")
    final.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        bundle = work / "output"
        bundle.mkdir()
        parts, subs, centers = [], [], []
        now = 0
        for i, b in enumerate(edit["beats"]):
            progress(f"{version} · Preparing shot {i + 1} of 5")
            parts.append(segment(root, p, edit, b, work))
            end = now + b["frames"]
            centers.append((now + end) // 2)
            if b["line"]:
                subs.append(
                    f"{len(subs) + 1}\n{timecode(now)} --> {timecode(end)}\n{b['line']}\n"
                )
            now = end
        progress(f"{version} · Mixing and encoding")
        film = bundle / "ad.mp4"
        frames = assemble(root, p, edit, parts, film)
        progress(f"{version} · Decoding the export")
        report = verify(film, frames, width)
        picks = "+".join(f"eq(n\\,{x})" for x in centers)
        run(
            [
                *BASE,
                "-i",
                film,
                "-vf",
                f"select={picks},scale=270:480,tile=5x1",
                "-frames:v",
                "1",
                "-q:v",
                "2",
                bundle / "frames.jpg",
            ]
        )
        run(
            [
                *BASE,
                "-ss",
                "0.45",
                "-i",
                film,
                "-vf",
                "scale=450:800",
                "-frames:v",
                "1",
                "-q:v",
                "2",
                bundle / "poster.jpg",
            ]
        )
        (bundle / "captions.srt").write_text("\n".join(subs), encoding="utf-8")
        (bundle / "shoot.md").write_text(shot_list(p), encoding="utf-8")
        report.update(
            id=code,
            variant=version,
            width=width,
            hook=edit["beats"][0]["line"],
            close=edit["beats"][-1]["line"],
            rev=p["rev"],
            cards=sum(not b["asset"] for b in edit["beats"]),
        )
        save(bundle / "report.json", report)
        save(bundle / "edit.json", edit)
        bundle.rename(final)
        return report
