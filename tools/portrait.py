"""Recompose a private copy of the Astra Motion starter for a portrait camera."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

src, dst = map(lambda v: Path(v).resolve(), sys.argv[1:3])
dst.mkdir(parents=True)
for f in (
    "kit.mjs",
    "score.mjs",
    "inspect.py",
    "render.mjs",
    "package.json",
    "package-lock.json",
):
    shutil.copy(src / f, dst / f)
film = json.loads((src / "film.json").read_text())
film.update(width=720, height=1280)
(dst / "film.json").write_text(json.dumps(film))
scene = (src / "orbit.mjs").read_text()
a = scene.index("  g.save();g.scale(p.width/1920")
b = scene.index("  g.lineCap=", a)
scene = (
    scene[:a]
    + """  g.save(); g.fillStyle=bg; g.fillRect(0,0,p.width,p.height);
  const zoom=mix(.605,.328,open);
  g.translate(360,507); g.scale(zoom,zoom); g.translate(-mix(1345,960,open),-540);
"""
    + scene[b:]
)
a = scene.index("  if(i<3)")
b = scene.index("    const end=out", a)
scene = scene[:a] + "  if(i===4){\n" + scene[b:]
scene = (
    scene[: scene.index("  stock??=")]
    + "  g.restore();\n"
    + scene[scene.index("}\nfunction mixColor") :]
)
(dst / "orbit.mjs").write_text(scene)
if (src / "node_modules").is_dir():
    (dst / "node_modules").symlink_to(src / "node_modules", target_is_directory=True)
else:
    subprocess.run(
        ["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
        cwd=dst,
        check=True,
    )
subprocess.run(["node", "render.mjs", "render"], cwd=dst, check=True)
