"""Refresh the screenshot for slide 8 from the running Streamlit app."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
                                 args=['--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
    page = browser.new_page(viewport=dict(width=1270, height=970), device_scale_factor=2)
    page.goto(os.getenv("DEMO_URL","http://127.0.0.1:8517"))
    page.get_by_text("Step 4 · 模型生成",exact=False).first.wait_for(timeout=60000)
    page.get_by_role("tab").nth(1).click()
    page.get_by_text("Case 2: 口语化联网故障").click()
    page.locator(".hit").nth(5).get_by_text("校园网无线认证故障指南").wait_for()
    plot = page.locator('.js-plotly-plot').last
    plot.scroll_into_view_if_needed()
    page.mouse.move(105,410)
    page.wait_for_timeout(1500)
    plot.screenshot(path=Path(__file__).resolve().parents[1]/"slides/assets/pca_3d_demo.png")
    browser.close()
