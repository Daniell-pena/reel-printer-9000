"""
Arregla flashes y saltos feos en un video YA terminado, sin volver a montarlo.

    python tools/arreglo.py reel.mp4                  busca y dice que encontro
    python tools/arreglo.py reel.mp4 --arreglar       quita los flashes de 1 cuadro
    python tools/arreglo.py reel.mp4 --suavizar 12.4  disuelve el corte de ese segundo
    python tools/arreglo.py reel.mp4 --ver 12.4       saca los cuadros de alrededor

Escribe reel-v2.mp4 al lado (o v3, v4...). Nunca pisa tu original. El audio se copia
tal cual, asi que la voz no puede moverse.
"""
import argparse
import pathlib
import subprocess

import numpy as np
from PIL import Image

from config import FFMPEG, FFPROBE

MARGEN = 5                     # cuadros que dura la disolvencia


def datos(video):
    s = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True, check=True).stdout.strip().split(",")
    n, d = s[2].split("/")
    return int(s[0]), int(s[1]), s[2], int(n) / int(d)


def leer(video, w, h, filtro=()):
    """Cuadros RGB de w x h, uno a uno."""
    p = subprocess.Popen([FFMPEG, "-v", "error", "-i", str(video), *filtro, "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-"], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(w * h * 3)) == w * h * 3:
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


def analizar(video):
    """(flashes, cortes, cuadros negros o blancos), en numero de cuadro."""
    f = np.stack(list(leer(video, 135, 240, ("-vf", "scale=135:240")))).astype(np.int16)
    d = np.array([0] + [np.abs(f[i] - f[i - 1]).mean() for i in range(1, len(f))])
    flashes = [i for i in range(1, len(f) - 1) if d[i] > 8 and d[i + 1] > 8
               and np.abs(f[i - 1] - f[i + 1]).mean() < d[i] * .5]
    luz = f.mean((1, 2, 3))
    vacio = (luz < 15) | (luz > 235)
    # un cuadro vacio justo en el corte tambien es un flash, aunque los vecinos no se parezcan
    flashes += [i for i in range(1, len(f) - 1) if vacio[i] and not vacio[i - 1] and not vacio[i + 1]]
    flashes = sorted(set(flashes))
    cerca = set(flashes) | {i + 1 for i in flashes if np.abs(f[i - 1] - f[i + 1]).mean() <= 12}
    cortes = [i for i in range(1, len(f)) if d[i] > 12 and i not in cerca]
    return flashes, cortes, [i for i in range(len(f)) if vacio[i]]


def siguiente(video):
    n = 2
    while (sale := video.with_name(f"{video.stem}-v{n}.mp4")).exists():
        n += 1
    return sale


def arreglar(video, flashes, suaves, sale):
    """flashes: cuadros que se cambian por el anterior. suaves: cortes que se disuelven."""
    w, h, fps, _ = datos(video)
    p = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                          "-r", fps, "-i", "-", "-i", str(video), "-map", "0:v", "-map", "1:a?", "-vf",
                          "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf",
                          "15", "-preset", "slow", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart", str(sale)],
                         stdin=subprocess.PIPE)
    antes, quieto, desde = None, None, None
    for k, im in enumerate(leer(video, w, h)):
        sacar = im
        if k in flashes and antes is not None:
            sacar = antes                               # el cuadro malo se tapa con el anterior
        elif k in suaves and antes is not None:
            quieto, desde = antes.astype(np.float32), k
        if desde is not None and k < desde + MARGEN:
            t = (k - desde + 1) / (MARGEN + 1)
            t = t * t * (3 - 2 * t)
            sacar = ((1 - t) * quieto + t * im + .5).clip(0, 255).astype(np.uint8)
        antes = sacar
        p.stdin.write(sacar.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg no pudo escribir el arreglo")


def ver(video, cuadro, sale):
    """Una fila con los 8 cuadros de alrededor, para mirar el corte."""
    fila = [Image.fromarray(im) for k, im in enumerate(leer(video, 270, 480, ("-vf", "scale=270:480")))
            if cuadro - 3 <= k <= cuadro + 4]
    hoja = Image.new("RGB", (280 * len(fila), 480), "white")
    for k, im in enumerate(fila):
        hoja.paste(im, (280 * k, 0))
    hoja.save(sale, quality=92)


def main():
    ap = argparse.ArgumentParser(description="Arregla flashes y saltos en un video terminado.")
    ap.add_argument("video", type=pathlib.Path)
    ap.add_argument("--arreglar", action="store_true", help="quita los flashes que encuentre")
    ap.add_argument("--suavizar", type=float, nargs="+", default=[], help="segundos cuyo corte quieres disolver")
    ap.add_argument("--ver", type=float, help="segundo que quieres mirar cuadro por cuadro")
    a = ap.parse_args()
    if not a.video.exists():
        raise SystemExit(f"No existe {a.video}")
    fps = datos(a.video)[3]
    if a.ver is not None:
        sale = a.video.with_name(f"{a.video.stem}-ver.jpg")
        ver(a.video, round(a.ver * fps), sale)
        print(f"Miralo: {sale}")
        return
    flashes, cortes, vacios = analizar(a.video)
    seg = lambda xs: ", ".join(f"{x / fps:.2f}" for x in xs) or "ninguno"   # noqa: E731
    print(f"flashes de 1 cuadro: {seg(flashes)}\ncortes:              {seg(cortes)}\nnegros o blancos:    {seg(vacios)}")
    suaves = set()
    for s in a.suavizar:
        cerca = min(cortes, key=lambda c: abs(c - s * fps), default=None)
        if cerca is None or abs(cerca - s * fps) > fps * .5:
            raise SystemExit(f"No hay ningun corte cerca del segundo {s}")
        suaves.add(cerca)
    if not (a.arreglar and flashes) and not suaves:
        return
    sale = siguiente(a.video)
    arreglar(a.video, set(flashes) if a.arreglar else set(), suaves, sale)
    quedan = analizar(sale)[0]
    print(f"Listo: {sale}. Flashes que quedan: {seg(quedan)}")


if __name__ == "__main__":
    main()
