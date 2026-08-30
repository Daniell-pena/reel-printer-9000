"""
Fondos y texturas para tus graficos. Varios motores, gratis por defecto.

    python tools/imagen.py "fondo oscuro con vetas coral"
    python tools/imagen.py "..." --motor gemini --salida fondo.png
    python tools/imagen.py --motores          # cual tienes disponible

Lo importante: **esto NO sirve para iconos.** Los modelos de imagen sacan iconos
deformes y sin alfa limpio. Para iconos usa `tools/iconos.py`, que baja SVG de
verdad. Aqui solo fondos, texturas y ambientes.

Motores, comprobados el 2026-08-30:

    gratis    pollinations   sin clave, sin cuenta, calidad decente
    pago      gemini         gemini-3-pro-image, el mejor de los que hay hoy
    pago      openai         gpt-image-1, ~$0.04-0.08 por imagen

Las claves salen de ~/.claude/.env o de las variables de entorno. Nunca se
imprimen ni se guardan en el repo.
"""
import argparse
import base64
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

NEGATIVO = ("no text, no letters, no numbers, no watermark, no logo, "
            "no people, no faces")


# ------------------------------------------------------------- claves -------
def clave(nombre):
    """Lee una clave del entorno o del .env central. Nunca la imprime."""
    v = os.environ.get(nombre)
    if v:
        return v
    central = pathlib.Path.home() / ".claude" / ".env"
    if central.exists():
        for l in central.read_text(encoding="utf-8").splitlines():
            if l.strip().startswith(f"{nombre}="):
                return l.split("=", 1)[1].strip()
    return None


# ------------------------------------------------------------ motores -------
def pollinations(prompt, ancho, alto):
    """Gratis, sin clave. El que se usa si no dices otra cosa."""
    p = urllib.parse.quote(f"{prompt}. {NEGATIVO}")
    url = (f"https://image.pollinations.ai/prompt/{p}"
           f"?width={ancho}&height={alto}&nologo=true")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=180).read()


def gemini(prompt, ancho, alto, modelo="gemini-3-pro-image"):
    k = clave("GEMINI_API_KEY")
    if not k:
        raise SystemExit("Falta GEMINI_API_KEY. Sacala gratis en aistudio.google.com "
                         "y ponla en ~/.claude/.env")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={k}"
    cuerpo = json.dumps({"contents": [{"parts": [{"text": f"{prompt}. {NEGATIVO}"}]}]}).encode()
    req = urllib.request.Request(url, data=cuerpo,
                                 headers={"Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=300))
    for parte in d["candidates"][0]["content"]["parts"]:
        if "inlineData" in parte:
            return base64.b64decode(parte["inlineData"]["data"])
    raise SystemExit("Gemini no devolvio imagen. Suele ser el filtro de contenido: "
                     "reescribe el prompt sin nombres de personas ni marcas.")


def openai(prompt, ancho, alto):
    k = clave("OPENAI_API_KEY")
    if not k:
        raise SystemExit("Falta OPENAI_API_KEY.")
    # gpt-image-1 solo acepta estos tres tamanos
    tam = ("1024x1024" if ancho == alto else
           "1536x1024" if ancho > alto else "1024x1536")
    cuerpo = json.dumps({"model": "gpt-image-1", "prompt": f"{prompt}. {NEGATIVO}",
                         "size": tam, "quality": "high", "n": 1}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations",
                                 data=cuerpo,
                                 headers={"Authorization": f"Bearer {k}",
                                          "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=300))
    return base64.b64decode(d["data"][0]["b64_json"])


MOTORES = {"pollinations": pollinations, "gemini": gemini, "openai": openai}
GRATIS = {"pollinations"}


def disponibles():
    """Que puedes usar ahora mismo, sin adivinar."""
    print(f"\n  {'motor':<14} {'costo':<8} {'estado'}")
    print("  " + "-" * 52)
    print(f"  {'pollinations':<14} {'gratis':<8} listo, no necesita clave")
    for m, k in (("gemini", "GEMINI_API_KEY"), ("openai", "OPENAI_API_KEY")):
        print(f"  {m:<14} {'pago':<8} " +
              ("clave puesta" if clave(k) else f"falta {k} en ~/.claude/.env"))
    print("\n  Para iconos NO uses esto. Usa  python tools/iconos.py\n")


# --------------------------------------------------------------- main -------
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt", nargs="?", help="que quieres ver")
    ap.add_argument("--motor", default="pollinations", choices=list(MOTORES))
    ap.add_argument("--ancho", type=int, default=1024)
    ap.add_argument("--alto", type=int, default=1024)
    ap.add_argument("--salida", default=None)
    ap.add_argument("--motores", action="store_true", help="que tienes disponible")
    a = ap.parse_args()

    if a.motores or not a.prompt:
        disponibles()
        return

    if a.motor not in GRATIS:
        print(f"[aviso] '{a.motor}' cuesta dinero. Gratis: "
              f"{', '.join(sorted(GRATIS))}", file=sys.stderr)

    datos = MOTORES[a.motor](a.prompt, a.ancho, a.alto)
    ext = "png" if datos[:4] == b"\x89PNG" else "jpg"
    salida = a.salida or f"fondo-{a.motor}.{ext}"
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    with open(salida, "wb") as f:
        f.write(datos)
    print(f"{salida}  {len(datos)//1024} KB  ({a.motor})")
    print("Abrelo y miralo antes de meterlo en el video.")


if __name__ == "__main__":
    main()
