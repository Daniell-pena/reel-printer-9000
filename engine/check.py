"""Reviews a finished video and lists the seconds that look or sound wrong. It changes nothing.

    python engine/check.py my-reel/script.json                 (reads out/my-reel.mp4)
    python engine/check.py my-reel/script.json --video x.mp4

Voice (transcribes the mp4): extra, missing or repeated words against the script, pauses over 0.35 s,
    the same bit of sound played twice in a row, sentences that start cut off.
Picture: frames that flash and come back, jumps between takes on the person, sudden changes of light or colour.
"""
import argparse, difflib, json, pathlib, re, subprocess, sys, unicodedata

import numpy as np

import config
from config import CFG
from listen import listen

SR, FPS = 16000, 30


def norm(x):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", x.lower()).encode("ascii", "ignore").decode())


def check_words(G, W, level, found):
    misheard = {norm(k): norm(v) for k, v in (G.get("misheard") or {}).items()}
    n2 = lambda x: misheard.get(norm(x), norm(x))
    A = [n2(x) for s in G["scenes"] for x in s["say"].split()]
    B = [n2(x["w"]) for x in W]
    text = lambda j1, j2: " ".join(x["w"] for x in W[j1:j2])
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        said, heard = " ".join(A[i1:i2]), " ".join(B[j1:j2])
        if op == "replace" and (said.replace(" ", "") == heard.replace(" ", "")
                                or j2 - j1 == i2 - i1 and difflib.SequenceMatcher(None, said, heard).ratio() >= .8):
            continue    # one letter heard differently is not an extra word
        if op in ("insert", "replace"):
            found.append((W[j1]["s"], f"voice: extra '{text(j1, j2)}'" + (f" instead of '{said}'" if op == "replace" else "")))
        if op == "delete":
            found.append((W[min(j1, len(W) - 1)]["s"], f"voice: missing '{said}'"))
    for k in range(1, len(W)):
        if B[k] == B[k - 1] and len(B[k]) > 1:
            found.append((W[k]["s"], f"voice: repeated word '{W[k]['w']}'"))
        if k > 2 and B[k - 1:k + 1] == B[k - 3:k - 1]:
            found.append((W[k - 1]["s"], f"voice: repeated phrase '{text(k - 1, k + 1)}'"))
        gap = W[k]["s"] - W[k - 1]["e"]
        if gap > .35:
            found.append((W[k - 1]["e"], f"voice: pause of {gap:.2f} s"))
    db = 20 * np.log10(np.sqrt(np.convolve(level ** 2, np.ones(160) / 160, "same")[::160]) + 1e-6)   # every 10 ms
    loud = np.percentile(db[db > -50], 80) if (db > -50).any() else -20
    for k, x in enumerate(W):
        if k and x["s"] - W[k - 1]["e"] > .25:
            i = int(x["s"] * 100)
            before = db[max(0, i - 6):max(1, i - 2)]
            if len(before) and before.max() > loud - 4:
                found.append((x["s"], f"voice: the start may be cut off '{x['w']}'"))


def check_repeats(au, found):
    """The same 0.12 s of sound again, 0.06 to 0.6 s later."""
    nf, hop, L = 512, 160, 12
    fr = np.lib.stride_tricks.sliding_window_view(au, nf)[::hop] * np.hanning(nf)
    S = np.log(np.abs(np.fft.rfft(fr))[:, 4:200] + 1e-4)
    S -= S.mean(1, keepdims=True)
    en = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-6)
    for i in range(60, len(S) - L, 2):
        if en[i:i + L].mean() < en.max() - 25:
            continue
        x = S[i:i + L].ravel()
        x = (x - x.mean()) / x.std()
        best = (0, 0)
        for g in range(6, 60):
            y = S[i - g:i - g + L].ravel()
            best = max(best, (float((x * (y - y.mean()) / y.std()).mean()), g))
        if best[0] > .92:
            found.append((i / 100, f"audio: same sound as {best[1] / 100:.2f} s before (match {best[0]:.2f})"))


def check_picture(video, scenes, found):
    w, h = 135, 240
    raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", str(video), "-vf", f"scale={w}:{h}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8)
    F = F[:len(F) // (w * h * 3) * (w * h * 3)].reshape(-1, h, w, 3)
    n, low = len(F), F[:, int(1020 / 1920 * h):].astype(np.int16)      # the person is in the lower part
    d = lambda i, j: np.abs(low[i] - low[j]).mean()
    cuts = {int(np.ceil(s["start"] * FPS)) for s in scenes}
    face = lambda i: any(s.get("face") and s["start"] <= i / FPS < s["end"] for s in scenes)
    light, colour = F.mean((1, 2, 3)), F.mean((1, 2))
    dd = np.array([d(i, i - 1) for i in range(1, n)])
    for i in range(2, n - 2):
        if any(-2 <= i - c <= 9 for c in cuts):
            continue
        for m in (1, 2):
            if i + m < n and dd[i - 1] > 6 and dd[i + m - 1] > 6 and d(i - 1, i + m) < dd[i - 1] * .45:
                found.append((i / FPS, f"picture: {m} frame(s) that flash and come back"))
        if abs(light[i] - light[i - 1]) > 12 and abs(light[i] - light[i + 1]) > 12:
            found.append((i / FPS, f"picture: sudden light change ({light[i] - light[i - 1]:+.0f})"))
        elif np.abs(colour[i] - colour[i - 1]).max() > 14 and np.abs(colour[i] - colour[i + 1]).max() > 14:
            found.append((i / FPS, "picture: sudden colour change"))
    for i in range(3, n - 3):
        if face(i) and not any(0 <= i - c <= 7 for c in cuts):
            near = np.median(np.r_[dd[max(0, i - 6):i - 2], dd[i + 1:i + 5]])
            if dd[i - 1] > max(5, near * 4):
                found.append((i / FPS, "picture: jump between takes on the person"))
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("--video")
    a = ap.parse_args()
    config.need_ffmpeg()
    f = pathlib.Path(a.script)
    f = f / "script.json" if f.is_dir() else f
    G = json.loads(f.read_text(encoding="utf-8"))
    G.setdefault("id", f.resolve().parent.name)
    video = pathlib.Path(a.video or pathlib.Path(CFG["out_dir"]) / (G["id"] + ".mp4"))
    if not video.exists():
        sys.exit(f"{video} does not exist. Render it first with engine/make.py")
    data = pathlib.Path(CFG["work_dir"]) / G["id"] / "data.json"
    scenes = json.loads(data.read_text(encoding="utf-8"))[0] if data.exists() else []
    if not scenes:
        print("No timing data for this video: the picture check will also flag the normal scene cuts")
    au = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                      capture_output=True, check=True).stdout, np.float32)
    found, W = [], listen(video, G.get("language"))
    if not W:
        sys.exit("No speech found in the video")
    print("heard:", " ".join(x["w"] for x in W))
    check_words(G, W, au, found)
    check_repeats(au, found)
    n = check_picture(video, scenes, found)
    found.sort()
    out = []
    for t, q in found:
        if not out or q.split("(")[0] != out[-1][1].split("(")[0] or t - out[-1][0] > .3:
            out.append((t, q))
    print(f"\n{video.name}: {n / FPS:.1f} s, {n} frames")
    for t, q in out:
        print(f"  {t:6.2f} s  {q}")
    print(f"LOOK AT: {len(out)} thing(s)" if out else "CLEAN: nothing strange found")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
