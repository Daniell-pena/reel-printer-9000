"""Lists the frames of a video that flash, cut hard, or go black or white. Works on any video.

    python engine/find_flashes.py video.mp4

Frame numbers are the ones engine/quickfix.py takes.
"""
import subprocess, sys

import numpy as np

import config

W, H = 135, 240


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    config.need_ffmpeg()
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    rate = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", sys.argv[1]],
                          capture_output=True, text=True, check=True).stdout.strip().strip(",").split("/")
    fps = int(rate[0]) / int(rate[1] if len(rate) > 1 else 1)
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    diff = lambda i, j: np.abs(f[i].astype(np.int16) - f[j]).mean()
    d = [0] + [diff(i, i - 1) for i in range(1, len(f))]
    for i in range(len(f)):
        light, flag = f[i].mean(), ""
        if 0 < i < len(f) - 1 and d[i] > 8 and d[i + 1] > 8 and diff(i - 1, i + 1) < d[i] * .5:
            flag += " FLASH?"
        if d[i] > 12:
            flag += " CUT"
        if light < 15 or light > 235:
            flag += " BLACK/WHITE"
        if flag or d[i] > 5:
            print(f"{i:5d}  {i / fps:6.2f} s  light {light:3.0f}  change {d[i]:4.1f}{flag}")


if __name__ == "__main__":
    main()
