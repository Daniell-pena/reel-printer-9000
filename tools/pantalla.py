"""
Captura una pagina web de verdad para usarla en tu video, con una frase resaltada en
el color de tu marca.

    python tools/pantalla.py https://ejemplo.com captura.png
    python tools/pantalla.py https://ejemplo.com captura.png --resaltar "gratis"
    python tools/pantalla.py https://ejemplo.com captura.png --fila "Plan basico"
    python tools/pantalla.py https://ejemplo.com captura.png --zona 60,120,840,560

Una pantalla real convence mas que un dibujo de la pantalla. Solo paginas publicas,
y revisa que no salga nada privado antes de publicarla.

Necesita playwright (opcional):  pip install playwright
Usa tu Chrome. Si no tienes:     playwright install chromium
"""
import argparse
import pathlib

from config import CFG

QUITAR = """() => { for (const e of document.querySelectorAll('body *')) {
  const p = getComputedStyle(e).position, r = e.getBoundingClientRect();
  if ((p === 'fixed' || p === 'sticky') && r.height < innerHeight * .9) e.style.display = 'none'; } }"""
MARCAR = """([t, fila, color, letra]) => {
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while (n = w.nextNode()) {
    const i = n.textContent.toLowerCase().indexOf(t.toLowerCase()), p = n.parentElement;
    if (i < 0 || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(p.tagName) || !p.getClientRects().length) continue;
    let e;
    if (fila) { e = p.closest('tr, li') || p.parentElement;
      e.style.outline = '4px solid ' + color; e.style.outlineOffset = '-2px'; }
    else { e = document.createElement('mark'); const r = document.createRange();
      e.style.cssText = `background:${color};color:${letra};border-radius:3px;padding:0 3px`;
      r.setStart(n, i); r.setEnd(n, i + t.length); r.surroundContents(e); }
    const b = e.getBoundingClientRect();
    return [b.x + scrollX, b.y + scrollY, b.width, b.height];
  } return null; }"""


def main():
    ap = argparse.ArgumentParser(description="Captura una pagina web para tu video.")
    ap.add_argument("url")
    ap.add_argument("salida", type=pathlib.Path)
    ap.add_argument("--resaltar", help="texto que se marca como con resaltador")
    ap.add_argument("--fila", help="texto cuya fila de tabla o lista se encierra")
    ap.add_argument("--zona", help="x,y,ancho,alto en pixeles de la pagina")
    ap.add_argument("--ancho", type=int, default=1100, help="ancho de la ventana")
    ap.add_argument("--espera", type=float, default=4, help="segundos para que cargue")
    a = ap.parse_args()
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise SystemExit("Falta playwright. Instalalo con:  pip install playwright")
    acento = CFG["color"]["acento"]
    r, g, b = (int(acento.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    letra = "#111" if .299 * r + .587 * g + .114 * b > 140 else "#fff"
    alto = int(a.ancho * .64)
    with sync_playwright() as p:
        try:
            nav = p.chromium.launch(channel="chrome")
        except Error:
            nav = p.chromium.launch()
        pag = nav.new_page(viewport={"width": a.ancho, "height": alto}, device_scale_factor=2)
        pag.goto(a.url, wait_until="domcontentloaded", timeout=60000)
        pag.wait_for_timeout(int(a.espera * 1000))
        pag.evaluate(QUITAR)
        caja = None
        if a.resaltar or a.fila:
            caja = pag.evaluate(MARCAR, [a.fila or a.resaltar, bool(a.fila), acento, letra])
            if not caja:
                raise SystemExit(f'No encontre "{a.fila or a.resaltar}" en la pagina')
        x, y, w, h = 0, 0, a.ancho, alto
        if a.zona:
            x, y, w, h = map(int, a.zona.split(","))
        elif caja:
            y = max(0, int(caja[1] + caja[3] / 2 - alto / 2))   # lo marcado queda al centro
        pag.screenshot(path=str(a.salida), full_page=True, clip={"x": x, "y": y, "width": w, "height": h})
        nav.close()
    print(f"Guardada: {a.salida}  ({w * 2}x{h * 2})")


if __name__ == "__main__":
    main()
