"""Offline only. Run python -m modules.foundups.pfmall.tests.card_face_browser."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright

from modules.foundups.pfmall.card_projection import project, public_cards

root = Path(__file__).resolve().parents[4]
web = root / "public"
directory = web / "f"


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


registry = load(root / "modules/foundups/foundup_registry.json")
public = load(directory / "public_catalog.json")
scores = load(web / "member/discovery/foundup-scores.json")
details = public_cards(root)
assert details == load(directory / "card-details.json")
ids = list(details)
assert len(ids) == len(public["entities"]) == 6
stream = BytesIO()
Image.new("RGB", (40, 50), "teal").save(stream, "WEBP")
data = stream.getvalue()
digest = sha256(data).hexdigest()
approval = dict(foundup_id=ids[0], approval="public", alt="Synthetic test", sha256=digest)
example = project(registry, public, scores, [approval], lambda _: data)
for bad in [dict(approval, approval="member"), dict(approval, foundup_id="hidden"),
            dict(approval, sha256="0"*64), dict(approval, alt="https://invalid.invalid")]:
    try:
        project(registry, public, scores, [bad], lambda _: data)
    except ValueError:
        continue
    raise AssertionError("invalid art accepted")
for state in ["hidden", "member", None]:
    denied = deepcopy(registry)
    next(r for r in denied["entities"] if r["foundup_id"] == ids[0])["public_surface_status"] = state
    try:
        project(denied, public, scores)
    except ValueError:
        continue
    raise AssertionError("stale projection accepted")
example[ids[0]].update(wsp15_mps=0, status="stale", cabr_score=.8)
example[ids[1]].update(wsp15_mps=None, status="unknown")
print("catalog parity + 7 denial cases PASS")


def intercept(route):
    path = urlsplit(route.request.url).path
    if path == "/f/":
        return route.fulfill(path=directory / "index.html")
    if path == "/f/card-details.json":
        return route.fulfill(json=details if mode == "real" else example)
    if mode == "real" and path in assets:
        return route.fulfill(path=assets[path], content_type="image/webp")
    if path == "/f/art/" + digest + ".webp":
        return route.fulfill(body=data if mode == "valid" else b"bad", content_type="image/webp")
    if path in ["/f/card-face.js", "/f/card-face.css", "/f/public_catalog.json",
                "/member/css/member.css", "/member/css/project-links.css", "/member/js/mall-video-projection.js"]:
        return route.fulfill(path=web / path[1:])
    route.abort()


assets = {"/f/art/" + item["art"]["sha256"] + ".webp":
          directory / "art" / (item["art"]["sha256"] + ".webp") for item in details.values()}
assert len(assets) == 6 and set(assets.values()) == set((directory / "art").iterdir())

with sync_playwright() as p:
    for engine in (p.chromium, p.webkit):
        browser = engine.launch()
        for width, mode in [(320, "real"), (390, "real"), (1440, "real"),
                            (390, "valid"), (1440, "corrupt")]:
            page = browser.new_page(viewport=dict(width=width, height=820), service_workers="block")
            page.set_default_timeout(4000)
            page.route("**/*", intercept)
            page.goto("https://mall.invalid/f/")
            page.wait_for_selector(".fu-stats")
            assert page.locator(".fu-stats").count() == 6
            assert page.locator(".portfolio-card-links").evaluate_all(
                "(nodes)=>nodes.map(n=>n.dataset.foundupId).sort()") == sorted(ids)
            assert page.locator(".fu-face").evaluate_all(
                "(nodes)=>nodes.every(n=>n.getBoundingClientRect().right<=innerWidth+1)")
            page.evaluate("document.fonts.ready")
            cabr = page.locator(".fu-stats dt").filter(has_text="CABR")
            assert cabr.count() == len(ids)
            assert cabr.evaluate_all("""labels => labels.every(label => {
                const value = label.nextElementSibling;
                const range = document.createRange();
                range.selectNodeContents(value);
                const rects = range.getClientRects();
                const box = value.getBoundingClientRect();
                return rects.length === 1 && rects[0].width > 0 &&
                    rects[0].left >= box.left - 1 && rects[0].right <= box.right + 1 &&
                    box.right <= innerWidth && value.scrollWidth <= value.clientWidth;
            })"""), (engine.name, width, "CABR status wrapped or clipped")
            if mode == "real":
                assert all("Unreviewed" in s for s in page.locator(".fu-stats").all_inner_texts())
            else:
                assert any("0 · Stale" in s for s in page.locator(".fu-stats").all_inner_texts())
                assert not any("0.8" in s for s in page.locator(".fu-stats").all_inner_texts())
            if mode == "real":
                page.wait_for_function("document.querySelectorAll('.fu-face img').length === 6")
                for key in ids:
                    image = page.locator(f'.portfolio-card:has([data-foundup-id="{key}"]) .fu-face img')
                    assert image.get_attribute("alt") == details[key]["art"]["alt"]
                    assert image.evaluate("""img => img.naturalWidth === 627 && img.naturalHeight === 627
                        && getComputedStyle(img).objectFit === 'contain'""")
            elif mode == "valid":
                page.get_by_alt_text("Synthetic test").wait_for()
            else:
                page.wait_for_load_state("networkidle")
                assert not page.locator(".fu-face img").count()
            link = page.locator(".portfolio-card-links a").first
            link.focus()
            assert link.evaluate("a=>a===document.activeElement && a.getBoundingClientRect().height>=44")
            page.keyboard.press("Tab")
            assert not link.evaluate("a=>a===document.activeElement")
            if mode == "real" and os.environ.get("CARD_SCREENSHOTS"):
                page.locator(".portfolio-card").first.screenshot(
                    path=Path(os.environ["CARD_SCREENSHOTS"]) / f"{engine.name}-{width}.png")
            search = page.locator("#showcaseSearch")
            search.fill(ids[0])
            assert page.locator(".fu-face").count() == 1
            search.fill("")
            assert page.locator(".fu-face").count() == 6
            print(engine.name, width, mode, "PASS")
            page.close()
        browser.close()
