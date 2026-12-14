"""Draws one piece of the video: graphics from the template, the person on top, then x264.
make.py runs many of these in parallel. The person never zooms, never moves and is never covered."""
import atexit, base64, json, os, pathlib, subprocess, time
import cv2
import numpy as np
from config import TEMPLATES, launch

cv2.setNumThreads(2)
W, H = 1080, 1920
Y0, HH = 1020, 900                        # the person lives in a 1080x900 strip that starts at y=1020
CX0, CX1, CY = 100, 980, 1370 - Y0        # the wall window behind the person
HEAD_TOP = 142                            # the top of the head always lands here, in every video
BLUE = (255, 150, 123)                    # BGR
CURSOR = cv2.imread(str(TEMPLATES / "img/cursor.png"), -1).astype(np.float32)
KERNEL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
page = cdp = work = pw = browser = masks = None
face_ranges, shift, full_window = [], None, None


def open_page(folder):
    """Load the template once per process and warm up images and fonts."""
    global page, cdp, work, face_ranges, masks, pw, browser, shift
    work, masks, shift = pathlib.Path(folder), None, None
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    browser = launch(pw)
    page = browser.new_page(viewport={"width": W, "height": H})

    def log(e):
        with open(work / "errors.txt", "a", encoding="utf-8") as f:
            f.write(str(e) + "\n")
    page.on("pageerror", log)
    page.goto((TEMPLATES / "reel.html").as_uri())
    scenes, words, cfg = json.load(open(work / "data.json", encoding="utf-8"))
    face_ranges = [(s["start"], s["end"], s.get("t0", 0), s.get("t1", 10**9)) for s in scenes if s["face"]]
    page.evaluate("([s,w,g])=>load(s,w,g)", [scenes, words, cfg])
    page.evaluate("()=>{seek(0);return Promise.all([...document.images].map(i=>i.decode().catch(()=>{throw new Error('image not found: '+i.src)})))}")
    for s in scenes:
        page.evaluate("t=>seek(t)", (s["start"] + s["end"]) / 2)
        page.wait_for_timeout(60)
    page.evaluate("document.fonts.ready.then(()=>1)")
    page.wait_for_timeout(150)
    cdp = page.context.new_cdp_session(page)
    atexit.register(close)


def close():
    try:
        browser.close()
        pw.stop()
    except Exception:
        pass


def shot(i):
    page.evaluate("t=>seek(t)", i / 30)
    b = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 96, "optimizeForSpeed": True})["data"]
    return cv2.imdecode(np.frombuffer(base64.b64decode(b), np.uint8), 1)


