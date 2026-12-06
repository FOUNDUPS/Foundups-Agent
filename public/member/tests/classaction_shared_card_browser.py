"""Offline Playwright browser proof for Slice 1 (CA-2510-SHARED-CARD-20261203).

Verifies real HTML, CSS, JS, and published discovery pages across Desktop plus
iPhone 11, iPhone 12, and iPhone 16 Pro viewports (Chromium & WebKit):
  - Signed-out public Mall mounts with zero auth SDK and one normal ClassAction card
  - ClassAction card geometry matches neighboring card (voteballots) within <= 1px
  - Root -> ClassAction swaps ONLY children inside #mallTileField (same grid, density,
    aspect ratio, scrolling, and shared dock)
  - Back (Back to Mall button, Browser Back, Escape) restores root tile, focus, and scroll
  - Direct entry (/member/?foundup=classaction and /classaction/) leaks ZERO frames of
    root tiles (verified via pre-load MutationObserver) and Back restores ClassAction tile
  - Unaffected FoundUps (voteballots neighbor flip, move2japan video lane + player) stay intact

Run:
    C:/Python312/python.exe -B public/member/tests/classaction_shared_card_browser.py
"""
from __future__ import annotations

import json
import mimetypes
from pathlib import Path
import sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[3]
PUBLIC_DIR = REPO_ROOT / "public"
ORIGIN = "https://play.foundups.com"
ROOT_TILE_IDS = {
    "move2japan", "undaodu", "foundups_main", "antifafm", "eduit", "science_swarm",
    "autopost", "kosei", "gotjunk_001", "holoindex_prod_01", "esingularity_001", "hpc",
    "voteballots", "trade", "magadoom_001", "kids_episodes", "foundups_house_project",
    "classaction",
}

VIEWPORTS = [
    {"name": "desktop_1280x800", "width": 1280, "height": 800, "has_touch": False, "is_mobile": False},
    {"name": "iphone_11_414x896", "width": 414, "height": 896, "has_touch": True, "is_mobile": True},
    {"name": "iphone_12_390x844", "width": 390, "height": 844, "has_touch": True, "is_mobile": True},
    {"name": "iphone_16_pro_402x874", "width": 402, "height": 874, "has_touch": True, "is_mobile": True},
]

# Pre-load MutationObserver installed before any page script runs.
ROOT_LEAK_OBSERVER_SCRIPT = """(() => {
  const rootIds = new Set(""" + json.dumps(sorted(ROOT_TILE_IDS)) + """);
  window.__tileMutationLog = [];
  window.__rootTilesSeenBeforeBack = [];
  window.__allowRootAfterBack = false;
  function recordNode(node) {
    if (!node || node.nodeType !== 1) return;
    const tiles = [];
    if (node.matches && node.matches('.mall-tile[data-foundup-id]')) tiles.push(node);
    if (node.querySelectorAll) {
      node.querySelectorAll('.mall-tile[data-foundup-id]').forEach(t => tiles.push(t));
    }
    for (const t of tiles) {
      const fid = t.getAttribute('data-foundup-id') || '';
      window.__tileMutationLog.push(fid);
      if (!window.__allowRootAfterBack && rootIds.has(fid)) {
        window.__rootTilesSeenBeforeBack.push(fid);
      }
    }
  }
  const obs = new MutationObserver(records => {
    for (const rec of records) {
      for (const added of rec.addedNodes) recordNode(added);
    }
  });
  obs.observe(document, { childList: true, subtree: true });
})();"""

# Stub YT API so tapping unaffected move2japan does not hit real network.
YT_STUB_SCRIPT = """(() => {
  window.YT = {
    PlayerState: { UNSTARTED: -1, ENDED: 0, PLAYING: 1, PAUSED: 2, BUFFERING: 3, CUED: 5 },
    Player: function(target, opts) {
      const api = this;
      this.getIframe = () => target;
      this.getPlayerState = () => 1;
      this.getDuration = () => 60;
      this.getCurrentTime = () => 1;
      this.playVideo = () => {};
      this.pauseVideo = () => {};
      this.loadVideoById = () => {};
      this.cueVideoById = () => {};
      this.mute = () => {};
      this.unMute = () => {};
      this.isMuted = () => false;
      this.destroy = () => {};
      setTimeout(() => opts?.events?.onReady?.({ target: api }), 10);
    }
  };
})();"""

