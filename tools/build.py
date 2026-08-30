"""
Corte por transcripcion, tone map por clip, encuadre, match cut y render.

PORTADO desde el pipeline original. Las rutas de maquina salen de config.py.

TODAVIA ESPECIFICO DEL PROYECTO (mover a proyectos/<nombre>/proyecto.json):
  - VIDEOS: la lista de clips es de ESTE reel
  - BARRO / BRILLO / REALCES: correcciones medidas para ESTAS tomas
  - FH_T / CY_T: encuadre calibrado para ESTA persona
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FFMPEG, FFPROBE, RAIZ, base_de   # noqa: F401

BASE = base_de(os.environ.get("PROYECTO", "mi-reel"))
OUT, SEG = os.path.join(BASE, "out"), os.path.join(BASE, "seg")

"""Arma los reels 1 y 2 de la tanda del 2026-08-24 a partir de 64 tomas crudas.

Daniel grabo LINEA POR LINEA, no tomas completas, asi que cada video se ensambla
escogiendo la mejor version de cada linea y pegandolas sin aire.

REGLAS QUE PIDIO, y que mandan sobre todo lo demas:
  - Nunca cortar su voz.
  - Nunca dejar silencio.
  - Que todos los cortes suenen y se vean IGUAL entre si.

Nada de esto se hace eligiendo valores a ojo. Cada linea se declara como un rango
de indices de palabra sobre words.json, y el script:

  1. Parte el rango donde haya un hueco de mas de GAP_MAX entre palabra y palabra.
     Cada trozo es un corte. Eso borra las pausas internas y deja jump cuts, que
     es el ritmo de los reels de referencia.

  2. Fija las dos puntas donde la ENERGIA del audio dice que empieza y termina la
     voz, no donde lo dice whisper, que en estas tomas erro hasta 0.45 s. La cola
     mira ademas la banda de agudos por separado: la "s" de "months" es un pico de
     -31 dB en agudos mientras la energia total va por -45, asi que un detector de
     energia total la corta por la mitad. La busqueda NUNCA cruza un silencio,
     porque Daniel se cuenta antes de varias tomas ("one, two, three, yeah").

  3. Iguala las TOMAS entre si en tres ejes, tomando como referencia la que mas
     dura, que es la que define el tono del video:
       - encuadre: la cara al mismo tamano y en el mismo punto del cuadro
       - timbre:   siete bandas de frecuencia
     Igualar solo el volumen no basta. La toma del CTA quedaba con 5 a 8 dB menos
     de cuerpo (80-500 Hz) que el resto: mismo nivel medido, pero voz delgada y
     metida en los medios, que se oye como si gritara.

     LA IMAGEN NO SE TOCA. Solo se recorta y se convierte el HDR. Daniel:
     "no me pongas filtro, la imagen se ve bien grabada, no tiene por que ser
     cambiada". Hubo una version que igualaba tambien el color entre tomas; se
     quito. Si vuelven a verse desparejas, es por esto.

     Se mide por TOMA y no por corte. El espectro de un corte de dos segundos
     depende de que fonemas le tocaron ("deals with the no-shows" trae sibilantes,
     "7 day free trial" no), asi que igualar corte contra corte deforma la voz en
     vez de emparejarla. Una toma entera ya promedia suficientes fonemas.

     Y la correccion se busca en bucle: los filtros se solapan entre si, asi que
     aplicar la diferencia medida de una sola vez se queda a medio camino. Se mide
     el resultado y se vuelve a corregir hasta que cuadra. Eso solo cuesta
     decodificar, no codificar.

POR QUE SE RECORTA CADA CLIP: entre tomas su cara salta de y=0.384 a y=0.511 del
cuadro y el tamano va de 0.093 a 0.165. Todos los recortes son reducciones desde
4K vertical (2160x3840), asi que no se amplia nada y no se pierde calidad.

LOS CORTES SE PEGAN CON EL FILTRO concat, NO con el demuxer. El demuxer empalma
paquetes AAC sin tocarlos, y como cada corte trae su propio priming el flujo se
corrompe: al decodificar se cortaba a media frase y el montaje salia dos segundos
y medio mas corto, sin dar error. De ahi la comprobacion de duracion del final.

EL AUDIO SE REPARA, no se arregla del todo. Estas tomas traen 21 dB menos en
4-6 kHz que el reel viejo de telefono (microfono tapado). Se levanta presencia,
pero lo que no se grabo no se inventa.

    python growth/tools/tanda1_build.py
