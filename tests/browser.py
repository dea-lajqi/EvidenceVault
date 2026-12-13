"""Live Chromium smoke test. Optionally capture numbered frames with FRAMES."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"))
    page = browser.new_page(viewport={"width": 1360, "height": 900})
    page.set_default_timeout(12000)
    page.goto("http://127.0.0.1:8000")
    frames = os.getenv("FRAMES")

    def snap(n):
        if frames:
            page.screenshot(path=f"{frames}/{n:02}.png")

    def click(text):
        page.get_by_role("button", name=text, exact=True).click()

    def submit():
        page.locator("form > button").click()
        expect(page.locator("form")).to_have_count(0)

    click("Register evidence")
    page.locator("[name=owner]").fill("Ana")
    page.locator("[name=file]").set_input_files("demo/original.txt")
    snap(1)
    submit()
    expect(page.locator("article h2")).to_have_text("original.txt")
    snap(2)
    for n, (file, verdict) in enumerate([("original", "Matched"), ("modified", "Tampered")]):
        click("Verify file")
        page.locator("[name=file]").set_input_files(f"demo/{file}.txt")
        snap(3 + n*2)
        submit()
        expect(page.locator("article em")).to_have_text(verdict)
        expect(page.locator(".checks b").nth(1)).to_have_text("Matched")
        snap(4 + n*2)
    with page.expect_download() as download:
        page.locator("article a").click()
    assert json.loads(download.value.path().read_text())["file"] == "Tampered"
    click("Custody")
    click("Transfer custody")
    page.locator("[name=owner]").fill("Ben")
    page.locator("[name=reason]").fill("Independent incident review")
    snap(7)
    submit()
    click("Retrieve v1")
    expect(page.get_by_text("Registry v1 · Ana")).to_be_visible()
    snap(8)
    click("Retrieve v2")
    expect(page.get_by_text("Registry v2 · Ben")).to_be_visible()
    snap(9)
    click("Integrity")
    expect(page.locator("article em")).to_have_text("Pending")
    expect(page.locator(".checks b").nth(0)).to_have_text("Pending", timeout=2000)
    expect(page.locator(".checks b").nth(1)).to_have_text("Pending")
    expect(page.locator("article a")).to_contain_text("Report · v1")
    click("Local audit")
    expect(page.locator(".event")).to_have_count(4)
    snap(10)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    browser.close()
    print("Live dashboard workflow passed")
