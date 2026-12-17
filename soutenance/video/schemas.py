"""Exporte des images fixes de l'animation (schemas pour les slides et le rapport)."""
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "captures"
# (fichier, instant de l'animation, elements a masquer)
SHOTS = [
    ("schema-architecture.png", 72, "#brand,#steps,#caption,#s7tag"),
    ("schema-moteur.png", 41.5, "#brand,#steps,#caption"),
    ("schema-webhook.png", 26.3, "#brand,#steps,#caption"),
    ("schema-load-balancing.png", 53.5, "#brand,#steps,#caption"),
    ("schema-supervision.png", 62.5, "#brand,#steps,#caption"),
    ("video-couverture.png", 3.5, ""),
]

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge")
    page = b.new_page(viewport={"width": 1920, "height": 1080})
    page.goto((HERE / "animation.html").as_uri())
    page.wait_for_timeout(500)
    for name, t, hide in SHOTS:
        page.evaluate(f"render({t})")
        page.evaluate("(sel) => { document.querySelectorAll('#brand,#steps,#caption,#s7tag').forEach(e => e.style.visibility = ''); "
                      "if (sel) document.querySelectorAll(sel).forEach(e => e.style.visibility = 'hidden'); }", hide)
        page.screenshot(path=str(OUT / name))
        print(name)
    b.close()
