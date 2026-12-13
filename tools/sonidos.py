"""
La libreria de sonidos: 429 efectos cortos, ordenados por lo que significan.

    python tools/sonidos.py                  lista las categorias y para que sirve cada una
    python tools/sonidos.py click            lista los sonidos de una categoria

En apoyo.json pones la categoria ("sonido": "notificacion") y el motor escoge uno
distinto cada vez, sin repetir dentro del mismo video. Las licencias estan en
sonidos/LICENCIAS.txt: todo se puede usar en videos comerciales y redistribuir.
"""
import hashlib
import json
import pathlib
import sys

CARPETA = pathlib.Path(__file__).resolve().parent.parent / "sonidos"
MANIFIESTO = json.loads((CARPETA / "manifest.json").read_text(encoding="utf-8"))


def elegir(categoria, semilla, usados):
    """Un sonido de la categoria. Misma semilla, mismo sonido; nunca uno ya usado."""
    if categoria not in MANIFIESTO:
        raise SystemExit(f"No existe el sonido \"{categoria}\". Hay: {', '.join(MANIFIESTO)}")
    lista = [a["archivo"] for a in MANIFIESTO[categoria]["archivos"]]
    i = int(hashlib.md5(str(semilla).encode()).hexdigest(), 16) % len(lista)
    orden = lista[i:] + lista[:i]
    cual = next((f for f in orden if f not in usados), orden[0])
    usados.add(cual)
    return CARPETA / cual


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pedidas = sys.argv[1:]
    for nombre, c in MANIFIESTO.items():
        if not pedidas:
            print(f"  {nombre:13s} {len(c['archivos']):3d}  {c['para']}")
        elif nombre in pedidas:
            for a in c["archivos"]:
                print(f"  sonidos/{a['archivo']:42s} {a['dur']:.2f} s  {a['fuente']}")
