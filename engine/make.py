"""One command makes the whole reel: listen, clean the takes, time every scene to the voice, draw, mix and check.

    python engine/make.py my-reel/script.json                    -> out/my-reel.mp4 and a contact sheet
    python engine/make.py my-reel/script.json --sheet            -> only the contact sheet, in seconds
    python engine/make.py my-reel/script.json --clip a.mov b.mov --out my-reel.mp4

Work that did not change is never done twice. The script format is in docs/script-format.md."""
import argparse, difflib, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time, unicodedata
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
import render
from config import CFG, ROOT, SOUNDS, TEMPLATES, need_ffmpeg, workers

ENGINE = pathlib.Path(__file__).resolve().parent
FPS, SR = 30, 48000
VIDEO = (".mov", ".mp4", ".m4v", ".mkv", ".webm")
CLOCK = []
NUMBERS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
           "uno": "1", "dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "diez": "10", "veinticinco": "25"}
VOICE = ("highpass=f=85,equalizer=f=225:t=q:w=1:g=1.6,equalizer=f=3200:t=q:w=1.1:g=3,equalizer=f=8000:t=q:w=1:g=1.5,"
         "acompressor=threshold=-20dB:ratio=3.5:attack=6:release=120:makeup=4dB,alimiter=limit=0.95")


def norm(x):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", x.lower()).encode("ascii", "ignore").decode())


def word_key(script):
    """Compare words without accents or case, and with the words Whisper mishears in this video."""
    heard = {norm(k): norm(v) for k, v in script.get("misheard", {}).items()}
    return lambda x: {**NUMBERS, **heard}.get(norm(x), norm(x))


def ff(*x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, x)], check=True)


