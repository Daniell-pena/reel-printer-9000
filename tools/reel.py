"""
De tus clips crudos a un reel terminado, con un comando. Todo corre en tu maquina.

    python tools/reel.py <carpeta o video> --solo-texto
    python tools/reel.py <carpeta o video> [--gancho "texto"] [--cta "texto"]
                         [--cierre "linea 1|LINEA 2|linea 3"]

Que hace:
  1. Transcribe con faster-whisper. La primera vez baja el modelo.
  2. Corta silencios, muletillas y tomas repetidas (se queda con la ULTIMA).
     Si al grabar dices "corta" ("cut" en ingles) entre dos pausas, borra lo de antes.
  3. Baja a SDR cada clip HDR del telefono, y solo esos.
  4. Pone tarjeta de gancho, subtitulos con la palabra que suena en color, imagenes
     o videos de apoyo (apoyo.json), CTA y cierre.
     Busca tu cara y pone los subtitulos donde no la tapen.
  5. Efectos y musica suave que baja sola cuando hablas.
  6. Nivela el audio y pasa la puerta de calidad (verificar_reel.py).

Sale en <carpeta>/listo/: el reel, una version sin musica, los subtitulos .srt y
hoja.jpg con cuadros de todo el video para mirarlos de un vistazo.

--solo-texto transcribe y escribe listo/texto.txt con cada frase numerada. Si
quito algo que querias, usa --dejar 4. Si sobra una, --quitar 7,8.

apoyo.json (opcional, en la carpeta de los clips) pone algo en pantalla mientras
tu voz sigue:
    [{"cuando": "las palabras que dices", "archivo": "captura.png",
      "segundos": 2.5, "modo": "ventana", "titulo": "opcional", "sonido": "notificacion"},
     {"cuando": "le doy clic", "sonido": "click"}]
Modos: "ventana" (marco redondeado arriba, tu quieto abajo), "escena" (la ventana
sola, a pantalla completa), "lleno" (ocupa toda la pantalla) y "mitad" (la mitad de
arriba, sin marco). Sin "archivo" es solo un sonido en esa palabra. Los sonidos
salen de la libreria: python tools/sonidos.py

--guion guion.txt: si leiste un texto, una frase por linea, se queda con la ultima
toma de cada linea y quita lo que no estaba escrito.

--corrige "red line=Redline": arregla en los subtitulos lo que se oyo mal. Corre
primero --solo-texto, mira como quedo escrito y corrige lo que haga falta.
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx  # noqa: E402
import sonidos  # noqa: E402
import ventana  # noqa: E402
from config import (ALTO as H, ANCHO as W, CFG, COLOR, FFMPEG, FFPROBE, FPS,  # noqa: E402
                    LUFS, SUBS, TONEMAP_HDR, TP, fuente)

SR = 48000
REEL = CFG.get("reel", {})
VIDEO_EXT = {".mov", ".mp4", ".m4v", ".mkv", ".webm"}
IMAGEN_EXT = {".png", ".jpg", ".jpeg", ".webp"}
MODOS = ("lleno", "mitad", "ventana", "escena")
ZONA_VENTANA = 1020        # la ventana vive arriba de esta raya y la persona debajo
MARCAS_CORTE = {"corta", "corten", "cut"}
MULETILLAS = {"eh", "ehh", "em", "emm", "mm", "mmm", "hmm", "um", "umm", "uh", "uhm", "ah", "ahh"}
SEG_CIERRE = 2.5
VOZ = ("highpass=f=85,equalizer=f=225:t=q:w=1:g=1.6,equalizer=f=3200:t=q:w=1:g=3,"
       "equalizer=f=8000:t=q:w=1:g=1.5,"
       "acompressor=threshold=-20dB:ratio=3.5:attack=5:release=80")


def correr(args, **kw):
    r = subprocess.run([str(a) for a in args], capture_output=True, **kw)
    if r.returncode:
        raise SystemExit("ffmpeg fallo:\n" + r.stderr.decode("utf-8", "replace")[-2500:])
    return r


def norm(w):
    w = unicodedata.normalize("NFKD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if not unicodedata.combining(c)))


def probe(p):
    j = json.loads(correr([FFPROBE, "-v", "error", "-show_entries",
                           "stream=codec_type,width,height,color_transfer:"
                           "stream_side_data=rotation:format=duration", "-of", "json", p]).stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    if v is None:
        raise SystemExit(f"{p} no tiene video.")
    w, h = v["width"], v["height"]
    rot = next((int(d["rotation"]) for d in v.get("side_data_list", []) if "rotation" in d), 0)
    if abs(rot) == 90:
        w, h = h, w
    return {"w": w, "h": h, "dur": float(j["format"].get("duration") or 0),
            "hdr": v.get("color_transfer") in ("arib-std-b67", "smpte2084"),
            "audio": any(s["codec_type"] == "audio" for s in j["streams"])}


# ------------------------------------------------------- 1. transcripcion ----
_MODELO = None


CORRIGE = []        # [(["red", "line"], ["Redline"])], sale de --corrige


def leer_corrige(texto):
    """"red line=Redline; jeison=JSON" a pares (lo que oyo, lo que va)."""
    for par in filter(str.strip, (texto or "").split(";")):
        mal, _, bien = par.partition("=")
        mal, bien = [x for x in map(norm, mal.split()) if x], bien.split()
        if not mal or not bien:
            raise SystemExit(f"--corrige va asi: \"mal=bien; mal=bien\". No entiendo: {par.strip()}")
        CORRIGE.append((mal, bien))


def corregir(pal):
    """Cambia lo que Whisper oyo mal y reparte el tiempo entre las palabras nuevas."""
    for mal, bien in CORRIGE:
        i = 0
        while i <= len(pal) - len(mal):
            trozo = pal[i:i + len(mal)]
            if [norm(p[0]) for p in trozo] != mal:
                i += 1
                continue
            a, z, letras = trozo[0][1], trozo[-1][2], sum(map(len, bien))
            signo = re.search(r"[.,;:?!…]*$", trozo[-1][0]).group()
            nuevas, van = [], 0
            for w in bien:
                ini = a + (z - a) * van / letras
                van += len(w)
                nuevas.append([w, round(ini, 3), round(a + (z - a) * van / letras, 3)])
            if not re.search(r"[.,;:?!…]$", bien[-1]):
                nuevas[-1][0] += signo
            pal[i:i + len(mal)] = nuevas
            i += len(nuevas)
    return pal


def transcribir(clip, idioma, cache):
    """[[palabra, inicio, fin], ...] en segundos del clip. Se guarda en cache."""
    clip, modelo = pathlib.Path(clip), REEL.get("modelo_whisper", "small")
    st = clip.stat()
    clave = re.sub(r"[^\w.-]", "_", f"{clip.name}-{st.st_size}-{int(st.st_mtime)}-{modelo}-{idioma}")
    guardado = pathlib.Path(cache) / (clave + ".json")
    if guardado.exists():
        return corregir(json.loads(guardado.read_text(encoding="utf-8")))
    global _MODELO
    if _MODELO is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise SystemExit("Falta faster-whisper. Corre: pip install -r requirements.txt")
        _MODELO = WhisperModel(modelo, device="cpu", compute_type="int8",
                               cpu_threads=max(4, (os.cpu_count() or 8) // 2))
    crudo = correr([FFMPEG, "-v", "error", "-i", clip, "-vn", "-ac", "1", "-ar", "16000",
                    "-f", "s16le", "-"]).stdout
    audio = np.frombuffer(crudo, np.int16).astype(np.float32) / 32768
    segs, _ = _MODELO.transcribe(audio, language=None if idioma == "auto" else idioma,
                                 word_timestamps=True, vad_filter=True,
                                 condition_on_previous_text=False)
    pal = [[w.word.strip(), w.start, w.end] for s in segs for w in s.words or [] if w.word.strip()]
    # Whisper suele marcar las palabras antes de que suenen. Se mide donde arranca
    # la voz de verdad (primer bloque de 10 ms sobre -30 dBFS) y se corre todo eso.
    if pal:
        b = audio[:len(audio) // 160 * 160].reshape(-1, 160)
        db = 20 * np.log10(np.sqrt((b ** 2).mean(1)) + 1e-9)
        ini = max(0, int((pal[0][1] - 0.2) * 100))
        suena = np.nonzero(db[ini:] > -30)[0]
        corre = min(0.6, max(0.0, (ini + suena[0]) / 100 - pal[0][1])) if len(suena) else 0.0
        fin = len(audio) / 16000
        pal = [[p, round(min(fin, a + corre), 3), round(min(fin, z + corre), 3)] for p, a, z in pal]
    guardado.write_text(json.dumps(pal, ensure_ascii=False), encoding="utf-8")
    return corregir(pal)


def energia(clip):
    """Volumen de la voz en dBFS cada 10 ms."""
    crudo = correr([FFMPEG, "-v", "error", "-i", clip, "-vn", "-ac", "1", "-ar", "16000",
                    "-f", "s16le", "-"]).stdout
    x = np.frombuffer(crudo, np.int16).astype(np.float32) / 32768
    return 20 * np.log10(np.sqrt((x[:len(x) // 160 * 160].reshape(-1, 160) ** 2).mean(1)) + 1e-9)


def ajustar_bordes(tr, db, palabras):
    """Whisper marca el inicio de una palabra un poco tarde y el corte se la come.
    Aqui cada borde se corre hasta donde la voz de verdad empieza y termina, sin
    invadir la palabra vecina."""
    for t in tr:
        e = db.get(t["clip"])
        if e is None or not t["w"] or not len(e):
            continue
        piso, voz = np.percentile(e, 10), np.percentile(e, 80)
        raya = piso + 0.3 * (voz - piso)
        pal = palabras[t["clip"]]
        antes = max([p[2] for p in pal if p[2] <= t["w"][0][1] + 1e-6], default=0.0)
        luego = min([p[1] for p in pal if p[1] >= t["w"][-1][2] - 1e-6], default=len(e) / 100)
        a, z = int(t["w"][0][1] * 100), int(t["w"][-1][2] * 100)
        tope = max(int(antes * 100), a - 45)
        # 5 bloques callados seguidos = ahi empezaba la palabra
        while a > tope and (e[max(0, a - 5):a] > raya).any():
            a -= 1
        tope = min(int(luego * 100), z + 40, len(e))
        while z < tope and (e[z:z + 5] > raya).any():
            z += 1
        t["a"] = max(antes, min(t["a"], a / 100 - 0.05), 0.0)
        t["b"] = max(t["b"], min(luego, z / 100 + 0.06))


# --------------------------------------------------- 2. decidir que queda ----
def termina(palabra):
    return bool(re.search(r"[.?!…]$", palabra))


def frases_de(clip, pal, entero):
    """Parte en frases: pausa de 0.6 s o punto."""
    salen, cur = [], []
    for p in pal:
        if cur and (p[1] - cur[-1][2] >= 0.6 or termina(cur[-1][0])):
            salen.append(cur)
            cur = []
        cur.append(p)
    if cur:
        salen.append(cur)
    return [{"clip": clip, "w": f, "entero": entero, "fuera": ""} for f in salen]


def marcar_cortes(frases):
    """Aplica la palabra de corte, que solo cuenta si va sola: entre pausas o signos.
    Asi "una frase corta y clara" no borra nada."""
    planas = [(f["clip"], p) for f in frases for p in f["w"]]
    partes, n = [], -1
    for f in frases:
        k = None
        for i, p in enumerate(f["w"]):
            n += 1
            if f["entero"] or norm(p[0]) not in MARCAS_CORTE:
                continue
            antes = planas[n - 1] if n else None
            luego = planas[n + 1] if n + 1 < len(planas) else None
            sola_a = (antes is None or antes[0] != f["clip"] or p[1] - antes[1][2] >= 0.25
                      or re.search(r"[.,;:?!…]$", antes[1][0]))
            sola_b = (luego is None or luego[0] != f["clip"] or luego[1][1] - p[2] >= 0.25
                      or re.search(r"[.,;:?!…]$", p[0]))
            if sola_a and sola_b:
                k = i
        if k is None:
            partes.append(f)
            continue
        if k == 0:
            previa = next((g for g in reversed(partes) if g["clip"] == f["clip"] and not g["fuera"]), None)
            if previa:
                previa["fuera"] = "dijiste corta"
        partes.append({**f, "w": f["w"][:k + 1], "fuera": "dijiste corta"})
        if f["w"][k + 1:]:
            partes.append({**f, "w": f["w"][k + 1:]})
    return partes


def marcar_repetidas(frases):
    """Si una frase arranca igual que una de las 3 siguientes, era una toma fallida."""
    vivas = [f for f in frases if not f["fuera"] and not f["entero"]]
    for i, f in enumerate(vivas):
        a = [x for x in (norm(p[0]) for p in f["w"]) if x]
        for g in vivas[i + 1:i + 4]:
            b = [x for x in (norm(p[0]) for p in g["w"]) if x]
            igual = 0
            while igual < min(len(a), len(b)) and a[igual] == b[igual]:
                igual += 1
            if a and igual >= (len(a) if len(a) < 3 else max(3, len(a) * 0.5)):
                f["fuera"] = "toma repetida"
                break


def marcar_guion(frases, texto):
    """Cada frase dicha se busca en el guion. Si dos tomas cubren el mismo pedazo de la
    misma linea, gana la ultima. Lo que no estaba escrito se va."""
    from difflib import SequenceMatcher
    lineas = [[x for x in map(norm, l.split()) if x] for l in texto.splitlines()]
    lineas = [l for l in lineas if l]
    buenas = []
    for f in (f for f in frases if not f["entero"] and f["fuera"] != "dijiste corta"):
        a = [x for x in (norm(p[0]) for p in f["w"]) if x]
        mejor = (0, 0, 0, 0)
        for k, l in enumerate(lineas):
            m = [b for b in SequenceMatcher(None, a, l, autojunk=False).get_matching_blocks() if b.size]
            if m and sum(b.size for b in m) > mejor[0]:
                mejor = (sum(b.size for b in m), k, m[0].b, m[-1].b + m[-1].size)
        igual, k, ini, fin = mejor
        f["fuera"] = "" if igual and (igual >= len(a) * 0.5 or igual >= len(lineas[k]) * 0.7) else "no esta en el guion"
        if f["fuera"]:
            continue
        for g, gk, gi, gf in buenas:
            if gk == k and min(fin, gf) - max(ini, gi) > 0.5 * (gf - gi):
                g["fuera"] = "toma repetida"
        buenas.append((f, k, ini, fin))
    for k, l in enumerate(lineas):
        dicho = {i for f, gk, a, b in buenas if gk == k and not f["fuera"] for i in range(a, b)}
        if len(dicho) < len(l) * 0.7:
            print(f"  aviso: la linea {k + 1} del guion no aparece completa en tus tomas")


def tramos(frases, info, pausa, db, palabras):
    """Frases a pedazos (clip, a, b), cortando las pausas largas de adentro."""
    res = []
    for f in frases:
        d = info[f["clip"]]["dur"]
        if f["entero"]:
            if not (res and res[-1]["clip"] == f["clip"]):
                res.append({"clip": f["clip"], "a": 0.0, "b": d, "w": []})
            res[-1]["w"] = res[-1]["w"] + f["w"]
            continue
        grupo = []
        for p in f["w"] + [None]:
            if grupo and (p is None or p[1] - grupo[-1][2] > pausa):
                res.append({"clip": f["clip"], "a": max(0.0, grupo[0][1] - 0.08),
                            "b": min(d, grupo[-1][2] + 0.14), "w": grupo})
                grupo = []
            if p:
                grupo.append(p)
    ajustar_bordes([t for t in res if not info[t["clip"]]["pantalla"]], db, palabras)
    juntos = []
    for t in res:
        if (juntos and juntos[-1]["clip"] == t["clip"] and t["a"] >= juntos[-1]["a"]
                and t["a"] - juntos[-1]["b"] < 0.06):
            juntos[-1]["b"] = max(juntos[-1]["b"], t["b"])
            juntos[-1]["w"] = juntos[-1]["w"] + t["w"]
        else:
            juntos.append(dict(t))
    # cada pedazo dura un numero entero de cuadros: si no, la imagen y la voz se
    # van separando un poco en cada corte
    for t in juntos:
        t["n"] = max(4, round((t["b"] - t["a"]) * FPS))
        t["d"] = t["n"] / FPS
    return juntos


# ----------------------------------------------------------- 3. graficos -----
def rgb(h, alfa=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (alfa,)


def luz(h):
    c = [x / 255 for x in rgb(h)[:3]]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def sobre(color):
    """Texto oscuro o blanco, el que mas contraste tenga encima de ese color."""
    def contraste(otro):
        a, b = sorted((luz(color), luz(otro)))
        return (b + .05) / (a + .05)
    return max((COLOR.get("fondo_oscuro", "#111111"), "#FFFFFF", "#111111"), key=contraste)


def envolver(d, texto, f, ancho):
    lineas, cur = [], ""
    for w in texto.split():
        if cur and d.textlength(f"{cur} {w}", font=f) > ancho:
            lineas.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lineas + [cur]


def caber(d, texto, ruta, tam, ancho, lineas, minimo=44):
    while True:
        f = ImageFont.truetype(ruta, tam)
        ls = envolver(d, texto, f, ancho)
        if (len(ls) <= lineas and max(d.textlength(x, font=f) for x in ls) <= ancho) or tam <= minimo:
            return f, ls, tam
        tam -= 4


def png_tarjeta(texto, path, tam, lineas, fondo, raya=None):
    """Tarjeta del gancho (con raya) o boton del CTA (sin raya)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f, ls, tam = caber(d, texto, fuente("titular")[1], tam, W - 240, lineas)
    alto, pie = int(tam * 1.12), 30 if raya else 0
    w = int(max(d.textlength(x, font=f) for x in ls)) + 104
    h = alto * len(ls) + 46 + pie
    x, y = (W - w) // 2, int(REEL.get("gancho_y", 300))
    d.rounded_rectangle([x, y, x + w, y + h], 32, fill=rgb(fondo))
    if raya:
        d.rounded_rectangle([x + 52, y + h - 32, x + w - 52, y + h - 22], 5, fill=rgb(raya))
    for i, l in enumerate(ls):
        d.text((W // 2, y + 23 + i * alto + alto // 2), l, font=f, fill=rgb(sobre(fondo)), anchor="mm")
    im.save(path)


def png_cierre(textos, path):
    fondo = COLOR.get("fondo_oscuro", "#111111")
    im = Image.new("RGB", (W, H), rgb(fondo)[:3])
    d = ImageDraw.Draw(im)
    estilo = [("italica", 92, sobre(fondo), 2), ("titular", 230, COLOR["acento"], 2),
              ("italica", 70, sobre(fondo), 3)]
    if len(textos) == 1:
        estilo = estilo[1:]
    bloques = []
    for t, (rol, tam, color, n) in zip(textos, estilo):
        f, ls, tam = caber(d, t, fuente(rol)[1], tam, W - 160, n)
        bloques += [(l, f, color, int(tam * 1.12)) for l in ls] + [("", None, "", 34)]
    y = (H - sum(b[3] for b in bloques)) // 2
    for l, f, color, alto in bloques:
        if f:
            d.text((W // 2, y + alto // 2), l, font=f, fill=rgb(color), anchor="mm")
        y += alto
    im.save(path)


# ------------------------------------------------------------- la cara -------
def buscar_cara(clip, i, tr, centro):
    """(arriba, abajo) de la cara en pixeles del reel, o None si no hay una clara."""
    try:
        import cv2
        det = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
    except (ImportError, AttributeError):
        return None
    w, h, cajas = W // 3, H // 3, []
    momentos = [t["a"] + t["d"] * f for t in tr for f in (0.25, 0.75)]
    momentos = momentos[::max(1, len(momentos) // 12)]
    for m in momentos:
        crudo = correr([FFMPEG, "-v", "error", "-ss", f"{m:.3f}", "-i", clip, "-frames:v", "1", "-vf",
                        f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}:(iw-ow)*{centro}:(ih-oh)/2,"
                        "format=gray", "-f", "rawvideo", "-"]).stdout
        if len(crudo) != w * h:
            continue
        caras = det.detectMultiScale(np.frombuffer(crudo, np.uint8).reshape(h, w), 1.1, 8, minSize=(w // 8, w // 8))
        if len(caras):
            cajas.append(max(caras, key=lambda c: c[2]))
    if len(cajas) < max(2, len(momentos) / 3):
        return None
    y, alto = np.median([c[1] for c in cajas]), np.median([c[3] for c in cajas])
    # el detector marca de las cejas a la boca: se agranda hasta el pelo y la barbilla
    return float((y - 0.12 * alto) * 3), float((y + 1.08 * alto) * 3)


def margen_subs(caras, acercar):
    """Margen inferior de los subtitulos. El tuyo si no tapa a nadie; si no, debajo
    de la barbilla; y si ahi no cabe, encima de la cabeza."""
    quiero, alto = SUBS.get("margen_inferior_px", 420), SUBS.get("tamano_px", 118) * SUBS.get("max_lineas", 2) * 1.05
    if not caras:
        return quiero
    arriba, abajo = min(c[0] for c in caras), max(c[1] for c in caras)
    if acercar > 1:                                     # el encuadre cercano agranda desde el 35 %
        eje = H * 0.35
        arriba = min(arriba, eje + (arriba - eje) * acercar)
        abajo = max(abajo, eje + (abajo - eje) * acercar)
    if H - quiero - alto >= abajo + 10 or H - quiero <= arriba - 10:
        return quiero
    minimo = int(H * 0.15)                              # mas abajo estan los botones de la app
    if H - minimo - alto >= abajo + 10:
        return int(H - abajo - 10 - alto)
    return int(H - arriba + 40)


# --------------------------------------------------------- 4. subtitulos -----
# palabras que no pueden cerrar una pantalla: se van con lo que sigue
SUELTAS = set("a an the and or but of to in on at for with your my his her its our their is are "
              "el la los las un una unos unas y e o u de del al en con por para que tu su mi se lo es".split())


def bloques_de(pal):
    """Agrupa en pantallas: pocas palabras, y siempre corta en punto o pausa."""
    maxp = (SUBS.get("palabras_por_pantalla") or [3, 5])[-1]
    maxc, maxl = SUBS.get("max_caracteres_linea", 16), SUBS.get("max_lineas", 2)

    def lineas(ws):
        ls = [[]]
        for w in ws:
            if ls[-1] and len(" ".join(x[0] for x in ls[-1] + [w])) > maxc:
                ls.append([])
            ls[-1].append(w)
        return ls
    salen, cur = [], []
    for p in pal:
        if cur and (len(cur) >= maxp or len(lineas(cur + [p])) > maxl or termina(cur[-1][0])
                    or len(cur[-1]) > 3 or p[1] - cur[-1][2] > 0.6):
            pasan = []
            if not (termina(cur[-1][0]) or len(cur[-1]) > 3 or p[1] - cur[-1][2] > 0.6):
                while len(cur) > 1 and norm(cur[-1][0]) in SUELTAS:
                    pasan.insert(0, cur.pop())
            salen.append(lineas(cur))
            cur = pasan
        cur.append(p)
    if cur:
        salen.append(lineas(cur))
    return salen


def reloj(t, base=100):
    """100 = formato ASS (h:mm:ss.cc), 1000 = formato SRT (hh:mm:ss,mmm)."""
    c = round(max(0, t) * base)
    h, m, s, r = c // (3600 * base), c // (60 * base) % 60, c // base % 60, c % base
    return f"{h:02d}:{m:02d}:{s:02d},{r:03d}" if base == 1000 else f"{h}:{m:02d}:{s:02d}.{r:02d}"


def escribir_subs(pal, ass, srt, total, margen, zonas=(), cajas=()):
    """zonas = [(a, b, margen)]: ratos con otro margen, porque la persona esta en otro sitio.
    cajas = [(a, b)]: ratos con recuadro detras, porque el fondo puede tener letras.
    Cada linea termina EXACTAMENTE donde empieza la siguiente. Si se solapan,
    libass apila en vez de sustituir y la frase se lee al reves."""
    def color(h):
        r, g, b, _ = rgb(h)
        return f"&H00{b:02X}{g:02X}{r:02X}"

    def limpia(t):
        t = re.sub(r"[.,;:]+$", "", t).replace("{", "").replace("}", "").replace("\\", "")
        return t.upper() if SUBS.get("mayusculas") else t

    blanco, acento = color(COLOR.get("texto", "#FFFFFF")), color(COLOR["acento"])
    resalta = SUBS.get("resaltar_palabra", True)
    bloques = bloques_de(pal)
    eventos, srts = [], []
    for i, ls in enumerate(bloques):
        ws = [w for l in ls for w in l]
        sig = bloques[i + 1][0][0][1] if i + 1 < len(bloques) else total
        fin = sig if sig - ws[-1][2] <= 0.6 else ws[-1][2] + 0.3
        srts.append(f"{i + 1}\n{reloj(ws[0][1], 1000)} --> {reloj(fin, 1000)}\n"
                    + "\n".join(" ".join(w[0] for w in l) for l in ls) + "\n")
        cortes = [w[1] for w in ws] + [fin] if resalta else [ws[0][1], fin]
        for k in range(len(cortes) - 1):
            a, z = reloj(cortes[k]), reloj(cortes[k + 1])
            if a == z:
                continue
            n, filas = 0, []
            for l in ls:
                fila = []
                for w in l:
                    t = limpia(w[0])
                    if resalta and n == k:
                        t = f"{{\\1c{acento}&}}{t}{{\\1c{blanco}&}}"
                    fila.append(t)
                    n += 1
                filas.append(" ".join(fila))
            raya = sorted({cortes[k], cortes[k + 1],
                           *(x for q in (*zonas, *cajas) for x in q[:2] if cortes[k] < x < cortes[k + 1])})
            for x, y in zip(raya, raya[1:]):
                if reloj(x) != reloj(y):
                    m = next((q[2] for q in zonas if q[0] <= (x + y) / 2 < q[1]), 0)
                    en_zona = any(q[0] <= (x + y) / 2 < q[1] for q in zonas)
                    estilo = "C" if not en_zona and any(q[0] <= (x + y) / 2 < q[1] for q in cajas) else "S"
                    eventos.append(f"Dialogue: 0,{reloj(x)},{reloj(y)},{estilo},,0,0,{m},," + "\\N".join(filas))
    ass.write_text(
        f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: S,{fuente('titular')[0]},{SUBS.get('tamano_px', 118)},{blanco},{blanco},&H00101010,"
        f"&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,{margen},1\n"
        f"Style: C,{fuente('titular')[0]},{SUBS.get('tamano_px', 118)},{blanco},{blanco},&H00101010,"
        f"&H00101010,-1,0,0,0,100,100,0,0,3,16,0,2,60,60,{margen},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        + "\n".join(eventos) + "\n", encoding="utf-8")
    srt.write_text("\n".join(srts), encoding="utf-8")


# -------------------------------------------------------------- 5. apoyo -----
def leer_apoyo(carpeta, pal, total):
    """(apoyos, sonidos sueltos). Cada uno entra cuando se dice su frase. Si la frase no
    esta, avisa y sigue."""
    f = carpeta / "apoyo.json"
    if not f.exists():
        return [], []
    dichas = [norm(p[0]) for p in pal]
    salen, sueltos, desde = [], [], 0
    for it in json.loads(f.read_text(encoding="utf-8-sig")):
        modo = it.get("modo", "lleno")
        if modo not in MODOS:
            raise SystemExit(f"apoyo.json: no existe el modo \"{modo}\". Hay: {', '.join(MODOS)}")
        archivo = carpeta / it["archivo"] if it.get("archivo") else None
        if archivo and not archivo.exists():
            raise SystemExit(f"apoyo.json pide {it['archivo']} y no esta en {carpeta}")
        busca = [x for x in map(norm, it["cuando"].split()) if x]
        donde = next((i for i in range(desde, len(dichas) - len(busca) + 1)
                      if dichas[i:i + len(busca)] == busca), None)
        if donde is None:
            print(f"  aviso: nadie dice \"{it['cuando']}\" (en ese orden), {it.get('archivo', 'su sonido')} no se usa")
            continue
        desde = donde + bool(archivo)
        a = round(pal[donde][1] * FPS) / FPS
        if not archivo:
            sueltos.append((a, it.get("sonido", "click")))
            continue
        salen.append({"archivo": archivo, "a": a, "b": min(total, a + float(it.get("segundos", 2.5))),
                      "modo": modo, "titulo": it.get("titulo", ""), "sonido": it.get("sonido"),
                      "imagen": archivo.suffix.lower() in IMAGEN_EXT})
    for x, y in zip(salen, salen[1:]):
        # nunca dos a la vez, ni un parpadeo de cara entre dos seguidos
        if x["b"] > y["a"] - 0.5:
            x["b"] = y["a"]
    return salen, sueltos


def encuadre(modo, caras):
    """(y donde empieza la persona, cuantos pixeles se sube su imagen) en cada modo."""
    if modo == "ventana":                               # la cabeza siempre a la misma altura
        sube = min(c[0] for c in caras) - 60 if caras else H * 0.14
        return ZONA_VENTANA, int(min(ZONA_VENTANA, max(0, sube)))
    sube = (min(c[0] for c in caras) + max(c[1] for c in caras)) / 2 - H * 0.27 if caras else H * 0.14
    return H // 2, int(min(H // 2, max(0, sube)))       # la cara al centro de la mitad de abajo


def zonas_subs(apoyo, caras, acercar):
    """Donde van los subtitulos mientras hay algo en pantalla que cambia el encuadre."""
    salen = []
    for x in apoyo:
        if x["modo"] == "ventana":
            m = H - (ZONA_VENTANA - 10)                 # entre la ventana y la cabeza
        elif x["modo"] == "escena":
            m = H - 1180 - int(SUBS.get("tamano_px", 118) * SUBS.get("max_lineas", 2) * 1.05)   # debajo de la ventana
        elif x["modo"] == "mitad" and caras:
            y, sube = encuadre("mitad", caras)
            m = margen_subs([(c[0] - sube + y, c[1] - sube + y) for c in caras], 1)
        else:
            continue
        salen.append((x["a"], x["b"], m))
    return salen


def pintar_ventanas(apoyo, tmp):
    """Los modos ventana y escena se dibujan aparte y entran al render como un video mas."""
    letra, k = fuente("titular")[1], 0
    for x in apoyo:
        if x["modo"] not in ("ventana", "escena"):
            continue
        n = round((x["b"] - x["a"]) * FPS)
        arriba = 450 if x.get("boton") else 350 if x["titulo"] else 240
        if x["modo"] == "ventana":
            alto = ZONA_VENTANA
            subs = int(SUBS.get("tamano_px", 118) * SUBS.get("max_lineas", 2) * 1.05)
            caja = (arriba, max(260, ZONA_VENTANA - 10 - subs - 24 - arriba))
        else:
            alto, caja = H, (450, 700)
        i = probe(x["archivo"])                         # una captura ancha se ve entera, no recortada
        justo = max(260, round(ventana.VENTANA_W * i["h"] / i["w"]))
        if justo < caja[1]:
            caja = (caja[0] + (0 if x["modo"] == "ventana" else (caja[1] - justo) // 2), justo)
        sale = tmp / f"ventana{k}.mp4"
        color = ventana.fondos(COLOR)
        tonemap = TONEMAP_HDR + "," if not x["imagen"] and i["hdr"] else ""
        ventana.dibujar(x, n, caja, alto, W, ventana.ENTRADAS[k % len(ventana.ENTRADAS)], color[k % len(color)],
                        x["titulo"], letra, sale, FFMPEG, FPS, tonemap)
        x["archivo"], x["imagen"], k = sale, False, k + 1


# ------------------------------------------------------------- 6. render -----
def bandera_filtro():
    """Desde ffmpeg 7 el grafo en archivo se pasa con -/filter_complex."""
    v = correr([FFMPEG, "-version"]).stdout.decode("utf-8", "replace")
    m = re.match(r"ffmpeg version n?(\d+)\.", v)
    return "-filter_complex_script" if m and int(m.group(1)) < 7 else "-/filter_complex"


def render(clips, info, tr, apoyo, capas, tmp, acercar, centro, lento, caras):
    """Una sola pasada: imagen a tmp/imagen.mp4 y voz a tmp/voz.wav."""
    args, fc, n_in, entrada, por_clip = [FFMPEG, "-v", "error", "-y"], [], 0, {}, {}
    for s, t in enumerate(tr):
        por_clip.setdefault(t["clip"], []).append(s)
    for c in por_clip:
        args += ["-i", clips[c]]
        entrada[c] = n_in
        n_in += 1
    fondo = COLOR.get("fondo_oscuro", "#111111").replace("#", "0x")
    for c, segs in por_clip.items():
        i = info[c]
        if i["pantalla"]:
            geom = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                    f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={fondo}")
        else:
            geom = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:(iw-ow)*{centro}:(ih-oh)/2"
        # el tone map va POR CLIP y despues de achicar: en 4K es mucho mas lento
        color = TONEMAP_HDR if i["hdr"] else "format=yuv420p"
        fc.append(f"[{entrada[c]}:v]{geom},{color},fps={FPS},setsar=1,split={len(segs)}"
                  + "".join(f"[v{s}]" for s in segs))
        if i["audio"]:
            voz = "anull" if i["pantalla"] else VOZ
            fc.append(f"[{entrada[c]}:a:0]aresample={SR},aformat=channel_layouts=stereo,{voz},"
                      f"asplit={len(segs)}" + "".join(f"[a{s}]" for s in segs))
    alterna = False
    for s, t in enumerate(tr):
        i, cerca = info[t["clip"]], ""
        if acercar > 1 and not i["pantalla"]:
            if alterna:
                cerca = f",crop=iw/{acercar}:ih/{acercar}:(iw-ow)/2:(ih-oh)*0.35,scale={W}:{H}"
            alterna = not alterna
        fc.append(f"[v{s}]trim=start={t['a']:.4f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=1,"
                  f"trim=end_frame={t['n']},setpts=PTS-STARTPTS{cerca},setsar=1[sv{s}]")
        if i["audio"]:
            fc.append(f"[a{s}]atrim={t['a']:.4f}:{t['a'] + t['d']:.4f},asetpts=PTS-STARTPTS,"
                      f"apad=whole_dur={t['d']:.4f},afade=t=in:d=0.02,"
                      f"afade=t=out:st={max(0, t['d'] - 0.03):.4f}:d=0.03[sa{s}]")
        else:
            fc.append(f"anullsrc=r={SR}:cl=stereo:d={t['d']:.4f}[sa{s}]")
    fc.append("".join(f"[sv{s}][sa{s}]" for s in range(len(tr))) + f"concat=n={len(tr)}:v=1:a=1[m][voz]")
    base = "m"
    for k, x in enumerate(apoyo):
        n = round((x["b"] - x["a"]) * FPS)
        parte = x["modo"] in ("mitad", "ventana")
        alto, sube = encuadre(x["modo"], caras) if parte else (H, 0)
        if x["imagen"]:
            args += ["-i", x["archivo"]]
            # se agranda al doble antes del zoom para que no tiemble
            mov = (f"scale={W * 2}:{alto * 2}:force_original_aspect_ratio=decrease,"
                   f"pad={W * 2}:{alto * 2}:(ow-iw)/2:(oh-ih)/2:color={fondo},"
                   f"zoompan=z='1+0.05*on/{n}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={n}:s={W}x{alto}:fps={FPS}")
        else:
            args += ["-t", f"{n / FPS + 0.2:.3f}", "-i", x["archivo"]]
            mov = (f"scale={W}:{alto}:force_original_aspect_ratio=increase,crop={W}:{alto},"
                   + (TONEMAP_HDR + "," if probe(x["archivo"])["hdr"] else "")
                   + f"fps={FPS},tpad=stop_mode=clone:stop_duration=10,trim=end_frame={n}")
        cuando = f"enable='between(t,{x['a'] - .001:.4f},{x['a'] + (n - .5) / FPS:.4f})'"
        if parte:
            # la persona baja sin achicarse y ahi se queda quieta
            fc.append(f"[{base}]split[b{k}][c{k}]")
            fc.append(f"[c{k}]crop={W}:{H - alto}:0:{sube}[d{k}]")
            fc.append(f"[b{k}][d{k}]overlay=0:{alto}:{cuando}[e{k}]")
            base = f"e{k}"
        fc.append(f"[{n_in}:v]{mov},format=yuv420p,setsar=1,setpts=PTS-STARTPTS+{x['a']:.4f}/TB[ap{k}]")
        fc.append(f"[{base}][ap{k}]overlay=0:0:eof_action=pass:{cuando}[f{k}]")
        base = f"f{k}"
        n_in += 1

    for k, (png, a, b) in enumerate(capas):
        args += ["-i", png]
        fc.append(f"[{base}][{n_in}:v]overlay=0:0:eof_action=repeat:enable='between(t,{a:.3f},{b:.3f})'[g{k}]")
        base = f"g{k}"
        n_in += 1
    fc.append(f"[{base}]subtitles=subs.ass:fontsdir=fuentes[h]")
    base = "h"
    if (tmp / "cierre.png").exists():
        args += ["-loop", "1", "-framerate", FPS, "-t", SEG_CIERRE, "-i", "cierre.png"]
        fc.append(f"[{n_in}:v]fps={FPS},format=yuv420p,setsar=1[ci]")
        fc.append(f"[{base}]format=yuv420p[h2]")
        fc.append("[h2][ci]concat=n=2:v=1:a=0[z]")
        base = "z"
    fc.append(f"[{base}]format=yuv420p[fin]")
    (tmp / "filtro.txt").write_text(";\n".join(fc), encoding="utf-8")
    args += [bandera_filtro(), "filtro.txt", "-map", "[fin]", "-c:v", "libx264",
             "-preset", "slow" if lento else "fast", "-crf", "16" if lento else "18",
             "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
             "-color_trc", "bt709", "-color_range", "tv", "imagen.mp4",
             "-map", "[voz]", "-c:a", "pcm_s16le", "voz.wav"]
    correr(args, cwd=tmp)


# -------------------------------------------------------------- 7. audio -----
def leer_wav(path):
    with wave.open(str(path)) as f:
        return np.frombuffer(f.readframes(f.getnframes()), np.int16).reshape(-1, 2).astype(np.float64) / 32768


def musica_de(cual, n, tmp):
    """Estereo de n muestras, o None. 'suave' se sintetiza: no tiene dueno."""
    if cual in ("", "no", None, False):
        return None
    if cual == "suave":
        m = np.stack(sfx.musica(n / SR + 1), 1)
    else:
        if not os.path.exists(cual):
            raise SystemExit(f"No encuentro la musica: {cual}")
        correr([FFMPEG, "-v", "error", "-y", "-i", cual, "-vn", "-ac", "2", "-ar", SR,
                "-c:a", "pcm_s16le", tmp / "musica.wav"])
        m = leer_wav(tmp / "musica.wav")
        m = np.tile(m, (int(np.ceil(n / len(m))), 1))
    m = m[:n] / max(np.sqrt((m[:n] ** 2).mean()), 1e-9)
    r = min(int(1.2 * SR), n // 2)                      # entra y sale despacio
    m[:r] *= np.linspace(0, 1, r)[:, None]
    m[-r:] *= np.linspace(1, 0, r)[:, None]
    return m


def mezclar(tmp, golpes, musica, vol_db, total, salida):
    """Voz + efectos + musica que baja sola cuando hablas. Nivelado en dos pasadas."""
    n = int(round(total * SR))
    voz = leer_wav(tmp / "voz.wav")[:n]
    mezcla = np.zeros((n, 2))
    mezcla[:len(voz)] = voz
    bloque = SR // 50
    e = np.sqrt((mezcla[:n // bloque * bloque].reshape(-1, bloque, 2) ** 2).mean((1, 2)))
    activa = e > 0.01
    nivel = np.sqrt((e[activa] ** 2).mean()) if activa.any() else 0.1
    for t, nombre, db in golpes:
        if isinstance(nombre, pathlib.Path):
            correr([FFMPEG, "-v", "error", "-y", "-i", nombre, "-ac", "2", "-ar", SR, "-c:a", "pcm_s16le",
                    tmp / "golpe.wav"])
            s = leer_wav(tmp / "golpe.wav")
        else:
            s = np.stack(getattr(sfx, nombre)(), 1)
        s = s / np.abs(s).max() * nivel * 10 ** (db / 20)
        i = int(t * SR)
        cabe = min(len(s), n - i)
        if cabe > 0:
            mezcla[i:i + cabe] += s[:cabe]
    if musica is not None:
        habla = np.convolve(activa.astype(float), np.ones(25) / 25, "same")   # medio segundo
        baja = np.interp(np.arange(n), (np.arange(len(habla)) + .5) * bloque, np.clip(habla * 2, 0, 1))
        db = vol_db + 9 * (1 - baja)                    # 9 dB mas alta cuando nadie habla
        mezcla += musica * (nivel * 10 ** (db / 20))[:, None]
    pico = max(np.abs(mezcla).max() / 0.95, 1)
    with wave.open(str(tmp / "mezcla.wav"), "w") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((mezcla / pico * 32767).astype(np.int16).tobytes())
    meta = f"loudnorm=I={LUFS}:TP={TP - 0.5}:LRA=11"
    r = correr([FFMPEG, "-hide_banner", "-nostats", "-i", tmp / "mezcla.wav", "-af",
                meta + ":print_format=json", "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    m = json.loads(re.search(r"\{[^{}]*input_i[^{}]*\}", r, re.S).group(0))
    if "inf" not in m["input_i"]:
        meta += (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                 f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    correr([FFMPEG, "-v", "error", "-y", "-i", tmp / "imagen.mp4", "-i", tmp / "mezcla.wav",
            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"{meta},aresample={SR}",
            "-ar", SR, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", salida])


def se_oye_todo(video, pal, idioma, cache):
    """Vuelve a transcribir el resultado: si un corte se comio una palabra, aqui sale."""
    from difflib import SequenceMatcher
    a = [x for x in (norm(p[0]) for p in pal) if x]
    b = [x for x in (norm(p[0]) for p in transcribir(video, idioma, cache)) if x]
    if not a:
        return
    faltan, iguales = [], 0
    for op, i, j, _, _ in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            iguales += j - i
        else:
            faltan += a[i:j]
    print(f"\nVoz\n{'-' * 60}\n  info  se entienden {iguales} de {len(a)} palabras en el video final")
    if faltan:
        print("  oye estas, al volver a transcribir salieron distintas: " + ", ".join(faltan[:12]))


# --------------------------------------------------------------- main --------
def numeros(s):
    return {int(x) for x in re.findall(r"\d+", s or "")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta", help="carpeta con tus clips, o un solo video")
    ap.add_argument("--solo-texto", action="store_true", help="solo transcribe y muestra que quita")
    ap.add_argument("--idioma", help="es, en... o auto. Si no, el de tu marca")
    ap.add_argument("--quitar", help="numeros de frase a quitar: 3,7")
    ap.add_argument("--dejar", help="numeros de frase a recuperar: 2")
    ap.add_argument("--guion", help="tu texto, una frase por linea: se queda con la ultima toma de cada una")
    ap.add_argument("--corrige", help='palabras que oyo mal: "red line=Redline; jeison=JSON"')
    ap.add_argument("--gancho", default="", help="texto de la tarjeta del principio")
    ap.add_argument("--cta", help="boton de los ultimos 3 segundos")
    ap.add_argument("--cierre", help="pantalla final, hasta 3 textos separados por |")
    ap.add_argument("--musica", help="suave, no, o la ruta a tu archivo")
    ap.add_argument("--acercar", type=float, help="1.06 alterna el encuadre en cada corte")
    ap.add_argument("--centro", type=float, default=0.5, help="si grabaste horizontal: 0 izquierda, 1 derecha")
    ap.add_argument("--nombre", default="reel")
    ap.add_argument("--maxima", action="store_true", help="codifica mas lento y con mas calidad")
    ap.add_argument("--rapido", action="store_true", help="no vuelve a transcribir el resultado")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    leer_corrige(a.corrige)
    t0 = time.time()

    origen = pathlib.Path(a.carpeta).resolve()
    if not origen.exists():
        raise SystemExit(f"No existe: {origen}")
    carpeta = origen.parent if origen.is_file() else origen
    de_apoyo = set()
    if (carpeta / "apoyo.json").exists():
        de_apoyo = {it.get("archivo") for it in json.loads((carpeta / "apoyo.json").read_text(encoding="utf-8-sig"))}
    clips = [origen] if origen.is_file() else sorted(
        p for p in carpeta.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXT and p.name not in de_apoyo)
    if not clips:
        raise SystemExit(f"No hay videos en {carpeta}")
    listo, tmp = carpeta / "listo", carpeta / "listo" / "_trabajo"
    (tmp / "fuentes").mkdir(parents=True, exist_ok=True)
    idioma = a.idioma or (CFG.get("marca") or {}).get("idioma", "es")

    print("\nTranscribiendo", flush=True)
    info, frases, palabras = [], [], {}
    for i, c in enumerate(clips):
        d = probe(c)
        d["pantalla"] = d["w"] / d["h"] < 0.5 or bool(
            re.search(r"rpreplay|screen.?record|pantalla|screen", c.name, re.I))
        info.append(d)
        pal = palabras[i] = transcribir(c, idioma, tmp) if d["audio"] else []
        print(f"  {c.name}: {d['dur']:.1f} s, {len(pal)} palabras"
              + (", HDR" if d["hdr"] else "") + (", pantalla: va entera" if d["pantalla"] else ""), flush=True)
        if d["pantalla"] and not pal:
            frases.append({"clip": i, "w": [], "entero": True, "fuera": ""})
        frases += frases_de(i, pal, d["pantalla"])

    frases = marcar_cortes(frases)
    if a.guion:
        marcar_guion(frases, pathlib.Path(a.guion).read_text(encoding="utf-8-sig"))
    else:
        marcar_repetidas(frases)
    quitar, dejar = numeros(a.quitar), numeros(a.dejar)
    lineas = []
    for n, f in enumerate(frases, 1):
        if n in quitar:
            f["fuera"] = "lo pediste"
        if n in dejar:
            f["fuera"] = ""
        marca = f"QUITADA ({f['fuera']})  " if f["fuera"] else ""
        dura = f"[{f['w'][-1][2] - f['w'][0][1]:.1f} s] " if f["w"] else ""
        lineas.append(f"{n:3d}. {dura}{marca}{' '.join(p[0] for p in f['w']) or '(sin voz)'}")
    (listo / "texto.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lineas))
    if a.solo_texto:
        print(f"\nGuardado en {listo / 'texto.txt'}")
        return

    quedan = []
    for f in frases:
        if not f["entero"]:
            f["w"] = [p for p in f["w"] if norm(p[0]) not in MULETILLAS]
        if not f["fuera"] and (f["w"] or f["entero"]):
            if f["w"]:                                  # marca donde acaba cada frase
                f["w"] = f["w"][:-1] + [(*f["w"][-1][:3], True)]
            quedan.append(f)
    if not quedan:
        raise SystemExit("\nNo quedo ninguna frase. Si el video no tiene voz, este motor no es para el.")
    usados = {f["clip"] for f in quedan}
    db = {c: energia(clips[c]) for c in usados if info[c]["audio"]}
    tr = tramos(quedan, info, float(REEL.get("pausa_maxima_s", 0.4)), db, palabras)
    acercar = float(a.acercar or REEL.get("acercar", 1.0))
    cara_de = {c: None if info[c]["pantalla"] else
               buscar_cara(clips[c], info[c], [t for t in tr if t["clip"] == c], a.centro) for c in sorted(usados)}
    caras = [c for c in cara_de.values() if c]
    margen = margen_subs(caras, acercar)

    pal, voz_total, cajas = [], 0.0, []
    for t in tr:
        if not cara_de[t["clip"]]:
            cajas.append((voz_total, voz_total + t["d"]))
        for p in t["w"]:
            pal.append((p[0], max(0, p[1] - t["a"]) + voz_total,
                        min(t["d"], max(0, p[2] - t["a"])) + voz_total, *p[3:]))
        voz_total += t["d"]

    for rol in ("titular", "italica"):
        shutil.copy(fuente(rol)[1], tmp / "fuentes")
    apoyo, sueltos = leer_apoyo(carpeta, pal, voz_total)
    escribir_subs(pal, tmp / "subs.ass", listo / f"{a.nombre}.srt", voz_total, margen,
                  zonas_subs(apoyo, caras, acercar), cajas)
    capas, golpes = [], []
    if a.gancho:
        png_tarjeta(a.gancho, tmp / "gancho.png", 92, 3, COLOR.get("fondo_claro", "#FFFFFF"),
                    COLOR.get("acento_2", COLOR["acento"]))
        capas.append(("gancho.png", 0, min([float(REEL.get("gancho_segundos", 4)) or voz_total, voz_total]
                                             + [x["a"] for x in apoyo if x["a"] > 0.8])))   # se va cuando entra otra cosa
    # cada cosa que entra suena a lo que es, y ningun sonido se repite en el video
    usados_sfx = set()
    for k, x in enumerate(apoyo):
        cual = x["sonido"] or ("transicion" if x["modo"] in ("lleno", "escena") else "imagen")
        if cual != "no":
            golpes.append((x["a"], sonidos.elegir(cual, f"{carpeta.name}-{k}", usados_sfx), -9))
    for k, (cuando, cual) in enumerate(sueltos):
        golpes.append((cuando, sonidos.elegir(cual, f"{carpeta.name}-s{k}", usados_sfx), -9))
    cta = REEL.get("cta", "") if a.cta is None else a.cta
    if cta:
        png_tarjeta(cta, tmp / "cta.png", 76, 2, COLOR["acento"])
        ini = max(0, voz_total - 3)
        capas = [(p, i, min(z, ini)) for p, i, z in capas]
        capas.append(("cta.png", ini, voz_total + 1))
        for x in apoyo:
            if x["b"] > ini and x["modo"] in ("ventana", "escena"):
                if x["titulo"]:
                    print(f"  aviso: \"{x['titulo']}\" no se pone, ahi va el boton final")
                x["titulo"], x["boton"] = "", True
        golpes.append((ini, sonidos.elegir("texto", carpeta.name, usados_sfx), -8))
    cierre = [x.strip() for x in a.cierre.split("|")] if a.cierre is not None else REEL.get("cierre", [])
    cierre = [x for x in cierre if x][:3]
    (tmp / "cierre.png").unlink(missing_ok=True)
    total = voz_total
    if cierre:
        png_cierre(cierre, tmp / "cierre.png")
        golpes.append((voz_total, "chime", -8))
        total += SEG_CIERRE
    if not REEL.get("efectos", True):
        golpes = []

    crudo = sum(i["dur"] for i in info)
    print(f"\nRender: de {crudo:.1f} s crudos a {total:.1f} s, {len(tr)} pedazos, {len(apoyo)} apoyos, "
          + (f"cara encontrada, subtitulos a {margen} px de abajo" if caras else "sin cara clara"), flush=True)
    pintar_ventanas(apoyo, tmp)
    render(clips, info, tr, apoyo, capas, tmp,
           acercar, a.centro, a.maxima, caras)
    musica = musica_de(a.musica or REEL.get("musica", "suave"), int(round(total * SR)), tmp)
    final = listo / f"{a.nombre}.mp4"
    mezclar(tmp, golpes, musica, float(REEL.get("volumen_musica_db", -24)), total, final)
    if musica is not None:
        mezclar(tmp, golpes, None, 0, total, listo / f"{a.nombre}-sin-musica.mp4")
    print(f"Listo en {time.time() - t0:.0f} s: {final}")

    if not a.rapido:
        se_oye_todo(final, pal, idioma, tmp)
    sys.stdout.flush()
    raise SystemExit(subprocess.run(
        [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "verificar_reel.py"),
         str(final), str(tmp / "subs.ass")]).returncode)


if __name__ == "__main__":
    main()
