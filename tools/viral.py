"""
Saca las metricas reales de videos virales, para poder copiar el formato con
datos y no con impresiones.

    python tools/viral.py enriquecer urls.txt salida.csv
    python tools/viral.py bajar https://...            # el video, para medirlo
    python tools/viral.py apify perfil nick_saraev 30  # descubrimiento (de pago)

`enriquecer` y `bajar` son GRATIS y no piden ninguna clave: usan yt-dlp.
`apify` necesita APIFY_TOKEN y una cuenta al dia.

Que devuelve cada fuente, probado el 2026-08-30 con yt-dlp 2026.08.19:

    TikTok, video suelto ....... vistas, likes, comentarios, duracion
    Instagram, reel suelto ..... likes, comentarios          (SIN vistas)
    TikTok / IG, listar perfil . no funciona gratis, hace falta Apify

Por eso el flujo es: junta las URLs a mano o con Apify, y enriquece gratis.
"""
import csv
import json
import os
import pathlib
import sys
import urllib.request

CAMPOS = ["url", "plataforma", "id", "cuenta", "vistas", "likes", "comentarios",
          "duracion_s", "fecha", "caption"]


# --------------------------------------------------------------- gratis ------
def _plataforma(url):
    u = url.lower()
    return ("tiktok" if "tiktok.com" in u else
            "instagram" if "instagram.com" in u else
            "youtube" if "youtu" in u else "otra")


def metricas(url):
    """Metadatos de un video, sin descargarlo y sin clave."""
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as y:
        i = y.extract_info(url, download=False)
    return {
        "url": url,
        "plataforma": _plataforma(url),
        "id": i.get("id"),
        "cuenta": i.get("uploader") or i.get("channel") or i.get("uploader_id"),
        "vistas": i.get("view_count"),
        "likes": i.get("like_count"),
        "comentarios": i.get("comment_count"),
        "duracion_s": i.get("duration"),
        "fecha": i.get("upload_date"),
        "caption": (i.get("description") or i.get("title") or "").replace("\n", " ")[:2000],
    }


def enriquecer(entrada, salida):
    """Lee un .txt con una URL por linea y escribe un CSV con las metricas."""
    urls = [l.strip() for l in pathlib.Path(entrada).read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.lstrip().startswith("#")]
    filas, fallos = [], []
    for n, u in enumerate(urls, 1):
        try:
            f = metricas(u)
            filas.append(f)
            print(f"  {n}/{len(urls)}  {f['plataforma']:<9} vistas={f['vistas']} "
                  f"likes={f['likes']} coment={f['comentarios']}")
        except Exception as e:
            fallos.append((u, str(e)[:100]))
            print(f"  {n}/{len(urls)}  FALLA {u[:50]} -> {str(e)[:70]}")

    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(filas)
    print(f"\n{len(filas)} filas en {salida}" +
          (f"  ({len(fallos)} fallaron)" if fallos else ""))
    resumen(filas)


def resumen(filas):
    """La unica metrica que importa: comentarios entre vistas."""
    con = [f for f in filas if f.get("vistas") and f.get("comentarios")]
    if not con:
        print("\nSin vistas no se puede calcular la tasa de comentarios. "
              "Instagram no las da gratis; TikTok si.")
        return
    tasas = sorted(f["comentarios"] / f["vistas"] for f in con)
    med = tasas[len(tasas) // 2]
    print(f"\nComentarios / vistas, mediana de {len(con)} videos: {med * 100:.2f}%")
    print("  referencia:  3% = una cuenta que crece con CTA de comentario")
    print("               0.1% = el resto")


def bajar(url, destino="referencias"):
    """Baja el video para medirlo cuadro a cuadro. Es como se saca un formato."""
    import yt_dlp
    os.makedirs(destino, exist_ok=True)
    opts = {"quiet": False, "outtmpl": f"{destino}/%(id)s.%(ext)s",
            "format": "mp4/best"}
    with yt_dlp.YoutubeDL(opts) as y:
        y.download([url])
    print(f"\nGuardado en {destino}/. Sacale cuadros con ffmpeg y midelos; "
          f"no describas un formato sin haberlo visto.")


# ---------------------------------------------------------------- apify ------
def _token():
    tok = os.environ.get("APIFY_TOKEN")
    if tok:
        return tok
    central = pathlib.Path.home() / ".claude" / ".env"
    if central.exists():
        for l in central.read_text(encoding="utf-8").splitlines():
            if l.strip().startswith("APIFY_TOKEN="):
                return l.split("=", 1)[1].strip()
    raise SystemExit("No hay APIFY_TOKEN. Ponlo en ~/.claude/.env "
                     "o usa 'enriquecer', que es gratis.")


ACTORES = {
    "instagram": "apify~instagram-reel-scraper",
    "tiktok": "clockworks~tiktok-scraper",
}


def apify(plataforma, objetivo, limite=30):
    """Descubrimiento: lista los videos de un perfil o hashtag. Cuesta creditos."""
    actor = ACTORES.get(plataforma)
    if not actor:
        raise SystemExit(f"plataforma no soportada: {plataforma}. "
                         f"Usa: {', '.join(ACTORES)}")
    cuerpo = ({"username": [objetivo], "resultsLimit": limite} if plataforma == "instagram"
              else {"profiles": [objetivo], "resultsPerPage": limite})
    url = f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?token={_token()}"
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        items = json.load(urllib.request.urlopen(req, timeout=600))
    except urllib.error.HTTPError as e:
        detalle = e.read().decode()[:300]
        if "outstanding invoices" in detalle:
            raise SystemExit(
                "Apify tiene la cuenta bloqueada por facturas sin pagar.\n"
                "Paga en console.apify.com/billing, o usa 'enriquecer', que es gratis.")
        raise SystemExit(f"Apify devolvio {e.code}: {detalle}")

    print(f"{len(items)} resultados")
    for it in items:
        print("  " + (it.get("webVideoUrl") or it.get("url") or ""))
    return items


# ----------------------------------------------------------------- main ------
if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    cmd = sys.argv[1]
    if cmd == "enriquecer":
        enriquecer(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "virales.csv")
    elif cmd == "bajar":
        bajar(sys.argv[2], *(sys.argv[3:4] or []))
    elif cmd == "apify":
        apify(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 30)
    else:
        raise SystemExit(__doc__)
