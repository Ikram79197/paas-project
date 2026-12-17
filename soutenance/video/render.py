"""Rend animation.html en video MP4 (1920x1080, 30 images/s) avec Edge + ffmpeg.

    python render.py            -> video complete (mini-paas-explication.mp4)
    python render.py 3 12 30    -> seulement des images de controle a ces secondes
"""
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FPS = 30


def main() -> None:
    previews = [float(a) for a in sys.argv[1:]]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.goto((HERE / "animation.html").as_uri())
        page.wait_for_timeout(500)

        if previews:
            out = HERE / "preview"
            out.mkdir(exist_ok=True)
            for s in previews:
                page.evaluate(f"render({s})")
                page.screenshot(path=str(out / f"t{s:05.1f}.png"))
            print("images :", out)
            return

        duration = page.evaluate("DURATION")
        ffmpeg = subprocess.Popen(
            [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
             "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(HERE / "mini-paas-explication.mp4")],
            stdin=subprocess.PIPE,
        )
        total = int(duration * FPS)
        for i in range(total):
            page.evaluate(f"render({i / FPS})")
            ffmpeg.stdin.write(page.screenshot(type="png"))
            if i % 300 == 0:
                print(f"{i}/{total}", flush=True)
        ffmpeg.stdin.close()
        ffmpeg.wait()
        browser.close()
        print("OK :", HERE / "mini-paas-explication.mp4")


if __name__ == "__main__":
    main()