# ---------- the person ----------
def measure_height():
    """How far to shift the take so the head lands at HEAD_TOP. Measured once per video."""
    global shift
    tops = []
    for m in masks[::max(1, len(masks) // 80)]:
        r = np.where((m > 128).sum(1) > 8)[0]
        if len(r):
            tops.append(r[0] * HH / m.shape[0])
    shift = int(np.clip(HEAD_TOP - np.median(tops), -80, 160)) if tops else 0


def place(frame, m):
    if not shift:
        return frame, m
    M = np.float32([[1, 0, 0], [0, 1, shift]])
    return (cv2.warpAffine(frame, M, (W, HH), borderMode=cv2.BORDER_REPLICATE),
            cv2.warpAffine(m, M, (W, HH), borderMode=cv2.BORDER_CONSTANT, borderValue=0))


def skin(f, m):
    """Natural filter: softens only skin and gives some pore texture back."""
    yc = cv2.cvtColor(f, cv2.COLOR_BGR2YCrCb)
    y, cr, cb = [yc[..., k].astype(np.float32) for k in range(3)]
    k = ((cr > 136) & (cr < 178) & (cb > 84) & (cb < 130) & (y > 70)).astype(np.float32)
    x = f.astype(np.float32)
    s = cv2.ximgproc.guidedFilter(f, x, 7, 11**2)
    d = np.abs(x - s).max(2)
    k = cv2.GaussianBlur(cv2.erode(k, np.ones((3, 3))), (0, 0), 4) * np.clip(1 - (d - 14) / 14, 0, 1) * m
    k = cv2.GaussianBlur(k, (0, 0), 1.2)[..., None] * .6
    return np.clip(x * (1 - k) + s * k, 0, 255).astype(np.uint8)


def hair(f, m, y0=380):
    """Dark hair on a light wall: cut by brightness, strand by strand. Falls back to the model mask."""
    m0 = m.copy()
    c = f[:y0].astype(np.float32)
    lum, mm = c.mean(2), m[:y0]
    near = cv2.dilate((mm > .5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (91, 91)))
    wall_px = (cv2.dilate((mm > .1).astype(np.uint8), np.ones((61, 61))) == 0) & (lum > 110)
    if near.sum() < 500 or wall_px.sum() < 5000:
        return m0, f.astype(np.float32)
    q = cv2.resize(wall_px.astype(np.float32), (270, 95), interpolation=cv2.INTER_AREA)
    v = cv2.resize(c * wall_px[..., None], (270, 95), interpolation=cv2.INTER_AREA)
    wall = cv2.resize(cv2.GaussianBlur(v, (0, 0), 25) / (cv2.GaussianBlur(q, (0, 0), 25)[..., None] + 1e-4), (W, y0))
    r = lum / np.maximum(wall.mean(2), 1)
    k = np.clip((.86 - r) / (.86 - .42), 0, 1) * cv2.GaussianBlur(near.astype(np.float32), (0, 0), 5)
    core = cv2.erode((mm > .95).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    core = cv2.GaussianBlur(core, (0, 0), 4)
    al = np.maximum(k, core)
    _, lab, st, _ = cv2.connectedComponentsWithStats((al > .15).astype(np.uint8))
    if len(st) > 1:
        al *= (lab == 1 + st[1:, 4].argmax())
    al = np.maximum(al, np.clip((mm - .5) / .3, 0, 1))      # inside the face nothing turns transparent
    fg = np.clip((c - (1 - al[..., None]) * wall) / np.maximum(al[..., None], .12), 0, 255)
    fg = np.where(al[..., None] > .98, c, fg)
    fg = np.where((al[..., None] < .98) & (core[..., None] < .3), np.minimum(fg, c), fg)
    m0[:y0] = al
    p = f.astype(np.float32)
    p[:y0] = fg
    return m0, p


def refine(frame, mk, prev):
    """Small model mask -> full size, snapped to the real edges and smoothed over time."""
    m = cv2.resize(mk, (W, HH), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
    g = cv2.resize(frame, (W // 2, HH // 2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    m = cv2.ximgproc.guidedFilter(g, cv2.resize(m, (W // 2, HH // 2)), 7, 2e-4)
    m = np.clip((cv2.resize(m, (W, HH), interpolation=cv2.INTER_LINEAR) - .56) / .34, 0, 1)
    return m if prev is None else .7 * m + .3 * prev


def fill_holes(m):
    """Fill closed holes of the mask (eyes, glasses, shine)."""
    yc = min(HH, 1350 - Y0 + 60)
    inv = (1 - (m[:yc] > .5).astype(np.uint8)).copy()
    ff = np.zeros((yc + 2, W + 2), np.uint8)
    for x in (0, W - 1):
        if inv[0, x]:
            cv2.floodFill(inv, ff, (x, 0), 2)
    holes = (inv == 1).astype(np.float32)
    if not holes.any():
        return m
    m = m.copy()
    m[:yc] = np.maximum(m[:yc], cv2.GaussianBlur(holes, (0, 0), 1.5))
    return m


# ---------- the window behind the person ----------
def outline(im, x0, y0, x1, y1, r, col, th):
    S = 8
    p = lambda a, b: (int(a * S), int(b * S))
    cv2.line(im, p(x0, y1), p(x0, y0 + r), col, th, cv2.LINE_AA, 3)
    cv2.line(im, p(x0 + r, y0), p(x1 - r, y0), col, th, cv2.LINE_AA, 3)
    cv2.line(im, p(x1, y0 + r), p(x1, y1), col, th, cv2.LINE_AA, 3)
    cv2.ellipse(im, p(x0 + r, y0 + r), p(r, r), 0, 180, 270, col, th, cv2.LINE_AA, 3)
    cv2.ellipse(im, p(x1 - r, y0 + r), p(r, r), 0, 270, 360, col, th, cv2.LINE_AA, 3)


def window(u, opening):
    """In the first scene the window opens from the bottom left, dragged by the mouse."""
    p = 1.0
    if opening:
        p = .05 + .95 * (1 - (1 - min(1, max(0, (u - .04) / .46)))**3)
    x1, y0, S = CX0 + (CX1 - CX0) * p, HH - (HH - CY) * p, 2
    r = min(36, (x1 - CX0) / 2 - 1, (HH - y0) / 2 + 8)
    c = np.zeros((HH * S, W * S), np.uint8)
    R, a, b, d = int(r * S), int(CX0 * S), int(x1 * S), int(y0 * S)
    cv2.rectangle(c, (a + R, d), (b - R, HH * S), 255, -1)
    cv2.rectangle(c, (a, d + R), (b, HH * S), 255, -1)
    for x in (a + R, b - R):
        cv2.circle(c, (x, d + R), R, 255, -1)
    return (cv2.resize(c, (W, HH), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)[..., None], x1, y0, r


def person(f, f0, m, u, first):
    """Paint the take and the person over the graphics frame f."""
    global full_window
    f0, m = place(f0, m)
    top = 380
    f0 = skin(f0, m)
    img = f0.astype(np.float32)
    solid = cv2.erode((m > .97).astype(np.float32), KERNEL, iterations=2)   # clean the wall colour off the edge
    w1 = cv2.GaussianBlur(solid, (0, 0), 7)
    fg = cv2.GaussianBlur(img * solid[..., None], (0, 0), 7) / (w1[..., None] + 1e-4)
    mix = np.clip((w1 - .02) * 8, 0, 1) * (1 - cv2.GaussianBlur(solid, (0, 0), 1.5))
    per = img * (1 - mix[..., None]) + fg * mix[..., None]
    m, per2 = hair(f0, m, top)
    per = np.concatenate([per2[:top], per[top:]])
    m = fill_holes(m)
    if first and u < .6:
        card, x1, y0, r = window(u, True)
    else:
        if full_window is None:
            full_window = window(9, False)
        card, x1, y0, r = full_window
    b = f[Y0:].copy()
    outline(b, CX0 - 10, y0 - 10, x1 + 10, HH + 30, r + 10, BLUE, 6)
    mid = (CX0 + x1) / 2
    for hx, hy in ((CX0 - 10, y0 + r), (CX0 + r, y0 - 10), (mid - 330, y0 - 10), (mid + 330, y0 - 10), (x1 - r, y0 - 10),
                   (x1 + 10, y0 + r), (CX0 - 10, (y0 + HH) / 2 + 40), (x1 + 10, (y0 + HH) / 2 + 40)):
        if CX0 - 20 < hx < x1 + 20:
            q = (int(hx), int(hy))
            cv2.rectangle(b, (q[0] - 8, q[1] - 8), (q[0] + 8, q[1] + 8), (255, 255, 255), -1)
            cv2.rectangle(b, (q[0] - 8, q[1] - 8), (q[0] + 8, q[1] + 8), BLUE, 4)
    o = b.astype(np.float32)
    o = o * (1 - card) + img * card
    if first and u < 1.0:
        al = min(1, max(0, (1.0 - u) / .25))
        x, y = int(x1 - 4), int(y0 - 4)
        h, w = CURSOR.shape[:2]
        y2, x2 = min(HH, y + h), min(W, x + w)
        k = CURSOR[:y2 - y, :x2 - x, 3:] / 255 * al
        o[y:y2, x:x2] = o[y:y2, x:x2] * (1 - k) + CURSOR[:y2 - y, :x2 - x, :3] * k
    a = m[..., None] if first and u < 1.0 else m[..., None] * (1 - card)
    f[Y0:] = np.clip(o * (1 - a) + per * a, 0, 255).astype(np.uint8)


def take(i0):
    ss = ["-ss", f"{(i0 - .5) / 30:.5f}"] if i0 > 0 else []
    p = subprocess.Popen(["ffmpeg", "-v", "quiet", *ss, "-threads", "2", "-i", str(work / "take.mp4"),
                          "-vf", "scale=in_color_matrix=bt709:in_range=tv:out_range=pc", "-fps_mode", "passthrough",
                          "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, bufsize=W * HH * 3)
    last = None
    while True:
        b = p.stdout.read(W * HH * 3)
        if len(b) == W * HH * 3:
            last = np.frombuffer(b, np.uint8).reshape(HH, W, 3)
        if last is None:
            raise RuntimeError(f"the take does not reach frame {i0}")
        yield last


def frames(i0, i1):
    """Finished frames i0..i1-1. Every change of scene is a hard cut."""
    global masks
    at = lambda i: next((x for x in face_ranges if x[0] <= i / 30 < x[1] - .001), None)
    src = prev = None
    nxt = 0
    for i in range(i0, i1):
        r = at(i)
        f = shot(i)
        if r is None:
            prev = None
            yield f
            continue
        a = r[0]
        q = min(max(i, r[2]), r[3] - 1)     # outside the good take the frame stays frozen
        if src is None:
            while not (work / "take.ok").exists():
                if (work / "take.failed").exists():
                    raise RuntimeError("cutout.py failed")
                time.sleep(.2)
            if masks is None:
                masks = np.load(work / "masks.npy", mmap_mode="r")
            if shift is None:
                measure_height()
            j = q
            while j > 0 and j > q - 12 and at(j - 1) is not None and j - 1 >= r[2]:
                j -= 1                       # warm up the mask smoothing, never with the neighbour take
            src = take(j)
            for k in range(j, q):
                prev = refine(next(src), masks[min(k, len(masks) - 1)], prev)
            nxt = q
        if q >= nxt:
            while nxt < q:
                next(src)
                nxt += 1
            f0 = next(src)
            nxt += 1
        prev = refine(f0, masks[min(q, len(masks) - 1)], prev)
        person(f, f0, prev, i / 30 - a, a == 0)
        yield f


def piece(args):
    i0, i1, out = args
    tmp = out + ".tmp.mp4"
    e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-threads", "3",
                          "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", tmp], stdin=subprocess.PIPE)
    for f in frames(i0, i1):
        e.stdin.write(f.tobytes())
    e.stdin.close()
    if e.wait():
        raise RuntimeError("could not encode " + out)
    os.replace(tmp, out)
    return out


def still(args):
    i, out = args
    cv2.imwrite(out, next(frames(i, i + 1)))
    return out
