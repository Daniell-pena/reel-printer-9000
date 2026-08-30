"""
Subtitulos ASS + overlay de graficos + mezcla y master de audio.

PORTADO desde el pipeline original. Las rutas de maquina salen de config.py.

TODAVIA ESPECIFICO DEL PROYECTO (mover a proyectos/<nombre>/proyecto.json):
  - ESTILO: el tamano y la fuente deben salir de config.SUBS y config.fuente()
  - ARREGLOS: las correcciones a Whisper son de ESTE guion
  - CUES / GRAFICOS / CORTES: los tiempos son de ESTE reel
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FFMPEG, FFPROBE, RAIZ, base_de   # noqa: F401

BASE = base_de(os.environ.get("PROYECTO", "mi-reel"))
SFX = os.path.join(BASE, "sfx")
FONTS = os.path.join(RAIZ, "fonts")

"""Pone los motion graphics, los subtitulos y el sonido sobre el reel 2 ya montado.

Es el gemelo de tanda1_overlay.py, que hizo el reel 1. La cadena de audio, el
estilo de subtitulos y los niveles son los MISMOS: lo unico que cambia es el
guion, y por tanto la lista de gestos y el texto.

TRES REGLAS QUE MANDAN, de Daniel, 2026-08-29:

  1. "cada 3 segundos debes o un sound effect o una transicion brusca, o un zoom
     in, o un zoom out". Aqui se cuentan como golpe: los cortes (que ya traen su
     movimiento de camara desde tanda1_build.py), los graficos que aterrizan, y
     estos efectos. La comprobacion del final falla si dos golpes seguidos se
     separan mas de 3 s.

  2. "sonido que haga sentido en la vida real del grafico". Cada efecto de aqui
     abajo nombra el gesto que acompana. Si un gesto se mueve en hf2/index.html,
     su sonido se mueve con el. Ninguno esta de relleno.

  3. "usa fotos reales del sistema siempre". Las dos capturas del remate salen de
     la app de verdad: hf2/assets/aviso.png es el SMS que recibio la clienta y
     panel.png es su ficha en el panel del staff, recortada por encima del
     telefono y el correo para no publicar datos de nadie.

    python growth/tools/tanda1_overlay2.py            -> reel2-FINAL.mp4
    SIN_MUSICA=1 python growth/tools/tanda1_overlay2.py  -> ...-sinmusica.mp4