PNG_1X1 = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\x0bIDATx\x9cc`\x00\x02"
    b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _host_matches(host: str, domains: tuple[str, ...]) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def install_offline_routes(context, auth_requests: list[str]) -> None:
    def handle(route):
        url = route.request.url
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower()
        if _host_matches(host, ("clerk.com", "clerk.accounts.dev", "firebaseapp.com", "firebaseio.com", "gstatic.com")) or (
            host == "googleapis.com" or host.endswith(".googleapis.com")
        ) and not _host_matches(host, ("fonts.googleapis.com",)):
            auth_requests.append(url)
            route.abort()
            return
        if host in ("play.foundups.com", "classaction.foundups.com"):
            path = parsed.path or "/"
            if path.endswith("/"):
                path += "index.html"
            rel = path.lstrip("/")
            disk = (PUBLIC_DIR / rel).resolve()
            if not str(disk).startswith(str(PUBLIC_DIR)) or not disk.is_file():
                # Hosting rewrites for /classaction/* and /f/*
                if parsed.path.startswith("/classaction"):
                    disk = PUBLIC_DIR / "classaction" / "index.html"
                elif parsed.path.startswith("/f/"):
                    disk = PUBLIC_DIR / "f" / "index.html"
                elif parsed.path.startswith("/media/posters/") and parsed.path.endswith((".jpg", ".jpeg", ".png", ".webp")):
                    route.fulfill(status=200, content_type="image/png", body=PNG_1X1)
                    return
                else:
                    route.fulfill(status=404, body="not found")
                    return
            ctype, _ = mimetypes.guess_type(str(disk))
            if disk.suffix == ".mjs":
                ctype = "application/javascript"
            route.fulfill(status=200, content_type=ctype or "application/octet-stream", body=disk.read_bytes())
            return
        # Offline YouTube embed stub for unaffected video FoundUp verification (move2japan).
        if _host_matches(host, ("youtube.com", "youtube-nocookie.com")):
            if parsed.path.endswith("/iframe_api") or parsed.path.endswith(".js"):
                route.fulfill(status=200, content_type="application/javascript", body="")
            else:
                route.fulfill(status=200, content_type="text/html", body="<!doctype html><html><body></body></html>")
            return
        # External poster/avatar/font stubs: return 1x1 PNG or empty CSS so offline test stays deterministic.
        if parsed.path.endswith((".jpg", ".jpeg", ".png", ".webp", ".svg")) or _host_matches(host, ("yt3.ggpht.com", "ytimg.com")):
            route.fulfill(status=200, content_type="image/png", body=PNG_1X1)
            return
        if _host_matches(host, ("fonts.googleapis.com", "fonts.gstatic.com")):
            route.fulfill(status=200, content_type="text/css", body="")
            return
        route.abort()

    context.route("**/*", handle)


def _record_console_error(console_errors: list[str], msg) -> None:
    if msg.type != "error":
        return
    # WebKit emits a benign parser notice for Chromium's standard interactive-widget viewport meta key.
    if msg.text == 'Viewport argument key "interactive-widget" not recognized and ignored.':
        return
    console_errors.append(msg.text)


def run_viewport_suite(browser, engine_name: str, vp: dict) -> dict:
    auth_requests: list[str] = []
    console_errors: list[str] = []
    page_errors: list[str] = []

    ctx_kwargs = {
        "viewport": {"width": vp["width"], "height": vp["height"]},
        "has_touch": vp["has_touch"],
        "service_workers": "block",
    }
    if engine_name == "chromium":
        ctx_kwargs["is_mobile"] = vp["is_mobile"]
    context = browser.new_context(**ctx_kwargs)
    install_offline_routes(context, auth_requests)

    # ---- Journey A: Signed-out root -> ClassAction geometry vs neighbor -> Child swap -> Back (btn, history, Escape) -> Unaffected FoundUps ----
    page = context.new_page()
    page.add_init_script(YT_STUB_SCRIPT)
    page.on("console", lambda msg: _record_console_error(console_errors, msg))
    page.on("pageerror", lambda err: page_errors.append(str(err)))

    page.goto(f"{ORIGIN}/member/", wait_until="domcontentloaded")
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="move2japan"]', timeout=10000)

    assert "signin=required" not in page.url, f"Unexpected signin redirect: {page.url}"
    assert len(auth_requests) == 0, f"Unexpected auth SDK requests on public root: {auth_requests}"

    # Load remaining catalog pages (page 1 & page 2) via scroll / Load more cards button.
    # Scrolling the tail into view can trigger IntersectionObserver auto-append, detaching the button mid-click.
    for _ in range(8):
        if page.locator('#mallTileField .mall-tile[data-foundup-id="classaction"]').count() > 0:
            break
        prev_count = page.locator('#mallTileField .mall-tile').count()
        page.evaluate("""() => {
          const w = document.getElementById('mallTileField')?.closest('.mall-tile-field-wrapper');
          if (w) w.scrollTop = w.scrollHeight;
        }""")
        more_btn = page.locator(".mall-video-grid-tail button")
        if more_btn.count() > 0:
            try:
                more_btn.first.click(timeout=1500)
            except Exception:
                pass
        try:
            page.wait_for_function(
                "prev => document.querySelectorAll('#mallTileField .mall-tile').length > prev || !!document.querySelector('#mallTileField .mall-tile[data-foundup-id=\"classaction\"]')",
                arg=prev_count,
                timeout=3000,
            )
        except Exception:
            page.wait_for_timeout(150)

    ca_loc = page.locator('#mallTileField .mall-tile[data-foundup-id="classaction"]')
    nb_loc = page.locator('#mallTileField .mall-tile[data-foundup-id="voteballots"]')
    assert ca_loc.count() == 1, "Expected exactly 1 ClassAction card in public Mall"
    assert nb_loc.count() == 1, "Expected neighboring Vote/Ballots card"

    # Scroll to ClassAction cleanly (centered, instant) and let scroll-snap settle before measuring
    page.evaluate("""() => {
      const ca = document.querySelector('#mallTileField .mall-tile[data-foundup-id="classaction"]');
      if (ca) ca.scrollIntoView({ block: 'center', behavior: 'instant' });
    }""")
    page.wait_for_timeout(150)

    root_metrics = page.evaluate("""() => {
      const field = document.getElementById('mallTileField');
      const wrapper = field.closest('.mall-tile-field-wrapper');
      const ca = field.querySelector('.mall-tile[data-foundup-id="classaction"]');
      const nb = field.querySelector('.mall-tile[data-foundup-id="voteballots"]');
      const dock = document.querySelector('#redDogAnchor .mall-member-search-dock');
      window.__rootFieldRef = field;
      const caRect = ca.getBoundingClientRect();
      const nbRect = nb.getBoundingClientRect();
      const cs = getComputedStyle(field);
      return {
        tileCount: field.querySelectorAll('.mall-tile').length,
        density: field.getAttribute('data-density'),
        isPortraitGrid: field.classList.contains('mall-entity-portrait-grid'),
        gridColumns: cs.gridTemplateColumns,
        dockVisible: !!(dock && dock.getBoundingClientRect().height > 0),
        hasFractalShell: !!document.getElementById('fractalTileGrid'),
        scrollTop: wrapper ? wrapper.scrollTop : 0,
        ca: { w: caRect.width, h: caRect.height, ratio: caRect.width / caRect.height, bg: getComputedStyle(ca).backgroundColor },
        nb: { w: nbRect.width, h: nbRect.height, ratio: nbRect.width / nbRect.height, bg: getComputedStyle(nb).backgroundColor },
      };
    }""")

    assert root_metrics["tileCount"] == 18, f"Expected 18 loaded root cards, got {root_metrics['tileCount']}"
    assert root_metrics["isPortraitGrid"] is True
    assert root_metrics["dockVisible"] is True, "Expected shared bottom dock visible"
    assert root_metrics["hasFractalShell"] is False, "Duplicate #fractalTileGrid must not mount"
    assert abs(root_metrics["ca"]["w"] - root_metrics["nb"]["w"]) <= 1.0, (
        f"Width mismatch ca={root_metrics['ca']['w']} nb={root_metrics['nb']['w']}"
    )
    assert abs(root_metrics["ca"]["h"] - root_metrics["nb"]["h"]) <= 1.0, (
        f"Height mismatch ca={root_metrics['ca']['h']} nb={root_metrics['nb']['h']}"
    )
    assert abs(root_metrics["ca"]["ratio"] - root_metrics["nb"]["ratio"]) <= 0.01

    saved_scroll_top = root_metrics["scrollTop"]

    # Tap ClassAction card -> verify ONLY children swap inside exact same #mallTileField
    ca_loc.click()
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]', timeout=8000)

    child_metrics = page.evaluate("""() => {
      const field = document.getElementById('mallTileField');
      const wrapper = field.closest('.mall-tile-field-wrapper');
      const firstChild = field.querySelector('.mall-tile[data-foundup-id="classaction-readme"]');
      const dock = document.querySelector('#redDogAnchor .mall-member-search-dock');
      const backBtn = document.querySelector('.mall-selected-controls [data-selected-back]');
      const label = document.querySelector('.mall-selected-controls .mall-selected-label');
      const childRect = firstChild.getBoundingClientRect();
      const cs = getComputedStyle(field);
      return {
        sameFieldNode: field === window.__rootFieldRef,
        childIds: Array.from(field.querySelectorAll('.mall-tile')).map(t => t.getAttribute('data-foundup-id')),
        plusButtonCount: field.querySelectorAll('.mall-grid-add-video').length,
        selectedLabel: label ? label.textContent : '',
        density: field.getAttribute('data-density'),
        isPortraitGrid: field.classList.contains('mall-entity-portrait-grid'),
        gridColumns: cs.gridTemplateColumns,
        dockVisible: !!(dock && dock.getBoundingClientRect().height > 0),
        backVisible: !!(backBtn && !backBtn.closest('[hidden]')),
        scrollTop: wrapper ? wrapper.scrollTop : -1,
        url: window.location.pathname + window.location.search,
        child: { w: childRect.width, h: childRect.height, ratio: childRect.width / childRect.height },
        hasFractalShell: !!document.getElementById('fractalTileGrid'),
        hasSeparateReader: !!document.getElementById('fractalLeafSurface'),
      };
    }""")

    assert child_metrics["sameFieldNode"] is True, "Must reuse exact #mallTileField node (children swap only)"
    assert child_metrics["childIds"] == [
        "classaction-readme",
        "classaction-roadmap",
        "classaction-skill-hub-architect",
        "classaction-interface",
        "classaction_team_surface",
    ], f"Unexpected ClassAction public docs child list: {child_metrics['childIds']}"
    assert child_metrics["plusButtonCount"] == 1, f"Expected exactly 1 .mall-grid-add-video Plus button, got {child_metrics['plusButtonCount']}"
    assert "ClassAction · All" == child_metrics["selectedLabel"], f"Unexpected header label: {child_metrics['selectedLabel']}"
    assert child_metrics["isPortraitGrid"] is True
    assert child_metrics["density"] == root_metrics["density"]
    assert child_metrics["gridColumns"] == root_metrics["gridColumns"]
    assert child_metrics["dockVisible"] is True
    assert child_metrics["backVisible"] is True
    assert child_metrics["hasFractalShell"] is False
    assert child_metrics["hasSeparateReader"] is False
    assert child_metrics["url"] == "/member/?foundup=classaction"
    assert abs(child_metrics["child"]["w"] - root_metrics["ca"]["w"]) <= 1.0
    assert abs(child_metrics["child"]["h"] - root_metrics["ca"]["h"]) <= 1.0

    # ---- Slice 2 (O:(2)): Public GitHub doc + read-only skill on shared WikiTube Canvas + Full-screen -> Videos -> Read Source ----
    page.locator('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]').click()
    page.wait_for_selector('#videoPlayerFullscreen.open.public-doc-player .video-player-doc-canvas[data-doc-id="classaction-readme"]', timeout=5000)

    canvas_info = page.evaluate("""() => {
      const player = document.getElementById('videoPlayerFullscreen');
      const canvas = player.querySelector('.video-player-doc-canvas');
      const railItems = Array.from(player.querySelectorAll('.video-player-queue-rail .video-player-queue-doc-item'))
        .map(el => el.getAttribute('data-doc-id'));
      const ghLink = canvas.querySelector('.video-player-doc-github');
      return {
        isWikiTube: player.classList.contains('video-player-wikitube'),
        hasSeparateReader: !!document.getElementById('fractalLeafSurface'),
        railItems,
        hasOverview: !!canvas.querySelector('.video-player-doc-overview'),
        hasMissingSources: !!canvas.querySelector('.video-player-doc-missing'),
        githubHref: ghLink ? ghLink.href : '',
        readOnly: canvas.dataset.readOnly,
        executable: canvas.dataset.executable,
      };
    }""")
    assert canvas_info["isWikiTube"] is True
    assert canvas_info["hasSeparateReader"] is False
    assert canvas_info["railItems"] == [
        "classaction-readme",
        "classaction-roadmap",
        "classaction-skill-hub-architect",
        "classaction-interface",
    ], f"Unexpected queue rail docs: {canvas_info['railItems']}"
    assert canvas_info["hasOverview"] is True
    assert canvas_info["hasMissingSources"] is True
    assert canvas_info["githubHref"].startswith("https://github.com/FOUNDUPS/Foundups-Agent/blob/")
    assert canvas_info["readOnly"] == "true" and canvas_info["executable"] == "false"

    # Switch via shared .video-player-queue-rail to read-only skill (viewing never executes)
    page.locator('#videoPlayerFullscreen .video-player-queue-doc-item[data-doc-id="classaction-skill-hub-architect"]').click()
    page.wait_for_selector('#videoPlayerFullscreen .video-player-doc-canvas[data-doc-id="classaction-skill-hub-architect"]', timeout=5000)
    skill_info = page.evaluate("""() => {
      const canvas = document.querySelector('#videoPlayerFullscreen .video-player-doc-canvas');
      return {
        kind: canvas.dataset.docKind,
        readOnly: canvas.dataset.readOnly,
        executable: canvas.dataset.executable,
        notice: canvas.querySelector('.video-player-doc-notice')?.textContent || '',
      };
    }""")
    assert skill_info["kind"] == "skill"
    assert skill_info["readOnly"] == "true" and skill_info["executable"] == "false"
    assert "never executes" in skill_info["notice"].lower()

    # Switch back to classaction-readme via shared queue rail, enter Full Screen, jump to a lower section, scroll, Videos -> Read Source
    page.locator('#videoPlayerFullscreen .video-player-queue-doc-item[data-doc-id="classaction-readme"]').click()
    page.wait_for_selector('#videoPlayerFullscreen .video-player-doc-canvas[data-doc-id="classaction-readme"]', timeout=5000)
    page.locator('#videoPlayerFullscreen [data-doc-action="toggle-fullscreen"]').click()
    page.wait_for_selector('#videoPlayerFullscreen.video-player-full-video', timeout=3000)

    # Jump to a lower section and establish a positive reading scrollTop
    before_videos = page.evaluate("""() => {
      const chapters = Array.from(document.querySelectorAll('#videoPlayerFullscreen .video-player-doc-chapter-btn'));
      const targetBtn = chapters[Math.min(3, chapters.length - 1)];
      if (targetBtn) targetBtn.click();
      const scrollEl = document.querySelector('#videoPlayerFullscreen .video-player-doc-scroll');
      if (scrollEl && scrollEl.scrollTop < 40 && scrollEl.scrollHeight > scrollEl.clientHeight) {
        scrollEl.scrollTop = Math.min(220, scrollEl.scrollHeight - scrollEl.clientHeight);
      }
      return {
        scrollTop: scrollEl ? scrollEl.scrollTop : 0,
        maxScroll: scrollEl ? Math.max(0, scrollEl.scrollHeight - scrollEl.clientHeight) : 0,
        state: {...window.mallVideoPlayer.getDocCanvasState(), fullScreen: document.querySelector('#videoPlayerFullscreen').classList.contains('video-player-full-video')},
      };
    }""")
    assert before_videos["state"]["fullScreen"] is True
    assert before_videos["state"]["docId"] == "classaction-readme"
    if before_videos["maxScroll"] > 0:
        assert before_videos["scrollTop"] > 0, f"Expected positive reading scrollTop, got {before_videos}"

    # Switch to Videos -> verify savedReturn preserved -> tap Read Source -> verify exact restoration
    page.locator('#videoPlayerFullscreen [data-doc-action="videos"]').click()
    page.wait_for_selector('#videoPlayerFullscreen .video-player-doc-videos-pane:not([hidden])', timeout=3000)
    in_videos = page.evaluate("() => window.mallVideoPlayer.getDocCanvasState()")
    assert in_videos["mode"] == "videos"
    assert in_videos["savedReturn"]["docId"] == "classaction-readme"
    assert in_videos["savedReturn"]["sectionId"] == before_videos["state"]["sectionId"]
    assert in_videos["savedReturn"]["wasFullScreen"] is True

    page.locator('#videoPlayerFullscreen [data-doc-action="read-source"]').click()
    page.wait_for_selector('#videoPlayerFullscreen .video-player-doc-scroll:not([hidden])', timeout=3000)
    page.wait_for_timeout(80)
    after_read_source = page.evaluate("""() => ({
      scrollTop: document.querySelector('#videoPlayerFullscreen .video-player-doc-scroll')?.scrollTop ?? -1,
      state: {...window.mallVideoPlayer.getDocCanvasState(), fullScreen: document.querySelector('#videoPlayerFullscreen').classList.contains('video-player-full-video')},
    })""")
    assert after_read_source["state"]["mode"] == "doc"
    assert after_read_source["state"]["fullScreen"] is True
    assert after_read_source["state"]["docId"] == "classaction-readme"
    assert after_read_source["state"]["sectionId"] == before_videos["state"]["sectionId"]
    assert abs(after_read_source["scrollTop"] - before_videos["scrollTop"]) <= 2.0, (
        f"Read Source scrollTop drift: before={before_videos['scrollTop']} after={after_read_source['scrollTop']}"
    )

    # Escape closes ONLY the WikiTube Canvas (stays inside ClassAction child grid)
    page.keyboard.press("Escape")
    page.wait_for_function("() => !window.mallVideoPlayer.isOpen()", timeout=3000)
    assert page.locator('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]').count() == 1

    # Tap approved generic locked Team Workspace tile -> opens single contextual Gate (no private strings, no auto-submit)
    page.locator('#mallTileField .mall-tile[data-foundup-id="classaction_team_surface"]').click()
    page.wait_for_selector('#mallContributionReview[open]', timeout=3000)
    team_gate = page.evaluate("""() => {
      const dlg = document.getElementById('mallContributionReview');
      return {
        foundupId: dlg.dataset.gateFoundupId,
        itemId: dlg.dataset.gateItemId,
        action: dlg.dataset.gateAction,
        autoSubmit: dlg.dataset.autoSubmit,
        text: dlg.textContent || '',
      };
    }""")
    assert team_gate["foundupId"] == "classaction"
    assert team_gate["itemId"] == "classaction_team_surface"
    assert team_gate["action"] == "open_team_surface"
    assert team_gate["autoSubmit"] == "false"
    assert "separately granted" in team_gate["text"].lower()
    assert "byo compute grants no team" in team_gate["text"].lower()
    assert "docs.google.com" not in team_gate["text"] and "Sentinel_" not in team_gate["text"]
    page.keyboard.press("Escape")
    page.wait_for_function("() => !document.getElementById('mallContributionReview')", timeout=3000)
    assert page.locator('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]').count() == 1

    # Tap the single existing-style .mall-grid-add-video Plus button -> contextual Gate with add_document
    page.locator('#mallTileField .mall-grid-add-video').click()
    page.wait_for_selector('#mallContributionReview[open]', timeout=3000)
    plus_gate = page.evaluate("""() => {
      const dlg = document.getElementById('mallContributionReview');
      return { action: dlg.dataset.gateAction, autoSubmit: dlg.dataset.autoSubmit };
    }""")
    assert plus_gate == {"action": "add_document", "autoSubmit": "false"}
    page.locator('#mallContributionReview button', has_text='Back to browsing').click()
    page.wait_for_function("() => !document.getElementById('mallContributionReview')", timeout=3000)

    # Back via "Back to Mall" button -> verify original root tile, focus, scroll restored
    page.locator('.mall-selected-controls [data-selected-back]').click()
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction"]', timeout=5000)
    page.wait_for_timeout(80)

    back_btn_state = page.evaluate("""() => {
      const field = document.getElementById('mallTileField');
      const wrapper = field.closest('.mall-tile-field-wrapper');
      const ca = field.querySelector('.mall-tile[data-foundup-id="classaction"]');
      return {
        sameFieldNode: field === window.__rootFieldRef,
        tileCount: field.querySelectorAll('.mall-tile').length,
        focusedId: document.activeElement?.getAttribute?.('data-foundup-id') || null,
        scrollTop: wrapper ? wrapper.scrollTop : -1,
        url: window.location.pathname + window.location.search,
        caVisible: !!(ca && ca.getBoundingClientRect().height > 0),
      };
    }""")
    assert back_btn_state["sameFieldNode"] is True
    assert back_btn_state["tileCount"] == 18
    assert back_btn_state["focusedId"] == "classaction", f"Expected focus on classaction, got {back_btn_state['focusedId']}"
    assert abs(back_btn_state["scrollTop"] - saved_scroll_top) <= 2.0, (
        f"Scroll drift after Back button: saved={saved_scroll_top}, got={back_btn_state['scrollTop']}"
    )
    assert back_btn_state["url"] == "/member/"

    # Tap ClassAction -> Browser Back (popstate) -> verify exact focus & scroll restoration
    page.locator('#mallTileField .mall-tile[data-foundup-id="classaction"]').click()
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]', timeout=5000)
    captured_hist_scroll = page.evaluate("() => window.history.state?.pfmallEntityRoot?.scrollTop")
    assert captured_hist_scroll is not None and captured_hist_scroll > 0
    page.go_back()
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction"]', timeout=5000)
    page.wait_for_timeout(80)
    back_hist_state = page.evaluate("""() => ({
      focusedId: document.activeElement?.getAttribute?.('data-foundup-id') || null,
      scrollTop: document.getElementById('mallTileField').closest('.mall-tile-field-wrapper').scrollTop,
      url: window.location.pathname + window.location.search,
    })""")
    assert back_hist_state["focusedId"] == "classaction", f"go_back focus mismatch: {back_hist_state}"
    assert abs(back_hist_state["scrollTop"] - captured_hist_scroll) <= 2.0, (
        f"Scroll drift after go_back ({engine_name} {vp['name']}): captured={captured_hist_scroll}, got={back_hist_state['scrollTop']}, url={back_hist_state['url']}"
    )
    assert back_hist_state["url"] == "/member/"

    # Tap ClassAction -> Escape key -> verify restoration
    page.locator('#mallTileField .mall-tile[data-foundup-id="classaction"]').click()
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]', timeout=5000)
    page.keyboard.press("Escape")
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction"]', timeout=5000)
    page.wait_for_timeout(80)
    back_esc_focus = page.evaluate("() => document.activeElement?.getAttribute?.('data-foundup-id') || null")
    assert back_esc_focus == "classaction"

    # Tap ClassAction -> Header brand logo click -> verify in-place restoration (focus + scroll)
    page.locator('#mallTileField .mall-tile[data-foundup-id="classaction"]').click()
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]', timeout=5000)
    captured_logo_scroll = page.evaluate("() => window.history.state?.pfmallEntityRoot?.scrollTop")
    brand = page.locator('.mall-header .mall-brand-minimal')
    (brand if brand.is_visible() else page.locator('.mall-selected-controls [data-selected-back]')).click()
    page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction"]', timeout=5000)
    page.wait_for_timeout(80)
    back_logo_state = page.evaluate("""() => ({
      sameFieldNode: document.getElementById('mallTileField') === window.__rootFieldRef,
      focusedId: document.activeElement?.getAttribute?.('data-foundup-id') || null,
      scrollTop: document.getElementById('mallTileField').closest('.mall-tile-field-wrapper').scrollTop,
      url: window.location.pathname + window.location.search,
    })""")
    assert back_logo_state["sameFieldNode"] is True
    assert back_logo_state["focusedId"] == "classaction"
    assert abs(back_logo_state["scrollTop"] - captured_logo_scroll) <= 2.0
    assert back_logo_state["url"] == "/member/"

    # VoteBallots now opens its registered scope. Browser Back must restore the Mall.
    nb_loc.click()
    page.wait_for_function("() => new URL(location.href).searchParams.get('foundup') === 'voteballots' || location.hostname === 'vote.foundups.com'", timeout=5000)
    page.go_back()
    nb_loc.wait_for(state="visible", timeout=5000)
    # Unaffected video FoundUp (move2japan) -> opens its real video lane + player cleanly
    page.evaluate("""() => {
      const w = document.getElementById('mallTileField')?.closest('.mall-tile-field-wrapper');
      if (w) w.scrollTo({ top: 0, behavior: 'instant' });
    }""")
    page.wait_for_timeout(80)
    m2j = page.locator('#mallTileField .mall-tile[data-foundup-id="move2japan"]')
    m2j.click()
    page.wait_for_selector('#mallTileField .mall-tile[data-video-id]', timeout=8000)
    unaffected_m2j_videos = page.locator('#mallTileField .mall-tile[data-video-id]').count()
    assert unaffected_m2j_videos >= 1, "Unaffected Move2Japan video lane failed to open"
    page.close()

    # ---- Journey B: Direct Entry (/member/?foundup=classaction) with ZERO root-tile frame leak ----
    direct_page = context.new_page()
    direct_page.add_init_script(ROOT_LEAK_OBSERVER_SCRIPT)
    direct_page.on("console", lambda msg: _record_console_error(console_errors, msg))
    direct_page.on("pageerror", lambda err: page_errors.append(str(err)))

    direct_page.goto(f"{ORIGIN}/member/?foundup=classaction", wait_until="domcontentloaded")
    direct_page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]', timeout=10000)
    direct_page.wait_for_timeout(80)

    direct_state = direct_page.evaluate("""() => ({
      leakedRootTiles: window.__rootTilesSeenBeforeBack.slice(),
      childIds: Array.from(document.querySelectorAll('#mallTileField .mall-tile')).map(t => t.getAttribute('data-foundup-id')),
      dockVisible: !!document.querySelector('#redDogAnchor .mall-member-search-dock'),
      backVisible: !!document.querySelector('.mall-selected-controls [data-selected-back]'),
      hasFractalShell: !!document.getElementById('fractalTileGrid'),
    })""")
    assert direct_state["leakedRootTiles"] == [], f"ROOT TILE FRAME LEAK on direct entry: {direct_state['leakedRootTiles']}"
    assert len(direct_state["childIds"]) == 5
    assert direct_state["dockVisible"] is True
    assert direct_state["backVisible"] is True
    assert direct_state["hasFractalShell"] is False

    # Back from direct entry -> restores root Mall with ClassAction card rendered & focused
    direct_page.evaluate("() => { window.__allowRootAfterBack = true; }")
    direct_page.locator('.mall-selected-controls [data-selected-back]').click()
    direct_page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction"]', timeout=5000)
    direct_page.wait_for_timeout(80)

    direct_back = direct_page.evaluate("""() => {
      const ca = document.querySelector('#mallTileField .mall-tile[data-foundup-id="classaction"]');
      const rect = ca ? ca.getBoundingClientRect() : null;
      return {
        focusedId: document.activeElement?.getAttribute?.('data-foundup-id') || null,
        url: window.location.pathname + window.location.search,
        inViewport: !!(rect && rect.bottom > 0 && rect.top < window.innerHeight),
      };
    }""")
    assert direct_back["focusedId"] == "classaction", f"Direct entry Back focus mismatch: {direct_back}"
    assert direct_back["url"] == "/member/"
    assert direct_back["inViewport"] is True
    direct_page.close()

    # ---- Journey C: /classaction/ alias redirect -> ZERO root-tile leak ----
    alias_page = context.new_page()
    alias_page.add_init_script(ROOT_LEAK_OBSERVER_SCRIPT)
    alias_page.on("console", lambda msg: _record_console_error(console_errors, msg))
    alias_page.on("pageerror", lambda err: page_errors.append(str(err)))
    alias_page.goto(f"{ORIGIN}/classaction/", wait_until="domcontentloaded")
    alias_page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]', timeout=10000)
    alias_leaks = alias_page.evaluate("() => window.__rootTilesSeenBeforeBack.slice()")
    assert alias_leaks == [], f"ROOT TILE FRAME LEAK on /classaction/ redirect: {alias_leaks}"
    alias_page.close()

    # ---- Journey D: classaction.foundups.com dedicated host -> ZERO root-tile leak + Back to Mall ----
    host_page = context.new_page()
    host_page.add_init_script(ROOT_LEAK_OBSERVER_SCRIPT)
    host_page.on("console", lambda msg: _record_console_error(console_errors, msg))
    host_page.on("pageerror", lambda err: page_errors.append(str(err)))
    host_page.goto("https://classaction.foundups.com/", wait_until="domcontentloaded")
    host_page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]', timeout=10000)
    host_leaks = host_page.evaluate("() => window.__rootTilesSeenBeforeBack.slice()")
    assert host_leaks == [], f"ROOT TILE FRAME LEAK on classaction.foundups.com: {host_leaks}"
    host_page.evaluate("() => { window.__allowRootAfterBack = true; }")
    host_page.locator('.mall-selected-controls [data-selected-back]').click()
    host_page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction"]', timeout=5000)
    host_page.wait_for_timeout(80)
    host_back = host_page.evaluate("""() => ({
      focusedId: document.activeElement?.getAttribute?.('data-foundup-id') || null,
      url: window.location.pathname + window.location.search,
    })""")
    assert host_back["focusedId"] == "classaction", f"Dedicated host Back focus mismatch: {host_back}"
    assert host_back["url"] == "/member/?foundup=mall", f"Dedicated host Back URL mismatch: {host_back}"
    host_page.close()

    # ---- Journey E: Direct /f/classaction -> same stage & dock, ZERO root-tile leak, Back restores ClassAction ----
    f_page = context.new_page()
    f_page.add_init_script(ROOT_LEAK_OBSERVER_SCRIPT)
    f_page.on("console", lambda msg: _record_console_error(console_errors, msg))
    f_page.on("pageerror", lambda err: page_errors.append(str(err)))
    f_page.goto(f"{ORIGIN}/f/classaction", wait_until="domcontentloaded")
    f_page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]', timeout=10000)
    f_state = f_page.evaluate("""() => ({
      leakedRootTiles: window.__rootTilesSeenBeforeBack.slice(),
      url: window.location.pathname + window.location.search,
      dockVisible: !!document.querySelector('#redDogAnchor .mall-member-search-dock'),
      backVisible: !!document.querySelector('.mall-selected-controls [data-selected-back]'),
      isPortraitGrid: document.getElementById('mallTileField')?.classList.contains('mall-entity-portrait-grid') === true,
      hasFractalShell: !!document.getElementById('fractalTileGrid'),
    })""")
    assert f_state["leakedRootTiles"] == [], f"ROOT TILE FRAME LEAK on /f/classaction: {f_state['leakedRootTiles']}"
    assert f_state["url"] == "/member/?foundup=classaction"
    assert f_state["dockVisible"] is True
    assert f_state["backVisible"] is True
    assert f_state["isPortraitGrid"] is True
    assert f_state["hasFractalShell"] is False
    f_page.evaluate("() => { window.__allowRootAfterBack = true; }")
    f_page.locator('.mall-selected-controls [data-selected-back]').click()
    f_page.wait_for_selector('#mallTileField .mall-tile[data-foundup-id="classaction"]', timeout=5000)
    f_page.wait_for_timeout(80)
    f_back = f_page.evaluate("""() => ({
      focusedId: document.activeElement?.getAttribute?.('data-foundup-id') || null,
      url: window.location.pathname + window.location.search,
    })""")
    assert f_back["focusedId"] == "classaction", f"/f/classaction Back focus mismatch: {f_back}"
    assert f_back["url"] == "/member/"
    f_page.close()

    context.close()
    assert auth_requests == [], f"Auth SDK requests leaked: {auth_requests}"
    assert page_errors == [], f"Uncaught page errors: {page_errors}"
    assert console_errors == [], f"Console errors: {console_errors}"

    return {
        "engine": engine_name,
        "viewport": vp["name"],
        "root_density": root_metrics["density"],
        "grid_columns": root_metrics["gridColumns"],
        "classaction_card_px": [round(root_metrics["ca"]["w"], 1), round(root_metrics["ca"]["h"], 1)],
        "neighbor_voteballots_px": [round(root_metrics["nb"]["w"], 1), round(root_metrics["nb"]["h"], 1)],
        "child_card_px": [round(child_metrics["child"]["w"], 1), round(child_metrics["child"]["h"], 1)],
        "scroll_saved_px": round(saved_scroll_top, 1),
        "scroll_after_back_px": round(back_btn_state["scrollTop"], 1),
        "read_source_scroll_before_px": round(before_videos["scrollTop"], 1),
        "read_source_scroll_after_px": round(after_read_source["scrollTop"], 1),
        "read_source_fullscreen_restored": after_read_source["state"]["fullScreen"],
        "plus_button_count": child_metrics["plusButtonCount"],
        "direct_entry_root_leaks": 0,
        "alias_entry_root_leaks": 0,
        "unaffected_move2japan_videos": unaffected_m2j_videos,
        "auth_sdk_requests": 0,
        "status": "PASS",
    }


def main() -> int:
    results = []
    with sync_playwright() as p:
        for engine_name in ("chromium", "webkit"):
            browser = getattr(p, engine_name).launch()
            try:
                for vp in VIEWPORTS:
                    res = run_viewport_suite(browser, engine_name, vp)
                    results.append(res)
                    print(
                        f"PASS [{engine_name}] {vp['name']}: ca={res['classaction_card_px']} "
                        f"nb={res['neighbor_voteballots_px']} child={res['child_card_px']} "
                        f"scroll={res['scroll_saved_px']}->{res['scroll_after_back_px']} "
                        f"doc={res['read_source_scroll_before_px']}->{res['read_source_scroll_after_px']} "
                        f"plus={res['plus_button_count']} leaks=0",
                        flush=True,
                    )
            finally:
                browser.close()
    print(json.dumps({"slice": "PLAY-CA-PUBLIC-DOCS-TEAM-20261203:SLICE_1+2", "passed": len(results), "physical_device": "UNEXECUTED", "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