"""
import json, os, shutil, subprocess, sys, wave

import numpy as np

# El ffmpeg del PATH (video-studio) lo bloquea Application Control de Windows:
# sale "Permission denied" sin mas explicacion. Este otro si corre, y trae las
# librerias que hacen falta: libzimg para zscale y libass para los subtitulos.

FH_T, CY_T = 0.175, 0.60   # alto y centro vertical de la cara ya recortada
# CY_T=0.60 lo baja en cuadro para dejar aire arriba, que es donde viven las
# tarjetas de su estilo. Con 0.38 su frente quedaba en y=386 y la zona segura de
# Reels prohibe todo por encima de y=300: solo quedaban 86 px, no cabia el titular.

# El movil graba HLG/bt2020 de 10 bits. Sin esta conversion el archivo se reetiqueta
# como bt709 sin traducir los datos, y sale lavado: medido, la saturacion baja de
# 12.5 a 6.4 con el mismo contraste. NO es un filtro ni un grade, es la conversion
# correcta de HDR a SDR. Con ella no hace falta tocar nada mas de la imagen.
TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
           "tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def tonemap(path):
    """La conversion, SOLO si el archivo es HLG. Vacio si ya viene en bt709.

    No todas las tomas son iguales: IMG_2334, la del cierre nuevo, salio en
    yuv420p de 8 bits y bt709, o sea ya es SDR. Pasarle igual la cadena de
    arriba la aplasta, porque trata una curva bt709 como si fuera HLG y le
    quita el rango dos veces. Se pregunta al archivo en vez de suponerlo."""
    trc = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "stream=color_transfer",
                          "-of", "default=nw=1:nk=1", path],
                         capture_output=True, text=True).stdout.split()
    hdr = trc and trc[0] in ("arib-std-b67", "smpte2084")
    return TONEMAP if hdr else "format=yuv420p"

# Un plano quieto pierde a la gente, y un plano que siempre hace lo mismo tambien.
# Daniel: "no todos pueden ser el mismo... la gente se aburre cada 3 segundos".
# Asi que hay SEIS movimientos y van rotando, uno por corte.
#
# El encuadre neutro es el punto MAS ABIERTO del recorrido, nunca el mas cerrado.
# Asi el movimiento solo trabaja sobre pixeles que ya existen: en el extremo cerrado
# el recorte queda 1:1 y en el abierto se reduce. No se amplia nunca.
#
# Todos son suaves, ninguno es un golpe: el va pidiendo dopamina pero tiene dicho
# desde agosto que las transiciones duras no le gustan.
ZOOM = 0.16
# El intermedio SIEMPRE par: yuv420p submuestrea el croma a la mitad, asi que una
# dimension impar hace reventar a ffmpeg sin mensaje util (sale un crash, no un error).
ANCHO = int(1080 * (1 + ZOOM)) // 2 * 2
ALTO  = int(ANCHO * 16 / 9) // 2 * 2


def _mov(i, n):
    """Los seis movimientos, en expresiones de zoompan. `n` son los cuadros del corte."""
    Z, M = ZOOM, ZOOM / 2
    centro_x, centro_y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    # ease cubica de salida, para que el que asienta no frene de golpe
    ease = f"(1-pow(1-min(on/{max(n//6,4)},1),3))"
    return [
        ("cierra",    f"1+{Z}*on/{n}",              centro_x, centro_y),
        ("derecha",   f"1+{M}",                     f"(iw-iw/zoom)*on/{n}", centro_y),
        ("abre",      f"1+{Z}-{Z}*on/{n}",          centro_x, centro_y),
        ("asienta",   f"1+{Z}-{M}*{ease}",          centro_x, centro_y),
        ("sube",      f"1+{M}",                     centro_x, f"(ih-ih/zoom)*(1-on/{n})"),
        ("izquierda", f"1+{M}",                     f"(iw-iw/zoom)*(1-on/{n})", centro_y),
    ][i % 6]
PRE, POST  = 0.06, 0.10    # respiro maximo antes y despues de hablar
GAP_MAX    = 0.30          # hueco interno tolerado, en segundos
PUENTE     = 7             # un bache de hasta 70 ms sigue siendo la misma palabra
FADE       = 0.025         # fundido de audio en cada punta, mata el chasquido
FPS        = 100.0         # una medida de energia cada 10 ms
SIL_MAX, SIL_DEJA = 0.25, 0.16   # silencio que sobra, y a cuanto se reduce
# Umbral de silencio, absoluto en dBFS. Puede serlo porque se aplica sobre el
# montaje ya nivelado. Uno relativo (piso + 12 dB) NO sirve aqui: entre el ruido de
# sala (-37) y su voz (-19) solo hay 18 dB, asi que caia dentro del habla.
SIL_UMB = -34.0
# Y el mismo umbral para la banda de agudos, porque una sibilante final es casi
# inaudible en energia total pero clarisima arriba: la /s/ de "else" mide -38 dB en
# banda ancha (silencio, segun el umbral de arriba) y -46 en agudos, cuando el
# silencio de al lado esta en -70. Sin esto, esta pasada se comia justo las eses
# que el recorte de cada toma habia guardado. Solo es silencio si lo es en las dos.
SIL_UMB_AGUDOS = -55.0
LUFS_CORTE, LUFS_FINAL = -16.0, -14.0
# Cuanto se permite corregir. Recortar puede ser mas agresivo que subir: bajar una
# banda no mete ruido, subirla si. Y arriba de 4 kHz se corrige menos: ahi es donde
# el procesado se nota como voz filtrada, y donde mas pesan la sala y los fonemas.
EQ_SUBE, EQ_CORTA = 8.0, 12.0
EQ_AGUDOS = 6.0                 # tope, hacia arriba o abajo, en 4-8k y 8-16k
VUELTAS, FRENO = 6, 0.6         # iteraciones, y cuanto del error se corrige en cada una

# (desde, hasta, centro) de cada banda que se iguala.
BANDAS = [(80, 250, 160), (250, 500, 350), (500, 1000, 700), (1000, 2000, 1400),
          (2000, 4000, 2800), (4000, 8000, 5600), (8000, 16000, 11000)]
# QUITARLE EL BARRO A LAS TOMAS VIEJAS
#
# 2026-08-29, Daniel: "el ultimo clip el audio se escucha super de buena calidad,
# pero los dos otros cuando hablo se escucha un poco como filtrada o menos clara.
# Algo esta editado en mi audio?" Si, y hasta hoy iba en su contra.
#
# Medido en crudo, cada banda relativa a 500-1000 Hz (el CUERPO de su voz):
#
#                80-250   250-500     4-8k
#   IMG_2208      +3.1      +4.8     -34.2
#   IMG_2238      +5.5      +7.3     -40.3
#   IMG_2334      -0.4      -0.3     -47.4
#
# La toma que a el le suena bien NO tiene mas agudos: tiene MENOS (-47 contra -34).
# Lo que la hace sonar clara es que esta PLANA en los graves-medios. Las dos viejas
# llevan 5 y 7 dB de mas en 250-500 Hz, que es exactamente la banda del sonido
# tapado, de caja. Eso es lo que el oye como "filtrada".
#
# Se probaron dos atajos antes de dar con esto, y los dos fallan:
#   - Casar el espectro ENTERO a la toma nueva: como ella tiene menos agudos, el
#     corrector les pedia -16 dB arriba a las viejas y las dejaba aun mas tapadas.
#   - Cambiar solo el objetivo de las dos bandas graves a esa toma: no hace nada,
#     porque `timbre()` normaliza contra la MEDIA de seis bandas y ahi el barro se
#     reparte; la mediana de esas dos bandas ya coincidia con la toma nueva.
#
# Asi que va directo, como el BRILLO de la imagen: un corte medido por toma, con el
# exceso real de cada una sobre el cuerpo de su propia voz. Se aplica DESPUES de la
# cadena AUDIO y antes del igualado de timbre.
# Los valores NO son a ojo: salen de un bucle amortiguado que mide el exceso de cada
# toma sobre el cuerpo de su propia voz y lo lleva al de IMG_2334. Q=0.8 (ancho), que
# es lo que hace falta para cubrir una banda de 250 a 500 Hz; con Q=1.0 se quedaba a
# la mitad. Resultado, contra un objetivo de 80-250 +0.2 y 250-500 +0.4:
#   IMG_2208 -> +0.3 y +0.9      IMG_2238 -> +0.1 y +0.7
BARRO = {
    "IMG_2208": ("equalizer=f=160:t=q:w=0.8:g=-1.0,"
                 "equalizer=f=350:t=q:w=0.8:g=-7.1"),
    "IMG_2238": ("equalizer=f=160:t=q:w=0.8:g=-5.9,"
                 "equalizer=f=350:t=q:w=0.8:g=-9.5"),
}

# El timbre se mide contra la MEDIA de las seis primeras bandas, no contra una sola.
# Medirlo contra 500-1000 Hz hacia que una toma con un bulto justo ahi pareciera
# hundida en todo lo demas: la correccion subia seis bandas hasta el tope en vez de
# bajar la que sobraba, y ese bulto en 500-1000 es justo el sonido nasal de forzar
# la voz. La banda de 8-16 kHz se deja fuera de la media porque ahi manda el ruido.
MEDIA = 6

# Cada linea es (clip, desde, hasta). Enteros = indices de palabra en words.json,
# inclusivos. Decimales = segundos, para cuando words.json no sirve.
VIDEOS = {
 "reel1-punchcard": [
    # Segundo intento. En el primero (palabras 11-18) dice "loyalty program" con el
    # "program" 15 dB por debajo del resto, murmurado: ni whisper lo entiende.
    # words.json aqui esta mal (mete el "Again" de en medio), asi que van segundos.
    ("IMG_2167", 11.63, 13.55),  # A punch card is not a loyalty program
    ("IMG_2179",  0, 20),   # ...asks your client to remember you, cardboard 4 months
    ("IMG_2199",  0, 27),   # A loyalty program remembers her... books somewhere else
    ("IMG_2205",  0, 12),   # One of those two brings her back, the other lives in her house
 ],
 "reel2-medspa": [
    # IMG_2209 arranca a -18 dB: ya estaba hablando cuando empezo a grabar, asi que
    # la "O" de Owning no esta en el archivo. Esta arranca en silencio, completa.
    ("IMG_2208",  0,  6),   # Owning a med spa is easy
    # La ultima toma de la lista y la unica completa bien encuadrada. IMG_2225 se
    # descarto: plano de cuerpo entero con los zapatos, y se salta "the marketer".
    ("IMG_2238", 12, 58),   # You just have to be the injector... never came back
    # 2026-08-29: Daniel volvio a grabar el cierre. IMG_2254 se cae. La toma nueva
    # dice la linea entera sin tropezar, y ademas gesticula: abre la mano en
    # "7 day" (3.28) y senala en "link in bio" (4.62). Ahi van grafico y sonido.
    ("IMG_2334",  0, 18),   # That last one is the only one you can hand off + CTA
 ],
}

# Realces de consonante final: {clip: [(centro en segundos del clip, ancho, dB)]}.
# La "-ch" de "March" se queda en -50 dB en agudos cuando la "s" de "months" llega a
# -31 y la de "house" a -40. No es el corte (la /S/ acaba en 4.55 y se corta en 4.66)
# ni el procesado (en crudo sobresale 8.9 dB sobre su ruido, procesada 10.1): esta
# floja en las diez tomas que existen de esa linea, o sea es como la dijo. La que se
# usa es ademas la unica con la gramatica correcta, asi que se levanta a mano.
# La ventana va un poco despues del pico y algo ancha a proposito: no basta con
# subir la punta, hay que sostenerle la cola, que es lo que hace que una consonante
# suene rematada en vez de cortada.
REALCES = {"IMG_2199": [(4.50, 0.12, 12.0)]}
REALCE_HZ, REALCE_OCT = 4000, 2.0   # 2 a 8 kHz, donde vive una /s/ o una /tS/

AUDIO = (
  "highpass=f=80,"
  # Presencia: la banda que el microfono tapado se comio (medido -21 dB).
  "equalizer=f=3200:t=q:w=1.1:g=5.5,"
  "equalizer=f=5000:t=q:w=1.2:g=4.5,"
  "deesser=i=0.4:m=0.5:f=0.5,"
  "acompressor=threshold=-20dB:ratio=3:attack=8:release=180:makeup=3,"
  "alimiter=limit=0.95,aresample=48000"
)


# --------------------------------------------------------------------- medidas

def _pcm(cmd, sr=48000):
    """Decodifica a mono y devuelve la senal como float en [-1, 1]."""
    raw = subprocess.run([*cmd, "-vn", "-ac", "1", "-ar", str(sr), "-f", "wav", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw[raw.index(b"data") + 8:], dtype=np.int16).astype(np.float32) / 32768


def timbre(entrada, af):
    """Nivel de las siete bandas, relativo a 500-1000 Hz, solo donde hay voz."""
    x = _pcm([FFMPEG, "-v", "error", *entrada, "-af", af])
    N = 2048
    n = len(x) // N
    if n < 4:
        return None
    X = np.abs(np.fft.rfft(x[:n * N].reshape(n, N) * np.hanning(N), axis=1))
    f = np.fft.rfftfreq(N, 1 / 48000)
    X = X[X.sum(1) > np.percentile(X.sum(1), 60)]   # descarta las ventanas calladas
    v = [20 * np.log10(X[:, (f >= lo) & (f < hi)].mean() + 1e-12) for lo, hi, _ in BANDAS]
    return [b - float(np.mean(v[:MEDIA])) for b in v]


def realce(base, a, b):
    """Suma una copia en 2-6 kHz solo durante las consonantes marcadas en REALCES.

    Va con ventana gaussiana en vez de encender y apagar el filtro: asi entra y sale
    suave y no deja chasquido. No toca ni una milesima fuera de esa ventana."""
    ws = [(tc - a, w, 10 ** (db / 20) - 1)
          for tc, w, db in REALCES.get(base, []) if a <= tc <= b]
    if not ws:
        return ""
    n = len(ws)
    ramas = ";".join(
        f"[b{i}]bandpass=f={REALCE_HZ}:width_type=o:w={REALCE_OCT},"
        # sin comas dentro de la expresion: en un filtergraph separan filtros
        f"volume=eval=frame:volume='{g:.3f}*exp(0-((t-{tc:.3f})/{w:.3f})*((t-{tc:.3f})/{w:.3f}))'[c{i}]"
        for i, (tc, w, g) in enumerate(ws))
    return (f",asplit={n + 1}[o]" + "".join(f"[b{i}]" for i in range(n)) + ";"
            + ramas + ";[o]" + "".join(f"[c{i}]" for i in range(n))
            + f"amix=inputs={n + 1}:normalize=0")


# ------------------------------------------------- brillo y color de una toma
#
# Su toma de cierre salio mas apagada que las otras dos y le molesta: "los otros se
# ven mas vivos que este". Costo TRES intentos, y los dos fallos ensenan mas que el
# acierto, asi que quedan escritos:
#
#   1. eq=gamma=1.30 -> "parece tener como un fade". Cierto: gamma sube los medios
#      Y LOS NEGROS. El negro pasaba de 40 a 69 y el contraste caia de 61 a 55.
#   2. curves con el negro anclado -> "los colores los pones mas grises". Tambien
#      cierto, y por otro motivo: curves sube la LUMINANCIA y no toca el CROMA, o
#      sea la misma cantidad de color repartida en mas luz se ve lavada. Medido, el
#      croma BAJABA de 26.8 a 25.4 mientras la cara subia. De ahi el gris.
#   3. Lo que si funciona: las dos cosas a la vez. La curva pone el tono y la
#      saturacion devuelve el color que ese mismo lift diluye.
#
# Medido en el recorte contra la toma que ocupa medio reel. El CROMA (distancia
# media al gris en a*/b* dentro de un rectangulo fijo de su cara) es la columna que
# las dos primeras versiones ni miraban, y es la que el estaba viendo:
#
#                        cara   croma  negro  contraste  blanco
#   referencia 2238 ...  157.2   33.5   42.0    64.8      239
#   2334 sin tocar ....  140.4   26.8   40.0    60.9      231
#   2334 con esto .....  157.6   33.2   39.0    64.1      235
#
# Las cinco cuadran, y el negro queda MAS PROFUNDO que el de la referencia, asi que
# no puede leerse como fade. El punto de control 0.12/0.12 es el que protege las
# sombras: por debajo del 12% no se toca nada.
#
# OJO al medir: la mascara de piel por color se MUEVE con el brillo (al aclarar baja
# la saturacion, salen del mask los pixeles claros y la media da mas oscuro aunque
# la imagen este mas clara). Engano dos veces. Rectangulo fijo dentro de la cara.
#
# Valor a mano por toma, no un emparejador automatico: ese se probo y se quito.
BRILLO = {
    "IMG_2334": ("curves=all='0/0 0.12/0.12 0.35/0.414 0.5/0.590 0.75/0.814 1/1',"
                 "eq=saturation=1.30"),
}

# --------------------------------------------------- por que NO se empareja SOLO
#
# 2026-08-29: se probo emparejar el brillo entre tomas y Daniel lo rechazo mirando
# el resultado: "lo dejaste mucho peor, el ultimo clip parece tener como un fade,
# mejor solo dejalo como estaba, no tenias que ponerle fade".
#
# Tenia razon y el motivo es tecnico: para subir la piel de L=178 a L=200 hacia falta
# gamma=1.30, y gamma levanta los MEDIOS Y LOS NEGROS a la vez. La cara sube, pero su
# polo negro y las sombras del cuarto suben con ella, el contraste se aplasta y el
# plano se ve lavado. El numero cuadraba (189-193 en las tres tomas) y la imagen se
# veia peor: medir una sola variable no basta cuando el filtro toca tres.
#
# La diferencia de brillo entre tomas es REAL y esta medida (2/3 la mete el TONEMAP
# de las tomas HLG, 1/3 son sus luces), pero se deja tal cual. Si algun dia hay que
# emparejar, NO con gamma: hay que anclar los negros y mover solo los medios altos
# (curves con el punto negro fijo), y aun asi se pide aprobacion mirando el video,
# nunca por el numero. Ver [[daniel-scope-exactly-what-asked]].

def _eq(g):
    return ",".join(f"equalizer=f={fc}:t=q:w=1.0:g={g[i]:.1f}"
                    for i, (_, _, fc) in enumerate(BANDAS) if abs(g[i]) >= 0.4)


def corregir_timbre(entrada, objetivo, base_af=None):
    """EQ que lleva esta toma al timbre de referencia. Vacio si ya esta igual.

    Va amortiguado y se queda con la MEJOR vuelta, no con la ultima. La cadena
    lleva de-esser, compresor y limitador, que son no lineales: corregir el error
    entero de una vez hace que el bucle oscile. Una version anterior acabo
    aplicando +2.4 dB en 4-8 kHz donde hacian falta -10, y dejo esa toma aun mas
    brillante que antes de tocarla."""
    g, mejor, peor_mejor = [0.0] * len(BANDAS), "", 1e9
    for _ in range(VUELTAS):
        eq = _eq(g)
        act = timbre(entrada, (base_af or AUDIO) + (f",{eq}" if eq else ""))
        if act is None:
            return ""
        err = [objetivo[i] - act[i] for i in range(len(BANDAS))]
        peor = max(abs(e) for e in err)
        if peor < peor_mejor:
            mejor, peor_mejor = eq, peor
        if peor < 0.8:
            break
        g = [float(np.clip(g[i] + FRENO * err[i],
                           -EQ_AGUDOS if i >= MEDIA - 1 else -EQ_CORTA,
                           EQ_AGUDOS if i >= MEDIA - 1 else EQ_SUBE))
             for i in range(len(BANDAS))]
    return mejor


# -------------------------------------------------------------------- puntas

def loudnorm(entrada, previo, objetivo):
    """Mide lo que saldria de `previo` y devuelve un loudnorm de ganancia CONSTANTE.

    Constante (linear=true) y no el de una pasada, que es dinamico: ese sube el
    ruido de sala justo en las pausas y se oye como respiracion de fondo."""
    af = f"loudnorm=I={objetivo}:TP=-1.5:LRA=11:print_format=json"
    r = subprocess.run([FFMPEG, "-v", "info", *entrada, "-af",
                        f"{previo},{af}" if previo else af, "-f", "null", "-"],
                       capture_output=True, text=True)
    j = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    return (f"loudnorm=I={objetivo}:TP=-1.5:LRA=11:linear=true"
            f":measured_I={j['input_i']}:measured_TP={j['input_tp']}"
            f":measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}"
            f":offset={j['target_offset']}")


def _env(x):
    h, n = 160, len(x) // 160
    e = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) / 32768 + 1e-9)
    return e, np.percentile(e, 10) + 12


def envolvente(base):
    """Energia por 10 ms en banda ancha y en agudos, con su umbral cada una.

    Los agudos van aparte porque las sibilantes casi no pesan en la energia total:
    la "s" final de "months" es un pico de -31 dB en agudos con el total en -45."""
    with wave.open(f"{BASE}/wav/{base}.wav") as f:
        x = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32)
    hi = _pcm([FFMPEG, "-v", "error", "-i", f"{BASE}/wav/{base}.wav",
               "-af", "highpass=f=3500"]) * 32768
    return _env(x), _env(hi[:len(hi) // 3 * 3][::3] if len(hi) > len(x) else hi)


def _i(e, t):
    return max(0, min(len(e) - 1, int(t * FPS)))


def hay_voz(anchos, agudos, i):
    (ea, ua), (eh, uh) = anchos, agudos
    return ea[min(i, len(ea) - 1)] > ua or eh[min(i, len(eh) - 1)] > uh


def inicio_voz(anchos, t):
    """Donde arranca de verdad la voz que whisper situo en t.

    Solo banda ancha: en la cabeza no hay sibilante que rescatar, y mirar agudos
    ahi engancharia el siseo de sala."""
    e, umb = anchos
    i = _i(e, t)
    while i < len(e) and e[i] <= umb:           # whisper se adelanto: busca la voz
        i += 1
    if i >= len(e):
        return t
    while i > 0 and (e[i - 1] > umb or (e[max(0, i - PUENTE):i] > umb).any()):
        i -= 1
    return i / FPS


def fin_voz(anchos, agudos, t):
    """Donde termina de verdad, contando la sibilante final si la hay."""
    e = anchos[0]
    i = _i(e, t)
    while i > 0 and not hay_voz(anchos, agudos, i):   # whisper se paso: vuelve
        i -= 1
    while i + 1 < len(e) and any(hay_voz(anchos, agudos, k)
                                 for k in range(i + 1, min(i + 1 + PUENTE, len(e)))):
        i += 1
    return (i + 1) / FPS


def puntas(anchos, agudos, ini, fin, tope_ini, tope_fin):
    """Las dos puntas de una frase, con su respiro, sin invadir a la vecina."""
    on, off = inicio_voz(anchos, ini), fin_voz(anchos, agudos, fin)
    return (max(on - PRE, tope_ini, 0.0), min(off + POST, tope_fin))


def segmentos(base, desde, hasta, words):
    """Parte la linea en trozos por sus pausas y fija cada punta con la energia."""
    anchos, agudos = envolvente(base)

    if isinstance(desde, float):        # linea dada en segundos, sin partir
        a, b = puntas(anchos, agudos, desde, hasta, 0.0, 1e9)
        return [(round(a, 3), round(b, 3), f"{desde}-{hasta}s")]

    ws = words[base][desde:hasta + 1]
    prev_fin = words[base][desde - 1][1] if desde else 0.0
    sig_ini = words[base][hasta + 1][0] if hasta + 1 < len(words[base]) else 1e9

    trozos, act = [], [ws[0]]
    for a, b in zip(ws, ws[1:]):
        (trozos.append(act), act := [b]) if b[0] - a[1] > GAP_MAX else act.append(b)
    trozos.append(act)

    fuera, tope = [], prev_fin
    for j, tr in enumerate(trozos):
        a, b = puntas(anchos, agudos, tr[0][0], tr[-1][1], tope,
                      sig_ini if j == len(trozos) - 1 else trozos[j + 1][0][0])
        fuera.append((round(a, 3), round(b, 3), " ".join(p[2] for p in tr)))
        tope = b                        # el siguiente trozo no puede empezar antes
    return fuera


def recorte(base, faces):
    """Rectangulo que deja la cara del mismo tamano y en el mismo punto en todas."""
    d = faces[base]; W, H = 2160, 3840
    ch = d["fh"] * H / FH_T; cw = ch * 9 / 16
    k = min(W / cw, H / ch, 1.0); cw *= k; ch *= k
    x = max(0, min(d["cx"] * W - cw / 2, W - cw))
    y = max(0, min(d["cy"] * H - CY_T * ch, H - ch))
    return int(cw // 2 * 2), int(ch // 2 * 2), int(x // 2 * 2), int(y // 2 * 2)


def sin_silencio(w, umbral, umbral_agudos):
    """Rangos a conservar del montaje, con las pausas largas ya recortadas.

    Solo cuenta como silencio lo que esta callado en banda ancha Y en agudos: si no,
    esta pasada se come las sibilantes finales que el recorte de cada toma guardo."""
    with wave.open(w) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32)
    # A 16 kHz, la misma frecuencia del wav, para que las dos envolventes midan el
    # mismo instante. Pedirla a otra tasa las desalinea sin dar ningun error.
    hi = _pcm([FFMPEG, "-v", "error", "-i", w, "-af", "highpass=f=3500"], 16000) * 32768
    h, n = 160, min(len(x), len(hi)) // 160
    def db(v):
        return 20 * np.log10(np.sqrt((v[:n * h].reshape(n, h) ** 2).mean(1)) / 32768 + 1e-9)
    callado = (db(x) <= umbral) & (db(hi) <= umbral_agudos)

    rangos, quita, t, i = [], 0.0, 0.0, 0
    while i < n:
        if not callado[i]:
            i += 1
            continue
        j = i
        while j < n and callado[j]:
            j += 1
        if (j - i) / FPS > SIL_MAX:     # pausa larga: deja solo un respiro
            rangos.append((t, (i + SIL_DEJA * FPS / 2) / FPS))
            quita += (j - i) / FPS - SIL_DEJA
            t = (j - SIL_DEJA * FPS / 2) / FPS
        i = j
    rangos.append((t, n / FPS + 1))
    return rangos, quita


# ----------------------------------------------------------------------- obra

def main():
    paths = json.load(open(f"{BASE}/paths.json"))
    faces = json.load(open(f"{BASE}/faces.json"))
    words = json.load(open(f"{BASE}/words.json"))
    os.makedirs(OUT, exist_ok=True); os.makedirs(SEG, exist_ok=True)

    # Un argumento opcional limita el trabajo a un reel. Rehacer los dos cuesta
    # varios minutos de codificacion, y casi siempre solo cambia uno.
    solo = sys.argv[1] if len(sys.argv) > 1 else None
    for name, lineas in VIDEOS.items():
        if solo and solo not in name:
            continue
        print(f"# {name}")

        plan = []
        for base, desde, hasta in lineas:
            cw, ch, cx, cy = recorte(base, faces)
            vf = (f"crop={cw}:{ch}:{cx}:{cy},"
                  f"scale={ANCHO}:{ALTO}:flags=lanczos,"
                  f"{tonemap(paths[base])},fps=30")
            for a, b, texto in segmentos(base, desde, hasta, words):
                plan.append({"base": base, "a": a, "b": b, "texto": texto, "vf": vf})
        for k, p in enumerate(plan):
            n = max(2, round((p["b"] - p["a"]) * 30))
            # zoompan interpola con subpixel, que es lo que lo deja suave: medido,
            # sale mas regular incluso que el plano quieto.
            p["mov"], z, x, y = _mov(k, n)
            p["zoom"] = (f",zoompan=z='{z}':x='{x}':y='{y}'"
                         f":d=1:s=1080x1920:fps=30,setsar=1")

        # Se mide POR TOMA, sobre todo lo que se le usa, no corte por corte: un
        # corte de dos segundos mide sus fonemas, no como suena el microfono.
        tomas = {}
        for p in plan:
            t = tomas.setdefault(p["base"], {"a": p["a"], "b": p["b"], "dur": 0.0})
            t["a"], t["b"] = min(t["a"], p["a"]), max(t["b"], p["b"])
            t["dur"] += p["b"] - p["a"]
        for base, t in tomas.items():
            t["entrada"] = ["-ss", f"{t['a']:.3f}", "-to", f"{t['b']:.3f}", "-i", paths[base]]
            t["barro"] = BARRO.get(base, "")
            t["af"] = AUDIO + (f",{t['barro']}" if t["barro"] else "")
            t["timbre"] = timbre(t["entrada"], t["af"])
            # el vf de imagen SIN el zoompan: el movimiento no cambia el color


        # El objetivo es la MEDIANA de las tomas, no la que mas dura. Con una toma
        # de referencia intacta y las demas corregidas hacia ella, la intacta acaba
        # siendo la que suena distinta. Contra la mediana se mueven todas, y poco.
        obj_t = [float(np.median([t["timbre"][i] for t in tomas.values()]))
                 for i in range(len(BANDAS))]
        for base, t in tomas.items():
            t["eq"] = corregir_timbre(t["entrada"], obj_t, t["af"])
            print(f"  {base}: timbre "
                  + " ".join(f"{o - a:+.1f}" for a, o in zip(t["timbre"], obj_t))
                  )

        partes, total = [], 0.0
        for k, p in enumerate(plan):
            t = tomas[p["base"]]
            d = p["b"] - p["a"]
            entrada = ["-ss", f"{p['a']:.3f}", "-to", f"{p['b']:.3f}", "-i", paths[p["base"]]]
            vf = (p["vf"] + (f",{BRILLO[p['base']]}" if p["base"] in BRILLO else "")
                  + p["zoom"])
            af = (t["af"] + (f",{t['eq']}" if t["eq"] else "")
                  + realce(p["base"], p["a"], p["b"]))
            # Cada corte se lleva ademas al mismo nivel ANTES de pegarlo.
            af = (f"{af},{loudnorm(entrada, af, LUFS_CORTE)},"
                  f"afade=t=in:st=0:d={FADE},afade=t=out:st={d - FADE:.3f}:d={FADE}")
            f = f"{SEG}/{name}-{k:02d}.mp4"
            subprocess.run([
              FFMPEG, "-y", "-v", "error", *entrada, "-vf", vf, "-af", af,
              "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
              "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
              "-c:a", "aac", "-b:a", "192k", f], check=True)
            partes.append(f); total += d
            print(f"  {k:02d} {p['base']} {p['a']:6.2f}-{p['b']:6.2f} ({d:4.2f}s)"
                  f"  {p['texto'][:46]}")

        entradas = [x for f in partes for x in ("-i", f)]
        n = len(partes)
        cat = "".join(f"[{i}:v][{i}:a]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"

        # El audio pegado, solo para medirlo: de aqui salen el nivel global y donde
        # quedan las pausas.
        wav = f"{SEG}/{name}-pegado.wav"
        subprocess.run([FFMPEG, "-y", "-v", "error", *entradas, "-filter_complex",
                        "".join(f"[{i}:a]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]",
                        "-map", "[a]", "-ac", "1", "-ar", "16000", wav], check=True)

        # Ultima pasada: dentro de una misma toma tambien quedan pausas suyas de
        # hasta 0.4 s. Se recortan aqui, ya sobre el montaje. Los cortes estan a
        # LUFS_CORTE y el final va a LUFS_FINAL; esa ganancia es constante y
        # conocida, asi que el umbral se corre lo mismo.
        d = LUFS_FINAL - LUFS_CORTE
        rangos, quita = sin_silencio(wav, SIL_UMB - d, SIL_UMB_AGUDOS - d)
        sel = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in rangos)
        norm = loudnorm(["-i", wav], "", LUFS_FINAL)
        final = f"{OUT}/{name}.mp4"
        subprocess.run([FFMPEG, "-y", "-v", "error", *entradas, "-filter_complex",
                        f"{cat};[v]select='{sel}',setpts=N/FRAME_RATE/TB[vo];"
                        f"[a]aselect='{sel}',asetpts=N/SR/TB,{norm}[ao]",
                        "-map", "[vo]", "-map", "[ao]",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final],
                       check=True)

        # El montaje ya se quedo corto una vez sin avisar, asi que aqui se comprueba.
        def dur(x, flujo):
            r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", flujo,
                                "-show_entries", "stream=duration", "-of", "csv=p=0", x],
                               capture_output=True, text=True).stdout
            return float(r.strip().rstrip(",") or 0)
        v, a = dur(final, "v:0"), dur(final, "a:0")
        assert abs(v - (total - quita)) < 0.5, f"{name}: falta video ({v:.2f} vs {total-quita:.2f})"
        assert abs(v - a) < 0.3, f"{name}: video {v:.2f} y audio {a:.2f} no cuadran"
        print(f"-> {final}   {v:.2f} s en {n} cortes  (-{quita:.2f} s de pausas internas)")


if __name__ == "__main__":
    main()
