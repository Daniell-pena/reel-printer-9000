"""
Configuracion del kit. Todo lo que dependa de la maquina o de la marca sale de
aqui, nunca de una constante dentro de un script.

    from config import CFG, FFMPEG, FFPROBE, base_de

`mi-marca.json` lo escribe /setup. Se busca en este orden:
  1. la ruta de la variable REEL_MARCA
  2. la carpeta donde estas trabajando
  3. la carpeta del kit
Si no hay ninguno, se usa el ejemplo.

La 2 importa cuando el kit esta instalado como plugin: su carpeta se borra en
cada actualizacion, asi que tu marca tiene que vivir fuera de ella.
"""
import json
import os
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ES_EJEMPLO = False
RUTA_MARCA = ""


def _cargar():
    global ES_EJEMPLO, RUTA_MARCA
    puesta = os.environ.get("REEL_MARCA", "")
    if puesta and not os.path.exists(puesta):
        raise SystemExit(f"[config] REEL_MARCA apunta a {puesta} y no existe.")
    for ruta in (puesta, os.path.join(os.getcwd(), "mi-marca.json"),
                 os.path.join(RAIZ, "mi-marca.json")):
        if ruta and os.path.exists(ruta):
            RUTA_MARCA = os.path.abspath(ruta)
            break
    else:
        RUTA_MARCA = os.path.join(RAIZ, "ejemplos", "mi-marca.ejemplo.json")
        ES_EJEMPLO = True
        if not os.path.exists(RUTA_MARCA):
            raise SystemExit("No encuentro mi-marca.json ni el ejemplo. Corre /setup.")
        print("[config] no hay mi-marca.json, usando el ejemplo. Corre /setup.",
              file=sys.stderr)
    with open(RUTA_MARCA, encoding="utf-8-sig") as f:
        return json.load(f)


CFG = _cargar()


def _binario(nombre):
    """Resuelve un binario: primero lo que diga la config, si no el PATH.

    Caso conocido de Windows: Application Control o el antivirus matan el ffmpeg
    del PATH pero dejan correr ffprobe de la misma carpeta. Eso despista mucho,
    porque parece que ffmpeg esta instalado. Si te pasa, pon la ruta completa a
    otro binario en `binarios` de mi-marca.json.
    """
    puesto = (CFG.get("binarios") or {}).get(nombre, "")
    if puesto:
        if not os.path.exists(puesto):
            raise SystemExit(f"[config] {nombre} configurado pero no existe: {puesto}")
        return puesto
    hallado = shutil.which(nombre)
    if not hallado:
        raise SystemExit(
            f"[config] no encuentro {nombre} ni en la config ni en el PATH.\n"
            f"          Instalalo o pon la ruta en binarios.{nombre} de mi-marca.json"
        )
    return hallado


FFMPEG = _binario("ffmpeg")
FFPROBE = _binario("ffprobe")

# --- atajos de uso comun -----------------------------------------------------
VIDEO = CFG.get("video", {})
ANCHO = VIDEO.get("ancho", 1080)
ALTO = VIDEO.get("alto", 1920)
FPS = VIDEO.get("fps", 30)
GOLPE_MAX = VIDEO.get("golpe_maximo_s", 3.0)
ZONA = VIDEO.get("zona_segura", {"arriba": 300, "abajo": 1560})
LUFS = VIDEO.get("loudness_lufs", -14)
TP = VIDEO.get("true_peak_db", -1.0)

COLOR = CFG.get("color", {})
TIPO = CFG.get("tipografia", {})
SUBS = CFG.get("subtitulos", {})

# donde se guardan los proyectos: junto a tu mi-marca.json
TRABAJO = os.getcwd() if ES_EJEMPLO else os.path.dirname(RUTA_MARCA)


def fuente(rol):
    """Devuelve (familia, ruta_absoluta) de 'titular' o 'italica'.

    Verifica que el archivo exista: si libass no lo encuentra, sustituye por la
    fuente del sistema SIN dar error y el video sale con otra tipografia.
    """
    d = TIPO.get(rol) or {}
    familia = d.get("familia")
    archivo = d.get("archivo", "")
    if not familia:
        raise SystemExit(f"[config] falta tipografia.{rol} en mi-marca.json")
    if os.path.isabs(archivo):
        opciones = [archivo]
    else:  # primero junto a tu marca, luego las que trae el kit
        opciones = [os.path.join(os.path.dirname(RUTA_MARCA), archivo),
                    os.path.join(RAIZ, archivo)]
    ruta = next((os.path.normpath(o) for o in opciones if os.path.isfile(o)), None)
    if ruta is None:
        ruta = os.path.normpath(opciones[-1])
        raise SystemExit(
            f"[config] la fuente '{familia}' apunta a {ruta} y no existe.\n"
            f"          libass la sustituiria en silencio. Arreglalo antes de renderizar."
        )
    return familia, ruta


def base_de(proyecto):
    """Carpeta de trabajo de un proyecto de video. Se crea si no existe."""
    ruta = proyecto if os.path.isabs(proyecto) else os.path.join(TRABAJO, "proyectos", proyecto)
    os.makedirs(ruta, exist_ok=True)
    return ruta


def es_hdr(path):
    """True si el clip es HLG o PQ. El tone map va POR CLIP, nunca global:
    aplicar la cadena HDR a un archivo que ya es SDR le quita el rango dos veces."""
    import subprocess
    out = subprocess.run(
        [FFPROBE, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=color_transfer",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True).stdout.split()
    return bool(out) and out[0] in ("arib-std-b67", "smpte2084")


TONEMAP_HDR = (
    "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
    "tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
)


def tonemap(path):
    """La cadena de color correcta para ESTE clip."""
    return TONEMAP_HDR if es_hdr(path) else "format=yuv420p"
