"""Captures d'ecran haute resolution de la plateforme locale pour le rapport et les slides."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent.parent / "captures"
EMAIL, PASSWORD = sys.argv[1], sys.argv[2]   # compte de test local


def main() -> None:
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="msedge")
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page = ctx.new_page()

        page.goto("http://paas.localhost/login")
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / "01-connexion.png"))
        page.fill("input[type=email]", EMAIL)
        page.fill("input[type=password]", PASSWORD)
        page.click("button:has-text(\"Se connecter\")")
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT / "02-tableau-de-bord.png"))

        page.goto("http://paas.localhost/apps/new")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / "03-nouvelle-app.png"), full_page=True)

        page.goto("http://paas.localhost/apps/node-demo")
        page.wait_for_timeout(3500)
        page.screenshot(path=str(OUT / "04-detail-app.png"), full_page=True)

        app = ctx.new_page()
        app.goto("http://node-demo.localhost/")
        app.wait_for_timeout(1000)
        app.screenshot(path=str(OUT / "05-app-deployee.png"))

        g = ctx.new_page()
        g.set_viewport_size({"width": 1600, "height": 1000})
        g.goto("http://grafana.localhost/d/paas-apps?orgId=1&from=now-30m&to=now&kiosk")
        g.wait_for_timeout(7000)
        g.screenshot(path=str(OUT / "06-grafana.png"))
        b.close()
    print("\n".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()

