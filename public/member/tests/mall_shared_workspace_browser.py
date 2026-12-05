"""Source-bound shared Video/Canvas/WAVE acceptance; no hosting or server launch.

Run under the repository's bounded child runner after its exact-source security
gate. --origin must name an already owned, finite loopback static server rooted
at this candidate's public/. Real public documents are never replaced. Only the
YT provider API and read-only WAVE adapter are models. The loopback presentation
alias uses the existing host registry; it does not use devMall or grant admission.

The separate Play-origin check intercepts candidate files with workers blocked.
Loopback fresh/warm checks use the real worker and actual served bytes. Neither
mode is hosted, native-provider, physical Safari or Home Screen certification.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

sys.dont_write_bytecode = True

VIEWPORTS = {
    "desktop": (1366, 900), "iphone11": (414, 896),
    "iphone12": (390, 844), "iphone16pro": (402, 874),
}
SOURCE_PATHS = [
    "public/index.html", "public/member/index.html",
    "public/member/member-sw.js", "public/member/manifest.json",
    "public/member/js/mall-video-projection.js",
    "public/member/js/mall-tile-field.js", "public/member/js/mall-video-player.js",
    "public/member/js/mall-state-restore.js", "public/member/js/mall-wave-rooms.js",
    "public/member/css/mall-video-player.css",
    "public/member/discovery/catalog.json",
    "public/member/discovery/docs/classaction.public.json",
]
LOOPBACK_ALIAS = """(() => {
  let api;
  Object.defineProperty(window, 'mallVideoProjection', {
    configurable: true, get: () => api, set: value => {
      api = value;
      if (!value.registerFoundUpScope({id:'mall', hosts:['127.0.0.1','localhost'], publicVideoScope:false}))
        throw Error('Loopback public-host alias registration failed');
    }
  });
})();"""
PROVIDER_ACCESS = """(() => {
  if (!window.YT || !window.fixturePlayback) return;
  const Original = window.YT.Player;
  window.YT.Player = function(...args) {
    const api = new Original(...args);
    window.workspaceProvider = api;
    return api;
  };
})();"""
WAVE_ADAPTER = """() => {
  const fixture = window.workspaceWave = {mode:'ready', reads:[], listeners:[], grants:new Map()};
  const key = c => JSON.stringify(c);
  const grant = c => {
    if (fixture.mode === 'denied') return {available:false};
    if (!fixture.grants.has(key(c))) fixture.grants.set(key(c), {
      available:true, policyRevision:'local-fixture-v1', expiresAt:Date.now()+240000
    });
    return fixture.grants.get(key(c));
  };
  return window.mallWaveRooms.registerLocalAdapter({
    getAvailability: grant,
    subscribe(c, notify) {
      const entry = {context:c, notify}; fixture.listeners.push(entry);
      return () => {fixture.listeners = fixture.listeners.filter(x => x !== entry)};
    },
    async readRoom(c) {
      fixture.reads.push(c);
      const g = grant(c);
      return {status:'ready', context:fixture.mode === 'wrong-tenant' ? {...c,foundupId:'other-fixture'} : c,
        policyRevision:g.policyRevision, expiresAt:g.expiresAt,
        room:{id:'synthetic-room', title:'Synthetic scoped WAVE room',
          messages:[{id:'synthetic-message', author:'Local fixture', text:'Harmless local room fixture.'}]}};
    }
  });
}"""


def check(condition, detail):
    if not condition:
        raise AssertionError(detail)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def runtime_source_paths(root):
    """Bind all public runtime/source payload, including immutable discovery pages."""
    extensions = {".html", ".js", ".mjs", ".css", ".json", ".webmanifest", ".svg"}
    return sorted(set(SOURCE_PATHS) | {
        path.relative_to(root).as_posix() for path in (root / "public").rglob("*")
        if path.is_file() and path.suffix.lower() in extensions and
        "tests" not in path.relative_to(root / "public").parts and
        "node_modules" not in path.parts and "__pycache__" not in path.parts
    })


def source_state(root):
    sys.path.insert(0, str(root))
    from modules.infrastructure.foundups_mcp_bridge.src.reddog_bounded_child_process import bounded_child_runner
    result = bounded_child_runner(
        ["git", "-c", "core.commitGraph=false", "rev-parse", "HEAD"],
        cwd=str(root), env=dict(os.environ), stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, shell=False, timeout=10,
    )
    check(result.returncode == 0 and not result.output_oversized and not result.output_read_failed,
          "Exact source HEAD unavailable")
    return {"head": result.stdout.decode().strip(),
            "files": {name: digest(root / name) for name in runtime_source_paths(root)}}


def approved_sources(root):
    docs = approved_documents(root, "classaction")
    check(docs and docs[0]["doc_id"] == "classaction-readme", "Overview must be first")
    catalog = json.loads((root / "public/member/mall-public-video-catalog.json").read_text(encoding="utf-8"))
    video = deepcopy(catalog["hpc"]["lane"]["videos"][0])
    check(re.fullmatch(r"[A-Za-z0-9_-]{11}", video["video_id"]), "No approved public video available")
    return docs, video


def approved_documents(root, scope):
    check(scope in {"mall", "classaction"}, "Unknown public projection scope")
    projection = json.loads((root / f"public/member/discovery/docs/{scope}.public.json").read_text(encoding="utf-8"))
    expected = "SHELL_ALLOWLIST_APPROVED_PUBLIC_GITHUB" if scope == "mall" else "MANIFEST_APPROVED_PUBLIC_GITHUB"
    check(projection["approval_status"] == expected and projection["foundup_id"] == scope, "Public projection approval/scope missing")
    if scope == "mall":
        check(projection.get("scope_kind") == "mall_shell", "Mall shell projection marker missing")
    docs = projection["documents"]
    check(docs and len({d["doc_id"] for d in docs}) == len(docs), "Empty or duplicate approved document IDs")
    for doc in docs:
        check(doc["read_only"] is True and doc["executable_from_reader"] is False, doc["doc_id"])
        revision = doc["pinned_revision"]
        check(re.fullmatch(r"[a-f0-9]{40}", revision), "Unpinned document")
        check(doc["canonical_github_url"] ==
              f'https://github.com/{projection["repository"]}/blob/{revision}/{doc["source_path"]}',
              "Canonical document URL/revision mismatch")
    return docs


def verify_server(origin, root):
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, request, response, code, message, headers, target):
            raise AssertionError("Candidate source redirected; request stopped")

    opener = build_opener(ProxyHandler({}), NoRedirect())
    result = []
    for relative in runtime_source_paths(root):
        path = "/" + relative.removeprefix("public/")
        request = Request(origin + path, headers={"Cache-Control": "no-cache"})
        with opener.open(request, timeout=10) as response:
            check(response.geturl() == origin + path, "Candidate source redirected")
            body = response.read(4 * 1024 * 1024 + 1)
        check(len(body) <= 4 * 1024 * 1024, "Served source exceeded limit")
        received = hashlib.sha256(body).hexdigest()
        check(received == digest(root / relative), "Server source mismatch: " + relative)
        result.append({"path": path, "sha256": received})
    return result


def install_routes(context, root, origin, fixture, events, routed_public=False):
    public = root / "public"

    def route(request):
        parsed = urlsplit(request.request.url)
        request_origin = f"{parsed.scheme}://{parsed.netloc}"
        if request_origin == origin or (routed_public and request_origin in {
                "https://play.foundups.com", "https://foundups.com", "https://hpc.foundups.com"}):
            if not routed_public:
                request.continue_()
                return
            relative = parsed.path.lstrip("/")
            if relative.startswith("f/") and "." not in relative:
                relative = "f/index.html"
            if not relative or relative.endswith("/"):
                relative += "index.html"
            filename = (public / relative).resolve()
            if filename.is_relative_to(public) and filename.is_file():
                content_type = "text/javascript" if filename.suffix in {".js", ".mjs"} else mimetypes.guess_type(filename.name)[0]
                request.fulfill(status=200, content_type=content_type or "application/octet-stream", body=filename.read_bytes())
            else:
                events["missing_public_assets"].append(parsed.path)
                request.fulfill(status=404, content_type="text/plain", body="Missing candidate asset")
            return
        if parsed.hostname in {"www.youtube.com", "www.youtube-nocookie.com"} and parsed.path.startswith("/embed/"):
            request.fulfill(status=200, content_type="text/html", body="<button>Controlled provider fixture</button>")
            return
        events["blocked_external_hosts"].add(parsed.hostname)
        # Fonts remain blocked external fixtures; they are not account SDKs.
        # Classify only these specific public font endpoints, without queries.
        if ((parsed.hostname == "fonts.googleapis.com" and parsed.path in {"/css", "/css2"}) or
                (parsed.hostname == "fonts.gstatic.com" and parsed.path.startswith("/s/"))):
            events.setdefault("public_font_requests", []).append({"host": parsed.hostname, "path": parsed.path})
        if ("clerk" in (parsed.hostname or "") or
                "/@clerk/clerk-js" in parsed.path or
                (parsed.hostname or "").endswith((".firebaseapp.com", ".firebaseio.com")) or
                any(x in request.request.url for x in ("identitytoolkit", "securetoken", "/firebasejs/"))):
            events["auth_requests"].append(parsed.hostname)
        request.abort()

    context.route("**/*", route)
    context.route_web_socket("**/*", lambda socket: socket.close())
    context.add_init_script(fixture.provider + PROVIDER_ACCESS)
    if not routed_public:
        context.add_init_script(LOOPBACK_ALIAS)


def wait_grid(page):
    page.wait_for_selector('#mallTileField .mall-tile', timeout=12000)
    check("signin=required" not in page.url, "Guest admission bounce")
    check(page.locator('#mallTileField').count() == 1, "More than one tile field")
    check(page.locator('.mall-member-search-dock:visible').count() == 1, "Expected exactly one shared dock")


def normal_scroll_to(page, tile_id):
    locator = page.locator(f'#mallTileField .mall-tile[data-foundup-id="{tile_id}"]')
    for _ in range(12):
        if locator.count():
            locator.scroll_into_view_if_needed()
            return locator
        before = page.locator('#mallTileField .mall-tile').count()
        page.locator('.mall-tile-field-wrapper').evaluate("e=>e.scrollBy({top:e.clientHeight*.85,behavior:'instant'})")
        try:
            page.wait_for_function("n=>document.querySelectorAll('#mallTileField .mall-tile').length>n", arg=before, timeout=650)
        except Exception:
            pass
    raise AssertionError("Normal scrolling did not discover " + tile_id)


ROOT_METRICS_JS = """() => {
      const active=document.activeElement,h=window.history.state||{},browse=h.pfmallMallBrowse,view=h.pfmallMallView;
      const publicId=x=>typeof x==='string'&&/^[a-z0-9_-]{1,80}$/i.test(x)?x:null;
      const pixel=x=>typeof x==='number'&&Number.isFinite(x)?x:null;
      return {
      scroll:document.querySelector('.mall-tile-field-wrapper').scrollTop,
      focus:document.activeElement?.dataset?.foundupId || null,
      focusNode:active?{tag:active.tagName,id:active.id,classes:[...active.classList].slice(0,16),
        connected:active.isConnected,insideInert:!!active.closest('[inert]'),foundupId:active.dataset.foundupId||null}:null,
      ids:[...document.querySelectorAll('#mallTileField .mall-tile')].map(e=>e.dataset.foundupId),
      selection:[...document.querySelectorAll('#mallTileField .mall-tile[aria-current="true"]')].map(e=>e.dataset.foundupId),
      context:window.mallTileField?.getContentScopeContext?.(),
      dock:[...document.querySelectorAll('.mall-member-search-dock')].filter(e=>e.getBoundingClientRect().height>0&&!e.hidden).length,
      history:{scopedPlayer:publicId(h.pfmallScopedPlayer),
        view:view?{type:publicId(view.type),foundupId:publicId(view.foundupId),retainedPlayer:view.retainedPlayer===true}:null,
        browse:browse?{focusedFoundupId:publicId(browse.focusedFoundupId),scrollTop:pixel(browse.scrollTop),
          scrollLeft:pixel(browse.scrollLeft),fieldScope:publicId(browse.fieldScope)}:null}
    };}"""


def root_metrics(page):
    return page.evaluate(ROOT_METRICS_JS)


def record_root_return(page, phase, before, after, comparisons):
    """Diagnostic only: public scope markers, never storage or raw history."""
    page.evaluate("""e=>{window.workspaceRootReturnEvidence=(window.workspaceRootReturnEvidence||[]).slice(-7);
      window.workspaceRootReturnEvidence.push(e)}""",
                  {"phase": phase, "before": before, "after": after, "comparisons": comparisons})


def select_hud_view(page, view):
    """Use the current shared Dock's normal plus and visible destination button."""
    plus = page.locator('.mall-member-search-dock:visible .mall-search-plus')
    check(plus.count() == 1, "Expected one visible shared Dock plus control")
    plus.click()
    picker = page.locator('.mall-tile-type-picker[open]')
    picker.wait_for(state="visible")
    picker.locator(f'[data-hud-view="{view}"]').click()
    picker.wait_for(state="hidden")
    page.wait_for_function("document.querySelector('#videoPlayerFullscreen')?.dataset.hudOpen!=='true'")


