"""Lists what is said in every clip of a folder, so you can choose the good takes. Each clip is transcribed once.

    python engine/takes.py my-reel/clips [--language en] [--full]
"""
import argparse, json, pathlib, sys

import config
from config import CFG
from listen import listen

VIDEO = {".mov", ".mp4", ".m4v", ".mkv", ".webm"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--language")
    ap.add_argument("--full", action="store_true", help="print the whole text of long clips")
    a = ap.parse_args()
    config.need_ffmpeg()
    clips = sorted(p for p in pathlib.Path(a.folder).iterdir() if p.suffix.lower() in VIDEO)
    if not clips:
        sys.exit(f"No video clips in {a.folder}")
    saved = pathlib.Path(CFG["work_dir"]) / "takes"
    saved.mkdir(parents=True, exist_ok=True)
    for f in clips:
        j = saved / f"{f.stem}-{f.stat().st_size}-{a.language or CFG['language']}.json"
        if not j.exists():
            j.write_text(json.dumps(listen(f, a.language), ensure_ascii=False), encoding="utf-8")
        W = json.loads(j.read_text(encoding="utf-8"))
        t = " ".join(x["w"] for x in W)
        if len(t) > 260 and not a.full:
            t = t[:130] + " ... " + t[-110:]
        print(f"{f.name} {W[-1]['e'] if W else 0:.0f}s: {t}", flush=True)


if __name__ == "__main__":
    main()