"""
import json, os, shutil, subprocess

NOMBRE = os.path.basename(BASE)
REEL, OVER = f"{BASE}/out/{NOMBRE}.mp4", f"{BASE}/graficos/renders/overlay.mov"
FINAL = f"{BASE}/out/{NOMBRE}-FINAL.mp4"

# El ffmpeg del PATH lo bloquea Application Control de Windows. Ver tanda1_build.py.

# Copiado literal de reel-02/subs.ass, igual que en el reel 1. No tocar.
ESTILO = ("Style: Main,Anton,112,&H00FFFFFF,&H000000FF,&HD0000000,&HB0000000,"
          "0,0,0,0,100,100,2,0,1,6,5,2,60,60,300,1")
GRUPO = 3

# Whisper oye mal tres sitios de este montaje. Los tiempos suyos SI valen, el texto
# no. Se corrige por indice de palabra, no buscando y reemplazando, porque "the one"
# aparece seis veces y un reemplazo ciego tocaria las seis.
#   6  "G's"    -> en realidad dice "You just"
#   23 "p"      -> parte de "11 p.m."; se junta todo en la 23 y la 24 se queda vacia
#   36 "not"    -> dice "no", de "no-shows"
ARREGLOS = {6: "You just", 23: "PM,", 24: "", 36: "no"}

# (segundo, efecto, volumen, que gesto acompana)
CUES = [
    (1.02,  "pop",    0.19, "baja la placa negra y cae la palabra EASY"),
    (1.46,  "raya",   0.19, "la tachadura cruza EASY y la desmiente"),
    (1.88,  "whoosh", 0.17, "la placa sale DESPUES del corte, tapandolo"),
    (2.70,  "click",  0.13, "icono 1, la jeringa"),
    (3.68,  "click",  0.13, "icono 2, la recepcion"),
    (4.76,  "click",  0.13, "icono 3, el megafono"),
    (5.68,  "click",  0.13, "icono 4, el mensaje de las 11"),
    (8.22,  "click",  0.13, "icono 5, la caja de pedidos"),
    (9.98,  "click",  0.14, "icono 6, la silla vacia"),
    (11.84, "pop",    0.17, "icono 7: la que se fue. Pesa mas, por eso no es un click"),
    (13.40, "baja",   0.15, "se apagan los seis primeros, queda el septimo"),
    (15.10, "whoosh", 0.19, "sube la placa: entra el producto de verdad"),
    (15.34, "chime",  0.15, "el telefono con el SMS que le llego a la clienta"),
    (16.70, "click",  0.14, "se posa su ficha real del panel de staff"),
    (17.20, "click",  0.11, "la ficha da un latido antes de irse"),
    (17.62, "whoosh", 0.17, "la placa sale y el reaparece para el cierre"),
    (17.90, "chime",  0.16, "el abre la mano en 'seven day free trial'"),
    (19.24, "pop",    0.18, "senala, y la tarjeta salta a LINK IN BIO"),
]
VOL_MUSICA = 0.12
GOLPE_MAX = 3.0     # lo que pidio: nunca mas de 3 s sin que pase algo

# Los cortes del montaje, acumulando las duraciones que imprimio tanda1_build.py.
# Cada uno trae ademas su propio movimiento de camara, asi que cuenta como golpe.
CORTES = [0.00, 1.88, 3.54, 5.55, 7.76, 9.39, 11.16, 14.90]
# Cuando aterriza cada grafico en hf2/index.html. Tambien son golpes.
GRAFICOS = [1.02, 1.46, 1.88, 2.55, 2.70, 3.68, 4.76, 5.68, 8.22, 9.98, 11.84,
            13.40, 14.50, 15.10, 15.66, 16.00, 16.34, 16.70, 17.20, 17.60, 17.90, 19.24]

SIN_MUSICA = os.environ.get("SIN_MUSICA") == "1"


def hms(t):
    return f"{int(t//3600)}:{int(t//60)%60:02d}:{t%60:05.2f}"


def subtitulos(words, destino):
    """Agrupa de a tres y corta en la puntuacion, igual que el reel 1."""
    lineas, act = [], []
    for i, (a, b, t) in enumerate(words):
        if not t:
            continue
        act.append((a, b, t))
        if len(act) >= GRUPO or t.endswith((".", ",", "?", "!")) or i == len(words) - 1:
            lineas.append(act); act = []
    if act:
        lineas.append(act)
    with open(destino, "w", encoding="utf-8") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n"
                "WrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
                "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
                "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
                f"MarginL, MarginR, MarginV, Encoding\n{ESTILO}\n\n[Events]\n"
                "Format: Layer, Start, End, Style, Name, MarginL, MarginR, Effect, Text\n")
        # Cada linea se estira HASTA que empieza la siguiente, ni un milisegundo mas.
        # Con el +0.06 del reel 1 se solapaban 60 ms en cada cambio, y libass no
        # sustituye una linea por otra: las apila, y la nueva queda ARRIBA. O sea la
        # frase se leia al reves durante dos cuadros, veintiseis veces en 20 s.
        for i, g in enumerate(lineas):
            txt = " ".join(w[2] for w in g).upper()
            fin = lineas[i + 1][0][0] if i + 1 < len(lineas) else g[-1][1] + 0.30
            f.write(f"Dialogue: 0,{hms(g[0][0])},{hms(max(fin, g[-1][1]))},Main,,0,0,,{txt}\n")
    return len(lineas)


def revisar_ritmo():
    """Ningun hueco de mas de GOLPE_MAX entre dos cosas que pasan en pantalla."""
    golpes = sorted(set(round(t, 2) for t in
                        CORTES + GRAFICOS + [c[0] for c in CUES]))
    huecos = [(a, b, b - a) for a, b in zip(golpes, golpes[1:])]
    peor = max(huecos, key=lambda h: h[2])
    return golpes, peor


def main():
    final = FINAL.replace(".mp4", "-sinmusica.mp4") if SIN_MUSICA else FINAL
    words = json.load(open(f"{BASE}/r2_words.json", encoding="utf-8"))
    for i, t in ARREGLOS.items():
        words[i][2] = t
    subs = f"{BASE}/subs2.ass"
    n = subtitulos(words, subs)

    dur = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", REEL], capture_output=True, text=True).stdout)
    golpes, peor = revisar_ritmo()
    print(f"  {n} lineas de subtitulo, reel de {dur:.2f}s")
    print(f"  {len(golpes)} golpes en pantalla, el hueco mayor es {peor[2]:.2f}s "
          f"({peor[0]:.2f} -> {peor[1]:.2f})")
    assert peor[2] <= GOLPE_MAX, f"hueco de {peor[2]:.2f}s sin nada, el tope es {GOLPE_MAX}"
    assert CUES[-1][0] < dur, "hay un efecto despues de que acabe el reel"

    entradas = ["-i", REEL, "-i", OVER, "-i", f"{SFX}/music.wav"]
    for _, ef, _, _ in CUES:
        entradas += ["-i", f"{SFX}/{ef}.wav"]

    # cwd en BASE y rutas relativas: los dos puntos de "C:" rompen el parser de
    # filtros de ffmpeg en Windows.
    os.makedirs(f"{BASE}/fonts", exist_ok=True)
    shutil.copy(f"{FONTS}/Anton-Regular.ttf", f"{BASE}/fonts/Anton-Regular.ttf")

    ramas = [
        f"[2:a]atrim=0:{dur:.2f},asetpts=N/SR/TB,volume={0 if SIN_MUSICA else VOL_MUSICA},"
        f"afade=t=in:d=0.8,afade=t=out:st={dur - 1.2:.2f}:d=1.2[mus]",
    ]
    mezcla = "[0:a][mus]"
    for i, (t, ef, v, _) in enumerate(CUES):
        ramas.append(f"[{3 + i}:a]adelay={int(t * 1000)}|{int(t * 1000)},volume={v}[s{i}]")
        mezcla += f"[s{i}]"
    # normalize=0 suma en vez de promediar, para que su voz no baje al meter musica.
    ramas.append(f"{mezcla}amix=inputs={2 + len(CUES)}:normalize=0:dropout_transition=0,"
                 "alimiter=limit=0.95,aresample=48000[ao]")

    # La mezcla se hace aparte para poder MEDIRLA. Sumar musica y efectos sobre una
    # voz que ya venia a -14 LUFS deja el master por encima, y un limitador solo
    # recorta picos: no baja la sonoridad. Se mide y se corrige con ganancia
    # constante, que es lo unico que no bombea el ruido de sala en las pausas.
    mix = f"{BASE}/seg/mix2.wav"
    subprocess.run([FFMPEG, "-y", "-v", "error", *entradas, "-filter_complex",
                    ";".join(ramas), "-map", "[ao]", "-c:a", "pcm_s16le", mix], check=True)
    r = subprocess.run([FFMPEG, "-v", "info", "-i", mix, "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    norm = (f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={j['input_i']}"
            f":measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
            f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}")
    print(f"  mezcla medida en {j['input_i']} LUFS, se normaliza a -14")

    # aresample=48000 DESPUES del loudnorm: ese filtro saca 192 kHz, y sin esto el
    # AAC acaba escribiendo 96 kHz, que no es un formato de entrega normal.
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", REEL, "-i", OVER, "-i", mix,
                    "-filter_complex",
                    "[0:v][1:v]overlay=0:0:format=auto[ov];"
                    "[ov]subtitles=subs2.ass:fontsdir=fonts[vo];"
                    f"[2:a]{norm},aresample=48000[ao]",
                    "-map", "[vo]", "-map", "[ao]",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                    "-t", f"{dur:.2f}", final], check=True, cwd=BASE)

    v = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,duration", "-of", "csv=p=0", final],
                       capture_output=True, text=True).stdout.strip()
    print(f"-> {final}   {v}")
    for t, ef, vol, motivo in CUES:
        print(f"     {t:5.2f}s  {ef:6s} {vol:.2f}   {motivo}")


if __name__ == "__main__":
    main()
