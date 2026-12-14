"""Cuts the person out of the clean take. Called by make.py: cutout.py clean.mov workfolder "a-b,a-b"
Frames the shot from the original size and saves take.mp4 (1080x900) and masks.npz (320x320 per frame)."""
import json, os, pathlib, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from config import CFG

FILL = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
TONEMAP = (",zscale=t=linear:npl=200,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
MEAN = np.array([.485, .456, .406], np.float32)
STD = np.array([.229, .224, .225], np.float32)
LOCK = threading.Lock()
net = None


def open_model():
    """Uses the graphics card when the installed onnxruntime supports it, otherwise the processor."""
    import onnxruntime as ort
    if not os.path.isfile(CFG["model"]):
        sys.exit(f"the cutout model is missing: {CFG['model']}\nrun: python scripts/setup.py --model")
    so = ort.SessionOptions()
    so.log_severity_level = 3
    so.intra_op_num_threads = min(12, os.cpu_count() or 4)
    so.add_session_config_entry("session.intra_op.allow_spinning", "0")
    have = ort.get_available_providers()
    use = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider", "CPUExecutionProvider") if p in have]
    return ort.InferenceSession(CFG["model"], so, providers=use)


def mask(x):
    global net
    x = x.astype(np.float32)
    x = ((x / max(x.max(), 1) - MEAN) / STD).transpose(2, 0, 1)[None].astype(np.float32)
    with LOCK:
        net = net or open_model()
        m = net.run(None, {net.get_inputs()[0].name: x})[0][0, 0]
    return (m - m.min()) / (m.max() - m.min() + 1e-6)


def small_frames(src, vf):
    p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-i", src, "-vf", vf + ",scale=320:320", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    size = 320 * 320 * 3
    while len(b := p.stdout.read(size)) == size:
        yield np.frombuffer(b, np.uint8).reshape(320, 320, 3)


def main(clip, w, ranges):
    ranges = [tuple(map(float, x.split("-"))) for x in ranges.split(",")]
    jumps = json.load(open(pathlib.Path(w) / "cuts.json"))
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer", "-of", "json", clip],
                       capture_output=True, text=True, check=True)
    hdr = json.loads(p.stdout)["streams"][0].get("color_transfer") in ("arib-std-b67", "smpte2084")

    # 1. where the head is: one frame per second, 12 at most
    fr = list(small_frames(clip, "fps=1," + FILL))
    fr = fr[::max(1, len(fr) // 12)][:12]
    sm = np.median(np.stack([mask(x) for x in fr]), 0) > .5
    rows = np.where(sm.sum(1) > 10)[0]
    if not len(rows):
        sys.exit("no person was found in the recording")
    r0 = rows[0]
    top = r0 / 320 * 1920
    hw = np.median([sm[y].sum() for y in range(r0 + 12, min(r0 + 36, 320))]) / 320 * 1080
    cx = np.median(np.concatenate([np.where(sm[y])[0] for y in range(r0 + 5, min(r0 + 36, 320))])) / 320 * 1080
    k = float(np.clip(320 / max(hw, 60), 1, 2.2))
    k = max(k, min(2.2, 540 / max(min(cx, 1080 - cx), 250)))
    Wz, Hz = int(1080 * k) // 2 * 2, int(1920 * k) // 2 * 2
    X, Y = int(np.clip(cx * k - 540, 0, Wz - 1080)), int(np.clip(top * k - 60, 0, Hz - 900))

    body = ThreadPoolExecutor(1).submit(lambda: list(small_frames(clip, "fps=10," + FILL)))
    take = os.path.join(w, "take.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-vf",
                    f"fps=30,scale={Wz}:{Hz}:force_original_aspect_ratio=increase:flags=lanczos,crop={Wz}:{Hz},crop=1080:900:{X}:{Y}"
                    + (TONEMAP if hdr else ",format=yuv420p"), "-an", "-c:v", "libx264", "-crf", "8", "-preset", "veryfast",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", take], check=True)

    # 2. a mask every two frames where the person is on screen, and every frame next to a jump between takes
    fr, full = list(small_frames(take, "null")), body.result()
    n = len(fr)
    idx = sorted({*range(0, n, 2), *(c + d for c in jumps for d in (-1, 0, 1) if 0 <= c + d < n)})
    idx = [i for i in idx if any(a - .15 <= i / 30 <= b + .15 for a, b in ranges)]

    def body_frame(i):                  # whole-body frame (10 per second) from the same take as frame i
        q = i // 3
        c = [c for c in jumps if q * 3 < c <= i]
        return min((c[-1] + 2) // 3 if c else q, len(full) - 1)

    def whole(q):                       # second opinion with the whole body: removes chairs and curtains next to the head
        m = mask(full[q])
        yy = ((np.arange(320) + .5) * 900 / 320 + Y) / k / 1920 * 320
        xx = ((np.arange(320) + .5) * 1080 / 320 + X) / k / 1080 * 320
        m = m[np.clip(yy.astype(int), 0, 319)][:, np.clip(xx.astype(int), 0, 319)]
        for _ in range(5):
            m = np.maximum.reduce([m, np.roll(m, 1, 0), np.roll(m, -1, 0), np.roll(m, 1, 1), np.roll(m, -1, 1)])
        return m

    qs = sorted({body_frame(i) for i in idx})
    with ThreadPoolExecutor(3) as ex:
        head = list(ex.map(lambda i: mask(fr[i]), idx))
        whole_by = dict(zip(qs, ex.map(whole, qs)))
    d = {i: np.minimum(r, whole_by[body_frame(i)]) for i, r in zip(idx, head)}
    M = np.zeros((n, 320, 320), np.uint8)
    for i in range(n):
        if i in d:
            m = d[i]
        elif i - 1 in d and i + 1 in d and i not in jumps and i + 1 not in jumps:
            m = (d[i - 1] + d[i + 1]) / 2
        elif i + 1 in d and i in jumps:
            m = d[i + 1]
        elif i - 1 in d:
            m = d[i - 1]
        else:
            continue
        M[i] = (m * 255).astype(np.uint8)
    np.savez_compressed(os.path.join(w, "masks.npz"), M=M)
    print(f"cutout: {n} frames, {len(idx)} masks")


if __name__ == "__main__":
    main(*sys.argv[1:4])
