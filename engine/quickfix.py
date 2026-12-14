"""Repairs single frames of a finished mp4 without drawing the video again. The sound is copied untouched.

    python engine/quickfix.py in.mp4 out.mp4 --dissolve 106,108,113 --dissolve 265,267,270 --copy 517,516

--dissolve A,B,END   A = last good frame before the problem, B = first good frame after it, END = last frame replaced.
                     Frames A+1 to END become a short dissolve from A into B. Use it to hide a flash or a hard jump.
--copy BAD,GOOD      shows frame GOOD (an earlier one, at most 12 before) in place of frame BAD.

Get the frame numbers from engine/find_flashes.py.
"""
import argparse, collections, json, pathlib, subprocess, sys

import numpy as np

import config

KEEP = 12


def numbers(n):
    def f(x):
        v = tuple(int(i) for i in x.split(","))
        if len(v) != n:
            raise argparse.ArgumentTypeError(f"{n} numbers separated by commas")
        return v
    return f


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("output")
    ap.add_argument("--dissolve", type=numbers(3), action="append", default=[])
    ap.add_argument("--copy", type=numbers(2), action="append", default=[])
    a = ap.parse_args()
    config.need_ffmpeg()
    if pathlib.Path(a.source).resolve() == pathlib.Path(a.output).resolve():
        sys.exit("The output must be a new file, so the original stays safe")
    for x, b, e in a.dissolve:
        if not (x < b and x < e <= x + KEEP and b <= x + KEEP):
            sys.exit(f"--dissolve {x},{b},{e}: A must come first, and B and END at most {KEEP} frames later")
    copy = dict(a.copy)
    if any(not 0 < bad - good <= KEEP for bad, good in copy.items()):
        sys.exit(f"--copy: GOOD must be 1 to {KEEP} frames before BAD")
    s = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                                   "-of", "json", a.source], capture_output=True, check=True).stdout)["streams"][0]
    W, H = s["width"], s["height"]
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.source, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", s["r_frame_rate"], "-i", "-",
                           "-i", a.source, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "15", "-preset", "slow",
                           "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", a.output], stdin=subprocess.PIPE)
    ahead, past, done, k = collections.deque(), {}, False, 0
    while True:
        while not done and len(ahead) <= KEEP:
            raw = rd.stdout.read(W * H * 3)
            if len(raw) < W * H * 3:
                done = True
            else:
                ahead.append(np.frombuffer(raw, np.uint8).reshape(H, W, 3))
        if not ahead:
            break
        now = out = ahead[0]
        if k in copy:
            out = past[copy[k]]
        for x, b, e in a.dissolve:
            if x < k <= e:
                target = ahead[min(b - k, len(ahead) - 1)] if b > k else now
                t = (k - x) / (e - x + 1)
                t = t * t * (3 - 2 * t)
                out = ((1 - t) * past[x].astype(np.float32) + t * target.astype(np.float32) + .5).clip(0, 255).astype(np.uint8)
        past[k] = now
        past.pop(k - KEEP - 1, None)
        wr.stdin.write(np.ascontiguousarray(out).tobytes())
        ahead.popleft()
        k += 1
    wr.stdin.close()
    if wr.wait():
        sys.exit("ffmpeg could not write the video")
    print(f"READY {a.output}  {k} frames")


if __name__ == "__main__":
    main()
