"""
Iconos SVG de verdad, tenidos a tu color. Gratis y sin clave.

    python tools/iconos.py syringe calendar star
    python tools/iconos.py syringe --color "#D88057" --grosor 2.5
    python tools/iconos.py --buscar mensaje

**Por que NO se generan con IA:** los modelos de imagen sacan iconos deformes,
descentrados, con alfa sucia y sin tamano consistente entre uno y otro. Un icono
tiene que ser un trazo limpio, del mismo grosor que los demas, y escalar sin
pixelarse. Eso es un SVG, no una imagen generada.

Salen de Lucide (licencia ISC, uso comercial permitido). Son 1000+ iconos con el
mismo trazo, asi que un set tuyo siempre se ve parejo.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

CRUDO = "https://raw.githubusercontent.com/lucide-icons/lucide/main/icons/{}.svg"
LISTA = "https://api.github.com/repos/lucide-icons/lucide/contents/icons"

# los que mas se usan en un reel de negocio, para no tener que adivinar el nombre
ATAJOS = {
    "jeringa": "syringe", "cita": "calendar", "calendario": "calendar",
    "mensaje": "message-circle", "dm": "send", "telefono": "phone",
    "dinero": "dollar-sign", "cliente": "user", "clientes": "users",
    "estrella": "star", "corazon": "heart", "reloj": "clock",
    "campana": "bell", "caja": "package", "silla": "armchair",
    "tijeras": "scissors", "camara": "camera", "video": "video",
    "grafico": "trending-up", "check": "check", "equis": "x",
    "candado": "lock", "cohete": "rocket", "fuego": "flame",
    "megafono": "megaphone", "regalo": "gift", "tienda": "store",
}


def buscar(termino):
    """Busca un icono por nombre. Evita bajarte el que no era."""
    try:
        datos = json.load(urllib.request.urlopen(LISTA, timeout=60))
    except Exception as e:
        raise SystemExit(f"No pude leer la lista de Lucide: {e}")
    nombres = [d["name"][:-4] for d in datos if d["name"].endswith(".svg")]
    t = ATAJOS.get(termino.lower(), termino.lower())
    hits = [n for n in nombres if t in n]
    if not hits:
        raise SystemExit(f"Nada con '{termino}'. Hay {len(nombres)} iconos; "
                         f"busca en lucide.dev/icons")
    print(f"{len(hits)} coincidencias con '{termino}':\n")
    for h in hits[:40]:
        print("  ", h)


def bajar(nombre, color, grosor, tam, destino):
    real = ATAJOS.get(nombre.lower(), nombre.lower())
    try:
        svg = urllib.request.urlopen(CRUDO.format(real), timeout=60).read().decode()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise SystemExit(f"No existe el icono '{real}'. "
                             f"Prueba:  python tools/iconos.py --buscar {nombre}")
        raise

    # Lucide viene con stroke="currentColor" y width/height 24. Lo fijamos para
    # que el SVG se vea igual suelto, dentro de HyperFrames o en un navegador.
    svg = svg.replace('stroke="currentColor"', f'stroke="{color}"')
    svg = re.sub(r'width="\d+"', f'width="{tam}"', svg, count=1)
    svg = re.sub(r'height="\d+"', f'height="{tam}"', svg, count=1)
    svg = re.sub(r'stroke-width="[\d.]+"', f'stroke-width="{grosor}"', svg, count=1)

    os.makedirs(destino, exist_ok=True)
    ruta = os.path.join(destino, f"{real}.svg")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(svg)
    return ruta


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iconos", nargs="*", help="nombres, en ingles o en espanol")
    ap.add_argument("--buscar", help="busca un icono por nombre")
    ap.add_argument("--color", default=None, help="por defecto, tu color de acento")
    ap.add_argument("--grosor", type=float, default=2.0)
    ap.add_argument("--tam", type=int, default=256)
    ap.add_argument("--destino", default="iconos")
    a = ap.parse_args()

    if a.buscar:
        buscar(a.buscar)
        return
    if not a.iconos:
        raise SystemExit(__doc__)

    color = a.color
    if not color:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from config import COLOR
            color = COLOR.get("acento", "#FFFFFF")
        except Exception:
            color = "#FFFFFF"

    for n in a.iconos:
        print("  " + bajar(n, color, a.grosor, a.tam, a.destino))
    print(f"\n{len(a.iconos)} iconos en {a.destino}/ , trazo {a.grosor}, color {color}")
    print("Todos con el mismo trazo, asi el set se ve parejo en el video.")


if __name__ == "__main__":
    main()
