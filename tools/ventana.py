"""
La ventana: una imagen o un video dentro de un marco redondeado que nunca se queda
quieto. Lo usa reel.py para los modos "ventana" (arriba, contigo hablando debajo) y
"escena" (pantalla completa, sin ti).

Se dibuja cuadro por cuadro con subpixeles. Con overlay de ffmpeg las posiciones son
enteras y un movimiento lento se ve a saltitos.
"""
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ENTRADAS = ("pop", "lado", "cae", "abre", "encoge")   # rotan: dos seguidas nunca entran igual
SEG_ENTRADA = 0.27
RADIO = 40
VENTANA_W = 912
DERIVA = 22          # px que se corre el marco durante toda la escena
DERIVA_DENTRO = 34   # px que se corre lo de adentro, al reves


def _rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def fondos(color):
    """Tres fondos oscuros sacados de tu marca, para que dos escenas no se vean iguales."""
    base = _rgb(color.get("fondo_oscuro", "#111111"))
    otro = _rgb(color.get("acento_2", color["acento"]))
    return [base, base * .72 + otro * .28, base * .55]


def _cubrir(im, w, h):
    """Escala para llenar w x h y devuelve lo que sobra a lo alto."""
    e = max(w / im.shape[1], h / im.shape[0])
    modo = cv2.INTER_AREA if e < 1 else cv2.INTER_CUBIC
    return cv2.resize(im, (int(np.ceil(im.shape[1] * e)), int(np.ceil(im.shape[0] * e))), interpolation=modo)


def _cuadros(x, n, w, h, ffmpeg, fps, tonemap):
    """Generador de n cuadros RGB de al menos w x h."""
    if x["imagen"]:
        im = Image.open(x["archivo"]).convert("RGBA")
        plano = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = _cubrir(np.array(Image.alpha_composite(plano, im).convert("RGB")), w, h)
        for _ in range(n):
            yield im
        return
    p = subprocess.Popen([ffmpeg, "-v", "error", "-t", f"{n / fps + .3:.3f}", "-i", str(x["archivo"]), "-vf",
                          f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},{tonemap}fps={fps}",
                          "-frames:v", str(n), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    im = None
    for _ in range(n):
        crudo = p.stdout.read(w * h * 3)
        if len(crudo) == w * h * 3:
            im = np.frombuffer(crudo, np.uint8).reshape(h, w, 3)
        if im is None:
            raise SystemExit(f"No pude leer {x['archivo']}")
        yield im                                       # si el video es corto, se queda en el ultimo
    p.stdout.close()
    p.wait()


def _puntos(w, h, fondo):
    """Fondo de un color con una trama de puntos apenas visible, para que se note la deriva."""
    im = np.empty((h, w, 3), np.float32)
    im[:] = fondo
    claro = fondo + (255 - fondo) * .10
    for y in range(30, h, 60):
        for x in range(30, w, 60):
            cv2.circle(im, (x, y), 3, claro.tolist(), -1, cv2.LINE_AA)
    return im


def _entrada(tipo, t):
    """(escala x, escala y, dx, dy, alfa) de la ventana en t, de 0 a 1."""
    s = 1 - (1 - t) ** 3
    if tipo == "pop":
        e = .82 + .18 * s + .035 * np.sin(np.pi * t)
        return e, e, 0, 0, min(1, t * 3)
    if tipo == "lado":
        return 1, 1, (1 - s) * 1000, 0, 1
    if tipo == "cae":
        return 1, 1, 0, -(1 - s) * 900, 1
    if tipo == "abre":
        return 1, max(.02, s), 0, 0, 1
    e = 1.22 - .22 * s
    return e, e, 0, 0, min(1, t * 3)


def dibujar(x, n, caja, alto, ancho, entrada, fondo, titulo, letra, salida, ffmpeg, fps, tonemap=""):
    """Escribe en salida un video de ancho x alto y n cuadros: fondo, titulo y ventana.

    caja = (y, alto) de la ventana dentro de la zona."""
    vy, vh = caja
    vx = (ancho - VENTANA_W) // 2
    fondo_grande = _puntos(ancho + 90, alto + 10, fondo)
    borde = 2                                           # margen transparente para el antialias
    mascara = Image.new("L", ((VENTANA_W + 2 * borde) * 2, (vh + 2 * borde) * 2), 0)
    ImageDraw.Draw(mascara).rounded_rectangle(
        [borde * 2, borde * 2, (borde + VENTANA_W) * 2 - 1, (borde + vh) * 2 - 1], RADIO * 2, fill=255)
    mascara = np.array(mascara.resize((VENTANA_W + 2 * borde, vh + 2 * borde), Image.LANCZOS), np.float32) / 255
    rotulo = None
    if titulo:
        capa = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        tam = 84
        while tam > 40 and d.textlength(titulo, font=ImageFont.truetype(letra, tam)) > VENTANA_W:
            tam -= 4
        d.text((ancho // 2, vy - 26), titulo, font=ImageFont.truetype(letra, tam), fill=(255, 255, 255, 255),
               anchor="mb")
        rotulo = np.array(capa, np.float32)
    p = subprocess.Popen([ffmpeg, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                          f"{ancho}x{alto}", "-r", str(fps), "-i", "-", "-vf",
                          "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                          "-preset", "fast", "-crf", "12", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", str(salida)], stdin=subprocess.PIPE)
    dura = max(1, round(SEG_ENTRADA * fps))
    for k, im in enumerate(_cuadros(x, n, VENTANA_W + DERIVA_DENTRO, vh, ffmpeg, fps, tonemap)):
        u = k / max(1, n - 1)
        dx = DERIVA_DENTRO * u + (im.shape[1] - VENTANA_W - DERIVA_DENTRO) / 2
        sobra = im.shape[0] - vh                        # una captura larga se recorre hacia abajo
        dy = min(sobra * .6, 260 * n / fps / 3) * u if sobra > vh * .25 else sobra / 2
        dentro = cv2.warpAffine(im, np.float32([[1, 0, borde - dx], [0, 1, borde - dy]]),
                                (VENTANA_W + 2 * borde, vh + 2 * borde), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        ex, ey, ox, oy, alfa = _entrada(entrada, min(1, (k + 1) / dura))
        ox += DERIVA * (.5 - u)
        cx, cy = vx + VENTANA_W / 2 + ox, vy + vh / 2 + oy
        M = np.float32([[ex, 0, cx - ex * (borde + VENTANA_W / 2)], [0, ey, cy - ey * (borde + vh / 2)]])
        a = cv2.warpAffine(mascara, M, (ancho, alto))[..., None] * alfa
        v = cv2.warpAffine(dentro, M, (ancho, alto), borderMode=cv2.BORDER_REPLICATE)
        tela = cv2.warpAffine(fondo_grande, np.float32([[1, 0, -80 * u], [0, 1, 0]]), (ancho, alto))
        if rotulo is not None:
            r = rotulo[..., 3:] / 255
            tela = tela * (1 - r) + rotulo[..., :3] * r
        p.stdin.write((tela * (1 - a) + v * a + .5).clip(0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit(f"ffmpeg no pudo escribir {salida}")
