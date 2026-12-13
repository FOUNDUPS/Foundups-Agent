"""Run explicitly with Python and Playwright from the repo root."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright


def check():
    handler = partial(SimpleHTTPRequestHandler, directory="public")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch()
            for width in [360, 1280]:
                page = browser.new_page(viewport={"width": width, "height": 800})
                page.set_default_timeout(5000)
                page.goto(f"http://127.0.0.1:{server.server_port}/overview/")
                assert page.get_by_text("Enter Play FoundUps").is_visible()
                page.get_by_text("Read the ten-slide story").click()
                assert page.locator(".slide").count() == 10
                page.go_back()
                page.get_by_text("Try the coop planner").click()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert "$0.50" in page.inner_text("#results")
                page.click("button[type=submit]")
                page.click("#repeat")
                assert page.is_disabled("button[type=submit]")
                page.click("button[type=reset]")
                page.fill("#rate", "601")
                assert "$3.01" in page.inner_text("#price")
                page.fill("#oak", "-1")
                assert page.is_disabled("button[type=submit]")
                page.click("#rotate")
                assert "Elm" in page.inner_text("#history")
                page.evaluate("navigator.serviceWorker.ready.then(() => true)")
                page.context.set_offline(True)
                page.reload()
                assert "$0.50" in page.inner_text("#results")
                page.context.close()
                print("Passed at", width)
            browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    check()
