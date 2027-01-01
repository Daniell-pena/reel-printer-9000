"""Draws the icon and the social preview again.

    python docs/brand/render.py
"""
import pathlib, sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "engine"))
import config

with sync_playwright() as p:
    b = config.launch(p)
    for name, w, h, out in (("icon", 1024, 1024, ROOT / ".claude-plugin" / "icon.png"), ("social", 1280, 640, HERE / "social.png")):
        g = b.new_page(viewport={"width": w, "height": h})
        g.goto((HERE / f"{name}.html").as_uri())
        g.evaluate("document.fonts.ready")
        g.screenshot(path=str(out))
        print(out.relative_to(ROOT))
    b.close()
