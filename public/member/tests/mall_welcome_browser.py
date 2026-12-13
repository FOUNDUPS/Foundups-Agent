"""Browser smoke test for the real welcome UI, without live account or mail calls."""
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

PUBLIC = Path(__file__).resolve().parents[2]


def serve(route):
    path = urlsplit(route.request.url).path
    file = (PUBLIC / path.lstrip("/")).resolve()
    if file.is_relative_to(PUBLIC) and file.is_file():
        route.fulfill(path=file)
    else:
        route.fulfill(content_type="text/html", body='<header class="mall-header"></header>')


def load(page, member=None, scope="mall"):
    page.goto("https://test.invalid/member/?tile=original")
    page.add_style_tag(path=PUBLIC / "member/css/mall-welcome.css")
    page.add_script_tag(path=PUBLIC / "member/js/mall-welcome.js")
    page.evaluate("([scope,id])=>{window.mallWelcome(scope,id)}", [scope, member])


def main():
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        for width in (375, 1366):
            page = browser.new_page(viewport={"width": width, "height": 780})
            page.route("**/*", serve)
            page.set_default_timeout(5000)
            load(page)
            assert page.locator("#mallWelcome").evaluate("e=>e.scrollWidth<=e.clientWidth")
            assert not page.get_by_label("Auto-enter Mall").is_visible()
            for tile in page.locator(".story-grid button").all()[:5]:
                tile.click()
                page.wait_for_function("document.querySelector('video').currentTime > 0")
                page.keyboard.press("Escape")
                page.wait_for_function("!document.querySelector('video').hasAttribute('src')")
            page.locator(".investor").click()
            assert page.locator(".private-access").is_visible()
            assert not page.locator("a[href$='.pdf']").count()
            page.keyboard.press("Escape")
            page.locator(".enter").click()
            assert page.url.endswith("?tile=original")
            load(page)
            assert page.locator("#mallWelcome").is_visible()
            load(page, "member-a")
            page.get_by_label("Auto-enter Mall").check()
            load(page, "member-a")
            assert not page.locator("#mallWelcome").is_visible()
            page.locator("#mallWelcomeAbout").click()
            assert page.get_by_label("Auto-enter Mall").is_checked()
            load(page, "member-b")
            assert page.locator("#mallWelcome").is_visible()
            load(page, "member-a", "hpc")
            assert page.locator("#mallWelcome").is_visible()
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
