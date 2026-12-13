"""Loopback workspace. Export workers consume immutable snapshots."""

import json
import os
import re
import shutil
import tempfile
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file
from werkzeug.exceptions import HTTPException
from PIL import UnidentifiedImageError

from .project import (
    HERE,
    CUTS,
    blank,
    number,
    plan,
    read,
    save,
    shot_list,
    text,
    uid,
    update,
)
from .media import ingest
from .render import export, export_id
from .compare import compare
from .writer import draft, prompt, SCHEMA

FILES = {
    "ad.mp4",
    "captions.srt",
    "frames.jpg",
    "edit.json",
    "report.json",
    "shoot.md",
    "poster.jpg",
}


def create_app(data=None, seed=True):
    base = Path(
        data or os.environ.get("ASTRA_UGC_HOME", HERE.parent / ".appdata")
    ).resolve()
    base.mkdir(parents=True, exist_ok=True)
    if seed and not (base / "studio").exists():
        shutil.copytree(HERE.parent / "sample", base / "studio")
    app = Flask(__name__, static_url_path="/static")
    app.config.update(
        MAX_CONTENT_LENGTH=256 * 1024 * 1024, TRUSTED_HOSTS=["127.0.0.1", "localhost"]
    )
    mutex = threading.RLock()
    queue = ThreadPoolExecutor(max_workers=1)
    jobs = {}

    @app.before_request
    def protect():
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("Origin")
            if request.headers.get("X-Astra-Studio") != "1" or (
                origin and origin != request.host_url.rstrip("/")
            ):
                abort(403)
            if request.endpoint != "upload" and not request.is_json:
                abort(415)

    @app.after_request
    def headers(r):
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        r.headers["Referrer-Policy"] = "no-referrer"
        if request.path.startswith("/api/"):
            r.headers["Cache-Control"] = "no-store"
        return r

    @app.errorhandler(ValueError)
    @app.errorhandler(UnidentifiedImageError)
    def invalid(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(HTTPException)
    def http_error(e):
        return jsonify(error=e.description), e.code

    def folder(key):
        if (
            not re.fullmatch("studio|[a-f0-9]{16}", key)
            or not (base / key / "campaign.json").is_file()
        ):
            abort(404)
        return base / key

    def current(key):
        return read(folder(key) / "campaign.json")

    def view(p):
        p = dict(p)
        p["active"] = []
        for version in CUTS:
            for width in (720, 1080):
                try:
                    p["active"].append(export_id(p, plan(p, version, width)))
                except ValueError:
                    pass
        return jsonify(p)

    def put(p):
        p["rev"] += 1
        save(folder(p["id"]) / "campaign.json", p)
        return view(p)

    def body():
        obj = request.get_json()
        if not isinstance(obj, dict):
            raise ValueError("Expected a JSON object.")
        return obj

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/projects")
    def projects():
        items = []
        for f in sorted(base.glob("*/campaign.json")):
            p = read(f)
            items.append(dict(id=p["id"], title=p["title"]))
        return jsonify(projects=items, codex=bool(shutil.which("codex")))

    @app.post("/api/projects")
    def new():
        p = blank(body().get("title"))
        (base / p["id"]).mkdir()
        save(base / p["id"] / "campaign.json", p)
        return jsonify(p), 201

    @app.get("/api/<key>")
    def get(key):
        return view(current(key))

    @app.put("/api/<key>")
    def edit(key):
        with mutex:
            p = current(key)
            d = body()
            if d.get("rev") != p["rev"]:
                return jsonify(
                    error="Changed in another tab. Reload before making more edits."
                ), 409
            return put(update(p, d))

    @app.post("/api/<key>/upload")
    def upload(key):
        root = folder(key)
        label = text(request.args.get("name", ""), 200)
        ref = request.args.get("role") == "ref"
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            file = Path(tmp) / "in"
            with file.open("wb") as f:
                shutil.copyfileobj(request.stream, f)
            if file.stat().st_size == 0:
                raise ValueError("Empty upload.")
            asset = ingest(root, file, label, ref)
        with mutex:
            p = current(key)
            p["media"][asset["id"]] = asset
            if ref:
                p["references"].append(
                    dict(asset=asset["id"], label=asset["name"], note="")
                )
            put(p)
            return jsonify(project=view(p).get_json(), asset=asset)

    @app.get("/files/<key>/media/<asset>/<part>")
    def media(key, asset, part):
        m = current(key)["media"].get(asset)
        if not m or part not in {"original", "thumb", "study"}:
            abort(404)
        name = m["file"] if part == "original" else f"{asset}-{part}.jpg"
        path = folder(key) / "media" / name
        if not path.is_file():
            abort(404)
        return send_file(path, conditional=True)

    @app.get("/api/<key>/brief")
    def brief(key):
        p = current(key)
        return jsonify(
            prompt=prompt(p) + "\nJSON schema\n" + json.dumps(SCHEMA),
            shoot=shot_list(p),
        )

    @app.post("/api/<key>/astra")
    def astra(key):
        data = body()
        if data.get("confirm") != "gpt-6.3-astra":
            raise ValueError("Choose Draft with Astra first.")
        return jsonify(draft(folder(key), current(key), data.get("frames") is True))

    def worker(key, p, variants, width, jid):
        def progress(s):
            jobs[jid]["status"] = s

        try:
            for v in variants:
                report = export(folder(key), p, v, width, progress)
                with mutex:
                    fresh = current(key)
                    if not any(a["id"] == report["id"] for a in fresh["history"]):
                        fresh["history"].insert(0, report)
                        save(folder(key) / "campaign.json", fresh)
                    jobs[jid]["files"].append(report)
            jobs[jid].update(done=True, status="Ready")
        except Exception as e:
            jobs[jid].update(error=str(e), done=True, status="Stopped")

    @app.post("/api/<key>/render")
    def render(key):
        data = body()
        p = current(key)
        variants = data.get("variants")
        width = data.get("width", 720)
        if (
            not isinstance(variants, list)
            or not 1 <= len(variants) <= 6
            or not all(v in CUTS for v in variants)
            or len(set(variants)) != len(variants)
            or type(width) != int
        ):
            raise ValueError("Choose one to six unique cuts.")
        if data.get("rev") != p["rev"]:
            raise ValueError("Save the latest script before rendering.")
        for v in variants:
            plan(p, v, width)
        with mutex:
            if any(not j["done"] and j["key"] == key for j in jobs.values()):
                raise ValueError("A render is already running for this project.")
            jid = uid()
            jobs[jid] = dict(key=key, done=False, status="Queued", files=[])
            queue.submit(worker, key, p, variants, width, jid)
        return jsonify(id=jid), 202

    @app.get("/api/jobs/<jid>")
    def job(jid):
        if jid not in jobs:
            abort(404)
        return jsonify(jobs[jid])

    @app.get("/files/<key>/exports/<code>/<file>")
    def artifact(key, code, file):
        p = current(key)
        record = next((a for a in p["history"] if a["id"] == code), None)
        if not record or file not in FILES | {"bundle.zip"}:
            abort(404)
        name = "Astra-" + record["variant"] + "-" + code[:6]
        where = folder(key) / "exports" / code
        if file == "bundle.zip":
            copyfile = tempfile.SpooledTemporaryFile(max_size=1024 * 1024)
            with zipfile.ZipFile(copyfile, "w") as z:
                for f in sorted(FILES):
                    z.write(where / f, f)
            copyfile.seek(0)
            return send_file(
                copyfile,
                mimetype="application/zip",
                as_attachment=True,
                download_name=name + ".zip",
            )
        return send_file(
            where / file,
            as_attachment=request.args.get("download") == "1",
            download_name=name + "-" + file,
            conditional=True,
        )

    @app.get("/api/<key>/compare/<first>/<second>")
    def pair(key, first, second):
        records = {r["id"] for r in current(key)["history"]}
        if first not in records or second not in records or first == second:
            raise ValueError("Select two different exports.")
        directory = folder(key) / "exports"
        return jsonify(compare(directory / first, directory / second))

    @app.post("/api/<key>/metrics/<code>")
    def metrics(key, code):
        with mutex:
            p = current(key)
            if code not in [x["id"] for x in p["history"]]:
                abort(404)
            data = body()
            vals = {
                k: number(data.get(k), 0, 10**10) for k in ("views", "held", "clicks")
            }
            if (
                any(type(x) != int for x in vals.values())
                or not vals["views"]
                or max(vals["held"], vals["clicks"]) > vals["views"]
            ):
                raise ValueError(
                    "Use whole counts. Views must cover both holds and clicks."
                )
            p["results"][code] = vals
            return put(p)

    return app
