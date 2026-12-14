"""Turns HTML pages into the pictures that go inside the windows.

    python scripts/screens.py examples/four-questions/screens

Every .html in the folder becomes a .jpg with the same name. The page is 1400 px wide and as tall as its content.
Draw screens that look like the real thing: real layout, real text, real numbers. Do not use other people's pages without permission.
"""
import pathlib, sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "engine"))
import config


def main(folder, width=1400):
    pages = sorted(pathlib.Path(folder).resolve().glob("*.html"))
    if not pages:
        sys.exit(f"No .html files in {folder}")
    with sync_playwright() as p:
        b = config.launch(p)
        g = b.new_page(viewport={"width": width, "height": 600})
        for f in pages:
            g.goto(f.as_uri())
            g.evaluate("document.fonts.ready")
            out = f.with_suffix(".jpg")
            g.screenshot(path=str(out), full_page=True, type="jpeg", quality=92)
            print(out.name, width, "x", g.evaluate("document.documentElement.scrollHeight"))
        b.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
