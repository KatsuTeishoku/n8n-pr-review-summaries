#!/usr/bin/env python3
"""Record Project 11 Playwright portfolio demo (demo.mp4, demo.gif, and 5 PNGs at 1280x720)."""
import glob
import os
import shutil
import subprocess
import time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEMO = os.path.join(ROOT, "demo")
TMP_VID = os.path.join(DEMO, "_vid_tmp")
os.makedirs(DEMO, exist_ok=True)
if os.path.exists(TMP_VID):
    shutil.rmtree(TMP_VID)
os.makedirs(TMP_VID, exist_ok=True)

CHROME = shutil.which("google-chrome") or shutil.which("chromium") or "/usr/bin/google-chrome"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=TMP_VID,
            record_video_size={"width": 1280, "height": 720},
        )
        page = ctx.new_page()

        # 1. Live PR Review Inbox Overview
        page.goto("http://127.0.0.1:8101/", wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.screenshot(path=os.path.join(DEMO, "01-pr-inbox-overview.png"))

        # 2. Scroll to inspect high/critical risk review comments
        page.evaluate("window.scrollTo(0, 260)")
        page.wait_for_timeout(1500)
        page.screenshot(path=os.path.join(DEMO, "02-high-risk-review-comment.png"))

        # 3. 6-Workflow Diagram
        wf_svg = os.path.join(ROOT, "docs", "diagrams", "n8n-pr-review-workflow.svg")
        page.goto(f"file://{wf_svg}", wait_until="load")
        page.wait_for_timeout(1500)
        page.screenshot(path=os.path.join(DEMO, "03-workflow-diagram.png"))

        # 4. Live 12-Panel Monochrome Grafana Dashboard
        page.goto("http://127.0.0.1:3003/d/pr-review-summaries-v1?kiosk", wait_until="networkidle")
        page.wait_for_timeout(3500)
        page.screenshot(path=os.path.join(DEMO, "04-grafana-dashboard.png"))
        page.evaluate("window.scrollTo(0, 420)")
        page.wait_for_timeout(1500)

        # 5. Live 503 Outage Toggle & Recovery on PR Review Inbox
        page.goto("http://127.0.0.1:8101/", wait_until="networkidle")
        page.wait_for_timeout(1000)
        btn = page.locator("header button").first
        btn.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1200)
        page.screenshot(path=os.path.join(DEMO, "05-outage-503-recovery.png"))
        # Restore healthy mode
        page.locator("header button").first.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)

        ctx.close()
        browser.close()

    webms = glob.glob(os.path.join(TMP_VID, "*.webm"))
    if not webms:
        raise RuntimeError("No Playwright .webm recording produced")
    src = webms[0]
    mp4 = os.path.join(DEMO, "demo.mp4")
    gif = os.path.join(DEMO, "demo.gif")
    pal = os.path.join(TMP_VID, "palette.png")

    subprocess.run(
        ["ffmpeg", "-y", "-i", src, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-crf", "23", mp4],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", mp4, "-vf", "fps=8,scale=960:-1:flags=lanczos,palettegen=stats_mode=diff", pal],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", mp4, "-i", pal, "-lavfi", "fps=8,scale=960:-1:flags=lanczos [x]; [x][1:v] paletteuse=dither=bayer:bayer_scale=3", gif],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(TMP_VID)
    print(f"Recorded {mp4} ({os.path.getsize(mp4)} bytes) and {gif} ({os.path.getsize(gif)} bytes)")


if __name__ == "__main__":
    main()
