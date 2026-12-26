"""Draw page/share.png from page/share.html.

Run:  python3 page/share_image.py

This is the only script that needs more than Python: Playwright and Google Chrome.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    page.goto((HERE / "share.html").as_uri())
    page.screenshot(path=HERE / "share.png")
    browser.close()
print("Wrote page/share.png")
