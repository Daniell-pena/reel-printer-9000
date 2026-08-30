"""
Efectos de sonido sintetizados con numpy. Cero descargas.

PORTADO desde el pipeline original. Las rutas de maquina salen de config.py.

TODAVIA ESPECIFICO DEL PROYECTO (mover a proyectos/<nombre>/proyecto.json):
  - ninguno. Este archivo ya es generico.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FFMPEG, FFPROBE, RAIZ, base_de   # noqa: F401

BASE = base_de(os.environ.get("PROYECTO", "mi-reel"))
OUT = os.path.join(BASE, "sfx")
os.makedirs(OUT, exist_ok=True)

"""Sintetiza los efectos y la cama musical del reel, en estereo y a 48 kHz.

Los que venian del reel-02 estan sordos. Medido, el 99.5% de su energia cae por
debajo de:

    pop     1266 Hz      un golpe sin chasquido, sin ataque
    chime   1828 Hz      un tono casi puro, sin brillo de campana
    music   1031 Hz      un zumbido grave, no musica

Aqui se hacen con lo que les falta: transitorio de ataque real, parciales
inarmonicos en la campana, y una progresion de acordes de verdad en la cama.
Warm, no estridente: todo se filtra por arriba, porque Daniel los quiere
"warm no fuertes".

    python growth/tools/tanda1_sfx.py
"""
import os, wave

import numpy as np

SR = 48000


def guardar(nombre, izq, der=None):
    """Escribe estereo 16 bits, normalizado con algo de aire para no saturar."""
    der = izq if der is None else der
    a = np.stack([izq, der], 1)
    a = a / max(np.abs(a).max(), 1e-9) * 0.89
    with wave.open(f"{OUT}/{nombre}.wav", "w") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((a * 32767).astype(np.int16).tobytes())
    return a


def banda(x, lo, hi):
    """Filtro por FFT. Para sonidos cortos es exacto y no arrastra fase."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    # bordes suaves, para que no suene a filtro
    m = np.clip((f - lo) / max(lo * .5, 1), 0, 1) * np.clip((hi - f) / (hi * .35), 0, 1)
    return np.fft.irfft(X * m, len(x))


def t(dur):
    return np.arange(int(dur * SR)) / SR


def whoosh(dur=0.52):
    """Ruido con la banda barriendo de grave a agudo y volviendo. Es el aire."""
    x = t(dur); n = np.random.default_rng(7).normal(0, 1, len(x))
    fase = np.sin(np.pi * x / dur)                     # 0 -> 1 -> 0
    fuera = np.zeros(len(x))
    # el barrido se hace por tramos: cada tramo lleva su banda
    for i in range(24):
        a, b = int(i * len(x) / 24), int((i + 1) * len(x) / 24)
        c = 380 + 5200 * fase[(a + b) // 2] ** 1.4     # centro de la banda
        fuera[a:b] = banda(n[a:b], c * .45, c * 2.1)
    env = np.sin(np.pi * x / dur) ** 1.8
    fuera *= env
    # estereo: el mismo aire con la banda un pelo corrida en cada lado
    return fuera, banda(fuera, 300, 11000) * .92


def pop(dur=0.20):
    """Chasquido de ataque + cuerpo con caida de tono. Lo que le faltaba al viejo."""
    x = t(dur)
    ataque = banda(np.random.default_rng(3).normal(0, 1, len(x)), 1800, 9000)
    ataque *= np.exp(-x * 420)                          # 2 ms y fuera
    f = 190 * np.exp(-x * 16)                           # el tono cae, eso es el "pop"
    cuerpo = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 26)
    medio = banda(np.random.default_rng(4).normal(0, 1, len(x)), 900, 3400) * np.exp(-x * 90) * .5
    y = ataque * .85 + cuerpo * 1.0 + medio
    return y, y * .97


def click(dur=0.09):
    """Corto y suave. Marca sin picar el oido."""
    x = t(dur)
    y = banda(np.random.default_rng(11).normal(0, 1, len(x)), 1500, 6200)
    y *= np.exp(-x * 300)
    y += np.sin(2 * np.pi * 2400 * x) * np.exp(-x * 260) * .35
    return y, y * .95


def chime(dur=1.6):
    """Campana: parciales INARMONICOS, cada uno con su caida. Por eso suena a metal."""
    x = t(dur); f0 = 784.0                              # sol
    # relaciones de campana, no multiplos enteros
    partes = [(1.00, 1.00, 2.6), (2.00, 0.42, 3.4), (2.76, 0.30, 4.2),
              (5.40, 0.14, 6.0), (8.93, 0.07, 8.5)]
    y = np.zeros(len(x))
    for r, amp, dec in partes:
        y += amp * np.sin(2 * np.pi * f0 * r * x + r) * np.exp(-x * dec)
    y += banda(np.random.default_rng(5).normal(0, 1, len(x)), 2600, 9000) * np.exp(-x * 150) * .22
    y = banda(y, 180, 12000)                            # warm: nada por encima de 12k
    # estereo: los parciales altos abren un poco a la derecha
    return y, (y * .9 + banda(y, 2000, 12000) * .18)