def open_shared_options(page):
    plus = page.locator('.mall-member-search-dock:visible .mall-search-plus')
    check(plus.count() == 1, "Expected one visible shared Dock for Options")
    plus.click()
    picker = page.locator('.mall-tile-type-picker[open]')
    picker.wait_for(state="visible")
    picker.locator('[data-hud-options]').click()
    dialog = page.locator('.mall-member-search-options[open]').filter(has=page.locator('[data-video-commands]'))
    dialog.wait_for(state="visible")
    return dialog


def shared_hud_back(page):
    """R4 keeps the native video topbar clean; use its existing visible HUD Back."""
    dialog = open_shared_options(page)
    back = dialog.locator('[data-hud-player="back"]:visible')
    check(back.count() == 1, "Existing shared HUD Back is unavailable in this content scope")
    back.click()
    page.locator('.mall-member-search-options[open]').wait_for(state="hidden")


def playback_action(page, action):
    check(action in {"play", "return", "expand"}, "Unreviewed playback action")
    dialog = open_shared_options(page)
    commands = dialog.locator('[data-video-commands]')
    commands.wait_for(state="visible")
    if commands.get_attribute("open") is None:
        commands.locator(':scope > summary').click()
    commands.locator(f'[data-player-action="{action}"]').click()
    dialog.wait_for(state="hidden")
    page.wait_for_function("document.querySelector('#videoPlayerFullscreen')?.dataset.hudOpen!=='true'")


def wait_provider_ready(page):
    page.wait_for_function("""() => {
      const state=window.mallVideoPlayer?.getPlaybackSnapshot?.();
      return !!window.workspaceProvider && state?.provider==='youtube' &&
        ['paused','manual-play','playing'].includes(state.state);
    }""")


def assert_read_only_document(page, doc, scope, level):
    state = page.evaluate("window.mallVideoPlayer.getDocCanvasState()")
    context = page.evaluate("window.mallVideoPlayer.getContentContext()")
    check(state and state["docId"] == doc["doc_id"], "Wrong Canvas document")
    check(context == {"foundupId": scope, "tileId": doc["doc_id"], "level": level,
                      "sourceRevision": doc["pinned_revision"]}, {"document_context": context})
    source = page.locator('#videoPlayerFullscreen a[href="' + doc["canonical_github_url"] + '"]')
    check(source.count() >= 1, "Canvas lacks exact pinned source link")
    playback = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot()")
    has_media = page.locator('.video-player-stage iframe, .video-player-stage video, .video-player-stage .member-card-animation').count() > 0
    if playback and playback.get("provider") == "public-doc":
        check(playback.get("videoId") == doc["doc_id"] and playback.get("mediaVideoId", "__missing__") is None,
              {"public_document_status_stale": playback, "selected_document": doc["doc_id"]})
    elif not has_media:
        check(False, "Document without retained media lacks its public-doc reading status")
    check(page.locator('#videoPlayerFullscreen [data-doc-gate], #videoPlayerFullscreen [data-doc-gate-action], '
                       '#videoPlayerFullscreen [data-doc-action="participate"], '
                       '#videoPlayerFullscreen [data-doc-action="add_document"], '
                       '#videoPlayerFullscreen [data-doc-action="edit"]').count() == 0,
          "Public document exposed contribution/editor controls")
    return {"doc_id": doc["doc_id"], "context": context, "canonical_source": doc["canonical_github_url"]}


def root_canvas_journey(page, root, out):
    docs = approved_documents(root, "mall")
    check(len(docs) == 5, "Expected the existing five approved shell documents")
    normal_scroll_to(page, "classaction")
    page.wait_for_timeout(100)
    before = root_metrics(page)
    check(before["context"]["foundupId"] == "mall" and before["context"]["level"] == 0, "Root must be Mall level zero")
    page.evaluate("window.workspaceRootCanvasField=document.getElementById('mallTileField')")
    page.evaluate("window.workspaceRootCanvasPlus=[...document.querySelectorAll('.mall-member-search-dock')].find(e=>e.getBoundingClientRect().height>0&&!e.hidden).querySelector('.mall-search-plus')")
    select_hud_view(page, "canvas")
    first_id = docs[0]["doc_id"]
    page.locator(f'#mallTileField .mall-tile[data-foundup-id="{first_id}"]').wait_for(state="visible")
    actual = page.locator('#mallTileField .mall-tile').evaluate_all("es=>es.map(e=>e.dataset.foundupId)")
    check(actual == [d["doc_id"] for d in docs], {"approved_root_documents": actual})
    visits = []
    for doc in docs:
        caller = page.locator(f'#mallTileField .mall-tile[data-foundup-id="{doc["doc_id"]}"]')
        caller.click()
        page.locator('.video-player-doc-canvas').wait_for(state="visible")
        ordinary = assert_read_only_document(page, doc, "mall", 1)
        rail_visits = []
        for rail_doc in docs:
            page.locator(f'.video-player-queue-doc-item[data-doc-id="{rail_doc["doc_id"]}"]').click()
            page.wait_for_function("id=>window.mallVideoPlayer.getDocCanvasState()?.docId===id", arg=rail_doc["doc_id"])
            rail_visits.append(assert_read_only_document(page, rail_doc, "mall", 1))
        # Restore the ordinary origin before its normal Back action.
        page.locator(f'.video-player-queue-doc-item[data-doc-id="{doc["doc_id"]}"]').click()
        if doc is docs[0]:
            page.screenshot(path=str(out / "root-mall-approved-canvas.png"))
        shared_hud_back(page)
        caller.wait_for(state="visible")
        check(page.evaluate("document.activeElement?.dataset?.foundupId") == doc["doc_id"], "Root document Back lost its ordinary tile")
        visits.append({"ordinary_tile": ordinary, "scoped_rail": rail_visits})
    expected_papers = [d["doc_id"] for d in docs if d.get("collection") == "papers"]
    check(expected_papers, "Approved shell papers collection missing")
    for query in ("papers", "all papers"):
        page.locator('.mall-member-search-dock:visible textarea').fill(query)
        page.locator('.mall-member-search-dock:visible textarea').press("Enter")
        page.wait_for_function("ids=>JSON.stringify([...document.querySelectorAll('#mallTileField .mall-tile')].map(e=>e.dataset.foundupId))===JSON.stringify(ids)", arg=expected_papers)
    page.locator('.mall-member-search-dock:visible textarea').fill("")
    page.locator('.mall-member-search-dock:visible textarea').press("Enter")
    page.wait_for_function("ids=>JSON.stringify([...document.querySelectorAll('#mallTileField .mall-tile')].map(e=>e.dataset.foundupId))===JSON.stringify(ids)", arg=[d["doc_id"] for d in docs])
    page.locator('.mall-selected-controls [data-selected-back]').click()
    page.locator('#mallTileField .mall-tile[data-foundup-id="classaction"]').wait_for(state="visible")
    page.wait_for_timeout(100)
    after = root_metrics(page)
    record_root_return(page, "root-canvas-back", before, after, {
        "ids": after["ids"] == before["ids"], "selection": after["selection"] == before["selection"],
        "context": after["context"] == before["context"], "scroll_within_8px": abs(after["scroll"] - before["scroll"]) <= 8,
        "same_dock_plus_focused": page.evaluate("window.workspaceRootCanvasPlus?.isConnected&&document.activeElement===window.workspaceRootCanvasPlus")})
    check(page.evaluate("document.getElementById('mallTileField')===window.workspaceRootCanvasField"), "Root Canvas replaced shared field")
    check(after["ids"] == before["ids"] and after["selection"] == before["selection"] and
          after["context"] == before["context"], "Root Canvas Back lost root cards/selection/scope")
    check(abs(after["scroll"] - before["scroll"]) <= 8, {"root_canvas_back_before": before, "after": after})
    check(page.evaluate("window.workspaceRootCanvasPlus?.isConnected&&document.activeElement===window.workspaceRootCanvasPlus"),
          "Root Canvas Back did not restore its same Dock plus control")
    return {"status": "PASS", "input": "Dock plus → Canvas; five ordinary tiles and each scoped rail; normal Back",
            "visits": visits, "papers_ids": expected_papers, "root_before": before, "root_after": after,
            "root_focus_restored_to_same_dock_plus": True}


