"""Draws the three blueprint backgrounds and the mouse cursor. Change a palette here and run it again.

    python scripts/backgrounds.py
"""
import pathlib, sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "engine"))
import config

IMG = config.TEMPLATES / "img"
# base, thin grid, thick grid, ink, dashed border, accent, dark?
PALETTES = {
    "light": ("#EEF6F7", "#B9DDE2", "#8FC6CF", "#0B2A36", "#5F7DF2", "#F5862A", 0),
    "petrol": ("#0B2A36", "#1B4352", "#2A5C6C", "#A9D9DF", "#7B96FF", "#F5862A", 1),
    "bay": ("#134A58", "#23606F", "#357988", "#EEF6F7", "#A9B9FF", "#F5862A", 1),
}
CURSOR = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="80" viewBox="0 0 16 20"><path d="M1 1v15.2l3.6-3.4 2.4 5.6 '
          '2.9-1.2-2.4-5.5h5z" fill="#0B2A36" stroke="#fff" stroke-width="1.2" stroke-linejoin="round"/></svg>')


def svg(base,g1,g2,ink,blue,ora,dark):
    R=[]
    def a(s):R.append(s)
    L=lambda x1,y1,x2,y2,c=ink,w=2,x="":a(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" {x}/>')
    a(f'<rect width="1080" height="1920" fill="{base}"/>')
    # grid, faded in patches
    a('<g mask="url(#fade)">')
    for k in range(0,1081,30):L(k,0,k,1920,g2 if k%150==0 else g1,2 if k%150==0 else 1.3)
    for k in range(0,1921,30):L(0,k,1080,k,g2 if k%150==0 else g1,2 if k%150==0 else 1.3)
    a('</g>')
    # hatched strip outside the frame
    a(f'<path d="M0 0H1080V1920H0ZM36 36V1884H1044V36Z" fill="url(#hatch)" fill-rule="evenodd"/>')
    a(f'<g fill="none" stroke="{ink}" stroke-width="2.4"><path d="M36 36H320L344 84H736L760 36H1044V820L1022 842V1060L1044 1082V1884H760L736 1840H344L320 1884H36V1082L58 1060V842L36 820Z"/></g>')
    for y in range(0,5):L(352+y*5,44+y*8,728-y*5,44+y*8,ink,2)
    for y in range(0,5):L(352+y*5,1876-y*8,728-y*5,1876-y*8,ink,2)
    for k in range(13):
        h=16 if k%4==0 else 9;L(396+k*24,92,396+k*24,92+h,ink,2);L(396+k*24,1832,396+k*24,1832-h,ink,2)
    for k in range(9):
        h=14 if k%4==0 else 8;L(66,850+k*25,66+h,850+k*25,ink,2);L(1014,850+k*25,1014-h,850+k*25,ink,2)
    for x,y in((46,786),(1034,786),(46,1116),(1034,1116)):a(f'<rect x="{x-5}" y="{y-5}" width="10" height="10" fill="{ora}"/>')
    # dashed border (the orange dot travels along this path)
    a(f'<path d="M132 120H948A36 36 0 0 0 984 156V1764A36 36 0 0 0 948 1800H132A36 36 0 0 0 96 1764V156A36 36 0 0 0 132 120Z" fill="none" stroke="{blue}" stroke-width="3.5" stroke-dasharray="15 10"/>')
    for x,y in((96,120),(984,120),(96,1800),(984,1800)):a(f'<circle cx="{x}" cy="{y}" r="9" fill="{ink}"/><circle cx="{x}" cy="{y}" r="19" fill="none" stroke="{ink}" stroke-width="2"/>')
    # maths and engineering sketches
    op=.5
    a(f'<g fill="none" stroke="{ink}" stroke-width="2.4" opacity="{op}" font-family="JB" font-size="24">')
    T=lambda x,y,s,z=24:a(f'<text x="{x}" y="{y}" font-size="{z}" fill="{ink}" stroke="none">{s}</text>')
    if not dark:
        a('<path d="M124 1330C150 1180 270 1330 300 1190"/><path d="M124 1330L150 1180M300 1190L270 1330" stroke-dasharray="5 5"/>')
        for x,y in((124,1330),(300,1190)):a(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" fill="{base}"/>')
        for x,y in((150,1180),(270,1330)):a(f'<circle cx="{x}" cy="{y}" r="6" fill="{base}"/>')
        T(176,1160,'(x, y)',20)
        a('<path d="M780 1260H968M800 1345V1165M793 1177L800 1163L807 1177M956 1253L970 1260L956 1267"/><path d="M800 1260C820 1180 842 1180 862 1260S904 1340 924 1260S950 1200 960 1200"/>');T(826,1170,'sin(x)',20)
        T(128,200,'&lt;/&gt;',30);T(886,200,'{ }',34)
    else:
        a('<path d="M150 1690C190 1500 360 1740 420 1520"/><path d="M150 1690L190 1500M420 1520L360 1740" stroke-dasharray="6 6"/>')
        for x,y in((150,1690),(420,1520)):a(f'<rect x="{x-7}" y="{y-7}" width="14" height="14" fill="{base}"/>')
        for x,y in((190,1500),(360,1740)):a(f'<circle cx="{x}" cy="{y}" r="7" fill="{base}"/>')
        T(170,1476,'P1 (x, y)',20)
        a('<path d="M600 1640H930M630 1740V1510M622 1526L630 1508L638 1526M914 1632L932 1640L914 1648"/><path d="M630 1640C660 1530 700 1530 730 1640S800 1750 830 1640S890 1560 905 1560"/>');T(690,1526,'f(x) = sin(x)',22)
        a('<path d="M500 1570L560 1570M500 1570L545 1530M530 1570A30 30 0 0 0 522 1550"/>');T(552,1552,'42°',18)
        T(128,206,'&lt;/&gt;',34);T(884,206,'{ }',36);T(450,206,'a² + b² = c²',24)
    a('</g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920"><defs>
    <filter id="n" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0042" numOctaves="4" seed="11"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  5 0 0 0 -2.05"/></filter>
    <mask id="fade"><rect width="1080" height="1920" filter="url(#n)"/></mask>
    <pattern id="hatch" width="11" height="11" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="11" stroke="{ink}" stroke-width="2.2" opacity=".45"/></pattern></defs>{"".join(R)}</svg>'''


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    tmp = config.TEMPLATES / "_bg.html"
    with sync_playwright() as p:
        b = config.launch(p)
        g = b.new_page(viewport={"width": 1080, "height": 1920})
        for name, pal in PALETTES.items():
            tmp.write_text("<meta charset=utf8><style>@font-face{font-family:JB;src:url(fonts/JetBrainsMono-700.woff2)}body{margin:0}</style>"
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
