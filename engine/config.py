"""Settings. Every machine-specific value lives in config.json or in environment variables, never in the code."""
import json, os, pathlib, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
SOUNDS = ROOT / "sounds"
MODEL = pathlib.Path.home() / ".cache" / "reel-printer-9000" / "u2net_human_seg.onnx"
DEFAULTS = {
    "handle": "@yourname",        # small tag drawn on top of every scene
    "language": "en",             # language of the voice, for Whisper
    "whisper_model": "small",
    "browser_channel": "chrome",  # "chrome", "msedge" or "" (Chromium installed by Playwright)
    "ffmpeg_dir": "",             # folder with ffmpeg and ffprobe, only if they are not on PATH
    "model": "",                  # path to u2net_human_seg.onnx; empty = where scripts/setup.py --model puts it
    "workers": 0,                 # 0 = automatic
    "work_dir": "work",           # relative to the folder you run from
    "out_dir": "out",
}


def load():
    c = dict(DEFAULTS)
    for p in (ROOT / "config.json", pathlib.Path.cwd() / "config.json"):
        if p.exists():
            c.update(json.loads(p.read_text(encoding="utf-8")))
    c["model"] = os.environ.get("REEL_MODEL") or c["model"] or str(MODEL)
    c["ffmpeg_dir"] = os.environ.get("FFMPEG_DIR") or c["ffmpeg_dir"]
    return c


CFG = load()
if CFG["ffmpeg_dir"]:
    os.environ["PATH"] = CFG["ffmpeg_dir"] + os.pathsep + os.environ["PATH"]
for s in (sys.stdout, sys.stderr):
    try:
        s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def need_ffmpeg():
    for x in ("ffmpeg", "ffprobe"):
        if not shutil.which(x):
            sys.exit(f"{x} was not found. Install ffmpeg or set ffmpeg_dir in config.json.")


def workers(limit=14):
    return CFG["workers"] or max(1, min(limit, (os.cpu_count() or 4) - 2))


def launch(pw):
    """Open the browser that draws the graphics."""
    ch = CFG["browser_channel"]
    return pw.chromium.launch(channel=ch) if ch else pw.chromium.launch()
