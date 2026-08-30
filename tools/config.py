"""
Configuracion del kit. Todo lo que dependa de la maquina o de la marca sale de
aqui, nunca de una constante dentro de un script.

    from config import CFG, FFMPEG, FFPROBE, base_de

`mi-marca.json` lo escribe /setup. Si no existe, se usa el ejemplo.
"""
import json
import os
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


ES_EJEMPLO = False


def _cargar():
    global ES_EJEMPLO
    propio = os.path.join(RAIZ, "mi-marca.json")
    ejemplo = os.path.join(RAIZ, "ejemplos", "mi-marca.ejemplo.json")
    if os.path.exists(propio):
        ruta = propio
    elif os.path.exists(ejemplo):
        ruta = ejemplo
        ES_EJEMPLO = True
        print("[config] no hay mi-marca.json, usando el ejemplo. Corre /setup.",
              file=sys.stderr)
    else:
        raise SystemExit("No encuentro mi-marca.json ni el ejemplo. Corre /setup.")
    with open(ruta, encoding="utf-8") as f:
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
    ruta = os.path.normpath(
        archivo if os.path.isabs(archivo) else os.path.join(RAIZ, archivo))
    if not os.path.exists(ruta):
        raise SystemExit(
            f"[config] la fuente '{familia}' apunta a {ruta} y no existe.\n"
            f"          libass la sustituiria en silencio. Arreglalo antes de renderizar."
        )
    return familia, ruta


def base_de(proyecto):
    """Carpeta de trabajo de un proyecto de video. Se crea si no existe."""
    ruta = proyecto if os.path.isabs(proyecto) else os.path.join(RAIZ, "proyectos", proyecto)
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
