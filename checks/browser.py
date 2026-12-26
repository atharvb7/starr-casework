"""Optional black-box browser test. Creates a synthetic review and training job only."""

import os
import sys

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_BIN"))
    page = b.new_page(viewport={"width": 1420, "height": 920})
    page.on("pageerror", lambda err: print("ERROR", err))
    page.goto(sys.argv[1])
    page.wait_for_selector("#accept", timeout=30000)
    page.wait_for_selector("text=Ravi Sen")
    page.click("text=Admitted")
    assert page.locator("#docs").input_value() == "1"
    page.click("tr[data-page] >> nth=0")
    assert page.locator("#docs").input_value() == "0"
    page.fill("#ask input", "What is the payable amount?")
    page.click("#ask button")
    page.wait_for_selector('#answer:has-text("₹39,000")')

    page.click("#version")
    page.wait_for_selector("text=Policy comparison")
    page.click("text=Back to claim")
    page.fill("#ask input", "Why was room rent reduced?")
    page.click("#ask button")
    page.wait_for_selector("text=Evidence search", timeout=15000)
    page.click("text=Policy basis")
    page.wait_for_selector("blockquote")
    page.click("text=Nisha Roy")
    page.wait_for_selector('.warning:has-text("Line sum")')
    page.click("text=Arun Bose")
    page.click("text=Calculation")
    page.click("text=Override")
    page.fill("textarea", "Training verification")
    page.select_option("select[name=decision]", "reject")
    assert page.locator("input[name=amount]").input_value() == "0"
    page.click("text=Save decision")
    page.wait_for_selector("text=Training decision saved")
    page.click("text=Ravi Sen")
    page.select_option("#network", "false")
    page.wait_for_selector("text=₹35,700")
    page.click("text=Meera Shah")
    page.set_viewport_size({"width": 390, "height": 844})

    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    page.click("text=Sources")
    page.click("text=Close ×")
    print("OK")
    page.click("#training")
    page.wait_for_selector('h1:has-text("Uma Rao")', timeout=50000)
    page.click("#version")
    page.wait_for_selector("text=₹40,000")
    assert "₹35,000" in page.locator("dialog").inner_text()
    page.click("text=Back to claim")
    page.click("text=Sources")
    page.wait_for_function("document.querySelector('#paper img')?.naturalWidth > 100")
    page.select_option("#docs", "1")
    page.wait_for_function("document.querySelector('#paper img')?.naturalWidth > 100")
    print(
        "Training OCR, both scans, mobile layout, override and evidence navigation passed"
    )
