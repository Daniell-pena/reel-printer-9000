"""Draws the three print-shop backgrounds and the mouse cursor. Change a palette here and run it again.

    python scripts/backgrounds.py

The look comes from a print shop: continuous printer paper with sprocket strips on both sides,
crop marks, registration targets and the colour bar printers use to check their inks.
Every background is one solid colour. No gradients.
"""
import pathlib, sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "engine"))
import config

IMG = config.TEMPLATES / "img"
# Print shop palette (see skills/reel/references/style.md)
INK, CHARCOAL, PRESS, PRESS_DEEP = "#1C1B19", "#2B2A26", "#145C42", "#0F4A35"
PAPER, BAND, STRIP, PLATE = "#F6F8F3", "#DDEBDF", "#E6EAE3", "#C9CCC4"
YELLOW, MAGENTA, RED, GREEN, SLUG = "#FFD400", "#E5007E", "#D7263D", "#1E7B4F", "#8C877C"

# base, sprocket strip, rules, marks, green bars?
PALETTES = {
    "paper": (PAPER, STRIP, PLATE, INK, 1),
    "ink": (INK, CHARCOAL, "#34332E", "#8C877C", 0),
    "press": (PRESS, PRESS_DEEP, "#1D6A4E", "#9CC4B2", 0),
}
CURSOR = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="80" viewBox="0 0 16 20"><path d="M1 1v15.2l3.6-3.4 2.4 5.6 '
          f'2.9-1.2-2.4-5.5h5z" fill="{INK}" stroke="{YELLOW}" stroke-width="1.3" stroke-linejoin="round"/></svg>')


def svg(base, strip, rule, mark, bars):
    R = []
    a = R.append
    L = lambda x1, y1, x2, y2, c=mark, w=2, x="": a(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" {x}/>')
    a(f'<rect width="1080" height="1920" fill="{base}"/>')
    # green bars of computer paper, or thin ledger rules on the dark sheets
    for y in range(0, 1920, 192):
        if bars:
            a(f'<rect x="48" y="{y}" width="984" height="96" fill="{BAND}"/>')
        else:
            L(48, y, 1032, y, rule, 2)
            L(48, y + 96, 1032, y + 96, rule, 1)
    # sprocket strips and their perforation (the holes are drawn by reel.html so they can move)
    a(f'<rect width="48" height="1920" fill="{strip}"/><rect x="1032" width="48" height="1920" fill="{strip}"/>')
    L(48, 0, 48, 1920, mark, 2, 'stroke-dasharray="3 7" opacity=".55"')
    L(1032, 0, 1032, 1920, mark, 2, 'stroke-dasharray="3 7" opacity=".55"')
    # crop marks at the four corners of the trim
    for x, y, dx, dy in ((84, 92, -1, -1), (996, 92, 1, -1), (84, 1828, -1, 1), (996, 1828, 1, 1)):
        L(x, y + dy * 6, x, y + dy * 30, mark, 2.4)
        L(x + dx * 6, y, x + dx * 30, y, mark, 2.4)
    # registration targets, top and bottom centre
    for y in (70, 1850):
        a(f'<circle cx="540" cy="{y}" r="13" fill="none" stroke="{mark}" stroke-width="2.4"/>')
        L(516, y, 564, y, mark, 2.4)
        L(540, y - 24, 540, y + 24, mark, 2.4)
    # colour control bar: the inks this style uses, plus tints of black
    sw = [YELLOW, MAGENTA, RED, GREEN, INK, "#55534D", "#8C877C", "#C9CCC4"]
    for k, c in enumerate(sw):
        a(f'<rect x="{648 + k * 38}" y="1838" width="32" height="24" fill="{c}" stroke="{mark}" stroke-width="1" stroke-opacity=".5"/>')
    for k, c in enumerate(sw[::-1]):
        a(f'<rect x="{126 + k * 38}" y="1838" width="32" height="24" fill="{c}" stroke="{mark}" stroke-width="1" stroke-opacity=".5"/>')
    # slug lines, the small print at the edge of a press sheet
    T = lambda x, y, s, anchor="start": a(f'<text x="{x}" y="{y}" font-family="JB" font-size="19" fill="{mark}" opacity=".8" text-anchor="{anchor}">{s}</text>')
    T(126, 76, "REEL PRINTER 9000")
    T(954, 76, "1080 x 1920 / 30 FPS", "end")
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920">{"".join(R)}</svg>'


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    tmp = config.TEMPLATES / "_bg.html"
    with sync_playwright() as p:
        b = config.launch(p)
        g = b.new_page(viewport={"width": 1080, "height": 1920})
        for name, pal in PALETTES.items():
            tmp.write_text("<meta charset=utf8><style>@font-face{font-family:JB;src:url(fonts/CourierPrime-Bold.ttf)}body{margin:0}</style>"
                           + svg(*pal), encoding="utf-8")
            g.goto(tmp.as_uri())
            g.evaluate("document.fonts.load('20px JB')")
            g.wait_for_timeout(300)
            g.screenshot(path=str(IMG / f"bg-{name}.png"))
        g.set_viewport_size({"width": 64, "height": 80})
        g.set_content("<style>body{margin:0}</style>" + CURSOR)
        g.screenshot(path=str(IMG / "cursor.png"), omit_background=True)
        b.close()
    tmp.unlink()
    print("Backgrounds written to", IMG)


if __name__ == "__main__":
    main()