def audio(f, af=None):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), *(["-af", af] if af else []), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def key(*x):
    return hashlib.md5(json.dumps(x, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


def stamp(f):
    s = pathlib.Path(f).stat()
    return [str(f), s.st_size, int(s.st_mtime)]


def source(name):
    return (ENGINE / name).read_text(encoding="utf-8")


def tick(name):
    CLOCK.append((name, time.time()))


def concat_list(path, files):
    path.write_text("".join("file '" + str(f).replace("\\", "/").replace("'", "'\\''") + "'\n" for f in files), encoding="utf-8")
    return path


def is_video(f):
    return pathlib.Path(f).suffix.lower() in VIDEO


# ---------- 1. the script and the recording ----------
def load_script(path):
    path = pathlib.Path(path).resolve()
    if path.is_dir():
        path = path / "script.json"
    if not path.is_file():
        sys.exit(f"script not found: {path}")
    G = json.loads(path.read_text(encoding="utf-8"))
    G.setdefault("id", path.parent.name)
    files = []

    def links(v):                       # images are written relative to the script; the template needs full addresses
        if isinstance(v, dict):
            return {k: links(x) for k, x in v.items()}
        if isinstance(v, list):
            return [links(x) for x in v]
        if isinstance(v, str) and re.search(r"\.(png|jpe?g|webp|svg)$", v, re.I):
            f = path.parent / v
            if not f.is_file():
                sys.exit(f"image not found: {f}")
            files.append(f)
            return f.as_uri()
        return v

    for i, s in enumerate(G["scenes"]):
        s.setdefault("face", False)
        files.clear()
        s["visual"] = links(s.get("visual", {}))
        s["_images"] = [stamp(f) for f in files]
        if not s.get("say"):
            sys.exit(f"scene {i + 1} has no 'say'")
    return G, path.parent


def recording(G, base, given):
    if given:
        clips = [pathlib.Path(c).resolve() for c in given]
    else:
        v = G.get("voice") or G.get("clips") or []
        clips = [base / c for c in ([v] if isinstance(v, str) else v)]
    if not clips:
        sys.exit("no recording: pass --clip take.mov or set \"voice\" in the script")
    for c in clips:
        if not c.is_file():
            sys.exit(f"recording not found: {c}")
    if any(s["face"] for s in G["scenes"]) and not all(map(is_video, clips)):
        sys.exit("there are scenes with \"face\": true, so the recording must be a video")
    return [str(c) for c in clips]


def join(clips, w, k):
    """Several takes become one file. Each audio is fitted to the length of its own video, so words are never cut."""
    if len(clips) == 1:
        return clips[0]
    video = all(map(is_video, clips))
    out = w / f"joined-{k}.{'mov' if video else 'wav'}"
    if out.exists():
        return str(out)
    dur = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", c],
                                capture_output=True, text=True, check=True).stdout) for c in clips]
    fa = "".join(f"[{i + 1}:a]aresample=48000,apad,atrim=0:{d:.6f},asetpts=N/SR/TB[a{i}];" for i, d in enumerate(dur))
    fa += "".join(f"[a{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=0:a=1[a]"
    ins = [y for c in clips for y in ("-i", c)]
    if video:
        ff("-f", "concat", "-safe", 0, "-i", concat_list(w / "takes.txt", clips), *ins, "-filter_complex", fa,
           "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "pcm_s16le", out)
    else:
        fa = re.sub(r"\[(\d+):a\]", lambda m: f"[{int(m[1]) - 1}:a]", fa)
        ff(*ins, "-filter_complex", fa, "-map", "[a]", "-c:a", "pcm_s16le", out)
    return str(out)


# ---------- 2. timing: every scene starts on its own words ----------
def voice_end(voice, last, hp, drop):
    """When the last word really ends (Whisper is often late or early)."""
    q = audio(voice, f"highpass=f={hp},highpass=f={hp}")[int(last["s"] * SR):]
    h = 1200
    db = np.array([20 * np.log10(np.sqrt((q[k:k + h]**2).mean()) + 1e-6) for k in range(0, len(q) - h, h)])
    if not len(db):
        return last["e"]
    k = np.where(db > max(db.min() + 5, db.max() - drop))[0]
    return last["s"] + (k[-1] + 1) * .025 if len(k) else last["e"]


def timing(G, W, jumps, voice, n2):
    S = G["scenes"]
    A = [(n2(x), i, x) for i, s in enumerate(S) for x in s["say"].split()]
    sm = difflib.SequenceMatcher(None, [x[0] for x in A], [n2(x["w"]) for x in W], autojunk=False)
    at = {}
    for b in sm.get_matching_blocks():
        for j in range(b.size):
            at[b.a + j] = b.b + j
            W[b.b + j]["w"] = A[b.a + j][2]
    missing = [x[2] for j, x in enumerate(A) if j not in at]
    if missing:
        print("WARNING: in the script but not heard:", " ".join(missing))
    end = min(W[-1]["e"] + .3, max(voice_end(voice, W[-1], 200, 20), voice_end(voice, W[-1], 4000, 12)) + .03)
    st = []
    for i in range(len(S)):
        k = [at[j] for j, x in enumerate(A) if x[1] == i and j in at]
        st.append(0 if i == 0 else (max(W[k[0]]["s"] - .12, st[-1] + .5) if k else st[-1] + 2))
        if not k:
            print("WARNING: scene", i + 1, "was not heard")
    for i, s in enumerate(S):
        s["start"], s["end"] = st[i], st[i + 1] if i + 1 < len(st) else end
        if s["face"]:                   # never show frames of the neighbour take: freeze the last good one
            i0, i1 = int(np.ceil(s["start"] * FPS)), int(np.ceil(s["end"] * FPS))
            c0, c1 = [c for c in jumps if i0 < c <= i0 + 9], [c for c in jumps if i1 - 9 <= c < i1]
            if c0:
                s["t0"] = c0[-1]
            if c1:
                s["t1"] = c1[0]
    g = ln = 0
    prev = None
    for x in W:                         # subtitles: short groups that never cross a scene or a comma
        sc = sum(x["s"] >= q - .02 for q in st[1:])
        if prev and (sc != prev[1] or ln + len(x["w"]) > 15 or re.search(r"[.?!,]$", prev[0])):
            g, ln = g + 1, 0
        x["g"] = g
        ln += len(x["w"]) + 1
        prev = (x["w"], sc)
    for s in S:                         # "@word|0.6" = when that word is said, or at 60% of the scene if it is not heard
        for k, v in s.setdefault("events", {}).items():
            if isinstance(v, str):
                word, _, frac = v[1:].partition("|")
                h = [x["s"] for x in W if s["start"] - .2 <= x["s"] < s["end"] and norm(x["w"]) == norm(word)]
                if not h:
                    print("WARNING: event without its word:", word)
                s["events"][k] = round((h[-1] - s["start"]) if h else float(frac or .5) * (s["end"] - s["start"]), 3)
    for x in W:
        x["w"] = x["w"].rstrip(".,")
    return end, norm(A[-1][2])[-1:] in ("s", "z")


# ---------- 3. drawing in parallel, only the pieces that changed ----------
def pieces(G, W, w, end, face_key):
    S, N = G["scenes"], int(end * FPS)
    common = {k: v for k, v in G.items() if k not in ("scenes", "music", "music_volume", "sound_db", "voice", "clips")}
    code = [(TEMPLATES / "reel.html").read_text(encoding="utf-8"), source("render.py"),
            [stamp(f) for f in sorted((TEMPLATES / "img").glob("*"))]]
    cut = [0] + [int(np.ceil(s["start"] * FPS)) for s in S[1:]] + [N]
    out = []
    for i, s in enumerate(S):
        own = {k: v for k, v in s.items() if k not in ("sounds", "say")}
        near = [x for x in W if s["start"] - 1.2 < x["e"] and x["s"] < s["end"] + 1.2]
        k = key(own, i, len(S), near, common, code, face_key if s["face"] else 0, end if i == len(S) - 1 else 0)
        n = cut[i + 1] - cut[i]
        p = max(1, round(n / (22 if s["face"] else 34)))
        for q in range(p):
            a, b = cut[i] + n * q // p, cut[i] + n * (q + 1) // p
            if b > a:
                out.append((a, b, str(w / "pieces" / f"{k}-{a}-{b}.mp4"), s["face"]))
    return out, N


def cutout(G, w, clean, clean_key):
    """Starts cutting the person out while the graphics are drawn. Returns the key and a function that waits for it."""
    ranges = ",".join(f"{s['start']:.3f}-{s['end']:.3f}" for s in G["scenes"] if s["face"])
    if not ranges:
        return 0, lambda: None
    k, ok = key(clean_key, ranges, source("cutout.py")), w / "take.ok"
    (w / "take.failed").unlink(missing_ok=True)
    if ok.exists() and ok.read_text() == k:
        return k, lambda: None
    ok.unlink(missing_ok=True)
    proc = subprocess.Popen([sys.executable, str(ENGINE / "cutout.py"), str(clean), str(w), ranges])

    def wait():
        if proc.wait():
            (w / "take.failed").write_text("1")
            sys.exit("cutting the person out failed, see the message above")
        np.save(w / "masks.npy", np.load(w / "masks.npz")["M"])
        ok.write_text(k)
    return k, wait


# ---------- 4. sound: the voice always wins ----------
def mix(G, w, voice, N, base):
    L = N * SR // FPS

    def put(track, x, t, v):
        i = int(max(t, 0) * SR)
        n = min(len(x), L - i)
        if n > 0:
            track[i:i + n] += x[:n] * v

    def moment(s, q):                   # 0.8, "event", "event+.1" or "event-.3"
        if isinstance(q, str):
            k, _, m = q.replace("-", "+-").partition("+")
            return s["start"] + s["events"][k] + (float(m) if m else 0)
        return s["start"] + q

    vo, fx, mu = (np.zeros(L, np.float32) for _ in range(3))
    x = audio(voice, VOICE)
    put(vo, x / max(abs(x).max(), .01) * .8, 0, 1)
    n = 0
    for s in G["scenes"]:
        for q, name, vol in s.get("sounds", []):
            f = SOUNDS / f"{name}.mp3"
            if not f.exists():
                print("WARNING: sound not found:", name)
                continue
            if moment(s, q) < .3:
                print("WARNING: no sounds in the first 0.3 s, skipped:", name)
                continue
            y = audio(f)
            y /= max(abs(y).max(), .01)
            y = y[max(0, np.argmax(abs(y) > .08) - 200):]
            y = y[:int(SR * 1.6)] if "typing" not in name else y[:int(SR * .95)]
            peak = int(np.argmax(abs(y))) if "whoosh" in name else 0
            n += 1
            r = [1, .94, 1.06][n % 3]   # the same sound never plays twice at the same pitch in a row
            y = np.interp(np.arange(0, len(y) - 1, r), np.arange(len(y)), y).astype(np.float32)
            k = min(len(y), int(.04 * SR))
            y[-k:] *= np.linspace(1, 0, k)
            put(fx, y, moment(s, q) + 1 / FPS - peak / r / SR, vol)
    if G.get("music"):
        f = base / G["music"]
        if not f.is_file():
            sys.exit(f"music not found: {f}")
        m = audio(f, "equalizer=f=1800:t=q:w=.8:g=-4")
        m /= max(np.sqrt((m**2).mean()) * 4, .01)
        m = np.tile(m, L // len(m) + 1)
        put(mu, m, 0, G.get("music_volume", .14))

    H = 480                             # 10 ms steps
    env = lambda x: np.sqrt(np.convolve((x[:len(x) // H * H].reshape(-1, H)**2).mean(1), np.ones(5) / 5, "same")) + 1e-7
    ve, me, fe = env(vo), env(mu), env(fx)
    talking = np.convolve((ve > .012).astype(float), np.ones(31), "same") > 0
    ref = np.maximum(ve, np.percentile(ve[ve > .012], 30) if (ve > .012).any() else .05)

    def under(e, db0, db1):
        return np.where(talking, np.minimum(1, ref * 10**(db0 / 20) / e), np.minimum(1, ref.max() * 10**(db1 / 20) / e))

    def smooth(g, up):                  # down at once, up slowly
        o, x = np.empty_like(g), g[0]
        for k, v in enumerate(g):
            x = v if v < x else x + (v - x) * up
            o[k] = x
        return o

    def ride(track, g):
        t = (np.arange(len(g)) + .5) * H
        track[:len(g) * H] *= np.interp(np.arange(len(g) * H), t, g)

    ride(fx, smooth(under(fe, *G.get("sound_db", [-15, -8])), .15))
    if G.get("music_duck"):
        ride(mu, smooth(under(me, -20, -12), .06))
    k = int(.06 * SR)
    mu[-k:] *= np.linspace(1, 0, k)
    (w / "mix.f32").write_bytes((vo + fx + mu).astype(np.float32).tobytes())


def loudness(*x):
    return subprocess.run(["ffmpeg", "-hide_banner", *map(str, x), "-ac", "2", "-af", "ebur128=peak=true", "-f", "null", "-"],
                          capture_output=True, text=True).stderr


def finish(w, parts, N, ends_s, out):
    raw = ("-f", "f32le", "-ar", SR, "-ac", 1, "-i", w / "mix.f32")
    gain = -13.6 - float(re.findall(r"I:\s+(-[\d.]+) LUFS", loudness(*raw))[-1])
    T, tmp = N / FPS, w / "final.mp4"
    s_ = f"treble=g=8:f=4000:enable='between(t,{T - .177:.3f},{T - .047:.3f})'," if ends_s else ""      # a final "s" stays audible
    af = (f"volume={gain:.2f}dB,{s_}aresample=192000,alimiter=limit=0.82:level=0,aresample=48000,"
          f"afade=t=out:st={T - .036:.4f}:d=0.036")
    ff("-f", "concat", "-safe", 0, "-i", concat_list(w / "pieces.txt", parts), *raw, "-map", "0:v", "-map", "1:a", "-af", af, "-ac", 2,
       "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", tmp)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():                    # the version before is never lost
        old = out.parent / "previous"
        old.mkdir(exist_ok=True)
        shutil.move(out, old / f"{out.stem}-{time.strftime('%Y%m%d-%H%M%S', time.localtime(out.stat().st_mtime))}.mp4")
    shutil.move(tmp, out)


# ---------- 5. checks ----------
def contact_sheet(path, images, times):
    L = [cv2.resize(f, (270, 480), interpolation=cv2.INTER_AREA) for f in images]
    for f, t in zip(L, times):
        for col, th in (((0, 0, 0), 4), ((255, 255, 255), 1)):
            cv2.putText(f, f"{t:.1f}", (6, 20), 0, .55, col, th)
    L += [np.zeros_like(L[0])] * (-len(L) % 6)
    cv2.imwrite(str(path), np.vstack([np.hstack(L[i:i + 6]) for i in range(0, len(L), 6)]), [1, 85])


def sample(S, N, points):
    return sorted({0, N - 1, *(min(N - 1, int((s["start"] + (s["end"] - s["start"]) * q) * FPS)) for s in S for q in points)})


def report(w, message):
    tick("check")
    e = w / "errors.txt"
    if e.exists():
        print("WARNING, template errors:", *sorted(set(e.read_text(encoding="utf-8").splitlines()))[:3], sep="\n  ")
    print(message)
    print("contact sheet:", w / "sheet.jpg")
    print("time:", " ".join(f"{n} {t - CLOCK[i][1]:.0f}s" for i, (n, t) in enumerate(CLOCK[1:])), f"= {CLOCK[-1][1] - CLOCK[0][1]:.0f}s")


def main():
    ap = argparse.ArgumentParser(description="Make a vertical reel from a script and a recording.")
    ap.add_argument("script", help="script.json, or the folder that has it")
    ap.add_argument("--clip", nargs="+", help="recording, or several takes in order")
    ap.add_argument("--out", help="where to save the mp4")
    ap.add_argument("--sheet", action="store_true", help="only make the contact sheet")
    a = ap.parse_args()
    need_ffmpeg()
    tick("start")
    G, base = load_script(a.script)
    w = pathlib.Path(CFG["work_dir"]).resolve() / G["id"]
    (w / "pieces").mkdir(parents=True, exist_ok=True)
    (w / "errors.txt").unlink(missing_ok=True)
    n2 = word_key(G)
    G.setdefault("handle", CFG["handle"])
    G.setdefault("language", CFG["language"])

    # listen and clean, saved per recording
    clips = recording(G, base, a.clip)
    kc = key([stamp(c) for c in clips], G["language"], CFG["whisper_model"])
    clip = join(clips, w, kc)
    heard = w / f"heard-{kc}.json"
    if not heard.exists():
        from listen import listen
        heard.write_text(json.dumps(listen(clip, G["language"]), ensure_ascii=False), encoding="utf-8")
    tick("listen")
    kl = key(kc, [s["say"] for s in G["scenes"]], G.get("misheard"), source("clean.py"))
    clean, words = w / f"clean-{kl}{'.mov' if is_video(clip) else '.wav'}", w / f"clean-{kl}.json"
    if not words.exists():
        from clean import clean_takes
        W, jumps = clean_takes(clip, json.loads(heard.read_text(encoding="utf-8")), G["scenes"], n2, str(clean))
        words.write_text(json.dumps([W, jumps], ensure_ascii=False), encoding="utf-8")
        for f in w.glob("clean-*"):
            if kl not in f.name:
                f.unlink()
    W, jumps = json.loads(words.read_text(encoding="utf-8"))
    voice = w / "voice.wav"
    ff("-i", clean, "-ac", 1, "-ar", SR, voice)
    (w / "cuts.json").write_text(json.dumps(jumps))     # cutout.py and check.py read it
    tick("clean")

    end, ends_s = timing(G, W, jumps, voice, n2)
    face_key, wait_face = cutout(G, w, clean, kl)
    parts, N = pieces(G, W, w, end, face_key)
    for s in G["scenes"]:
        s.pop("_images")
    (w / "data.json").write_text(json.dumps([G["scenes"], W, G], ensure_ascii=False), encoding="utf-8")
    if a.sheet:
        wait_face()
        ts = sample(G["scenes"], N, (.12, .5, .95))
        with ProcessPoolExecutor(min(workers(6), len(ts)), initializer=render.open_page, initargs=(str(w),)) as ex:
            fs = list(ex.map(render.still, [(t, str(w / f"f{t}.png")) for t in ts]))
        contact_sheet(w / "sheet.jpg", [cv2.imread(f) for f in fs], [t / FPS for t in ts])
        for f in fs:
            os.unlink(f)
        return report(w, "SHEET READY")

    todo = sorted([t for t in parts if not os.path.exists(t[2])], key=lambda t: t[3])
    print(f"{end:.1f} s, scenes at {[round(s['start'], 1) for s in G['scenes']]}, drawing {len(todo)} of {len(parts)} pieces", flush=True)
    if todo:
        with ProcessPoolExecutor(min(workers(), len(todo)), initializer=render.open_page, initargs=(str(w),)) as ex:
            jobs = [ex.submit(render.piece, t[:3]) for t in todo]
            wait_face()
            for j in jobs:
                j.result()
    else:
        wait_face()
    alive = {t[2] for t in parts}
    for f in (w / "pieces").iterdir():
        if str(f) not in alive and time.time() - f.stat().st_mtime > 86400:
            f.unlink()
    tick("draw")

    out = pathlib.Path(a.out or pathlib.Path(CFG["out_dir"]) / (G["id"] + ".mp4")).resolve()
    mix(G, w, voice, N, base)
    finish(w, [t[2] for t in parts], N, ends_s, out)
    tick("sound")

    ts, ims, n = sample(G["scenes"], N, (.85,)), [], 0
    v = cv2.VideoCapture(str(out))
    while True:
        r, f = v.read()
        if not r:
            break
        if n in ts:
            ims.append(f)
        n += 1
    if n != N:
        print(f"WARNING: {n} frames came out, {N} were expected")
    contact_sheet(w / "sheet.jpg", ims, [t / FPS for t in ts])
    e = loudness("-i", out)
    report(w, f"READY {out}  {out.stat().st_size / 1e6:.0f} MB, {re.findall(r'I:\s+(-[\d.]+) LUFS', e)[-1]} LUFS, "
              f"peak {re.findall(r'Peak:\s+(-?[\d.]+)', e)[-1]} dB")


if __name__ == "__main__":
    main()
