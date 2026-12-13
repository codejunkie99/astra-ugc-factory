import argparse
import shutil
import threading
import webbrowser
from .server import create_app


def main():
    parser = argparse.ArgumentParser(description="Astra UGC Factory")
    parser.add_argument("--port", type=int, default=7823)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    for program in ("ffmpeg", "ffprobe"):
        if not shutil.which(program):
            parser.error(f"Install {program} before opening the studio.")
    app = create_app()
    if args.open:
        threading.Timer(
            1, webbrowser.open, args=[f"http://127.0.0.1:{args.port}"]
        ).start()
    app.run(
        host="127.0.0.1", port=args.port, debug=False, use_reloader=False, threaded=True
    )


if __name__ == "__main__":
    main()