def raya(dur=0.34):
    """La tachadura del reel 2: un roce que va de izquierda a derecha.

    Es ruido de banda estrecha con el centro subiendo, mas corto y mas seco que el
    whoosh. Suena a raya de marcador, no a viento, porque eso es lo que hace el
    grafico: dibujar una linea de un lado al otro."""
    x = t(dur); n = np.random.default_rng(31).normal(0, 1, len(x))
    y = np.zeros(len(x))
    for i in range(20):
        a, b = int(i * len(x) / 20), int((i + 1) * len(x) / 20)
        c = 900 + 2600 * (i / 19) ** 1.2
        y[a:b] = banda(n[a:b], c * .7, c * 1.9)
    y *= np.exp(-x * 3.0) * np.minimum(x / .012, 1)   # ataque rapido, cola corta
    y += np.sin(2 * np.pi * 320 * x) * np.exp(-x * 30) * .18   # el cuerpo del trazo
    return y, banda(y, 400, 9000) * .93


def baja(dur=0.9):
    """El apagon: seis luces que se apagan. Un tono que CAE, no que sube.

    Va con dos voces separadas una quinta para que no suene a sirena de dibujo
    animado, y todo por debajo de 3 kHz: es un sonido de peso, no de brillo."""
    x = t(dur)
    f = 430 * np.exp(-x * 1.9)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR)
    y += .45 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    y *= np.minimum(x / .03, 1) * np.exp(-x * 2.4)
    y = banda(y, 70, 3000)
    return y, y * .96


def musica(dur=24.0, bpm=88):
    """Cama tibia con progresion real: Fmaj7 - Cmaj7 - Am7 - G, dos vueltas.

    Pad de voces desafinadas entre si (eso da el ancho), bajo, y un arpegio muy
    bajito que marca el pulso sin robar atencion a su voz."""
    x = t(dur)
    compas = 4 * 60 / bpm
    acordes = [[349.23, 440.00, 523.25, 659.25],        # Fmaj7
               [261.63, 329.63, 392.00, 493.88],        # Cmaj7
               [220.00, 261.63, 329.63, 392.00],        # Am7
               [196.00, 246.94, 293.66, 392.00]]        # G
    L = np.zeros(len(x)); R = np.zeros(len(x))
    rng = np.random.default_rng(21)
    for i in range(int(np.ceil(dur / compas))):
        a, b = int(i * compas * SR), min(int((i + 1) * compas * SR) + int(.6 * SR), len(x))
        if a >= len(x): break
        xs = np.arange(b - a) / SR
        env = np.minimum(xs / .55, 1) * np.exp(-np.maximum(xs - compas * .7, 0) * 1.6)
        ac = acordes[i % 4]
        for j, f in enumerate(ac):
            for det in (-.4, .4):                       # dos voces por nota = ancho
                v = np.sin(2 * np.pi * (f + det) * xs + rng.random() * 6.28)
                v += .28 * np.sin(2 * np.pi * 2 * (f + det) * xs)   # un armonico, da cuerpo
                pan = .5 + .32 * (j / 3 - .5) * (1 if det > 0 else -1)
                L[a:b] += v * env * (1 - pan) * .5
                R[a:b] += v * env * pan * .5
        # bajo, una octava por debajo de la fundamental
        ba = np.sin(2 * np.pi * ac[0] / 2 * xs) * env * .55
        L[a:b] += ba; R[a:b] += ba
        # arpegio: una nota por negra, muy corta
        for k in range(4):
            p = a + int(k * compas / 4 * SR)
            if p + int(.5 * SR) > len(x): break
            xs2 = np.arange(int(.5 * SR)) / SR
            nota = ac[(k * 2) % len(ac)] * 2
            pl = np.sin(2 * np.pi * nota * xs2) * np.exp(-xs2 * 9) * .17
            L[p:p + len(pl)] += pl * .8; R[p:p + len(pl)] += pl
    # warm: fuera lo agudo, y un poco de aire en el suelo
    L = banda(L, 55, 5200); R = banda(R, 55, 5200)
    return L, R


def main():
    os.makedirs(OUT, exist_ok=True)
    hechos = [("whoosh", whoosh()), ("pop", pop()), ("click", click()),
              ("chime", chime()), ("raya", raya()), ("baja", baja()),
              ("music", musica())]
    print("  archivo      dur    99.5% de energia bajo   ancho estereo")
    for nombre, (l, r) in hechos:
        a = guardar(nombre, l, r)
        m = a.mean(1)
        X = np.abs(np.fft.rfft(m * np.hanning(len(m))))
        f = np.fft.rfftfreq(len(m), 1 / SR)
        corte = f[np.searchsorted(np.cumsum(X) / X.sum(), 0.995)]
        ancho = np.abs(a[:, 0] - a[:, 1]).mean() / max(np.abs(m).mean(), 1e-9)
        print(f"  {nombre:10s} {len(m)/SR:5.2f}s {corte:12.0f} Hz {ancho:16.2f}")


if __name__ == "__main__":
    main()
