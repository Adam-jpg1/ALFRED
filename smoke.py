from playwright.sync_api import sync_playwright
import os
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path="/usr/bin/chromium")
    page=browser.new_page()
    page.on("pageerror",lambda e: print(e))
    page.set_default_timeout(6000)
    page.goto("http://127.0.0.1:8123")
    page.fill("#login input",os.environ["TOKEN"])
    page.click("#login button")
    page.click("#add")
    for kind in ["project","memory","experiment"]:
        page.select_option("aside select",kind)
        page.fill("aside input",kind)
        page.fill("aside textarea","1")
        page.click("aside form button")
        page.wait_for_selector("h2:text-is('"+kind+"')")
        if kind!="experiment":
            page.click("text=+ Child")
    page.wait_for_selector("text=absolute error")
    print(page.inner_text("aside"))
    browser.close()
