"""Screenshot Streamlit dashboard headless -> dashboard_preview.png"""
from playwright.sync_api import sync_playwright
import time

URL = "http://localhost:8501"
OUT = "dashboard/dashboard_preview.png"

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1280, "height": 1400})
    page.goto(URL, wait_until="networkidle")
    # Tunggu chart benar-benar render
    page.wait_for_timeout(4000)
    page.screenshot(path=OUT, full_page=True)
    browser.close()
    print(f"Saved {OUT}")
