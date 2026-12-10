"""Offline Chromium check for public preview coverage and safe Mall handoffs."""
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

MODULE = Path(__file__).resolve().parents[1]
PUBLIC = MODULE.parents[2] / "public"
CATALOG = json.loads((PUBLIC / "f/public_catalog.json").read_text("utf-8"))["entities"]
ORIGIN = "https://foundups.com"


def serve(route):
    url = urlsplit(route.request.url)
    if url.netloc != "foundups.com":
        return route.abort()
    file = (PUBLIC / url.path.lstrip("/")).resolve()
    if not file.is_relative_to(PUBLIC):
        return route.abort()
    if route.request.resource_type == "document" and url.path.startswith("/f/"):
        file = PUBLIC / "f/index.html"
    elif url.path == "/member/":
        return route.fulfill(content_type="text/html", body="<title>Handoff</title>")
    if not file.is_file():
        return route.fulfill(status=404, body="")
    route.fulfill(path=file)


def preview(page, item, keyboard):
    name = item["display_name"]
    button = page.get_by_role("button", name="Preview " + name, exact=True)
    button.click()
    dialog = page.get_by_role("dialog", name=name, exact=True)
    expect(dialog).to_be_visible()
    assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth && d.matches(':modal')")
    link = dialog.get_by_role("link", name="Enter Play FoundUps", exact=False)
    tenant = item["foundup_id"]
    if tenant == "hpc":
        target = "https://hpc.foundups.com/"
    elif tenant in ("move2japan", "classaction"):
        target = "/member/?foundup=" + tenant
    else:
        assert tenant in {"kosei", "esingularity_001", "gotjunk_001", "holoindex_prod_01"}
        target = "https://play.foundups.com/member/foundup.html?id=" + tenant
    expect(link).to_have_attribute("href", target)
    if keyboard:
        page.keyboard.press("Escape")
    else:
        dialog.get_by_role("button", name="Close preview").click()
    expect(dialog).to_have_count(0)
    expect(button).to_be_focused()


def main():
    with sync_playwright() as engine:
        browser = engine.chromium.launch()
        page = browser.new_page(service_workers="block")
        page.set_default_timeout(3000)
        page.route("**/*", serve)
        for width in (320, 390, 1366):
            page.set_viewport_size({"width": width, "height": 660})
            page.goto(ORIGIN + "/f/")
            expect(page.locator(".project-preview-button")).to_have_count(len(CATALOG))
            for item in CATALOG:
                preview(page, item, True)
            for item in CATALOG:
                tenant = item["foundup_id"]
                assert (MODULE / "skillz" / ("theme_" + tenant) / "SKILLz.md").is_file()
                page.goto(ORIGIN + "/f/" + tenant)
                if tenant == "classaction":
                    # The research reader owns direct links. Never intercept its handoff.
                    expect(page).to_have_url(ORIGIN + "/member/?foundup=classaction")
                    continue
                expect(page.locator(".project-preview[open]")).to_have_count(0)
                preview(page, item, False)
            page.goto(ORIGIN + "/f/unknown-project")
            expect(page.locator(".entry-not-found")).to_be_visible()
            expect(page.locator(".project-preview-button")).to_have_count(0)
            print(f"{width}px: {len(CATALOG)} cards, detail routes and unknown ID passed")
        page.route("**/member/js/mall-video-projection.js*", lambda route: route.abort())
        page.goto(ORIGIN + "/f/gotjunk_001")
        page.get_by_role("button", name="Preview GotJunk").click()
        expect(page.locator(".project-preview a")).to_have_attribute("href", "/member/")
        browser.close()


if __name__ == "__main__":
    main()
