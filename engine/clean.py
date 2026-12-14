"""From the raw recording keeps the best take of every sentence (the last good one), removes pauses and joins them in order."""
import difflib, json, subprocess, sys
import numpy as np

VIDEO_ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-pix_fmt", "yuv420p"]


def pick_takes(W, scenes, n2):
    """For every sentence of the script, the range of heard words that matches it best in the last take."""
    heard, out = [n2(x["w"]) for x in W], []
    for k, s in enumerate(scenes):
        A = [n2(x) for x in s["say"].split()]
        n, c = len(A), []
        for j in range(len(W)):
            if heard[j] not in A[:2]:
                continue
            for m in range(max(1, n - 2), n + 3):
                if j + m > len(W):
                    break
                c.append((difflib.SequenceMatcher(None, A, heard[j:j + m], autojunk=False).ratio(), j, j + m))
        if not c or max(c)[0] < .5:
            print("WARNING: sentence", k + 1, "was not heard:", s["say"][:40])
            continue
        best = max(x[0] for x in c)
        last = max(x[2] for x in c if x[0] >= best - .06)
        r, i, f = max(x for x in c if x[1] >= last - n - 3)
        if r < .8:
            print(f"WARNING: sentence {k + 1} only matches {r:.0%}")
        while f - i > 1 and W[i + 1]["s"] - W[i]["e"] > 1.2:        # a lone word far away belongs to another take
            i += 1
        while f - i > 1 and W[f - 1]["s"] - W[f - 2]["e"] > 1.2:
            f -= 1
        out.append([i, f])
    if not out:
        sys.exit("no sentence of the script was heard in the recording. Check the language and the script.")
    return out


def split_pauses(W, takes):
    out = []
    for i, f in takes:
        g = i
        for q in range(i + 1, f):
            if W[q]["s"] - W[q - 1]["e"] > .38:
                out.append((g, q))
                g = q
        out.append((g, f))
    return out


def voiced(db, a, b):
    """Parts with real voice inside [a, b]. Pauses under 0.25 s stay."""
    d = db[int(a * 100):int(b * 100)]
    if len(d) < 5:
        return [(a, b)]
    v = d > max(np.percentile(d, 95) - 24, np.percentile(db, 10) + 10)
    r, k = [], 0
    while k < len(v):
        j = k
        while j < len(v) and v[j]:
            j += 1
        if j > k:
            r.append([k, j])
        k = max(j, k + 1)
    m = []
    for x in r:
        if m and x[0] - m[-1][1] < 25:
            m[-1][1] = x[1]
        else:
            m.append(x)
    m = [x for x in m if x[1] - x[0] >= 6]
    return [(a + x[0] / 100, a + x[1] / 100) for x in m] or [(a, b)]


def walk(db, k, step, limit, floor):
    """Walk while there is still voice (gaps up to 0.04 s are fine), so a word starts and ends with its full sound."""
    gap, last, k0 = 0, k, k
    while (k > limit if step < 0 else k < limit) and abs(k - k0) < 25:
        k += step
        if k >= len(db) or k < 0:
            break
        if db[k] > floor:
            last, gap = k, 0
        else:
            gap += 1
            if gap > 4:
                break
    return last


def cut_points(W, parts, db, dur):
    cuts = []
    for i, f in parts:
        near = i and W[i]["s"] - W[i - 1]["e"] < 1
        a = max(0, W[i]["s"] - (.25 if near else .7), W[i - 1]["e"] + .03 if near else 0)
        b = min(dur, W[f - 1]["e"] + .3, W[f]["s"] if f < len(W) else dur)
        tt = [r for r in voiced(db, a, b) if r[1] > W[i]["s"] - .05 and r[0] < W[f - 1]["e"] + .05] or [(W[i]["s"], W[f - 1]["e"])]
        floor = np.median(db[max(0, int(a * 100) - 60):int(a * 100) + 1]) + 7      # room noise just before, plus 7 dB
        for n, (x, y) in enumerate(tt):
            x = walk(db, int(x * 100), -1, int(a * 100), floor) / 100
            y = walk(db, int(y * 100), 1, int(b * 100) - 1, floor) / 100
            start = max(a, x - .1) if cuts else int(max(a, x - .03) * 30) / 30     # the first frame already has voice
            last = n == len(tt) - 1 and (i, f) == parts[-1]
            cuts.append((start, b if last else min(b, y + .1), i, f))
    cuts = [(round(a * 30) / 30, round(b * 30) / 30, i, f) for a, b, i, f in cuts]
    cuts = [x for x in cuts if x[1] - x[0] >= .1]
    for k in range(1, len(cuts)):                       # the voice never sounds twice
        p = cuts[k - 1]
        if p[0] < cuts[k][0] < p[1]:
            cuts[k - 1] = (p[0], cuts[k][0], *p[2:])
    return [x for x in cuts if x[1] - x[0] >= .1]


