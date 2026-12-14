"""Gets everything ready. Run it once, from the folder where you keep your reels.

    python scripts/setup.py                          packages, ffmpeg and browser
    python scripts/setup.py --handle @you --language es
    python scripts/setup.py --model                  also the cutout model (176 MB), needed to put a person on screen

It creates .venv and config.json in the current folder. Needs nothing but Python."""
import argparse, hashlib, json, os, pathlib, platform, shutil, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODEL_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx"
MODEL_MD5 = "c09ddc2e0104f800e3e1bb4652583d1f"
FFMPEG = {"Windows": "winget install Gyan.FFmpeg", "Darwin": "brew install ffmpeg"}.get(platform.system(), "sudo apt install ffmpeg")


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def get_model(path):
    if path.is_file() and md5(path) == MODEL_MD5:
        return print("cutout model: ready")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    print("cutout model: downloading 176 MB")
    urllib.request.urlretrieve(MODEL_URL, part)
    if md5(part) != MODEL_MD5:
        part.unlink()
        sys.exit("the model did not download correctly, run this again")
    part.replace(path)
    print("cutout model: ready")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--handle", help="the small tag on top of the video")
    a.add_argument("--language", help="language of your voice: en, es, pt...")
    a.add_argument("--ffmpeg-dir", help="folder with ffmpeg and ffprobe, if they are not on PATH")
    a.add_argument("--model", action="store_true", help="download the cutout model")
    a = a.parse_args()
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 or newer is needed")

    here = pathlib.Path.cwd()
    py = here / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not py.exists():
        print("creating .venv")
        subprocess.run([sys.executable, "-m", "venv", here / ".venv"], check=True)
    print("installing packages, the first time takes a few minutes")
    subprocess.run([py, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", ROOT / "requirements.txt"], check=True)

    cfg = here / "config.json"
    if cfg.exists():
        c = json.loads(cfg.read_text(encoding="utf-8"))
    else:
        c = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8"))
    for k in ("handle", "language", "ffmpeg_dir"):
        if getattr(a, k):
            c[k] = getattr(a, k)

    # browser: installed Chrome, then Edge, then the one Playwright downloads
    test = ("import sys; from playwright.sync_api import sync_playwright as P\n"
            "with P() as p: p.chromium.launch(channel=sys.argv[1] or None).close()")
    works = lambda ch: subprocess.run([py, "-c", test, ch], capture_output=True).returncode == 0
    ch = next((x for x in dict.fromkeys([c["browser_channel"], "chrome", "msedge", ""]) if works(x)), None)
    if ch is None:
        print("no Chrome or Edge found, downloading Chromium")
        subprocess.run([py, "-m", "playwright", "install", "chromium"], check=True)
        ch = ""
    c["browser_channel"] = ch
    cfg.write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("browser:", ch or "chromium")
    print("settings:", cfg)

    if a.model:
        get_model(pathlib.Path(os.environ.get("REEL_MODEL") or c.get("model") or
                               pathlib.Path.home() / ".cache" / "reel-printer-9000" / "u2net_human_seg.onnx"))
    ff = os.environ.get("FFMPEG_DIR") or c.get("ffmpeg_dir") or None
    missing = [x for x in ("ffmpeg", "ffprobe") if not (shutil.which(x, path=ff) if ff else shutil.which(x))]
    if missing:
        sys.exit(f"MISSING: {' and '.join(missing)}. Install it with: {FFMPEG}\nThen open a new terminal and run this again.")
    print("ffmpeg: ready")
    def show(p):
        """Short when the engine is in this folder, full and in quotes when it is somewhere else."""
        return str(p.relative_to(here)) if p.is_relative_to(here) else f'"{p}"'

    print(f"\nALL SET. Try the example:\n  {show(py)} {show(ROOT / 'engine' / 'make.py')} {show(ROOT / 'examples' / 'four-questions')}")


if __name__ == "__main__":
    main()
