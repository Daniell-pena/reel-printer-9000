"""
Comprueba que el entorno esta listo. Lo corre /setup al final.

    python tools/verificar.py
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

fallos = []
avisos = []


def ok(msg):
    print(f"  ok    {msg}")


def mal(msg):
    print(f"  FALLA {msg}")
    fallos.append(msg)


def aviso(msg):
    print(f"  aviso {msg}")
    avisos.append(msg)


print("\nEntorno\n" + "-" * 60)

# --- python ------------------------------------------------------------------
if sys.version_info < (3, 10):
    mal(f"Python {sys.version_info.major}.{sys.version_info.minor}; hace falta 3.10+")
else:
    ok(f"Python {sys.version_info.major}.{sys.version_info.minor}")

for mod in ("numpy", "PIL", "yt_dlp"):
    try:
        __import__(mod)
        ok(f"{mod} instalado")
    except ImportError:
        mal(f"falta {mod}  ->  pip install numpy Pillow yt-dlp")

# --- config y binarios -------------------------------------------------------
try:
    from config import CFG, FFMPEG, FFPROBE, RAIZ, ES_EJEMPLO, fuente
except SystemExit as e:
    print(f"  FALLA {e}")
    raise SystemExit(1)

if os.path.exists(os.path.join(RAIZ, "mi-marca.json")):
    ok("mi-marca.json encontrado")
else:
    aviso("no hay mi-marca.json todavia, se esta usando el ejemplo. Corre /setup")

for nombre, ruta in (("ffmpeg", FFMPEG), ("ffprobe", FFPROBE)):
    try:
        r = subprocess.run([ruta, "-version"], capture_output=True, text=True, timeout=20)
        if r.returncode == 0:
            ok(f"{nombre}  {r.stdout.splitlines()[0][:60]}")
        else:
            mal(f"{nombre} existe pero devuelve {r.returncode}")
    except Exception as e:
        mal(f"{nombre} no corre: {type(e).__name__}. "
            f"Si ffprobe si corre y ffmpeg no, es el antivirus o Application Control. "
            f"Pon otra ruta en binarios.ffmpeg")

# --- fuentes -----------------------------------------------------------------
for rol in ("titular", "italica"):
    try:
        fam, ruta = fuente(rol)
        ok(f"fuente {rol}: {fam}")
    except SystemExit as e:
        # Con la config de ejemplo las fuentes todavia no existen: es normal,
        # /setup las resuelve. Solo es un fallo real si ya hay mi-marca.json.
        (aviso if ES_EJEMPLO else mal)(" ".join(str(e).split()))

# --- marca -------------------------------------------------------------------
acento = (CFG.get("color") or {}).get("acento")
if acento and acento.startswith("#") and len(acento) in (4, 7):
    ok(f"color de acento {acento}")
else:
    mal(f"color.acento invalido: {acento!r}")

print("-" * 60)
if fallos:
    print(f"\n{len(fallos)} cosa(s) por arreglar antes de renderizar.\n")
    raise SystemExit(1)
print(f"\nTodo listo{'  (' + str(len(avisos)) + ' aviso(s))' if avisos else ''}. "
      f"Siguiente paso:  /reel <carpeta con tus clips>\n")