def video_encoder(clip):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer", "-of", "json", clip],
                       capture_output=True, text=True, check=True)
    trc = json.loads(p.stdout)["streams"][0].get("color_transfer")
    if trc not in ("arib-std-b67", "smpte2084"):
        return VIDEO_ENC
    return ["-c:v", "libx265", "-preset", "ultrafast", "-crf", "10", "-x265-params", "log-level=error", "-pix_fmt", "yuv420p10le",
            "-color_primaries", "bt2020", "-color_trc", trc, "-colorspace", "bt2020nc"]


def write(clip, cuts, out):
    N, has_video = len(cuts), not out.endswith(".wav")
    f = ["[0:a]asplit=%d%s" % (N, "".join(f"[y{n}]" for n in range(N)))]
    if has_video:
        f.append("[0:v]fps=30,split=%d%s" % (N, "".join(f"[x{n}]" for n in range(N))))
    for n, (a, b, *_) in enumerate(cuts):
        if has_video:
            f.append(f"[x{n}]trim={a:.4f}:{b:.4f},setpts=PTS-STARTPTS[v{n}]")
        f.append(f"[y{n}]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={b - a - .02:.4f}:d=0.02[a{n}]")
    f.append("".join((f"[v{n}]" if has_video else "") + f"[a{n}]" for n in range(N)) + f"concat=n={N}:v={int(has_video)}:a=1" +
             ("[v][a]" if has_video else "[a]"))
    video = ["-map", "[v]", *video_encoder(clip)] if has_video else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-filter_complex", ";".join(f), *video, "-map", "[a]", "-c:a", "pcm_s16le", out],
                   check=True)


def clean_takes(clip, W, scenes, n2, out):
    """Writes the clean take to out. Returns its words and the frames where the picture jumps from one take to another."""
    clip = str(clip)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                               capture_output=True, text=True, check=True).stdout)
    au = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                      capture_output=True, check=True).stdout, np.float32)
    db = 20 * np.log10(np.sqrt(np.convolve(au**2, np.ones(160) / 160, "same")[::160]) + 1e-6)       # one value every 10 ms
    cuts = cut_points(W, split_pauses(W, pick_takes(W, scenes, n2)), db, dur)
    T0, t = [], 0
    for a, b, *_ in cuts:
        T0.append(t)
        t += b - a
    jumps = [round(T0[k] * 30) for k in range(1, len(cuts)) if abs(cuts[k][0] - cuts[k - 1][1]) > .02]
    words = []
    for k, (a, b, i, f) in enumerate(cuts):
        for q in range(i, f):
            mid = (W[q]["s"] + W[q]["e"]) / 2
            own = [j for j, x in enumerate(cuts) if x[2] <= q < x[3]]
            best = min(own, key=lambda j: 0 if cuts[j][0] <= mid <= cuts[j][1] else min(abs(mid - cuts[j][0]), abs(mid - cuts[j][1])))
            if best != k:
                continue
            s = min(max(W[q]["s"], a), b - .05)
            e = max(min(W[q]["e"], b), s + .05)
            words.append({"w": W[q]["w"], "s": T0[k] + s - a, "e": T0[k] + e - a})
    words.sort(key=lambda x: x["s"])
    write(clip, cuts, out)
    print(f"clean: {dur:.0f} s -> {t:.0f} s, {len(cuts)} cuts")
    return words, jumps
