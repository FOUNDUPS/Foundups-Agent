"""Exercise the candidate homepage with synthetic auth and no external network access."""
import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright

PUBLIC = Path(__file__).resolve().parents[2]
ORIGIN = "https://foundups.com"
SDK = """
export const initializeApp = () => ({}), getAnalytics = () => ({}),
  getFirestore = () => ({}), getFunctions = () => ({}), getAuth = () => ({}),
  getRedirectResult = async () => null;
export class OAuthProvider { addScope() {} }
export class GoogleAuthProvider extends OAuthProvider {}
const offline = () => { throw Error('Unexpected provider action'); };
export const collection=offline, addDoc=offline, doc=offline, getDoc=offline,
  signInWithPopup=offline, signInWithRedirect=offline, createUserWithEmailAndPassword=offline,
  signInAnonymously=offline, httpsCallable=()=>offline;
"""


def local_only(route):
    request = route.request
    url = urlsplit(request.url)
    if url.hostname == "www.gstatic.com" and url.path.startswith("/firebasejs/11.4.0/firebase-"):
        route.fulfill(body=SDK, content_type="application/javascript",
                      headers={"Access-Control-Allow-Origin": "*"})
        return
    if request.is_navigation_request() and (
        url.hostname == "hpc.foundups.com"
        or (url.hostname == "foundups.com" and url.path.startswith("/member/"))
    ):
        route.fulfill(body="<title>Fixture destination</title>", content_type="text/html")
        return
    if request.method != "GET" or url.hostname != "foundups.com" or request.resource_type == "media":
        route.abort()
        return
    file = (PUBLIC / (unquote(url.path).lstrip("/") or "index.html")).resolve()
    if PUBLIC not in file.parents or not file.is_file() or file.suffix in {".mp3", ".mp4", ".webm", ".wav"}:
        route.abort()
        return
    mime = {".js": "application/javascript", ".mjs": "application/javascript",
            ".css": "text/css", ".json": "application/json"}.get(file.suffix)
    route.fulfill(path=file, content_type=mime or mimetypes.guess_type(file.name)[0] or "application/octet-stream")


def activate(locator, touch):
    if touch:
        locator.tap()
    else:
        locator.focus()
        locator.press("Enter")


def exercise(browser, width, touch, member):
    with browser.new_context(viewport={"width": width, "height": 850}, has_touch=touch,
                             service_workers="block", reduced_motion="reduce") as context:
        context.route("**/*", local_only)
        user = json.dumps({"id": "fixture-member"} if member else None)
        context.add_init_script(
            'window.__FOUNDUPS_FIREBASE_CONFIG__={projectId:"fixture"};'
            'window.Clerk={user:' + user + ',load:async()=>{},addListener:fn=>{window.fixtureListener=fn;}};'
        )
        page = context.new_page()
        page.set_default_timeout(8000)
        approved = json.loads((PUBLIC / "f/public_catalog.json").read_text(encoding="utf-8"))["entities"]
        ids = {item["foundup_id"] for item in approved}
        for selector in ("#enterBtn", "#accessEnterBtn"):
            page.goto(ORIGIN, wait_until="load")
            page.wait_for_function('typeof window.fixtureListener === "function"')
            tiles = page.locator("#apexDiscoveryTiles [data-discovery-id]")
            expect(tiles).to_have_count(3 + len(ids))
            assert set(tiles.evaluate_all("els => els.map(e => e.dataset.discoveryId)")) == ids | {
                "what-is-a-foundup", "what-is-the-foundup-mall", "foundups-economic-engine"
            }
            assert page.evaluate("""() => {
                const shelf = document.querySelector('#discovery');
                return Boolean(document.querySelector('#accessEnterBtn').compareDocumentPosition(shelf) & 4)
                    && Boolean(shelf.compareDocumentPosition(document.querySelector('footer')) & 4);
            }""")
            cta = page.locator(selector)
            expect(cta).to_have_text("Enter Mall" if member else "Sign in / Sign up")
            activate(cta, touch)
            if member:
                page.wait_for_url("**/member/")
            else:
                expect(page.locator("#disclaimerModal")).to_be_visible()
                assert page.url == ORIGIN + "/"
        for project in ("kosei", "hpc"):
            page.goto(ORIGIN, wait_until="load")
            activate(page.locator(f'[data-discovery-id="{project}"]'), touch)
            assert page.url == ORIGIN + "/"
            activate(page.locator("#apexEnterFoundupBtn"), touch)
            if project == "hpc":
                page.wait_for_url("https://hpc.foundups.com/")
            elif member:
                page.wait_for_url("**/member/foundup.html?id=kosei")
            else:
                expect(page.locator("#disclaimerModal")).to_be_visible()

        # Overview-only projects stay readable on the shelf. An admitted deck
        # opens the actual shared viewer and can display an approved document.
        page.goto(ORIGIN, wait_until="load")
        activate(page.locator('[data-discovery-id="kosei"]'), touch)
        expect(page.locator("#apexOpenWikiTubeBtn")).to_be_hidden()
        expect(page.locator("#apexStageTitle")).to_contain_text("Kosei")
        activate(page.locator('[data-discovery-id="what-is-a-foundup"]'), touch)
        viewer_button = page.locator("#apexOpenWikiTubeBtn")
        activate(viewer_button, touch)
        page.wait_for_function("window.mallVideoPlayer.isWikiTube()")
        stage = page.locator("#videoPlayerFullscreen")
        document_row = stage.get_by_role("button", name="FoundUps Overview")
        activate(document_row, touch)
        page.wait_for_function("window.mallVideoPlayer.getCanvasKind() === 'document'")
        expect(stage).to_contain_text("FoundUps Overview")
        back = stage.locator('button[data-action="back"]:visible')
        activate(back, touch)
        page.wait_for_function("!window.mallVideoPlayer.isOpen()")
        expect(viewer_button).to_be_focused()
        expect(page.locator("#apexStageTitle")).to_contain_text("What Is a FoundUp?")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        for engine in (playwright.chromium, playwright.webkit):
            with engine.launch() as browser:
                for width, touch in ((390, True), (1440, False)):
                    for member in (False, True):
                        exercise(browser, width, touch, member)
                        print(f"PASS {engine.name} {browser.version} {width}px touch={touch} member={member}", flush=True)
