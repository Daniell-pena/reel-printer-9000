"""
La puerta de calidad. Nunca digas que un reel quedo bien sin correr esto.

    python tools/verificar_reel.py salida.mp4 [subtitulos.ass]

Mide, no opina: tamano, sonido a -14 LUFS, huecos mudos, cuadros vacios, flashes y
subtitulos que se pisan. Deja hoja.jpg al lado del video, con 12 cuadros repartidos,
para mirarlos de un vistazo. Sale con codigo 1 si algo esta mal.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FFMPEG, FFPROBE, ANCHO, ALTO, LUFS, TP, GOLPE_MAX  # noqa: E402

fallos = []


def prueba(cond, bien, mal):
    print(f"  {'ok   ' if cond else 'FALLA'} {bien if cond else mal}")
    if not cond:
        fallos.append(mal)


def probe(path, entries, stream=None):
    cmd = [FFPROBE, "-v", "error"]
    if stream:
        cmd += ["-select_streams", stream]
    cmd += ["-show_entries", entries, "-of", "json", path]
    return json.loads(subprocess.run(cmd, capture_output=True, text=True).stdout)


def hms(s):
    return f"{int(s // 60)}:{s % 60:05.2f}"


# ---------------------------------------------------------------- video ------
def revisar_video(path):
    print("\nVideo\n" + "-" * 60)
    v = probe(path, "stream=width,height,r_frame_rate", "v:0")["streams"][0]
    f = probe(path, "format=duration")["format"]
    w, h = int(v["width"]), int(v["height"])
    dur = float(f["duration"])
    num, den = v["r_frame_rate"].split("/")
    fps = int(num) / int(den)

    prueba(w == ANCHO and h == ALTO,
           f"{w}x{h}", f"{w}x{h}, se esperaba {ANCHO}x{ALTO}")
    print(f"  info  duracion {hms(dur)}  ({dur:.2f} s)  a {fps:.2f} fps")
    return dur


# ---------------------------------------------------------------- audio ------
def revisar_audio(path):
    print("\nAudio\n" + "-" * 60)
    a = probe(path, "stream=sample_rate,codec_name", "a:0")["streams"]
    if not a:
        fallos.append("el archivo no trae pista de audio")
        print("  FALLA sin pista de audio")
        return False
    sr = int(a[0]["sample_rate"])
    prueba(sr == 48000, f"{a[0]['codec_name']} a {sr} Hz",
           f"{sr} Hz. loudnorm saca 192 kHz y el AAC queda a 96k: "
           f"pon aresample=48000 despues de loudnorm y -ar 48000 al encode")

    r = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats", "-i", path,
         "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True)
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", r.stderr, re.S)
    if not m:
        print("  aviso no pude medir loudness")
        return True
    d = json.loads(m.group(0))
    i, tp = float(d["input_i"]), float(d["input_tp"])
    prueba(abs(i - LUFS) <= 1.0, f"{i:.1f} LUFS (objetivo {LUFS})",
           f"{i:.1f} LUFS, fuera de +-1.0 del objetivo {LUFS}")
    prueba(tp <= TP + 0.5, f"true peak {tp:.1f} dBTP",
           f"true peak {tp:.1f} dBTP, por encima de {TP}")
    return True


def revisar_silencios(path, dur):
    """Un hueco mudo en medio del video casi siempre es un corte mal hecho."""
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", path,
                        "-af", "silencedetect=n=-45dB:d=0.8", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    malos = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r) if float(x) < dur - 1]
    prueba(not malos, "0 huecos mudos",
           "silencio de mas de 0.8 s en " + ", ".join(hms(max(0, x)) for x in malos))


# --------------------------------------------------------------- cuadros -----
def revisar_cuadros(path, dur):
    """Mira todos los cuadros en chico. Un flash es un cuadro distinto al de antes y
    al de despues, cuando esos dos se parecen entre si."""
    print("\nCuadros\n" + "-" * 60)
    crudo = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-vf", "scale=108:192,format=gray",
                            "-f", "rawvideo", "-"], capture_output=True).stdout
    f = np.frombuffer(crudo, np.uint8).reshape(-1, 192, 108).astype(np.float32)
    media, varia = f.mean((1, 2)), f.std((1, 2))
    vacios = np.nonzero((varia < 3) & ((media < 14) | (media > 241)))[0]
    d = np.abs(np.diff(f, axis=0)).mean((1, 2))
    flash = [i for i in range(1, len(f) - 1) if d[i - 1] > 8 and d[i] > 8
             and np.abs(f[i - 1] - f[i + 1]).mean() < 0.5 * min(d[i - 1], d[i])]
    fps = len(f) / dur
    prueba(not len(vacios), f"{len(f)} cuadros, ninguno vacio",
           f"{len(vacios)} cuadro(s) en negro o blanco, el primero en {hms(vacios[0] / fps) if len(vacios) else ''}")
    prueba(not flash, "0 flashes", "flash en " + ", ".join(hms(i / fps) for i in flash[:8]))
    hoja = os.path.join(os.path.dirname(os.path.abspath(path)), "hoja.jpg")
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", path, "-vf",
                    f"fps={12 / dur:.6f},scale=270:-2,tile=6x2:padding=8:margin=8:color=white",
                    "-frames:v", "1", "-q:v", "3", hoja], capture_output=True)
    if os.path.exists(hoja):
        print(f"  info  miralos todos en {hoja}")


# ----------------------------------------------------------- subtitulos ------
def revisar_subs(path):
    """El bug silencioso: si una linea termina despues de que empieza la
    siguiente, libass APILA en vez de sustituir y dibuja la nueva encima."""
    print("\nSubtitulos\n" + "-" * 60)

    def seg(t):
        hh, mm, ss = t.split(":")
        return int(hh) * 3600 + int(mm) * 60 + float(ss)

    lineas = []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("Dialogue:"):
                p = ln.split(",", 4)
                lineas.append((seg(p[1]), seg(p[2])))
    if not lineas:
        print("  aviso el .ass no tiene lineas de dialogo")
        return

    lineas.sort()
    solapes = sum(1 for i in range(len(lineas) - 1) if lineas[i][1] > lineas[i + 1][0] + 1e-6)
    # un hueco largo es una pausa de verdad; uno de pocos cuadros se ve como parpadeo
    huecos = sum(1 for i in range(len(lineas) - 1)
                 if 1e-6 < lineas[i + 1][0] - lineas[i][1] < 0.25)

    print(f"  info  {len(lineas)} lineas")
    prueba(solapes == 0, "0 solapes",
           f"{solapes} solape(s): libass va a apilar y la frase se lee al reves. "
           f"Cada linea tiene que terminar EXACTAMENTE donde empieza la siguiente")
    prueba(huecos == 0, "0 parpadeos", f"{huecos} parpadeo(s): huecos de menos de 0.25 s entre lineas")


# ------------------------------------------------------------------ main -----
if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    video = sys.argv[1]
    if not os.path.exists(video):
        raise SystemExit(f"no existe: {video}")

    sys.stdout.reconfigure(encoding="utf-8")
    duracion = revisar_video(video)
    if revisar_audio(video):
        revisar_silencios(video, duracion)
    revisar_cuadros(video, duracion)
    if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
        revisar_subs(sys.argv[2])

    print("\n" + "-" * 60)
    print("A mano todavia (miralo, no lo asumas):")
    print(f"  - que pase algo nuevo en pantalla cada {GOLPE_MAX:g} s o menos")
    print("  - que la tarjeta, el boton y los subtitulos no tapen la cara")
    print("  - que los botones de la app no tapen texto (arriba y abajo)")
    print("  - oyelo entero una vez, con audifonos")

    if fallos:
        print(f"\n{len(fallos)} problema(s). No lo entregues asi.\n")
        raise SystemExit(1)
    print("\nPasa. Igual mira los frames antes de subirlo.\n")
