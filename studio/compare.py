"""Compare corresponding beats using the encoded pictures and the edit decisions."""

from PIL import Image
from .media import BASE, run
from .project import read


def palette(path):
    with Image.open(path) as original:
        small = original.convert("RGB").resize((80, 144)).quantize(colors=5)
        colors = small.getpalette()
        return [
            "#" + bytes(colors[idx * 3 : idx * 3 + 3]).hex()
            for count, idx in sorted(small.getcolors(), reverse=True)
        ]


def decode(folder):
    data = read(folder / "edit.json")
    # Every sixth frame. Keep only luminance so a minute-long comparison stays small.
    pixels = run(
        [
            *BASE,
            "-i",
            folder / "ad.mp4",
            "-an",
            "-vf",
            "framestep=6,scale=36:64:flags=area,format=gray",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-",
        ]
    ).stdout
    frames = [pixels[k : k + 2304] for k in range(0, len(pixels), 2304)]
    if len(frames) != (sum(b["frames"] for b in data["beats"]) + 5) // 6:
        raise ValueError("The decoded frame count disagrees with the edit list.")
    return data, frames


def compare(first, second):
    left, a = decode(first)
    right, b = decode(second)
    rows = []
    t = u = 0
    for x, y in zip(left["beats"], right["beats"]):
        m, n = x["frames"], y["frames"]
        apart = []
        if m == n and t % 6 == u % 6:
            for i in range((-t) % 6, m, 6):
                fx, fy = a[(t + i) // 6], b[(u + i) // 6]
                apart.append(sum(abs(p - q) for p, q in zip(fx, fy)) / 2304)
        same = all(
            x[k] == y[k] for k in ("asset", "line", "start", "frames", "mute", "fit")
        )
        rows.append(
            dict(
                key=x["key"],
                other=y["key"],
                same=same,
                delta_frames=n - m,
                mean=round(sum(apart) / len(apart), 3) if apart else None,
                peak=round(max(apart), 3) if apart else None,
                samples=len(apart),
            )
        )
        t += m
        u += n
    return dict(
        beats=rows,
        palettes=[palette(folder / "poster.jpg") for folder in (first, second)],
        audio_settings_match=all(
            left[k] == right[k] for k in ("music", "voice", "bed")
        ),
        caption_settings_match=all(
            left[k] == right[k] for k in ("style", "position", "disclosure")
        ),
        same_middle=all(row["same"] for row in rows[1:4]),
    )