def document_journey(page, docs, screenshot):
    tile = normal_scroll_to(page, "classaction")
    page.wait_for_timeout(100)
    page.evaluate("window.workspaceRootField=document.getElementById('mallTileField')")
    tile.evaluate("""e=>{const capture=""" + ROOT_METRICS_JS + """;
      e.addEventListener('click',event=>{window.workspaceClassActionOrigin={...capture(),trusted:event.isTrusted}},
        {once:true,capture:true})}""")
    tile.click()
    baseline = page.evaluate("window.workspaceClassActionOrigin")
    check(baseline and baseline["trusted"], "ClassAction baseline did not capture its ordinary trusted departure")
    first_id = docs[0]["doc_id"]
    first = page.locator(f'#mallTileField .mall-tile[data-foundup-id="{first_id}"]')
    first.wait_for(state="visible")
    ids = page.locator('#mallTileField .mall-tile').evaluate_all("es=>es.map(e=>e.dataset.foundupId)")
    for doc in docs:
        check(ids.count(doc["doc_id"]) == 1, "Approved document missing or duplicated: " + doc["doc_id"])
    check(page.evaluate("document.getElementById('mallTileField')===window.workspaceRootField"), "Child entered another renderer")
    ordinary_visits = []
    for doc in docs:
        caller = page.locator(f'#mallTileField .mall-tile[data-foundup-id="{doc["doc_id"]}"]')
        caller.click()
        page.locator('.video-player-doc-canvas').wait_for(state="visible")
        assert_read_only_document(page, doc, "classaction", 2)
        for rail_doc in docs:
            rail = page.locator(f'.video-player-queue-doc-item[data-doc-id="{rail_doc["doc_id"]}"]')
            check(rail.count() == 1, "Approved document absent from scoped rail: " + rail_doc["doc_id"])
            rail.click()
            page.wait_for_function("id=>window.mallVideoPlayer.getDocCanvasState()?.docId===id", arg=rail_doc["doc_id"])
            assert_read_only_document(page, rail_doc, "classaction", 2)
        page.locator(f'.video-player-queue-doc-item[data-doc-id="{doc["doc_id"]}"]').click()
        if doc is docs[0]:
            page.screenshot(path=str(screenshot), full_page=False)
        shared_hud_back(page)
        caller.wait_for(state="visible")
        check(page.evaluate("document.activeElement?.dataset?.foundupId") == doc["doc_id"], "Document Back lost ordinary tile focus")
        ordinary_visits.append(doc["doc_id"])
    page.go_back()
    page.locator('#mallTileField .mall-tile[data-foundup-id="classaction"]').wait_for(state="visible")
    page.wait_for_timeout(100)
    after = root_metrics(page)
    record_root_return(page, "classaction-native-back", baseline, after, {
        "focus": after["focus"] == "classaction", "ids": after["ids"] == baseline["ids"],
        "selection": after["selection"] == baseline["selection"], "context": after["context"] == baseline["context"],
        "scroll_within_8px": abs(after["scroll"] - baseline["scroll"]) <= 8})
    check(after["focus"] == "classaction", "Native Back lost root selection")
    check(abs(after["scroll"] - baseline["scroll"]) <= 8, {"root_scroll_before": baseline, "after": after})
    return {"approved_document_ids": [d["doc_id"] for d in docs], "child_ids": ids,
            "ordinary_tile_and_scoped_rail_document_ids": ordinary_visits,
            "root_before": baseline, "root_after": after, "screenshot": str(screenshot)}


def remember_workspace_nodes(page):
    page.evaluate("""() => {window.workspaceNodes={viewer:document.getElementById('videoPlayerFullscreen'),
      stage:document.querySelector('.video-player-stage-frame'),iframe:document.querySelector('.video-player-stage iframe'),
      dock:[...document.querySelectorAll('.mall-member-search-dock')].find(e=>e.getBoundingClientRect().height>0&&!e.hidden)};}""")
    check(page.evaluate("Object.values(window.workspaceNodes).every(Boolean)"), "Shared viewer/stage/provider/Dock node missing")


def hpc_ui_journey(page, viewport, out):
    """Actual canonical HPC tiles and qualified About; only provider is a model."""
    page.wait_for_function("['theater','grid','phone'].includes(document.documentElement.dataset.mallVideoLayout)")
    startup_playback = page.evaluate("window.mallVideoPlayer?.isOpen?.()")
    if startup_playback:
        wait_provider_ready(page)
        playback_action(page, "return")
    page.locator('#mallTileField .mall-tile[data-video-id]').first.wait_for(state="visible")
    clip = page.locator('#mallTileField .mall-tile[data-video-id]').first
    clip_id = clip.get_attribute("data-video-id")
    check(clip_id and re.fullmatch(r"[A-Za-z0-9_-]{11}", clip_id), "HPC first clip has no valid source identity")
    clip.click()
    page.wait_for_function("window.mallVideoPlayer?.isOpen?.()")
    wait_provider_ready(page)
    check(page.evaluate("window.mallVideoPlayer.getFoundUpId()") == "hpc", "Canonical HPC tile opened another scope")
    if viewport == "desktop":
        check(page.evaluate("window.mallVideoPlayer.isWikiTube()"), "Fresh wide desktop clip did not default to WikiTube")
    # Simulate a native provider pause/seek; all app view changes below use UI.
    page.evaluate("window.workspaceProvider.pauseVideo();window.workspaceProvider.seekTo(19)")
    remember_workspace_nodes(page)
    before = workspace_snapshot(page)
    check(before["provider"]["created"] - before["provider"]["destroyed"] == 1 and
          page.locator('.video-player-stage iframe').count() == 1, "HPC did not have exactly one active modeled provider")
    check(before["context"] == {"foundupId": "hpc", "tileId": clip_id, "level": 2}, {"hpc_video_context": before["context"]})
    page.screenshot(path=str(out / "hpc-ordinary-video.png"))
    select_hud_view(page, "canvas")
    about = page.locator('.video-player-canvas .fv-about-content')
    about.wait_for(state="visible")
    check(about.locator('h2').inner_text().strip(), "Qualified About renderer produced no heading")
    check(page.locator('.video-player-canvas').get_attribute('data-foundup-id') == "hpc" and
          page.locator('.video-player-canvas').get_attribute('data-tile-id') == clip_id,
          "About did not retain its admitted HPC leaf")
    check(page.evaluate("window.mallVideoPlayer.getDocCanvasState()") is None, "HPC About retained another FoundUp document")
    canvas = workspace_snapshot(page)
    stable_geometry(before, canvas)
    check(canvas["context"] == before["context"] and all(canvas["identity"].values()), "About replaced source/context/shared owner")
    page.screenshot(path=str(out / "hpc-qualified-about.png"))
    select_hud_view(page, "tv")
    page.wait_for_function("window.mallVideoPlayer.getContentView()==='tv'")
    returned = workspace_snapshot(page)
    stable_geometry(before, returned)
    check(returned["context"] == before["context"] and all(returned["identity"].values()) and
          returned["playback"]["mediaVideoId"] == clip_id and
          abs(returned["playback"]["positionSeconds"] - 19) <= 2, "Actual Video return lost clip/place")
    select_hud_view(page, "chat")
    room = page.locator('.video-player-chat[data-status="unavailable"]')
    room.wait_for(state="visible")
    check(page.evaluate("window.mallVideoPlayer.getChatContext()") == before["context"], "Unavailable Chat changed HPC source")
    check(room.locator('input,textarea,[contenteditable="true"]').count() == 0, "Unavailable Chat exposed sending")
    chat = workspace_snapshot(page)
    stable_geometry(before, chat)
    page.screenshot(path=str(out / "hpc-chat-unavailable.png"))
    room.locator('[data-action="chat-back"]').click()
    page.wait_for_function("window.mallVideoPlayer.getContentView()==='tv'")
    after = workspace_snapshot(page)
    stable_geometry(before, after)
    check(after["context"] == before["context"] and all(after["identity"].values()) and
          after["playback"]["mediaVideoId"] == clip_id and
          abs(after["playback"]["positionSeconds"] - 19) <= 2, "Unavailable Chat Back jumped source/place")
    for state in (canvas, returned, chat, after):
        check(state["provider"] == before["provider"], "HPC view controls recreated the modeled provider")
    return {"status": "PASS", "startup_playback_returned_through_visible_controls": bool(startup_playback),
            "input": "Canonical HPC → Return to tiles when startup playback is active → ordinary first clip → Dock Canvas/About → Dock Video → Dock Chat → Back",
            "about_owner": "Existing admitted HPC Canvas leaf and mallPlanes.createAboutContent",
            "provider_pause_seek": "Controlled native-provider API model; not a physical/native playback result",
            "desktop_default_assertion": "WikiTube" if viewport == "desktop" else "Not applied to phone preferences",
            "video": before, "about": canvas, "video_return": returned, "chat": chat, "chat_back": after}


