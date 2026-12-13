#!/usr/bin/env python3
"""Small loopback client for the studio. Start ./start first. No Python packages required."""

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


def call(path, method="GET", payload=None, binary=False):
    headers = {
        "X-Astra-Studio": "1",
        "Content-Type": "application/octet-stream" if binary else "application/json",
    }
    if payload is not None and not binary:
        payload = json.dumps(payload, ensure_ascii=False).encode()
    req = urllib.request.Request(
        url + path, data=payload, headers=headers, method=method
    )
    try:
        with opener.open(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(e.read().decode()[:700]) from None
    except urllib.error.URLError:
        raise SystemExit(
            "Studio is unavailable. Start ./start and check the port."
        ) from None


def main():
    global url, opener
    a = argparse.ArgumentParser(
        description="Edit a running Astra UGC Factory workspace over localhost."
    )
    a.add_argument("--port", type=int, default=7823)
    cmds = a.add_subparsers(dest="mode", required=True)
    cmds.add_parser("list")
    cmds.add_parser("new").add_argument("title")
    for cmd in ("get", "prompt", "shoot", "apply", "upload", "render", "compare"):
        c = cmds.add_parser(cmd)
        c.add_argument("key")
        if cmd == "apply":
            c.add_argument("json_file", type=Path)
        if cmd == "upload":
            c.add_argument("file", type=Path)
            c.add_argument("--reference", action="store_true")
        if cmd == "render":
            c.add_argument("variants", nargs="+")
            c.add_argument("--width", type=int, choices=[720, 1080], default=720)
        if cmd == "compare":
            c.add_argument("first")
            c.add_argument("second")
    args = a.parse_args()
    url = "http://127.0.0.1:" + str(args.port)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    if args.mode == "list":
        return call("/api/projects")
    if args.mode == "new":
        return call("/api/projects", "POST", {"title": args.title})
    path = "/api/" + urllib.parse.quote(args.key, safe="")
    if args.mode == "get":
        return call(path)
    if args.mode in ("prompt", "shoot"):
        return call(path + "/brief")[args.mode]
    if args.mode == "apply":
        patch = json.loads(args.json_file.read_text(encoding="utf-8"))
        project = call(path)
        if "rev" not in patch or patch["rev"] != project["rev"]:
            raise SystemExit(
                "Include the current rev in the JSON. Re-read before editing."
            )
        allowed = {
            "rev",
            "title",
            "product",
            "audience",
            "action",
            "problem",
            "look",
            "disclosure",
            "evidence",
            "beats",
            "music",
            "voice",
            "style",
            "position",
            "bed",
            "references",
        }
        if not set(patch) <= allowed:
            raise SystemExit("Only supply editable fields. See the skill instructions.")
        for key, row in patch.pop("beats", {}).items():
            if key not in project["beats"] or not set(row) <= set(
                project["beats"][key]
            ):
                raise SystemExit("Unknown beat or beat field.")
            project["beats"][key].update(row)
        return call(path, "PUT", {**project, **patch})
    if args.mode == "upload":
        if not args.file.is_file() or args.file.stat().st_size > 256 * 1024 * 1024:
            raise SystemExit("Choose a local file under 256 MiB.")
        params = urllib.parse.urlencode(
            {"name": args.file.name, "role": "ref" if args.reference else "take"}
        )
        return call(path + "/upload?" + params, "POST", args.file.read_bytes(), True)[
            "asset"
        ]
    if args.mode == "compare":
        return call(path + "/compare/" + args.first + "/" + args.second)
    p = call(path)
    job = call(
        path + "/render",
        "POST",
        dict(rev=p["rev"], variants=args.variants, width=args.width),
    )
    last = ""
    while True:
        state = call("/api/jobs/" + job["id"])
        if state["status"] != last:
            print(state["status"], file=sys.stderr)
            last = state["status"]
        if state["done"]:
            if state.get("error"):
                raise SystemExit(state["error"])
            for record in state["files"]:
                record["video"] = (
                    url + "/files/" + p["id"] + "/exports/" + record["id"] + "/ad.mp4"
                )
            return state["files"]
        time.sleep(1)


if __name__ == "__main__":
    result = main()
    print(
        result
        if isinstance(result, str)
        else json.dumps(result, indent=2, ensure_ascii=False)
    )