def public_origin_journey(browser, engine, viewport, root, docs, fixture, out):
    """Real candidate routing at named hosts; no host alias or auth substitution."""
    width, height = VIEWPORTS[viewport]
    options = {"viewport": {"width": width, "height": height}, "has_touch": viewport != "desktop",
               "service_workers": "block", "reduced_motion": "reduce"}
    if engine == "chromium":
        options["is_mobile"] = viewport != "desktop"
    context, transport = fixture.offline_fixture_context(browser, **options)
    events = {"blocked_external_hosts": set(), "missing_public_assets": [], "auth_requests": []}
    install_routes(context, root, "https://play.foundups.com", fixture, events, routed_public=True)
    page = context.new_page()
    page.set_default_timeout(6000)
    page.set_default_navigation_timeout(12000)
    phase = "homepage-cta"
    try:
        page.goto("https://foundups.com/", wait_until="domcontentloaded")
        cta = page.locator('#playFoundupsCta')
        check(cta.count() == 1 and cta.get_attribute("href") == "https://play.foundups.com/", "Homepage Play CTA changed")
        check(cta.inner_text() == "Play FoundUps", "Homepage CTA text changed")
        geometry = page.evaluate("""() => {
          const r=e=>{const b=e.getBoundingClientRect();return {top:b.top+scrollY,bottom:b.bottom+scrollY,x:b.x,width:b.width,height:b.height}};
          const c=document.getElementById('playFoundupsCta');
          return {cta:r(c),hero:r(document.querySelector('.hero')),how:r(document.getElementById('how')),
            fontSize:parseFloat(getComputedStyle(c).fontSize),domOrder:c.closest('section').previousElementSibling?.className};
        }""")
        check(geometry["cta"]["top"] >= geometry["hero"]["bottom"] and
              geometry["cta"]["bottom"] < geometry["how"]["top"], "CTA no longer follows hero")
        check(geometry["cta"]["height"] >= 44 and geometry["cta"]["width"] >= 150 and
              geometry["fontSize"] >= 14 and geometry["cta"]["x"] >= 0 and
              geometry["cta"]["x"] + geometry["cta"]["width"] <= width, "CTA geometry is not prominent/usable")
        cta.scroll_into_view_if_needed()
        page.screenshot(path=str(out / "homepage-play-cta.png"))
        cta.click()
        wait_grid(page)
        check(urlsplit(page.url).hostname == "play.foundups.com", "CTA entered wrong host")
        # Corporate admission SDK requests, if any, are outside the guest boot.
        events["auth_requests"].clear()
        page.goto("https://play.foundups.com/", wait_until="domcontentloaded")
        wait_grid(page)
        phase = "root-dock-canvas-approved-documents"
        root_canvas = root_canvas_journey(page, root, out)
        phase = "classaction-ordinary-document-rail-back"
        guest = document_journey(page, docs, out / "public-origin-document.png")
        hpc = normal_scroll_to(page, "hpc")
        check(hpc.count() == 1, "Canonical HPC tile duplicated")
        hpc.click(position={"x": 20, "y": 60})
        page.wait_for_url("https://hpc.foundups.com/**")
        page.wait_for_selector('html[data-mall-video-scope="hpc"]')
        hpc_url = page.url
        phase = "canonical-hpc-ordinary-video-about-chat-back"
        hpc_journey = hpc_ui_journey(page, viewport, out)
        shared_hud_back(page)
        page.wait_for_function("!window.mallVideoPlayer.isOpen()&&window.history.state?.pfmallScopedPlayer!=='hpc'")
        phase = "canonical-hpc-native-back"
        page.go_back()
        wait_grid(page)
        for path in ("/f/classaction", "/classaction/"):
            phase = "direct-classaction-" + path
            page.goto("https://play.foundups.com" + path, wait_until="domcontentloaded")
            page.locator('#mallTileField .mall-tile[data-foundup-id="classaction-readme"]').wait_for(state="visible")
            check(page.locator('.mall-member-search-dock:visible').count() == 1, "Direct route lost shared dock")
        check(not events["auth_requests"], "Signed-out public boot attempted an account SDK")
        return {"classification": "CLOSED_NETWORK_CANDIDATE_PLAY_ORIGIN_BROWSER",
                "status": "PASS", "transport": transport, "cta_geometry": geometry,
                "root_canvas": root_canvas, "guest": guest, "canonical_hpc_url": hpc_url,
                "hpc_shared_ui": hpc_journey,
                "direct_routes": ["/f/classaction", "/classaction/"],
                "missing_public_assets": events["missing_public_assets"]}
    except Exception as error:
        # Preserve the actual failing public page before its context closes.
        # Capture only geometry/element identity, never page HTML, inputs,
        # storage, SDK attributes or provider URL parameters.
        evidence = {"classification": "PUBLIC_ORIGIN_FAILURE_BEFORE_CONTEXT_CLOSE",
                    "engine": engine, "viewport": viewport,
                    "exception": type(error).__name__, "url": page.url, "phase": phase,
                    "network": {**events, "blocked_external_hosts": sorted(x for x in events["blocked_external_hosts"] if x)}}
        try:
            target = out / "public-origin-first-failure.png"
            page.screenshot(path=str(target), full_page=False, timeout=5000)
            evidence["screenshot"] = str(target)
        except Exception as capture_error:
            evidence["screenshot_error"] = type(capture_error).__name__
        try:
            evidence["rendered"] = page.evaluate("""() => {
              const rect = e => {
                const r=e.getBoundingClientRect();
                return {x:r.x,y:r.y,width:r.width,height:r.height,top:r.top,bottom:r.bottom};
              };
              const node = e => {
                const s=getComputedStyle(e);
                return {tag:e.tagName,id:e.id,classes:[...e.classList],rect:rect(e),
                  position:s.position,zIndex:s.zIndex,pointerEvents:s.pointerEvents,
                  display:s.display,visibility:s.visibility,overflow:s.overflow,
                  hidden:e.hidden,inert:e.inert,insideInert:!!e.closest('[inert]'),
                  action:e.dataset.action||null,docId:e.dataset.docId||null};
              };
              const selectors=['.video-player-queue-doc-item','.video-player-queue-rail',
                '.video-player-queue-track','.video-player-shared-dock-host','.video-player-queue-dock-host',
                '.video-player-dock-host','.mall-member-search-dock','.red-dog-anchor',
                '#videoPlayerFullscreen','.video-player-stage-frame','.video-player-stage',
                '.video-player-canvas','.video-player-chat'];
              const selected=[...new Set(selectors.flatMap(s=>[...document.querySelectorAll(s)]))];
              const surfaces=selected.slice(0,50).map(e=>{
                const result=node(e), r=e.getBoundingClientRect();
                const x=r.left+r.width/2, y=r.top+r.height/2;
                result.center={x,y,inViewport:x>=0&&y>=0&&x<innerWidth&&y<innerHeight};
                result.hitStack=result.center.inViewport
                  ? document.elementsFromPoint(x,y).slice(0,10).map(node) : [];
                result.ancestors=[];
                for(let p=e.parentElement;p&&result.ancestors.length<5;p=p.parentElement)
                  result.ancestors.push(node(p));
                return result;
              });
              const p=window.mallVideoPlayer, doc=p?.getDocCanvasState?.(), playback=p?.getPlaybackSnapshot?.();
              const iframe=document.querySelector('.video-player-stage iframe');
              let provider=null;
              if(iframe){const u=new URL(iframe.src,location.href);provider={origin:u.origin,path:u.pathname,rect:rect(iframe)};}
              return {viewport:{width:innerWidth,height:innerHeight},
                activeElement:document.activeElement?node(document.activeElement):null,
                view:p?.getContentView?.(),foundup:p?.getFoundUpId?.(),
                document:doc?{docId:doc.docId,sectionId:doc.sectionId,scrollTop:doc.scrollTop}:null,
                playback:playback?{state:playback.state,provider:playback.provider,videoId:playback.videoId,
                  mediaVideoId:playback.mediaVideoId,positionSeconds:playback.positionSeconds}:null,
                provider:provider,surfaces:surfaces,rootReturns:window.workspaceRootReturnEvidence||[]};
            }""")
        except Exception as capture_error:
            evidence["geometry_error"] = type(capture_error).__name__
        try:
            (out / "public-origin-first-failure.json").write_text(
                json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        except OSError:
            pass  # Preserve the original acceptance failure if evidence storage fails.
        raise
    finally:
        context.close()


def install_content_geometry_trace(page):
    """One instance, native rect preserved; bounded diagnostic, not an app fix."""
    page.evaluate("""() => {
      const frame=document.querySelector('.video-player-stage-frame'),container=document.getElementById('videoPlayerFullscreen');
      if(!frame||!container)throw Error('Geometry trace requires the existing shared frame');
      const nativeRect=frame.getBoundingClientRect;
      const trace=window.workspaceContentGeometryTrace={
        classification:'TEST_ONLY_NATIVE_FRAME_INSTANCE_TRACE; extra reads may affect layout invalidation; not uninstrumented acceptance',
        limit:16,samples:[]};
      const rect=r=>({x:r.x,y:r.y,width:r.width,height:r.height});
      function node(e,frameBox){
        if(!e)return null;
        const r=e===frame?frameBox:nativeRect.call(e),s=getComputedStyle(e);
        return {rect:rect(r),display:s.display,height:s.height,width:s.width,position:s.position,flex:s.flex,
          classes:e.className,padding:s.padding,margin:s.margin,aspectRatio:s.aspectRatio,objectFit:s.objectFit,
          hidden:e.hidden,inert:e.inert,insideInert:!!e.closest('[inert]')};
      }
      function sample(phase,box){
        if(trace.samples.length>=trace.limit)return;
        // Copy the returned native box BEFORE any further style/layout reads.
        const nativeBox=rect(box),p=window.mallVideoPlayer?.getPlaybackSnapshot?.(),v=window.visualViewport;
        trace.samples.push({phase,nativeBox,
          inlineSlotHeight:frame.style.getPropertyValue('--viewer-slot-height'),
          containerSlotHeight:container.style.getPropertyValue('--viewer-slot-height'),
          keyboardVar:getComputedStyle(container).getPropertyValue('--video-player-keyboard'),
          visualViewport:v?{width:v.width,height:v.height,offsetTop:v.offsetTop,offsetLeft:v.offsetLeft,scale:v.scale}:null,
          container:node(container,box),frame:node(frame,box),
          mediaPanel:node(container.querySelector('.video-player-media-panel'),box),
          queuePanel:node(container.querySelector('.video-player-queue-panel'),box),
          queueRail:node(container.querySelector('.video-player-queue-rail'),box),queueTrack:node(container.querySelector('.video-player-queue-track'),box),queueEmpty:node(container.querySelector('.video-player-queue-empty'),box),
          queueItemCount:container.querySelectorAll('.video-player-queue-item').length,
          queueItems:[...container.querySelectorAll('.video-player-queue-item')].slice(0,3).map(e=>{const img=e.querySelector('img');return {
            item:node(e,box),image:node(img,box),label:node(e.querySelector('.video-player-queue-label'),box),
            imageState:img?{complete:img.complete,naturalWidth:img.naturalWidth,naturalHeight:img.naturalHeight}:null};}),
          internalDock:node(container.querySelector('.video-player-queue-panel > .mall-member-search-dock'),box),
          borrowedDockHost:node(container.querySelector('.video-player-shared-dock-host'),box),
          borrowedDock:node(container.querySelector('.video-player-shared-dock-host .mall-member-search-dock'),box),
          queueSearch:node(container.querySelector('.video-player-queue-search'),box),
          topbar:node(container.querySelector('.video-player-top-bar'),box),
          status:node(container.querySelector('.video-player-status'),box),
          manualPlay:node(container.querySelector('.video-player-manual-play'),box),
          contentView:window.mallVideoPlayer?.getContentView?.(),
          playback:p?{provider:p.provider,state:p.state,videoId:p.videoId,mediaVideoId:p.mediaVideoId,
            positionSeconds:p.positionSeconds}:null});
      }
      Object.defineProperty(frame,'getBoundingClientRect',{configurable:true,writable:true,value:function(...args){
        const box=nativeRect.apply(this,args);
        if((new Error().stack||'').includes('holdContentGeometry'))sample('BEFORE_HOLD_CONTENT_GEOMETRY',box);
        return box;
      }});
      sample('INSTALLED_BEFORE_FIRST_DOCUMENT',nativeRect.call(frame));
    }""")


def content_geometry_trace(page):
    return page.evaluate("""() => {const t=window.workspaceContentGeometryTrace;
      return t?{...t,currentInlineSlotHeight:document.querySelector('.video-player-stage-frame')?.style.getPropertyValue('--viewer-slot-height')}:null}""")


def native_failed_thumbnail_probe(page):
    observe = """() => {
      const frame=document.querySelector('.video-player-stage-frame'),rail=document.querySelector('.video-player-queue-rail');
      const b=rail?.getBoundingClientRect();
      const visible=[...(rail?.querySelectorAll('img.video-player-queue-thumb')||[])].filter(e=>{
        const r=e.getBoundingClientRect(),s=getComputedStyle(e);
        return b&&r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'&&
          r.right>Math.max(0,b.left)&&r.left<Math.min(innerWidth,b.right)&&
          r.bottom>Math.max(0,b.top)&&r.top<Math.min(innerHeight,b.bottom);
      });
      return {classification:'FINAL_UNINSTRUMENTED',traceAbsent:window.workspaceContentGeometryTrace===undefined,
        frameNative:!!frame&&!Object.prototype.hasOwnProperty.call(frame,'getBoundingClientRect'),
        count:visible.length,images:visible.map(e=>{const r=e.getBoundingClientRect();return {
          width:r.width,height:r.height,complete:e.complete,naturalWidth:e.naturalWidth,naturalHeight:e.naturalHeight};})};
    }"""
    before = page.evaluate(observe)
    check(before["traceAbsent"] and before["frameNative"] and before["count"] > 0,
          {"native_thumbnail_baseline": before})
    page.wait_for_function("(" + observe + ")().images[0]?.complete===true", timeout=6000)
    failed = page.evaluate(observe)
    check(failed["traceAbsent"] and failed["frameNative"] and failed["count"] > 0 and
          failed["images"][0]["complete"] and failed["images"][0]["naturalWidth"] == 0,
          {"visible_failed_thumbnail_not_observed": failed})
    for sample in (before, failed):
        check(all(abs(image["height"] - image["width"] * 9 / 16) <= 1 for image in sample["images"]),
              {"thumbnail_16_9_bounds": sample})
    return {"classification": "FINAL_UNINSTRUMENTED", "baseline": before, "failed_image_observed": failed,
            "pending_to_error_transition_observed": not before["images"][0]["complete"]}


def workspace_snapshot(page):
    return page.evaluate("""() => {
      const player=window.mallVideoPlayer, rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}};
      const frame=document.querySelector('.video-player-stage-frame');
      const scroll=document.querySelector('.video-player-doc-scroll');
      return {view:player.getContentView(), foundup:player.getFoundUpId(), context:player.getContentContext(),
        doc:player.getDocCanvasState(), playback:player.getPlaybackSnapshot(), query:player.getQueueQuery(),
        geometry:{viewer:rect(document.getElementById('videoPlayerFullscreen')),stage:rect(frame)},
        documentScroll:scroll?.scrollTop??null, documentMax:scroll?scroll.scrollHeight-scroll.clientHeight:null,
        identity:{viewer:document.getElementById('videoPlayerFullscreen')===window.workspaceNodes.viewer,
          stage:frame===window.workspaceNodes.stage,iframe:document.querySelector('.video-player-stage iframe')===window.workspaceNodes.iframe,
          dock:[...document.querySelectorAll('.mall-member-search-dock')].find(e=>e.getBoundingClientRect().height>0&&!e.hidden)===window.workspaceNodes.dock},
        provider:{created:window.fixturePlayback.created,destroyed:window.fixturePlayback.destroyed}};
    }""")


def stable_geometry(before, after):
    for surface in ("viewer", "stage"):
        for axis in ("x", "y", "width", "height"):
            check(abs(before["geometry"][surface][axis] - after["geometry"][surface][axis]) <= 1,
                  {"layout_jump": surface + "." + axis, "before": before["geometry"], "after": after["geometry"]})


def repeated_workspace(page, docs, video, out):
    # This deliberately combines two approved public owners through their
    # existing UI. It does not claim ClassAction owns or publishes HPC video.
    hpc = normal_scroll_to(page, "hpc")
    hpc.locator('.mall-card-flip').click()
    watch = hpc.locator('.mall-card-back [data-watch-in-mall="hpc"]')
    watch.wait_for(state="visible")
    origin = page.evaluate("location.origin")
    page.evaluate("window.workspaceDocumentToken={};window.workspaceExpectedDocument=window.workspaceDocumentToken")
    # Capture the actual trusted departure after click actionability scrolls,
    # before the ordinary owner handler enters HPC. Do not move the viewport.
    watch.evaluate("""e=>{const capture=""" + ROOT_METRICS_JS + """;
      e.addEventListener('click',event=>{window.workspaceWatchOrigin={...capture(),trusted:event.isTrusted}},
        {once:true,capture:true})}""")
    watch.click()
    page.wait_for_function("window.mallVideoPlayer?.isOpen?.()&&window.mallVideoPlayer.getFoundUpId()==='hpc'")
    wait_provider_ready(page)
    check(page.evaluate("location.origin") == origin, "Watch in Mall left its caller origin")
    departure = page.evaluate("window.workspaceWatchOrigin")
    check(departure and departure["trusted"] and departure["context"]["foundupId"] == "mall" and
          departure["context"]["level"] == 0, "Watch in Mall did not depart through ordinary root input")
    # Watch in Mall's existing openEntityVideos owner selects the first clip.
    check(page.evaluate("window.mallVideoPlayer.getCurrentVideoId()") == video["video_id"],
          "Watch in Mall did not open the first approved public HPC clip")
    expanded = page.evaluate("window.mallVideoPlayer.isFloating()")
    if expanded:
        playback_action(page, "expand")
        page.wait_for_function("!window.mallVideoPlayer.isFloating()")
    page.evaluate("window.workspaceProvider.pauseVideo();window.workspaceProvider.seekTo(37)")
    remember_workspace_nodes(page)
    thumbnail_evidence = native_failed_thumbnail_probe(page)
    initial_video = workspace_snapshot(page)
    initial_video["thumbnail_evidence"] = thumbnail_evidence
    check(initial_video["context"] == {"foundupId": "hpc", "tileId": video["video_id"], "level": 2},
          {"mixed_video_context": initial_video["context"]})
    page.evaluate("window.workspaceSeedIframe=window.workspaceNodes.iframe")
    playback_action(page, "return")
    page.wait_for_function("window.mallVideoPlayer.isMallHidden()&&window.mallTileField.getContentScopeContext()?.foundupId==='mall'")
    page.wait_for_timeout(100)
    root_return = root_metrics(page)
    record_root_return(page, "watch-in-mall-root-return", departure, root_return, {
        "context": root_return["context"] == departure["context"], "focus": root_return["focus"] == "hpc",
        "ids": root_return["ids"] == departure["ids"], "selection": root_return["selection"] == departure["selection"],
        "scroll_within_8px": abs(root_return["scroll"] - departure["scroll"]) <= 8})
    check(root_return["context"] == departure["context"] and root_return["focus"] == "hpc" and
          root_return["ids"] == departure["ids"], "Return to tiles lost the exact root/HPC origin")
    check(abs(root_return["scroll"] - departure["scroll"]) <= 8,
          {"watch_departure": departure, "root_return": root_return})
    page.screenshot(path=str(out / "watch-in-mall-root-return.png"))
    normal_scroll_to(page, "classaction").click()
    first_id = docs[0]["doc_id"]
    caller = page.locator(f'#mallTileField .mall-tile[data-foundup-id="{first_id}"]')
    caller.wait_for(state="visible")
    caller.click()
    page.locator('.video-player-doc-scroll').wait_for(state="visible")
    check(page.evaluate("document.querySelector('.video-player-stage iframe')===window.workspaceSeedIframe"),
          "Ordinary approved document entrance replaced provider")
    initial_document = workspace_snapshot(page)
    stable_geometry(initial_video, initial_document)
    check(all(initial_document["identity"].values()), "First Video→document entrance replaced a shared node")
    assert_read_only_document(page, docs[0], "classaction", 2)
    page.locator('.video-player-doc-scroll').evaluate("e=>e.scrollTop=Math.min(180,e.scrollHeight-e.clientHeight)")
    page.wait_for_timeout(50)
    ui_document = workspace_snapshot(page)
    check(ui_document["documentMax"] > 0 and ui_document["documentScroll"] > 0, "Actual UI cycle did not exercise reading place")
    page.locator('.video-player-doc-btn[data-doc-action="videos"]:visible').click()
    page.wait_for_function("window.mallVideoPlayer.getContentView()==='tv'&&window.mallVideoPlayer.getFoundUpId()==='hpc'")
    ui_video = workspace_snapshot(page)
    check(ui_video["context"] == initial_video["context"], "Document Videos button did not restore HPC video owner/depth")
    select_hud_view(page, "canvas")
    page.locator('.video-player-doc-scroll').wait_for(state="visible")
    ui_restored = workspace_snapshot(page)
    assert_read_only_document(page, docs[0], "classaction", 2)
    check(ui_restored["context"] == ui_document["context"] and
          ui_restored["doc"]["sectionId"] == ui_document["doc"]["sectionId"] and
          abs(ui_restored["documentScroll"] - ui_document["documentScroll"]) <= 2,
          "Actual Videos→Dock Canvas cycle lost document revision/paragraph/place")
    for state in (ui_document, ui_video, ui_restored):
        stable_geometry(initial_video, state)
        check(all(state["identity"].values()) and state["provider"] == initial_video["provider"],
              "Actual Video/Canvas controls replaced provider/shared owners")
    page.screenshot(path=str(out / "classaction-actual-ui-video-canvas-return.png"))
    query = page.locator('.mall-member-search-dock:visible textarea')
    check(query.count() == 1, "Scoped search lost compact shared dock")
    query.fill("ClassAction")
    query.press("Enter")
    page.wait_for_function("window.mallVideoPlayer.getQueueQuery()==='ClassAction'")
    check(page.evaluate(WAVE_ADAPTER), "Loopback adapter registration rejected")
    results = []
    for iteration in range(3):
        select_hud_view(page, "tv")
        page.wait_for_function("window.mallVideoPlayer.getContentView()==='tv'")
        page.evaluate("window.workspaceProvider.pauseVideo();window.workspaceProvider.seekTo(37)")
        playing = iteration == 1
        if playing:
            playback_action(page, "play")
            page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state==='playing'")
        before = workspace_snapshot(page)
        check(before["playback"]["mediaVideoId"] == video["video_id"], "Mixed-source video identity lost")
        check(before["context"] == initial_video["context"], "Dock Video cycle lost actual HPC owner/depth")
        check((before["playback"]["state"] == "playing") == playing, "UI playback setup lost its intended state")
        select_hud_view(page, "canvas")
        page.locator('.video-player-doc-scroll').wait_for(state="visible")
        scroll = page.locator('.video-player-doc-scroll')
        scroll.evaluate("e=>e.scrollTop=Math.min(180,e.scrollHeight-e.clientHeight)")
        page.wait_for_timeout(50)
        canvas = workspace_snapshot(page)
        check(canvas["documentMax"] > 0 and canvas["documentScroll"] > 0, "Document did not exercise a reading position")
        context = canvas["context"]
        check(context["foundupId"] == "classaction" and context["tileId"] == first_id and context["level"] == 2,
              "Chat scope/depth differs from active document")
        check(context.get("sourceRevision") == docs[0]["pinned_revision"], "Chat lost source revision")
        select_hud_view(page, "chat")
        page.locator('.video-player-chat[data-status="ready"]').wait_for(state="visible")
        chat = workspace_snapshot(page)
        check(page.evaluate("window.mallVideoPlayer.getChatContext()") == context, "Dock Chat opened another source")
        page.screenshot(path=str(out / f"cycle-{iteration + 1}-chat.png"))
        page.locator('[data-action="chat-back"]').click()
        page.locator('.video-player-doc-scroll').wait_for(state="visible")
        restored = workspace_snapshot(page)
        check(restored["doc"]["docId"] == canvas["doc"]["docId"] and
              restored["doc"]["sectionId"] == canvas["doc"]["sectionId"], "Chat Back lost paragraph")
        check(abs(restored["documentScroll"] - canvas["documentScroll"]) <= 2, "Chat Back lost reading scroll")
        check(restored["context"] == context and restored["query"] == canvas["query"], "Chat Back lost scope/query")
        check(restored["query"] == "ClassAction", "Search scope/query was not preserved")
        select_hud_view(page, "tv")
        page.wait_for_function("window.mallVideoPlayer.getContentView()==='tv'")
        video_return = workspace_snapshot(page)
        for state in (canvas, chat, restored, video_return):
            stable_geometry(before, state)
            check(all(state["identity"].values()), "Shared shell/dock/provider node replaced")
            check(state["provider"] == before["provider"], "Provider recreated during content swap")
        check(abs(video_return["playback"]["positionSeconds"] - 37) <= 3, "Video position reset")
        check((video_return["playback"]["state"] == "playing") == playing, "Play/pause intent changed")
        results.append({"iteration": iteration + 1, "playing_intent": playing,
                        "video": before, "canvas": canvas, "chat": chat,
                        "back": restored, "video_return": video_return})
    check(page.evaluate("!!window.workspaceDocumentToken&&window.workspaceDocumentToken===window.workspaceExpectedDocument&&window.performance.getEntriesByType('navigation').length===1"),
          "Unexpected refresh or document replacement")
    return {"setup": {"classification": "Ordinary root HPC flip → Watch in Mall → Return to tiles → ClassAction → approved document",
                      "watch_auto_selects_first_approved_clip": video["video_id"],
                      "visible_expand_used": expanded, "root_departure": departure, "root_return": root_return,
                      "video_before_first_document": initial_video, "first_document": initial_document},
            "actual_ui_cycle": {"input": "Ordinary CA tile → document Videos button → shared Dock plus/Canvas",
                                "document": ui_document, "video": ui_video, "restored": ui_restored},
            "ui_cycles": results}


def room_negatives(page):
    player_context = page.evaluate("window.mallVideoPlayer.getContentContext()")
    results = []
    for mode, expected in (("unavailable", "unavailable"), ("denied", "denied"), ("wrong-tenant", "denied"), ("revoked", "revoked")):
        page.evaluate("window.mallWaveRooms.clearLocalAdapter()")
        if mode != "unavailable":
            check(page.evaluate(WAVE_ADAPTER), "Cannot register local negative fixture")
            if mode in {"denied", "wrong-tenant"}:
                page.evaluate("m=>window.workspaceWave.mode=m", mode)
        check(page.evaluate("window.mallVideoPlayer.getContentContext()") == player_context, "Negative room setup lost source")
        select_hud_view(page, "chat")
        if mode == "revoked":
            page.locator('.video-player-chat[data-status="ready"]').wait_for()
            page.evaluate("window.workspaceWave.listeners.forEach(x=>x.notify({status:'revoked',context:x.context}))")
        pane = page.locator('.video-player-chat')
        page.locator(f'.video-player-chat[data-status="{expected}"]').wait_for(state="visible")
        check(pane.get_attribute("data-status") == expected, {"mode": mode, "status": pane.get_attribute("data-status")})
        check("Harmless local room fixture." not in pane.inner_text(), "Denied/revoked room text leaked")
        check(pane.locator('input,textarea,[contenteditable="true"]').count() == 0, "Live-message input exposed")
        page.locator('[data-action="chat-back"]').click()
        check(page.evaluate("window.mallVideoPlayer.getContentView()") != "chat", "Denied Chat Back trapped context")
        results.append({"fixture": mode, "status": expected})
    return results


def root_chat_invariants(page):
    check(not page.evaluate("window.mallVideoPlayer.isOpen()"), "Root Chat invariant requires empty viewer")
    context = page.evaluate("window.mallTileField.getContentScopeContext()")
    check(context["foundupId"] == "mall" and context["level"] == 0, "Root Chat must consume actual Mall level zero")
    select_hud_view(page, "chat")
    page.locator('.video-player-chat[data-status="unavailable"]').wait_for(state="visible")
    for view in ("tv", "canvas"):
        check(page.evaluate("v=>window.mallVideoPlayer.setContentView(v)", view) is False,
              "Unavailable root destination incorrectly succeeded: " + view)
        check(page.evaluate("window.mallVideoPlayer.getContentView()") == "chat" and
              page.evaluate("window.mallVideoPlayer.getChatContext()") == context,
              "Unavailable destination discarded root Chat/context")
    page.locator('[data-action="chat-back"]').click()
    check(not page.evaluate("window.mallVideoPlayer.isOpen()"), "Root Chat Back left a stray viewer")
    return {"status": "PASS", "context": context, "unavailable_destinations": ["tv", "canvas"]}


def hud_chat_playing_return(page):
    select_hud_view(page, "tv")
    playback_action(page, "play")
    page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state==='playing'")
    before = workspace_snapshot(page)
    select_hud_view(page, "chat")
    page.locator('.video-player-chat[data-status="ready"]').wait_for(state="visible")
    check(page.locator('.mall-tile-type-picker[open]').count() == 0, "Chat did not close the HUD picker")
    page.locator('[data-action="chat-back"]').click()
    page.wait_for_function("window.mallVideoPlayer.getContentView()==='tv'&&window.mallVideoPlayer.getPlaybackSnapshot()?.state==='playing'")
    after = workspace_snapshot(page)
    stable_geometry(before, after)
    check(all(after["identity"].values()) and after["playback"]["mediaVideoId"] == before["playback"]["mediaVideoId"],
          "HUD Chat Back lost retained clip/provider")
    return {"status": "PASS", "input": "Actual shared Dock plus → Chat → Back buttons",
            "before": before, "after": after}


def alongside_media(page, out):
    select_hud_view(page, "tv")
    playback_action(page, "play")
    page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state==='playing'")
    width = page.locator('.video-player-stage-frame').bounding_box()["width"]
    before = workspace_snapshot(page)
    select_hud_view(page, "canvas")
    page.locator('.video-player-doc-scroll').wait_for(state="visible")
    alongside_control = page.locator('[data-canvas-control="media-alongside"]:visible')
    if width >= 620:
        check(alongside_control.count() == 1, "Wide reader lacks its visible Video alongside control")
        check(alongside_control.inner_text() == "Video alongside", "Alongside control did not start in Canvas-only state")
        alongside_control.click()
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.mediaAlongside===true&&window.mallVideoPlayer.getPlaybackSnapshot()?.state==='playing'")
    else:
        check(alongside_control.count() == 0, "Narrow reader offered unsupported active media alongside")
    state = workspace_snapshot(page)
    stable_geometry(before, state)
    provider_visible = page.locator('.video-player-stage').is_visible()
    if width >= 620:
        check(provider_visible and state["playback"]["mediaAlongside"] and state["playback"]["state"] == "playing", "Wide Canvas did not retain visible active media")
        provider_box = page.locator('.video-player-stage iframe').bounding_box()
        check(provider_box and provider_box["width"] >= 200 and provider_box["height"] >= 200,
              {"provider_minimum_viewport": provider_box})
        start = state["playback"]["positionSeconds"]
        page.wait_for_function("n=>window.mallVideoPlayer.getPlaybackSnapshot()?.positionSeconds>n+.2", arg=start)
        check(page.locator('.video-player-doc-scroll').is_visible(), "Visible media displaced reading Canvas")
        advanced = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds")
    else:
        check(not provider_visible and not state["playback"]["mediaAlongside"] and state["playback"]["state"] != "playing", "Narrow Canvas hid active playback")
        provider_box, start, advanced = None, None, None
    check(all(state["identity"].values()) and state["provider"] == before["provider"], "Alongside mode replaced shared owner/provider")
    page.screenshot(path=str(out / "canvas-media-policy.png"))
    return {"input": "Dock Video → Options/Play → Dock Canvas → visible Video alongside when supported",
            "slot_width": width, "visible_media": provider_visible, "state": state,
            "provider_rect": provider_box, "time_start": start, "time_advanced": advanced,
            "policy": "visible active media at >=620px; retained paused provider on narrower surfaces"}


def canvas_presentation_probe(page, paused_baseline=None, full=False):
    """Measure actual available flow space; the floating Dock reserves none."""
    state = page.evaluate("""() => {
      const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}};
      const visible=e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();
        return !e.hidden&&s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0};
      const number=(s,k)=>parseFloat(s[k])||0;
      const viewer=document.getElementById('videoPlayerFullscreen'),panel=viewer.querySelector('.video-player-media-panel'),
        frame=viewer.querySelector('.video-player-stage-frame');
      function slot(parent,child){
        const s=getComputedStyle(parent),c=getComputedStyle(child),r=parent.getBoundingClientRect();
        const flow=[...parent.children].filter(e=>{const t=getComputedStyle(e),b=e.getBoundingClientRect();
          return !e.hidden&&t.display!=='none'&&!['absolute','fixed'].includes(t.position)&&b.height>0});
        const siblings=flow.filter(e=>e!==child),before=flow.slice(0,flow.indexOf(child)),gap=number(s,'rowGap');
        const outer=e=>{const t=getComputedStyle(e);return e.getBoundingClientRect().height+number(t,'marginTop')+number(t,'marginBottom')};
        const left=number(s,'borderLeftWidth')+number(s,'paddingLeft'),right=number(s,'borderRightWidth')+number(s,'paddingRight'),
          top=number(s,'borderTopWidth')+number(s,'paddingTop'),bottom=number(s,'borderBottomWidth')+number(s,'paddingBottom');
        return {parent:rect(parent),actual:rect(child),flowDirection:s.flexDirection,
          expected:{x:r.x+left+number(c,'marginLeft'),
            y:r.y+top+before.reduce((n,e)=>n+outer(e),0)+gap*before.length+number(c,'marginTop'),
            width:r.width-left-right-number(c,'marginLeft')-number(c,'marginRight'),
            height:r.height-top-bottom-siblings.reduce((n,e)=>n+outer(e),0)-gap*Math.max(0,flow.length-1)-number(c,'marginTop')-number(c,'marginBottom')},
          siblings:siblings.map(e=>({classes:e.className,rect:rect(e)})),
          measuredInsets:{left,right,top,bottom},gap};
      }
      const button=viewer.querySelector('[data-canvas-control="presentation"]'),status=viewer.querySelector('.video-player-status'),
        manual=viewer.querySelector('.video-player-manual-play'),p=window.mallVideoPlayer;
      return {view:p.getContentView(),playback:p.getPlaybackSnapshot(),
        model:{plays:window.fixturePlayback.plays,attempts:window.fixturePlayback.playAttempts},
        full:viewer.classList.contains('video-player-full-video'),
        control:button?{text:button.textContent,pressed:button.getAttribute('aria-pressed'),visible:visible(button)}:null,
        statusVisible:visible(status),manualPlayVisible:visible(manual),
        panelSlot:slot(viewer,panel),frameSlot:slot(panel,frame),
        dock:[...viewer.querySelectorAll('.mall-member-search-dock')].filter(visible).map(e=>({rect:rect(e),hostPosition:getComputedStyle(e.parentElement).position}))};
    }""")
    check(state["view"] == "canvas" and state["full"] == full, "Unexpected Canvas presentation")
    check(state["control"] and state["control"]["visible"] and
          state["control"]["text"] == ("Split Canvas" if full else "Full Screen") and
          state["control"]["pressed"] == ("true" if full else "false"),
          {"stale_canvas_presentation_control": state["control"], "full": full})
    check(state["playback"]["state"] == "paused" and not state["statusVisible"] and not state["manualPlayVisible"],
          {"paused_canvas_playback_or_error_regression": state})
    if paused_baseline:
        check(state["model"] == paused_baseline["model"] and
              state["playback"]["mediaVideoId"] == paused_baseline["playback"]["mediaVideoId"] and
              abs(state["playback"]["positionSeconds"] - paused_baseline["playback"]["positionSeconds"]) <= 1,
              {"canvas_presentation_implicitly_played_or_lost_media": {"before": paused_baseline, "after": state}})
    if full:
        for slot in ("panelSlot", "frameSlot"):
            check(state[slot]["flowDirection"] == "column", {"unexpected_full_canvas_flow": state[slot]})
            for axis in ("x", "y", "width", "height"):
                check(abs(state[slot]["actual"][axis] - state[slot]["expected"][axis]) <= 1,
                      {"full_canvas_unused_available_space": slot + "." + axis, "measurement": state[slot]})
    return state


def canvas_phone_gestures(page, engine, viewport, docs, fixture, out):
    """Shared app_touch input on the ordinary reader, never provider gestures."""
    if viewport == "desktop":
        return {"status": "NOT_APPLICABLE", "reason": "Phone-touch probe; desktop continuity is checked separately"}
    select_hud_view(page, "canvas")
    scroll = page.locator('.video-player-doc-scroll')
    scroll.wait_for(state="visible")
    check(page.evaluate("window.mallVideoPlayer.isWikiTube()"), "Phone Canvas did not retain the existing WikiTube presentation")
    # Set the existing preferences through their normal UI, retaining the exact
    # original choices. This does not change input capabilities or the viewport.
    choices = {"pinchOutDestination": "full-video", "pinchInDestination": "wikitube",
               "swipeUpDestination": "mall", "fullVideoSwipeRight": "next"}
    raw_pre_setup = page.evaluate("window.mallStateRestore.getVideoOptions()")

    def choose(values):
        dialog = open_shared_options(page)
        settings = dialog.locator('[data-video-settings]')
        if settings.get_attribute('open') is None:
            settings.locator(':scope > summary').click()
        effective_before = {key: settings.locator(f'[data-video-option="{key}"]').input_value() for key in values}
        for key, value in values.items():
            settings.locator(f'[data-video-option="{key}"]').select_option(value)
        check(all(settings.locator(f'[data-video-option="{key}"]').input_value() == value for key, value in values.items()),
              "Actual preference controls did not retain the requested selections")
        dialog.get_by_role('button', name='Close', exact=True).click()
        dialog.wait_for(state="hidden")
        page.wait_for_function("document.querySelector('#videoPlayerFullscreen')?.dataset.hudOpen!=='true'")
        return effective_before

    # Controlled isolated-case baseline, not an operator profile/default reset.
    seeded_optional = {key: choices[key] for key in ('pinchInDestination', 'swipeUpDestination') if key not in raw_pre_setup}
    if seeded_optional:
        choose(seeded_optional)
    original = choose(choices)
    applied = page.evaluate("window.mallStateRestore.getVideoOptions()")
    check(all(applied.get(key) == value for key, value in choices.items()), "Gesture preferences did not persist")
    query = page.locator('.mall-member-search-dock:visible textarea')
    original_query = query.input_value()
    query.fill("")
    query.press("Enter")
    page.wait_for_function("window.mallVideoPlayer.getQueueQuery()===''")
    page.locator(f'.video-player-queue-doc-item[data-doc-id="{docs[0]["doc_id"]}"]').click()
    page.wait_for_function("id=>window.mallVideoPlayer.getDocCanvasState()?.docId===id", arg=docs[0]["doc_id"])
    page.evaluate("window.workspaceProvider.pauseVideo()")
    page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state==='paused'")
    initial = workspace_snapshot(page)
    paused_presentation = canvas_presentation_probe(page)
    assert_read_only_document(page, docs[0], "classaction", 2)
    check(initial["documentMax"] > 150, "Reader lacks enough actual content to exercise vertical reading")
    # Use the full app-owned reading surface rather than the player edge grip.
    # Links/buttons remain native boundaries; never choose a covered point.
    hit = scroll.evaluate("""e=>{const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width*.35,r.y+r.height/2);
      return {within:e.contains(t),interactive:!!t?.closest('a,button,input,textarea,select,iframe,video'),tag:t?.tagName};}""")
    check(hit["within"] and not hit["interactive"], {"reader_gesture_start_not_app_content": hit})
    pinch_out = fixture.app_touch(page, scroll, pinch="out", start_fraction=.35)
    page.wait_for_function("document.getElementById('videoPlayerFullscreen').classList.contains('video-player-full-video')")
    full = workspace_snapshot(page)
    full_presentation = canvas_presentation_probe(page, paused_presentation, full=True)
    check(full["context"] == initial["context"] and all(full["identity"].values()) and
          full["provider"] == initial["provider"], "Canvas pinch out changed its source or provider")
    page.screenshot(path=str(out / "canvas-phone-pinch-full.png"))
    pinch_in = fixture.app_touch(page, scroll, pinch="in", start_fraction=.35)
    page.wait_for_function("window.mallVideoPlayer.isWikiTube()&&!document.getElementById('videoPlayerFullscreen').classList.contains('video-player-full-video')")
    restored = workspace_snapshot(page)
    restored_presentation = canvas_presentation_probe(page, paused_presentation)
    stable_geometry(initial, restored)
    check(restored["context"] == initial["context"] and all(restored["identity"].values()) and
          restored["provider"] == initial["provider"], "Canvas pinch in lost its same-size/source return")
    # A deliberate cancelled full-surface contact must never select a document.
    fixture.app_touch(page, scroll, pinch="out", start_fraction=.35)
    page.wait_for_function("document.getElementById('videoPlayerFullscreen').classList.contains('video-player-full-video')")
    canvas_presentation_probe(page, paused_presentation, full=True)
    before_cancel = workspace_snapshot(page)
    cancelled = fixture.app_touch(page, scroll, dx=100, start_fraction=.25, cancel=True)
    after_cancel = workspace_snapshot(page)
    stable_geometry(before_cancel, after_cancel)
    check(after_cancel["context"] == before_cancel["context"] and
          after_cancel["doc"]["docId"] == before_cancel["doc"]["docId"] and
          after_cancel["provider"] == before_cancel["provider"] and all(after_cancel["identity"].values()),
          "Cancelled Canvas swipe navigated or replaced its owner")
    horizontal = fixture.app_touch(page, scroll, dx=100, start_fraction=.25)
    page.wait_for_function("id=>window.mallVideoPlayer.getDocCanvasState()?.docId===id", arg=docs[1]["doc_id"])
    assert_read_only_document(page, docs[1], "classaction", 2)
    next_doc = workspace_snapshot(page)
    canvas_presentation_probe(page, paused_presentation, full=True)
    check(next_doc["provider"] == initial["provider"] and all(next_doc["identity"].values()),
          "Scoped Canvas swipe replaced the retained video/provider")
    check(next_doc["playback"]["mediaVideoId"] == initial["playback"]["mediaVideoId"],
          "ClassAction document swipe acquired another media owner")
    # Full Screen intentionally hides the rail. Return through the app-owned
    # Canvas pinch before choosing the normal visible source tile.
    fixture.app_touch(page, scroll, pinch="in", start_fraction=.35)
    page.wait_for_function("window.mallVideoPlayer.isWikiTube()&&!document.getElementById('videoPlayerFullscreen').classList.contains('video-player-full-video')")
    canvas_presentation_probe(page, paused_presentation)
    # Restore the first source through its normal rail, then test a vertical
    # reading contact while swipe-up navigation is explicitly set to Mall.
    page.locator(f'.video-player-queue-doc-item[data-doc-id="{docs[0]["doc_id"]}"]').click()
    page.wait_for_function("id=>window.mallVideoPlayer.getDocCanvasState()?.docId===id", arg=docs[0]["doc_id"])
    scroll.evaluate("e=>e.scrollTop=0")
    page.wait_for_timeout(60)
    reading_before = workspace_snapshot(page)
    vertical = fixture.app_touch(page, scroll, dy=-110, start_fraction=.35)
    reading_after = workspace_snapshot(page)
    stable_geometry(reading_before, reading_after)
    check(reading_after["context"] == reading_before["context"] and
          reading_after["doc"]["docId"] == reading_before["doc"]["docId"] and
          page.evaluate("window.mallVideoPlayer.isOpen()&&!window.mallVideoPlayer.isMallHidden()"),
          "Vertical native reading was taken as Mall/navigation")
    if engine == "chromium":
        check(reading_after["documentScroll"] > reading_before["documentScroll"] + 5,
              {"native_reading_did_not_scroll": {"before": reading_before, "after": reading_after}})
    # Dock background owns UP; editing controls and Red Dog keep separate starts.
    dock = page.locator('.mall-member-search-dock:visible')
    bar = dock.locator('.mall-member-search-bar')
    blank = bar.evaluate("""e=>{const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width*.005,r.y+r.height/2);
      return {within:e.contains(t),editable:!!t?.closest('input,textarea,select,button,a,label,dialog,[contenteditable],[role=button],[role=textbox]')};}""")
    check(blank["within"] and not blank["editable"], {"dock_has_no_hit_testable_background_start": blank})
    dock_up = fixture.app_touch(page, bar, dy=-85, start_fraction=.005)
    picker = page.locator('.mall-tile-type-picker[open]')
    picker.wait_for(state="visible")
    check(picker.count() == 1 and page.locator('[data-reddog-mode-sheet]:visible').count() == 0,
          "Dock-UP opened competing Red Dog/Mall surfaces")
    check(page.evaluate("window.mallVideoPlayer.getContentContext()") == reading_after["context"], "Dock-UP changed scope")
    picker.get_by_role('button', name='Close', exact=True).click()
    picker.wait_for(state="hidden")
    page.wait_for_function("document.querySelector('#videoPlayerFullscreen')?.dataset.hudOpen!=='true'")
    dog = dock.locator('.mall-search-dog:visible')
    check(dog.count() <= 1, "Borrowed shared Dock has duplicate visible Dog controls")
    dog_available = dog.count() == 1 and dog.evaluate("""e=>{
      const r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
      return !e.disabled&&!e.closest('[inert]')&&r.height>=44&&r.width>=44&&(e===hit||e.contains(hit));
    }""")
    dog_up_result = {"status": "UNEXECUTED", "availability": "UNAVAILABLE_BORROWED_ROOT_DOCK", "input": None}
    dog_return_result = {"status": "UNEXECUTED", "availability": "UNAVAILABLE_BORROWED_ROOT_DOCK"}
    try:
        if dog_available:
            dog_up = fixture.app_touch(page, dog, dy=-85)
            check(page.locator('.mall-tile-type-picker[open]').count() == 0,
                  "Red Dog start was misclassified as Search Dock-UP")
            modes_visible = page.locator('[data-reddog-mode-sheet]:visible').count()
            if modes_visible:
                page.keyboard.press('Escape')
                page.locator('[data-reddog-mode-sheet]:visible').wait_for(state="hidden")
            dog.click()
            conversation = page.get_by_role('dialog', name='Red Dog conversation', exact=True)
            conversation.wait_for(state="visible")
            check(conversation.get_by_text('Conversation is not connected on this build. No microphone is recording.').is_visible(),
                  "Red Dog availability is not explicit")
            conversation.get_by_role('button', name='Back to browsing', exact=True).click()
            conversation.wait_for(state="hidden")
            dog_up_result = {"status": "PASS_START_ZONE", "input": dog_up, "search_picker_not_opened": True,
                             "mode_sheet": "OBSERVED" if modes_visible else "UNAVAILABLE_PUBLIC_GUEST_OWNER"}
            dog_return_result = {"status": "PASS_UNAVAILABLE_CONVERSATION_RETURN", "live_conversation": "UNAVAILABLE"}
        after_dog = workspace_snapshot(page)
        stable_geometry(reading_after, after_dog)
        check(after_dog["context"] == reading_after["context"] and all(after_dog["identity"].values()),
              "Borrowed Dock scope check lost its reading owner")
    finally:
        choose({key: original[key] for key in choices})
        for key in choices:
            check(page.evaluate("window.mallStateRestore.getVideoOptions()")[key] == original[key], "Gesture preference restore failed")
        query.fill(original_query)
        query.press("Enter")
        page.wait_for_function("q=>window.mallVideoPlayer.getQueueQuery()===q", arg=original_query)
    page.screenshot(path=str(out / "canvas-phone-gesture-return.png"))
    return {"status": "PASS" if dog_available else "PARTIAL", "implemented_checks": "PASS",
            "delivery": pinch_out["delivery"], "surface": "Ordinary app-owned public document Canvas",
            "preferences": choices, "preferences_restored": True,
            "controlled_preference_setup": {"raw_pre_setup": raw_pre_setup, "seeded_optional": seeded_optional,
                "effective_case_baseline": original, "restoration_scope": "Strict explicit case baseline via actual Options UI",
                "unset_reset_ui": "OUT_OF_SCOPE_NOT_IMPLEMENTED; raw unset pre-setup is not claimed restored"},
            "pinch_out": pinch_out, "pinch_in": pinch_in, "same_size_return": restored,
            "presentation": {"paused_before": paused_presentation, "full": full_presentation,
                             "restored": restored_presentation,
                             "qualification": "Measured CSS flow/insets; no physical safe-area or native provider proof"},
            "cancelled_horizontal": cancelled, "scoped_next_document": {"input": horizontal, "doc_id": docs[1]["doc_id"]},
            "vertical": {"input": vertical, "before_scroll": reading_before["documentScroll"],
                         "after_scroll": reading_after["documentScroll"],
                         "native_scroll": "OBSERVED_CHROMIUM_CDP" if engine == "chromium" else "UNEXECUTED_WEBKIT_SYNTHETIC",
                         "app_navigation_unchanged": True},
            "dock_up": dock_up, "red_dog_up": dog_up_result,
            "red_dog_button_and_back": dog_return_result,
            "physical_or_provider_gestures": "UNEXECUTED"}


def run_row(browser, engine, viewport, args, root, docs, video, fixture, out):
    width, height = VIEWPORTS[viewport]
    result = {"engine": engine, "viewport": viewport, "dimensions": [width, height], "steps": []}
    # Windows WebKit changes existing contexts' proxy transport when another
    # context selects a different proxy. Finish the closed-network public owner
    # before creating the local worker-enabled context; keep both deny policies.
    try:
        result["public_origin"] = public_origin_journey(browser, engine, viewport, root, docs, fixture, out)
    except Exception as error:
        result.update(status="FAIL", first_failure=str(error), exception=type(error).__name__,
                      public_origin={"status": "FAIL", "evidence": str(out / "public-origin-first-failure.json")})
        result["failure_traceback"] = traceback.format_exc(limit=5)
        return result
    events = {"blocked_external_hosts": set(), "missing_public_assets": [], "auth_requests": []}
    kwargs = {"viewport": {"width": width, "height": height}, "has_touch": viewport != "desktop",
              "service_workers": "allow", "reduced_motion": "reduce"}
    # Worker-owned fetches can bypass Playwright routing. A negatively probed
    # closed proxy also denies those external requests; only loopback bypasses it.
    with socket.socket() as connection:
        connection.settimeout(.5)
        check(connection.connect_ex(("127.0.0.1", 9)) != 0, "Closed proxy port is unexpectedly listening")
    kwargs["proxy"] = {"server": "http://127.0.0.1:9", "bypass": "127.0.0.1,localhost"}
    if engine == "chromium":
        kwargs["is_mobile"] = viewport != "desktop"
    context = browser.new_context(**kwargs)
    probe = context.new_page()
    refused = False
    try:
        probe.goto("https://offline-escape.invalid/", timeout=2500)
    except Exception as error:
        check(type(error).__name__ != "TimeoutError", "Closed proxy refusal was not observed")
        refused = True
    finally:
        probe.close()
    check(refused, "Closed proxy allowed an unmatched external navigation")
    install_routes(context, root, args.origin, fixture, events)
    page = context.new_page()
    page.set_default_timeout(6000)
    page.set_default_navigation_timeout(15000)
    worker_responses = []
    page.on("response", lambda response: worker_responses.append(response.url) if response.from_service_worker else None)
    try:
        for cache in ("fresh", "worker-warm"):
            if cache == "worker-warm":
                worker_responses.clear()
            page.goto(args.origin + "/", wait_until="domcontentloaded")
            wait_grid(page)
            if cache == "fresh":
                result["root_chat_invariants"] = root_chat_invariants(page)
            if cache == "worker-warm":
                page.wait_for_function("!!navigator.serviceWorker.controller", timeout=10000)
                check(worker_responses, "Warm visitor has no service-worker-served response")
            evidence = document_journey(page, docs, out / f"{cache}-document.png")
            result["steps"].append({"name": cache + "-root-document-native-back", "status": "PASS", **evidence})
            if cache == "fresh":
                page.wait_for_function("!!navigator.serviceWorker.controller", timeout=10000)
        workspace = repeated_workspace(page, docs, video, out)
        result["initial_video_document_geometry"] = workspace["setup"]
        result["actual_document_video_canvas_ui_cycle"] = workspace["actual_ui_cycle"]
        result["cycles"] = workspace["ui_cycles"]
        result["hud_chat_playing_return"] = hud_chat_playing_return(page)
        result["canvas_phone_gestures"] = canvas_phone_gestures(page, engine, viewport, docs, fixture, out)
        if result["canvas_phone_gestures"].get("status") == "PARTIAL":
            result["steps"].append({"name": "borrowed-root-dock-red-dog", "status": "UNAVAILABLE_BORROWED_ROOT_DOCK"})
            result["coverage_limits"] = ["Borrowed root Dock Dog swipe/conversation unexecuted; implemented Canvas/Dock checks passed"]
        result["alongside"] = alongside_media(page, out)
        result["room_negatives"] = room_negatives(page)
        check(not events["auth_requests"], "Public guest attempted an account SDK")
        result["worker"] = page.evaluate("async()=>({controller:navigator.serviceWorker.controller?.scriptURL,caches:await caches.keys()})")
        result["worker"]["served_responses"] = worker_responses
        result["status"] = "PASS"
    except Exception as error:
        result.update(status="FAIL", first_failure=str(error), exception=type(error).__name__)
        result["failure_traceback"] = traceback.format_exc(limit=5)
        try:
            result["root_return_evidence"] = page.evaluate("window.workspaceRootReturnEvidence||[]")
            result["content_geometry_trace"] = content_geometry_trace(page)
        except Exception as capture_error:
            result["root_return_evidence"] = {"capture_error": type(capture_error).__name__}
        result["failure_geometry"] = page.evaluate("""() => {
          const selectors=['#videoPlayerFullscreen','.video-player-stage-frame','.video-player-stage',
            '.video-player-canvas','.video-player-info','.video-player-queue-panel',
            '.video-player-queue-track','.video-player-top-bar','.video-player-shared-dock-host'];
          return selectors.map(selector=>{const e=document.querySelector(selector);if(!e)return {selector,missing:true};
            const r=e.getBoundingClientRect(),s=getComputedStyle(e);
            return {selector,rect:{x:r.x,y:r.y,width:r.width,height:r.height},hidden:e.hidden,
              display:s.display,position:s.position,flex:s.flex,boxSizing:s.boxSizing,height:s.height,
              minHeight:s.minHeight,maxHeight:s.maxHeight,padding:s.padding,margin:s.margin,
              className:e.className};});
        }""")
        page.screenshot(path=str(out / "first-failure.png"))
    finally:
        result["network"] = {**events, "blocked_external_hosts": sorted(x for x in events["blocked_external_hosts"] if x)}
        context.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--origin", required=True, help="Already owned finite loopback server; this harness launches none")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--engine", action="append", choices=["chromium", "webkit"])
    parser.add_argument("--viewport", action="append", choices=list(VIEWPORTS))
    args = parser.parse_args()
    parts = urlsplit(args.origin)
    check(parts.scheme == "http" and parts.hostname in {"127.0.0.1", "localhost"} and parts.port and
          parts.path in {"", "/"} and not parts.query and not parts.fragment and
          parts.username is None and parts.password is None,
          "Only an explicit existing loopback HTTP server is admitted")
    args.origin = args.origin.rstrip("/")
    root = args.root.resolve()
    check(root == Path(__file__).resolve().parents[3], "This harness is bound to its owning checkout")
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    os.chdir(root)
    sys.path.insert(0, str(root / "public/member/tests"))
    import mall_scoped_video_browser as fixture
    from playwright.sync_api import sync_playwright
    report = {"schema": "mall_shared_workspace_browser.v1", "observed_at": datetime.now(timezone.utc).isoformat(),
              "root": str(root), "origin": args.origin, "source_before": source_state(root),
              "classification": "LOCAL_BROWSER_WITH_TEST_ONLY_PUBLIC_HOST_ALIAS",
              "geometry_qualification": "FINAL_UNINSTRUMENTED",
              "provider": "Existing controlled YT API model; actual public HPC video identity; no native decode proof",
              "documents": "Actual candidate manifest-approved pinned public GitHub projection; no document replacements",
              "wave": "Loopback-only synthetic read-only adapter; no live service or messages",
              "holds": ["physical devices UNEXECUTED", "Home Screen cold relaunch UNEXECUTED",
                        "hosted candidate UNEXECUTED", "production release HELD"], "rows": []}
    try:
        docs, video = approved_sources(root)
        report["served_source"] = verify_server(args.origin, root)
        with sync_playwright() as playwright:
            for engine in args.engine or ["chromium", "webkit"]:
                browser = getattr(playwright, engine).launch(headless=True)
                try:
                    for viewport in args.viewport or VIEWPORTS:
                        row_out = args.out / (engine + "-" + viewport)
                        row_out.mkdir(exist_ok=True)
                        result = run_row(browser, engine, viewport, args, root, docs, video, fixture, row_out)
                        report["rows"].append(result)
                        (args.out / "receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
                        print(engine, viewport, result["status"], flush=True)
                finally:
                    browser.close()
    except Exception as error:
        report.update(status="BLOCKED", blocker=str(error), exception=type(error).__name__)
    report["source_after"] = source_state(root)
    if report["source_before"] != report["source_after"]:
        report.update(status="INVALIDATED_SOURCE_CHANGED", blocker="Candidate changed during acceptance")
    elif "status" not in report:
        report["status"] = "PASS" if report["rows"] and all(r["status"] == "PASS" for r in report["rows"]) else "FAIL"
    (args.out / "receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "rows": len(report["rows"]), "receipt": str(args.out / "receipt.json")}))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
