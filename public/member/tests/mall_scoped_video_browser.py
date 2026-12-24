"""Offline browser regression for the shared Mall's scoped video field.

From the repo root, with Python Playwright and Chromium installed:
    python -B public/member/tests/mall_scoped_video_browser.py

The shell and CSS are real. All network routes and provider events are
fixtures. Real YouTube and physical iOS playback are separate gates.
"""
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit
import hashlib
import json
import mimetypes
import re
import socket
from playwright.sync_api import expect, sync_playwright

public = Path("public").resolve()
catalog = json.loads((public / "member/mall-public-video-catalog.json").read_text(encoding="utf-8"))
lane = catalog["hpc"]["lane"]
prototype = deepcopy(lane["videos"][0])
fixture_total = 31
videos = []
for i in range(fixture_total):
    video = deepcopy(prototype)
    identifier = f"HPC{i:08d}"
    suffix = " theater topic" if i in (2, 20) else " theater selection" if i == 24 else ""
    video.update(video_id=identifier, id=identifier, title=f"Fixture clip {i}{suffix}",
                 embed_url=f"https://www.youtube.com/embed/{identifier}",
                 source_url=f"https://www.youtube.com/shorts/{identifier}",
                 thumbnail_url="/logo-dog.png", poster_url="/logo-dog.png")
    videos.append(video)
lane.update(videos=videos, video_count=len(videos))


def app_touch(page, target, dx=0, dy=0, pinch=None, start_fraction=.5, *, cancel=False):
    """Hit-tested app surface; shared phone/workspace input owner.

    Chromium uses CDP touch; WebKit dispatches synthetic DOM events. No input
    enters a provider iframe. Neither proves physical iPhone/Safari behavior.
    The existing defaults are unchanged; cancel ends with touchcancel instead
    of a completed contact and must never count as a navigation success.
    """
    def assert_true(condition, detail):
        if not condition:
            raise AssertionError(detail)

    expect(target).to_be_visible()
    box = target.bounding_box()
    assert_true(box and box['width'] > 0 and box['height'] >= 44, box)
    viewport = page.viewport_size
    x, y = box['x'] + box['width'] * start_fraction, box['y'] + box['height'] / 2
    assert_true(target.evaluate('(e,p)=>e===document.elementFromPoint(p.x,p.y)||e.contains(document.elementFromPoint(p.x,p.y))', {'x': x, 'y': y}),
                {'app_surface_not_hit_testable': box})
    if pinch is None:
        start = [{'x': x, 'y': y}]
        end = [{'x': x + dx, 'y': y + dy}]
    else:
        assert_true(pinch in {'in', 'out'}, {'unknown_pinch': pinch})
        half = min(box['height'] / 2 - 8, y - 8, viewport['height'] - y - 8)
        assert_true(half >= 70, {'insufficient_pinch_surface': box})
        a, b = (half / 2, half) if pinch == 'out' else (half, half / 2)
        start = [{'x': x, 'y': y - a}, {'x': x, 'y': y + a}]
        end = [{'x': x, 'y': y - b}, {'x': x, 'y': y + b}]
    for point in start + end:
        assert_true(0 <= point['x'] < viewport['width'] and 0 <= point['y'] < viewport['height'],
                    {'gesture_point_outside_viewport': point, 'box': box})
    engine = page.context.browser.browser_type.name
    if engine == 'chromium':
        session = page.context.new_cdp_session(page)
        try:
            session.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': start})
            for step in range(1, 7):
                points = [{'x': a['x'] + (b['x'] - a['x']) * step / 6,
                           'y': a['y'] + (b['y'] - a['y']) * step / 6} for a, b in zip(start, end)]
                session.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': points})
            session.send('Input.dispatchTouchEvent', {'type': 'touchCancel' if cancel else 'touchEnd', 'touchPoints': []})
        finally:
            session.detach()
        mode = 'Chromium CDP touch on hit-tested visible app surface'
    else:
        target.evaluate("""(e,p)=>{
          const touches=points=>points.map((t,i)=>({identifier:i,clientX:t.x,clientY:t.y}));
          for(const [name,active,changed] of [['touchstart',p.start,p.start],['touchmove',p.end,p.end],
              [p.cancel?'touchcancel':'touchend',[],p.end]]){
            const event=new Event(name,{bubbles:true,cancelable:true});
            Object.defineProperties(event,{touches:{value:touches(active)},changedTouches:{value:touches(changed)}});
            e.dispatchEvent(event);
          }
        }""", {'start': start, 'end': end, 'cancel': cancel})
        mode = 'WebKit synthetic touch events on hit-tested visible app surface'
    # Settle the pinch fence and synthetic-click suppression, exposing any
    # accidental second navigation from pointer/touch delivery.
    page.wait_for_timeout(460)
    return {'surface': box, 'start': start, 'end': end, 'delivery': mode, 'cancelled': cancel}


# These scenarios exercise the collection after the guest chooses Enter Mall.
# The dedicated welcome suite separately checks dismiss, auto-entry and isolation.
provider = """(() => {
  const enter = new MutationObserver(() => {
    const action = document.querySelector('#mallWelcome[open] .enter');
    if (!action) return;
    enter.disconnect();
    action.click();
  });
  enter.observe(document, {subtree:true, childList:true, attributes:true, attributeFilter:['open']});

  if (window.top !== window) return;
  const trace = window.fixturePlayback = {
    created: 0, destroyed: 0, pause: 0, plays: 0, events: [],
    error: null, errorsByVideo: {}, loadedIds: [], playedIds: [], cuedIds: [],
    block: false, blockUnmuted: false, hang: false, holdReady: false, mutes: 0,
    playAttempts: 0, autoplayBlocks: 0, suppressReadyAutoplay: false
  };
  window.addEventListener('mallVideoPlayback', e => trace.events.push(e.detail));
  window.YT = {
    PlayerState: {UNSTARTED:-1,ENDED:0,PLAYING:1,PAUSED:2,BUFFERING:3,CUED:5},
    Player: function(target, options = {}) {
      let frame = typeof target === 'string' ? document.getElementById(target) : target;
      trace.created++;
      if (frame.tagName !== 'IFRAME') {
        const iframe = document.createElement('iframe');
        const args = options.playerVars || {};
        iframe.src = 'https://www.youtube.com/embed/' + (options.videoId || 'HPC00000000') + '?' + new URLSearchParams(args);
        frame.replaceWith(iframe);
        frame = iframe;
      }
      let currentVid = options.videoId || (new URL(frame.src).pathname.split('/').pop() || 'HPC00000000');
      const checkError = (vid) => (trace.errorsByVideo && vid in trace.errorsByVideo) ? trace.errorsByVideo[vid] : trace.error;
      const events = options.events || {}, api = this, emit = (fn, data) => events[fn]?.({target:api, data});
      let state = -1, dead = false, startedAt = null, elapsed = 0, muted = false;
      this.getIframe = () => frame;
      this.getPlayerState = () => state;
      this.getDuration = () => 180;
      this.getCurrentTime = () => elapsed + (startedAt === null ? 0 : (performance.now() - startedAt)/1000);
      this.seekTo = time => { elapsed = time; };
      this.playVideo = () => {
        trace.playAttempts++;
        if (trace.block || (trace.blockUnmuted && !muted)) {
          trace.autoplayBlocks++;
          emit('onAutoplayBlocked');
          return;
        }
        trace.plays++;
        if (startedAt === null) startedAt = performance.now();
        state = 1;
        emit('onStateChange', state);
      };
      this.loadVideoById = vid => {
        currentVid = vid;
        trace.loadedIds.push(vid);
        trace.playedIds.push(vid);
        frame.dataset.loadedVideoId = vid;
        elapsed = 0;
        startedAt = null;
        state = -1;
        setTimeout(() => {
          if (dead || trace.hang) return;
          const err = checkError(vid);
          if (err !== null && err !== undefined) emit('onError', err);
          else this.playVideo();
        }, 25);
      };
      this.cueVideoById = vid => {
        currentVid = vid;
        trace.loadedIds.push(vid);
        trace.cuedIds.push(vid);
        frame.dataset.loadedVideoId = vid;
        elapsed = 0;
        startedAt = null;
        state = 5;
        setTimeout(() => {
          if (dead || trace.hang) return;
          const err = checkError(vid);
          if (err !== null && err !== undefined) emit('onError', err);
          else emit('onStateChange', 5);
        }, 25);
      };
      this.pauseVideo = () => {
        trace.pause++;
        elapsed = this.getCurrentTime();
        startedAt = null;
        state = 2;
        emit('onStateChange', state);
      };
      this.destroy = () => { dead = true; trace.destroyed++; frame.remove(); };
      this.mute = () => { muted = true; trace.mutes++; };
      this.unMute = () => { muted = false; };
      this.isMuted = () => muted;
      trace.isMuted = () => muted;
      // Deliberately adversarial provider events: these are controlled fixture
      // events, never evidence of real YouTube or device visibility behavior.
      trace.forcePlaying = () => this.playVideo();
      trace.forceError = code => emit('onError', code);
      trace.forceAutoplayBlocked = () => emit('onAutoplayBlocked');
      trace.finishCurrent = () => {
        elapsed = this.getCurrentTime();
        startedAt = null;
        state = 0;
        emit('onStateChange', state);
      };
      const deliverReady = () => {
        if (dead || trace.hang) return;
        const err = checkError(currentVid);
        if (err !== null && err !== undefined) emit('onError', err);
        else {
          emit('onReady');
          const requested = new URL(frame.src).searchParams.get('autoplay') === '1' || options.playerVars?.autoplay === 1;
          if (requested && state !== 1 && !trace.suppressReadyAutoplay) this.playVideo();
        }
      };
      trace.deliverReady = deliverReady;
      setTimeout(() => { if (!trace.holdReady) deliverReady(); }, 50);
    }
  };
})();"""


def offline_fixture_context(browser, **options):
    """No internet delivery, including Windows WebKit's broken offline flag.

    WebKit1.57 fails before route interception when offline=True. Its closed
    loopback proxy is negatively probed before any application fixture loads.
    Callers still abort every unmatched request; WebSockets are closed here.
    """
    assert 'offline' not in options and 'proxy' not in options
    if browser.browser_type.name == 'webkit':
        with socket.socket() as connection:
            connection.settimeout(.5)
            assert connection.connect_ex(('127.0.0.1', 9)) != 0, 'Required closed proxy port is listening'
        context=browser.new_context(**options,proxy={'server':'http://127.0.0.1:9','bypass':''})
        probe=context.new_page();failure=None
        try:
            probe.goto('https://offline-escape.invalid/',timeout=2500)
        except Exception as error:
            assert type(error).__name__!='TimeoutError', 'Proxy probe timed out without refusal'
            failure=str(error)[:500]
        finally:
            probe.close()
        if failure is None:
            context.close()
            raise AssertionError('Closed proxy allowed unfulfilled navigation')
        transport={'mode':'closed-loopback-proxy','context_offline_flag':False,'negative_escape':failure}
    else:
        context=browser.new_context(**options,offline=True)
        transport={'mode':'context-offline','context_offline_flag':True}
    transport['websockets_blocked']=0
    def close_socket(socket):
        transport['websockets_blocked']+=1
        socket.close()
    context.route_web_socket('**/*',close_socket)
    return context,transport

def route_local(route):
    u = urlsplit(route.request.url)
    if u.hostname in {"hpc.foundups.com", "foundups.com", "play.foundups.com",
                      "foundupscom--play-v26-iphone-jxbn78ue.web.app",
                      "foundupscom--play-wave5-20261127-fixture.web.app",
                      "foundupscom--play-wave5-phone-20261127-fixture.web.app"}:
        if u.path == "/member/mall-public-video-catalog.json":
            route.fulfill(status=200, json=catalog)
            return
        vote_assets = {"congressional-cards.json"} | {
            "comics/" + person + "-card-" + suffix
            for person in ["schumer", "jeffries"] for suffix in ["loop.mp4", "loop.webp", "still.webp"]}
        if u.path.startswith('/member/vote/') and u.path[len('/member/vote/'):] in vote_assets:
            filename = public.parent / 'modules/foundups/voteballots/web' / u.path[len('/member/vote/'):]
            data = filename.read_bytes()
            headers = {'Accept-Ranges': 'bytes'}
            status = 200
            requested = route.request.headers.get('range')
            if requested and filename.suffix == '.mp4':
                match = re.fullmatch(r'bytes=(\d+)-(\d*)', requested)
                if not match or int(match[1]) >= len(data):
                    route.fulfill(status=416, headers={'Content-Range': 'bytes */'+str(len(data))})
                    return
                start, end = int(match[1]), min(int(match[2]) if match[2] else len(data)-1, len(data)-1)
                if end < start:
                    route.fulfill(status=416, headers={'Content-Range': 'bytes */'+str(len(data))})
                    return
                headers['Content-Range'] = f'bytes {start}-{end}/{len(data)}'
                data = data[start:end+1]
                status = 206
            route.fulfill(status=status, content_type=mimetypes.guess_type(filename.name)[0] or 'application/octet-stream',
                          headers=headers, body=data)
            return
        relative = u.path.lstrip("/")
        if relative.startswith("f/") and "." not in relative:
            relative = "f/index.html"
        if not relative or relative.endswith("/"):
            relative += "index.html"
        filename = (public / relative).resolve()
        if filename.is_relative_to(public) and filename.is_file():
            mime = mimetypes.guess_type(filename.name)[0] or "application/octet-stream"
            if filename.suffix in {".js", ".mjs"}:
                mime = "text/javascript"
            route.fulfill(status=200, content_type=mime, body=filename.read_bytes(), headers={"Referrer-Policy":"strict-origin-when-cross-origin"})
            return
        route.fulfill(status=404, content_type="text/plain", body="Missing fixture asset")
    elif u.hostname in {"www.youtube.com", "www.youtube-nocookie.com"} and u.path.startswith("/embed/"):
        route.fulfill(status=200, content_type="text/html", body="<button>Provider fixture</button>")
    elif u.hostname == "vote.mtrout.com" and u.path == "/contact":
        route.fulfill(status=200, content_type="text/html", body="<h1>Contact Congress fixture</h1>")
    else:
        route.abort()

def info(page):
    return page.evaluate("""() => ({
      scroll:document.querySelector('.mall-tile-field-wrapper').scrollTop,
      width:document.querySelector('.mall-tile-field-wrapper').clientWidth,
      contentWidth:document.querySelector('.mall-tile-field-wrapper').scrollWidth,
      tiles:[...document.querySelectorAll('.mall-tile')].map(t=>({id:t.dataset.videoId,x:t.offsetLeft,y:t.offsetTop,w:t.offsetWidth,h:t.offsetHeight})),
      player:window.mallVideoPlayer?.getPlaybackSnapshot?.(),
      stage:(()=>{const r=document.querySelector('.video-player-stage')?.getBoundingClientRect();return r&&{w:r.width,h:r.height}})()
    })""")

def video(page, index):
    return page.locator(f'.mall-tile[data-video-id="{videos[index]["video_id"]}"]')


def materialize_public_cards(page, total):
    """Use the real tail control; await each bounded metadata/DOM append."""
    field=page.locator('#mallTileField')
    expect(field.locator('.mall-tile').first).to_be_visible()
    for _ in range((total+5)//6+1):
        count=field.locator('.mall-tile').count()
        assert count<=total,count
        if count==total: return
        page.get_by_role('button',name='Load more cards',exact=True).click()
        page.wait_for_function('n=>document.querySelectorAll("#mallTileField .mall-tile").length>n',arg=count)
    raise AssertionError({'case':'bounded catalog append','expected':total,'actual':field.locator('.mall-tile').count()})

def expect_position(page, offset):
    page.wait_for_function("(expected) => Math.abs(document.querySelector('.mall-tile-field-wrapper').scrollTop - expected) <= 2", arg=offset, timeout=4000)

def expect_hpc_banner_header(page):
    """The full artwork and real-flow build replace only the left identity."""
    header = page.locator("#videoScopeHeader")
    image = header.locator(".mall-hpc-banner-image")
    build = header.locator(".mall-build-label")
    expect(header.locator("#videoScopeTitle")).to_have_text("HPC")
    brand = header.locator(".mall-hpc-navigation .mall-brand-minimal")
    expect(brand).to_have_attribute("href", "https://foundups.com/")
    expect(brand.locator("img")).to_have_attribute("src", "/logo-foundups.svg")
    expect(image).to_have_count(1)
    expect(image).to_have_attribute("src", "/member/hpc-banner.webp")
    expect(image).to_have_attribute("width", "1280")
    expect(image).to_have_attribute("height", "353")
    expect(image).to_be_visible()
    page.wait_for_function("document.querySelector('.mall-hpc-banner-image')?.naturalWidth === 1280")
    expect(build).to_contain_text("Home & Dock")
    image_box, build_box, header_box = image.bounding_box(), build.bounding_box(), header.bounding_box()
    assert abs(image_box["width"] / image_box["height"] - 1280 / 353) < .03
    brand_box = brand.bounding_box()
    assert brand_box["width"] >= 44 and brand_box["height"] >= 44
    assert brand.locator("img").bounding_box()["width"] <= 32
    assert brand_box["y"] + brand_box["height"] <= image_box["y"] + 1
    assert build_box["y"] + build_box["height"] <= image_box["y"] + 1
    assert build_box["y"] >= header_box["y"] - 1
    assert image_box["y"] + image_box["height"] <= header_box["y"] + header_box["height"] + 1
    phone_voice = header.locator("#videoScopeVoice")
    if phone_voice.count():
        voice_box = phone_voice.bounding_box()
        assert abs(image_box["y"] - voice_box["y"]) <= 1
        assert image_box["x"] + image_box["width"] <= voice_box["x"] - 1
        assert voice_box["x"] + voice_box["width"] <= page.viewport_size["width"]
        assert voice_box["height"] >= 44
    return {"banner": image_box, "build": build_box, "header": header_box}


def verify_hpc_banner_header(browser_type):
    """Bounded header geometry checks; provider playback remains a fixture."""
    browser = browser_type.launch()
    observed = {}
    try:
        for width, height in [(320, 640), (375, 812), (390, 844), (393, 852), (402, 874), (414, 896), (430, 932), (844, 390), (1366, 900), (1440, 900)]:
            phone = width < 900
            context = browser.new_context(viewport={"width": width, "height": height},
                is_mobile=phone, has_touch=phone, service_workers="block", reduced_motion="reduce")
            try:
                context.add_init_script(provider)
                context.route("**/*", route_local)
                page = context.new_page()
                page.set_default_timeout(8000)
                page.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
                expect(page.locator(".mall-hpc-navigation")).to_be_attached()
                page.wait_for_function("document.querySelector('.mall-hpc-banner-image')?.naturalWidth === 1280")
                if page.evaluate("window.mallVideoPlayer?.isWikiTube()"):
                    stage = page.locator(".video-player-context-back")
                    expect(stage).to_be_visible()
                    stage.click()
                observed[f"{width}x{height}"] = expect_hpc_banner_header(page)
                expect(page.locator("#videoScopeVoice")).to_have_attribute("href", "https://vote.mtrout.com/contact#hpc")
                expect(page.locator("#videoScopeDisclosureText")).to_contain_text("not affiliated")
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            finally:
                context.close()
    finally:
        browser.close()
    print(json.dumps({"engine": browser_type.name, "hpc_header": observed}, sort_keys=True))


def main():
    observed = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, service_workers="block", reduced_motion="reduce")
        context.add_init_script(provider)
        context.route("**/*", route_local)
        page = context.new_page()
        page.set_default_timeout(8000)
        page.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
        expect(page.locator("#videoScopeTitle")).to_have_text("HPC")
        expect(page.locator("#videoScopeHeader #videoScopeTopic")).to_have_text("#SchumerOUT")
        build = page.locator("#videoScopeHeader .mall-build-label")
        expect(build).to_contain_text("Home & Dock")
        expect(build).to_be_visible()
        expect(page.locator("#videoScopeHeader #videoScopeVoice")).to_have_attribute("href", "https://vote.mtrout.com/contact#hpc")
        expect(page.locator("#videoScopeInfo")).to_be_hidden()
        expect(page).to_have_title("HPC")
        expect(page.locator('meta[name="apple-mobile-web-app-title"]')).to_have_attribute("content", "HPC")
        expect(page.locator('link[rel="apple-touch-icon"]')).to_have_attribute("href", "/member/hpc-icon-180.png")
        session = context.new_cdp_session(page)
        manifest = session.send("Page.getAppManifest")
        assert manifest["url"].endswith("/member/hpc.webmanifest") and not manifest["errors"], manifest
        data = json.loads(manifest["data"])
        assert (data["name"], data["short_name"], data["display"]) == ("Hasan Piker Coalition", "HPC", "standalone")
        assert data["id"] == data["start_url"] == "/member/?foundup=hpc"
        mall_link = page.get_by_role("link", name="Return to Play FoundUps Mall")
        expect(mall_link).to_have_attribute("href", "https://play.foundups.com/")
        expect(mall_link.locator("img")).to_have_attribute("src", "/member/hpc-banner.webp")
        observed["header_390"] = expect_hpc_banner_header(page)
        expect(page.locator(".mall-tile-play-indicator")).to_have_count(0)
        layout = info(page)
        assert 6 <= len(layout["tiles"]) < fixture_total
        first = layout["tiles"][:6]
        assert len({t["x"] for t in first}) == 3 and len({t["y"] for t in first}) == 2, first
        assert max(t["w"] for t in first) - min(t["w"] for t in first) <= 1
        assert abs(layout["width"] - layout["contentWidth"]) <= 1
        observed["initial_tiles"] = len(layout["tiles"])

        first_header = page.locator("#videoScopeHeader").bounding_box()
        dock = page.locator("#videoScopePhoneDock")
        expect(dock).to_be_visible()
        first_nav = dock.bounding_box()
        assert first_nav["y"] + first_nav["height"] <= 844
        wrapper = page.locator(".mall-tile-field-wrapper")
        for _ in range(10):
            wrapper.evaluate("(el) => el.scrollTop = el.scrollHeight")
            if page.locator(".mall-tile").count() == fixture_total:
                break
            page.wait_for_timeout(200)
        expect(page.locator(".mall-tile")).to_have_count(fixture_total)
        assert len({t["id"] for t in info(page)["tiles"]}) == fixture_total
        assert abs(first_header["y"] - page.locator("#videoScopeHeader").bounding_box()["y"]) <= 1
        assert abs(first_nav["y"] - dock.bounding_box()["y"]) <= 1
        observed["unique_scrolled_tiles"] = fixture_total

        wrapper.evaluate("(el) => el.scrollTop = 0")
        selected = video(page, 2)
        original_row = selected.evaluate("tile => tile.offsetTop")
        selected.tap(position={"x":25,"y":90})
        player = page.locator("#videoPlayerFullscreen")
        expect(player).to_have_attribute("aria-label","Floating video player")
        expect(selected).to_be_visible()
        expect(selected).to_have_attribute("aria-current", "true")
        expect(page.locator(".mall-inline-player-slot")).to_have_count(0)
        floating_top_y = player.bounding_box()["y"]
        assert floating_top_y < 120
        expect(player.locator("iframe")).to_have_count(1)
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot().state === 'playing'")
        state = info(page)
        assert state["stage"]["w"] >= 200 and state["stage"]["h"] >= 200, state["stage"]
        assert state["player"]["videoId"] == videos[2]["video_id"]
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds > 0.15")
        page.evaluate("window.originalFixtureIframe = document.querySelector('#videoPlayerFullscreen iframe')")
        frame_clear = page.evaluate("""() => {
          const f=document.querySelector('#videoPlayerFullscreen iframe'), r=f.getBoundingClientRect();
          return [0.15,0.5,0.85].every(x => [0.15,0.5,0.85].every(y => document.elementFromPoint(r.left + x*r.width,r.top+y*r.height) === f));
        }""")
        assert frame_clear, "Floating player controls are covered"
        observed["floating"] = {**state["stage"], "nine_unobstructed_points": frame_clear}
        player_menu_action(page, "expand")
        expect(player).to_have_attribute("aria-label", "WikiTube viewer")
        assert page.evaluate("window.originalFixtureIframe === document.querySelector('#videoPlayerFullscreen iframe')")
        assert page.evaluate("window.fixturePlayback.created") == 1
        immersive_query = player.get_by_role("textbox", name="Search this queue")
        immersive_query.fill("theater topic")
        immersive_query.press("Enter")
        expect_playing(page, 2)
        expect(player.locator(".video-player-queue-item")).to_have_count(2)
        assert page.evaluate("window.originalFixtureIframe === document.querySelector('#videoPlayerFullscreen iframe')")
        player.get_by_role("button", name="Search options").tap()
        expect(player.get_by_role("dialog", name="Search options")).to_be_visible()
        expect(player.get_by_role("link", name="AutoPost camera and photos")).to_have_count(0)
        page.keyboard.press("Escape")
        expect(player.get_by_role("dialog", name="Search options")).to_be_hidden()
        expect(player).to_be_visible()
        assert page.evaluate("history.state.pfmallScopedPlayer") == "hpc"
        page.evaluate("history.back()")
        page.wait_for_function("!history.state?.pfmallScopedPlayer")
        expect(player).to_be_hidden()
        expect(selected).to_be_visible()
        assert abs(selected.evaluate("tile => tile.offsetTop") - original_row) <= 1
        expect(selected).to_be_focused()
        expect_position(page, 0)
        expect(player.locator("iframe")).to_have_count(0)
        observed["top_anchored_floating_and_same_iframe_wikitube"] = True

        middle = video(page, 1)
        middle.tap(position={"x":25,"y":90})
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot().state === 'playing'")
        expect(middle).to_be_visible()
        expect(middle).to_have_attribute("aria-current", "true")
        floating_box_before = player.bounding_box()
        assert floating_box_before["y"] < 120
        # Scroll so tile 0 is below the floating player card, then tap tile 0 to switch
        video(page, 6).tap(position={"x":25,"y":90})
        expect_playing(page, 6)
        expect(middle).not_to_have_attribute("aria-current", "true")
        expect(video(page, 6)).to_have_attribute("aria-current", "true")
        expect(player.locator("iframe")).to_have_count(1)
        trace = page.evaluate("window.fixturePlayback")
        assert trace["created"] == 2 and trace["destroyed"] == 1 and videos[6]["video_id"] in trace["loadedIds"], trace
        pos_before_scroll = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds")
        wrapper.evaluate("(el) => el.scrollTop = el.scrollHeight")
        page.wait_for_function("prev => window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds > prev + 0.08", arg=pos_before_scroll)
        assert abs(player.bounding_box()["y"] - floating_box_before["y"]) <= 1
        expect(player.locator("iframe")).to_have_count(1)
        page.keyboard.press("Escape")
        page.wait_for_function("!history.state?.pfmallScopedPlayer")
        observed["one_provider_reused_on_switch_and_stationary_scroll"] = True

        wrapper.evaluate("(el) => el.scrollTop = Math.min(860, el.scrollHeight)")
        saved_offset = info(page)["scroll"]
        saved_anchor = page.evaluate("mallTileField.getVideoGridState().anchorVideoId")
        assert saved_offset > 0
        with page.expect_navigation(wait_until="domcontentloaded"):
            page.locator("#videoScopeVoice").tap()
        expect(page.get_by_role("heading", name="Contact Congress fixture")).to_be_visible()
        page.go_back(wait_until="domcontentloaded")
        expect(page.locator("#videoScopeTitle")).to_have_text("HPC")
        expect_position(page, saved_offset)
        assert page.evaluate("mallTileField.getVideoGridState().anchorVideoId") == saved_anchor
        observed["voice_return_position"] = {"offset":saved_offset,"anchor":saved_anchor}

        page.set_viewport_size({"width": 844, "height":390})
        page.wait_for_timeout(300)
        assert page.evaluate("mallTileField.getVideoGridState().anchorVideoId") == saved_anchor
        oriented = info(page)
        assert abs(oriented["width"] - oriented["contentWidth"]) <= 1
        assert page.locator("#videoScopeHeader").bounding_box()["y"] >= 0
        assert page.locator("#videoScopeVoice").bounding_box()["y"] < 390
        observed["header_844_landscape"] = expect_hpc_banner_header(page)
        video(page, 4).tap(position={"x":25,"y":90})
        expect_playing(page, 4)
        expect(video(page, 4)).to_have_attribute("aria-current", "true")
        landscape_stage = player.locator(".video-player-stage").bounding_box()
        assert landscape_stage["width"] >= 200 and 200 <= landscape_stage["height"] <= 260
        player.get_by_role("button", name="Close player").tap()
        page.wait_for_function("!history.state?.pfmallScopedPlayer")
        expect(video(page, 4)).to_be_visible()
        observed["landscape_playback_without_horizontal_overflow"] = True

        page.set_viewport_size({"width":320, "height":640})
        voice = page.locator("#videoScopeVoice").bounding_box()
        assert voice["x"] + voice["width"] <= 320
        assert build.bounding_box()["x"] + build.bounding_box()["width"] <= voice["x"]
        observed["header_320"] = expect_hpc_banner_header(page)
        more = dock.get_by_role("button", name="More options")
        search = dock.get_by_role("textbox", name="Search videos")
        red_dog = dock.get_by_role("link", name="Red Dog")
        assert more.bounding_box()["x"] < search.bounding_box()["x"] < red_dog.bounding_box()["x"]
        page.evaluate("window.SpeechRecognition = window.webkitSpeechRecognition = undefined")
        dock.get_by_role("button", name="Dictate search").tap()
        expect(search).to_be_focused()
        expect(dock.get_by_role("status")).to_have_text("Use the microphone on your keyboard to dictate.")
        page.evaluate("""() => { window.SpeechRecognition = class {
          static available(options) { return options.processLocally ? 'available' : 'unavailable'; }
          get processLocally() { return this.local; }
          set processLocally(value) { this.local = value; }
          start() {
            if (this.local) this.onresult({results:[[{transcript:'theater topic'}]]});
            this.onend();
          }
          abort() {}
        }; }""")
        dock.get_by_role("button", name="Dictate search").tap()
        expect(search).to_have_value("theater topic")
        assert page.locator(".mall-tile").count() > 2, "Dictation must not submit"
        search.press("Enter")
        expect(page.locator(".mall-tile")).to_have_count(2)
        expect(video(page, 20)).to_be_visible()
        assert page.evaluate("document.querySelector('.mall-tile[data-index=\"20\"]').dataset.videoId") == videos[20]["video_id"]
        with page.expect_navigation(wait_until="domcontentloaded"):
            red_dog.tap()
        assert page.url.endswith("/f/hpc#red-dog")
        page.wait_for_function("window.entryRedDog?.isOpen() && window.entryRedDog.getContext().foundupId === 'hpc'")
        page.go_back(wait_until="domcontentloaded")
        expect(search).to_have_value("theater topic")
        expect(page.locator(".mall-tile")).to_have_count(2)
        search.fill("no matching clip")
        search.press("Enter")
        expect(page.locator(".mall-video-grid-empty")).to_have_text("No videos match your search.")
        more.tap()
        menu = page.get_by_role("dialog", name="More options")
        expect(menu.get_by_text("Build v30", exact=True)).to_be_visible()
        assert menu.bounding_box()["x"] <= more.bounding_box()["x"] + 1
        assert menu.bounding_box()["y"] + menu.bounding_box()["height"] < dock.bounding_box()["y"]
        expect(menu.get_by_role("combobox", name="Browser AI")).to_be_disabled()
        page.touchscreen.tap(20, 120)
        expect(menu).to_be_hidden()
        more.tap()
        menu.get_by_role("button", name="About this FoundUp").tap()
        disclosure = page.get_by_role("dialog", name="About this FoundUp")
        expect(disclosure).to_contain_text("independent satirical FoundUp")
        disclosure.get_by_role("button", name="Close").tap()
        more.tap()
        menu.get_by_role("button", name="Home").tap()
        expect(search).to_have_value("")
        expect(video(page, 0)).to_be_visible()
        observed["install_manifest_phone_search_dictation_and_dock"] = True
        browser.close()
    print(json.dumps(observed, sort_keys=True))


def verify_diagnostics():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width":430,"height":844}, is_mobile=True, has_touch=True, service_workers="block")
        context.add_init_script(provider)
        context.route("**/*", route_local)
        page = context.new_page()
        page.set_default_timeout(7000)
        page.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
        expect(page.locator("#videoScopeTitle")).to_have_text("HPC")
        player = page.locator("#videoPlayerFullscreen")
        observed = {}
        diagnostics = [(2,"configuration"), (5,"playback-error"), (100,"unavailable"), (101,"embedding-disabled"),
                       (150,"embedding-disabled"), (153,"client-identification"), (999,"provider-unknown")]
        for code,state in diagnostics:
            page.evaluate("(error) => window.fixturePlayback.error = error", code)
            video(page, 0).tap(position={"x":25,"y":90})
            page.wait_for_function("(expected) => window.mallVideoPlayer.getPlaybackSnapshot()?.state === expected", arg=state)
            snapshot = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot()")
            assert snapshot["code"] == code
            if code in (101, 150):
                expect(page.get_by_text("YouTube refused to play this embedded video.", exact=False)).to_be_visible()
            expect(player.locator(".video-player-status")).to_be_visible()
            expect(player.locator(".video-player-source")).to_have_attribute("href", videos[0]["source_url"])
            expect(player.locator("iframe")).to_have_count(1)
            assert page.url == "https://hpc.foundups.com/member/"
            page.keyboard.press("Escape")
            expect(player.locator("iframe")).to_have_count(0)
            observed[str(code)] = state

        page.evaluate("window.fixturePlayback.error = null; window.fixturePlayback.block = true")
        video(page, 0).tap(position={"x":25,"y":90})
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'autoplay-blocked'")
        expect(player.locator("iframe")).to_have_count(1)
        page.keyboard.press("Escape")
        observed["autoplay_blocked"] = True

        page.evaluate("window.fixturePlayback.block = false; window.fixturePlayback.hang = true")
        video(page, 0).tap(position={"x":25,"y":90})
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'timeout'", timeout=15000)
        expect(player.locator("iframe")).to_have_count(1)
        page.keyboard.press("Escape")
        observed["timeout_retains_provider_manual_controls"] = True

        page.evaluate("window.fixturePlayback.hang = false")
        video(page, 0).tap(position={"x":25,"y":90})
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'playing'")
        page.evaluate("Object.defineProperty(document, 'hidden', {value:true, configurable:true}); document.dispatchEvent(new Event('visibilitychange'));")
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'paused'")
        expect(player.locator("iframe")).to_have_count(1)
        page.evaluate("delete document.hidden")
        page.keyboard.press("Escape")
        observed["background_pause"] = True

        page.set_viewport_size({"width":320, "height":844})
        video(page, 0).tap(position={"x":25,"y":90})
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'manual-play'")
        assert info(page)["stage"]["w"] >= 200 and info(page)["stage"]["h"] >= 200
        player.get_by_role("button", name="Play video", exact=True).tap()
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.positionSeconds > 0.1")
        expect(player.get_by_role("button", name="Close player", exact=True)).to_be_focused()
        page.keyboard.press("Escape")
        expect(player.locator("iframe")).to_have_count(0)
        observed["small_thumbnail_requires_manual_play"] = True
        browser.close()
        print(json.dumps(observed, sort_keys=True))

def expect_playing(page, index):
    expect_playing_id(page, videos[index]["video_id"])


def expect_playing_id(page, video_id):
    page.wait_for_function("""id => {
        const snapshot = window.mallVideoPlayer.getPlaybackSnapshot();
        return snapshot?.videoId === id && snapshot.state === 'playing' && snapshot.positionSeconds > 0.1;
    }""", arg=video_id)


def verify_member_poster_grid(page):
    ordinary = json.loads((public / "member/mall-video-catalog.json").read_text(encoding="utf-8"))
    clips = next(item["videos"] for item in ordinary if item["foundup_id"] == "move2japan")
    page.goto("https://foundups.com/member/", wait_until="domcontentloaded")
    field = page.locator("#mallTileField")
    expect(field).to_have_attribute("data-layout", "grid")
    tiles = field.locator(".mall-tile")
    expect(tiles).to_have_count(len(ordinary))
    columns = tiles.evaluate_all("tiles => new Set(tiles.map(tile => tile.offsetLeft)).size")
    assert columns == 8
    row_gap = tiles.evaluate_all("(tiles, columns) => tiles[columns].offsetTop - tiles[0].offsetTop - tiles[0].offsetHeight", columns)
    assert 0 <= row_gap <= 8

    lane_tile = field.locator('.mall-tile[data-foundup-id="move2japan"]')
    assert lane_tile.evaluate("tile => getComputedStyle(tile).backgroundSize") == "contain"
    assert lane_tile.evaluate("tile => getComputedStyle(tile).backgroundPosition") == "50% 50%"
    lane_tile.hover()
    expect(field.locator("iframe, video")).to_have_count(0)
    expect(lane_tile.locator(".mall-tile-audio")).to_have_count(0)
    expect(lane_tile.get_by_role("button", name="Open fullscreen")).to_be_visible()
    mall_search = page.get_by_role("textbox", name="Search the Mall")
    expect(mall_search).to_be_visible()
    mall_search.fill("AutoPost")
    mall_search.press("Enter")
    expect(tiles).to_have_count(1)
    mall_search.fill("")
    expect(tiles).to_have_count(len(ordinary))

    lane_tile.click()
    inline = page.get_by_role("region", name="Floating video player")
    expect(inline).to_be_visible()
    expect(lane_tile).to_be_visible()
    expect(lane_tile).to_have_attribute("aria-current", "true")
    expect_playing_id(page, clips[0]["video_id"])
    inline_frame = inline.locator("iframe")
    inline_box = inline_frame.bounding_box()
    assert inline_box and min(inline_box["width"], inline_box["height"]) >= 200
    inline_frame.evaluate("el => { window.originalPlayerFrame = el; }")
    inline.get_by_role("button", name="Open WikiTube").click()
    player = page.get_by_role("dialog", name="WikiTube viewer")
    expect(player).to_have_attribute("aria-modal", "true")
    expect(player.get_by_role("button", name="Enter FoundUp")).to_be_visible()
    expect_playing_id(page, clips[0]["video_id"])
    frame = player.locator("iframe")
    expect(frame).to_have_count(1)
    assert frame.evaluate("el => el === window.originalPlayerFrame")
    assert "controls=1" in frame.get_attribute("src")
    box = frame.bounding_box()
    assert box and min(box["width"], box["height"]) >= 200
    query = player.get_by_role("textbox", name="Search this queue")
    query_box = query.bounding_box()
    rail_box = player.locator(".video-player-queue-rail").bounding_box()
    assert query_box and rail_box and box["y"] + box["height"] <= query_box["y"] < rail_box["y"]
    assert query_box["x"] < box["width"] / 4
    query.fill("vulnpocalypse")
    query.press("Enter")
    expect_playing_id(page, clips[0]["video_id"])
    assert frame.evaluate("el => el === window.originalPlayerFrame")
    matches = player.locator(".video-player-queue-item")
    expect(matches.first).to_be_visible()
    assert matches.count() < len(clips)
    query.fill("no-such-queue-match-298")
    expect(player.get_by_text("No videos match your search.")).to_be_visible()
    query.fill("")
    expect(matches).to_have_count(len(clips))
    page.evaluate("window.SpeechRecognition = window.webkitSpeechRecognition = undefined")
    player.get_by_role("button", name="Dictate search").click()
    expect(player.get_by_text("Use the microphone on your keyboard to dictate.")).to_be_visible()
    player.get_by_role("button", name="Search options").click()
    options = player.get_by_role("dialog", name="Search options")
    expect(options.get_by_role("combobox", name="Browser AI")).to_be_disabled()
    expect(options.get_by_text("Build v26", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    expect(options).not_to_be_visible()
    expect(player).to_be_visible()
    player.get_by_role("button", name="Search options").click()
    with page.expect_popup() as opened:
        options.get_by_role("link", name="AutoPost camera and photos").click()
    capture = opened.value
    capture.wait_for_url("https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app/")
    expect(capture.get_by_role("heading", name="AutoPost fixture")).to_be_visible()
    capture.close()
    expect(options).not_to_be_visible()
    assert frame.evaluate("el => el === window.originalPlayerFrame")
    if page.evaluate("mallVideoPlayer.getPlaybackSnapshot()?.state === 'paused'"):
        player.get_by_role("button", name="Play video", exact=True).click()
        expect_playing_id(page, clips[0]["video_id"])
    page.set_viewport_size({"width": 1010, "height": 768})
    assert frame.evaluate("el => el === window.originalPlayerFrame")
    page.set_viewport_size({"width": 1440, "height": 900})
    page.evaluate("fixturePlayback.finishCurrent()")
    expect_playing_id(page, clips[1]["video_id"])
    queued = player.locator(".video-player-queue-item").nth(2)
    thumbnail = queued.locator("img").bounding_box()
    assert thumbnail and thumbnail["width"] >= 120 and thumbnail["height"] >= 70
    queued.click()
    expect_playing_id(page, clips[2]["video_id"])
    expect(page.locator("iframe")).to_have_count(1)
    page.keyboard.press("Escape")
    expect(player).not_to_be_visible()
    expect(lane_tile).to_be_focused()
    expect(page.locator("iframe")).to_have_count(0)

    app = field.locator('.mall-tile[data-foundup-id="autopost"]')
    app.press("Enter")
    expect(page.locator("#foundupViewPlane")).to_have_class("foundup-view-plane open")
    expect(page.locator("#foundupViewBody")).to_contain_text("AutoPost")
    page.locator("#foundupViewClose").click()
    expect(app).to_be_focused()

    browse_offset = page.locator(".mall-tile-field-wrapper").evaluate("el => el.scrollTop")
    lane_tile.dispatch_event("wheel", {"ctrlKey": True, "deltaY": -100})
    clip_tile = field.locator('.mall-tile[data-foundup-id="move2japan_video_48"]')
    expect(clip_tile).to_be_attached()
    # Finish focus scrolling to the tile's snap point before activating it.
    clip_tile.evaluate("tile => { tile.focus(); tile.scrollIntoView({block: 'start'}); }")
    page.wait_for_function("""tile => {
        const wrapper = tile.closest('.mall-tile-field-wrapper');
        return Math.abs(tile.getBoundingClientRect().top - wrapper.getBoundingClientRect().top) <= 3;
    }""", arg=clip_tile.element_handle(), timeout=4000)
    offset = page.locator(".mall-tile-field-wrapper").evaluate("el => el.scrollTop")
    assert offset > 0
    page.keyboard.press("Enter")
    expect_playing_id(page, clips[48]["video_id"])
    page.keyboard.press("Escape")
    expect(player).not_to_be_visible()
    expect(clip_tile).to_be_focused()
    expect_position(page, offset)
    assert page.evaluate("mallTileField.isExpanded()")

    page.keyboard.press("Enter")
    expect_playing_id(page, clips[48]["video_id"])
    inline.locator("iframe").evaluate("el => { window.originalPlayerFrame = el; }")
    page.set_viewport_size({"width": 680, "height": 600})
    assert inline.locator("iframe").evaluate("el => el === window.originalPlayerFrame")
    page.keyboard.press("Escape")
    expect(clip_tile).to_be_focused()
    page.wait_for_function("""tile => {
        const tileBounds = tile.getBoundingClientRect();
        const fieldBounds = tile.closest('.mall-tile-field-wrapper').getBoundingClientRect();
        return tileBounds.bottom > fieldBounds.top && tileBounds.top < fieldBounds.bottom;
    }""", arg=clip_tile.element_handle(), timeout=4000)
    assert page.evaluate("mallTileField.isExpanded()")
    page.set_viewport_size({"width": 1440, "height": 900})
    clip_tile.dispatch_event("wheel", {"ctrlKey": True, "deltaY": 100})
    expect(lane_tile).to_be_visible()
    expect_position(page, browse_offset)

    page.evaluate("mallTileField.setDensity('15x4')")
    lane_tile.get_by_role("button", name="Open fullscreen").press("Enter")
    page.wait_for_function("mallVideoPlayer.getPlaybackSnapshot()?.state === 'manual-play'")
    query.fill("vulnpocalypse")
    query.press("Enter")
    expect_playing_id(page, clips[1]["video_id"])
    query.fill("")
    page.evaluate("fixturePlayback.finishCurrent()")
    expect_playing_id(page, clips[2]["video_id"])
    player.get_by_role("button", name="Back").click()

    page.evaluate("mallTileField.setLayoutMode('rows'); mallStateRestore.save()")
    page.reload(wait_until="domcontentloaded")
    expect(field).to_have_attribute("data-layout", "rows")
    lane_tile.click()
    expect_playing_id(page, clips[0]["video_id"])
    row_box = inline.locator("iframe").bounding_box()
    assert row_box and min(row_box["width"], row_box["height"]) >= 200
    inline.get_by_role("button", name="Open WikiTube").click()
    player.get_by_role("button", name="Open Red Dog").click()
    expect(player).not_to_be_visible()
    expect(page.locator("#accountPlane")).to_have_class(re.compile(r"\bopen\b"))
    page.evaluate("redDog.close()")
    lane_tile.get_by_role("button", name="Open fullscreen").press("Enter")
    player.get_by_role("button", name="Enter FoundUp").click()
    page.wait_for_url("https://foundups.com/f/move2japan")
    print(json.dumps({"member_desktop_columns": columns, "mixed_cards": len(ordinary),
                      "watch_viewport": box, "queue_advance_after_manual_play": True, "hover_frames": 0,
                      "quick_view_and_saved_rows": True, "expanded_clip_return": offset}))


def verify_member_phone(page, context, supports_cdp):
    page.goto("https://foundups.com/member/", wait_until="domcontentloaded")
    field = page.locator("#mallTileField")
    tile = field.locator('.mall-tile[data-foundup-id="move2japan"]')
    expect(tile).to_be_visible()
    clips = page.evaluate("mallTileField.getCatalog().find(item => item.foundup_id === 'move2japan').videos")
    field_scroll = page.locator(".mall-tile-field-wrapper")
    tile.scroll_into_view_if_needed()
    start_scroll = field_scroll.evaluate("el => el.scrollTop")
    tile.tap(position={"x":60,"y":40})
    inline = page.get_by_role("region", name="Floating video player")
    expect(inline).to_be_visible()
    expect(tile).to_have_attribute("aria-current", "true")
    stage = inline.locator("iframe")
    expect(stage).to_be_visible()
    assert min(stage.bounding_box()["width"], stage.bounding_box()["height"]) >= 200
    if page.evaluate("mallVideoPlayer.getPlaybackSnapshot()?.state === 'manual-play'"):
        inline.get_by_role("button", name="Play video", exact=True).tap()
    expect_playing_id(page, clips[0]["video_id"])
    stage.evaluate("frame => { window.phoneFrame = frame; window.phoneFrameContext = frame.contentWindow; }")

    inline.get_by_role("button", name="Open WikiTube").tap()
    player = page.get_by_role("dialog", name="WikiTube viewer")
    query = player.get_by_role("textbox", name="Search this queue")
    rail = player.locator(".video-player-queue-track")
    frame = player.locator("iframe")
    same_context = "frame => frame === window.phoneFrame && frame.contentWindow === window.phoneFrameContext"
    expect(query).to_be_visible()
    assert frame.evaluate(same_context)
    box = frame.bounding_box()
    assert box["y"] + box["height"] <= query.bounding_box()["y"] < rail.bounding_box()["y"]
    thumbnail = rail.locator("img").first.bounding_box()
    assert thumbnail["width"] >= 120 and thumbnail["height"] >= 70
    assert rail.evaluate("el => el.scrollWidth > el.clientWidth")

    if supports_cdp:
        session = context.new_cdp_session(page)
        rect = rail.bounding_box()
        y = round(rect["y"] + rect["height"] / 2)
        start = round(rect["x"] + rect["width"] * .8)
        end = round(rect["x"] + rect["width"] * .2)
        session.send("Input.dispatchTouchEvent", {"type":"touchStart", "touchPoints":[{"x":start,"y":y}]})
        for step in range(1, 7):
            x = round(start + (end - start) * step / 6)
            session.send("Input.dispatchTouchEvent", {"type":"touchMove", "touchPoints":[{"x":x,"y":y}]})
        session.send("Input.dispatchTouchEvent", {"type":"touchEnd", "touchPoints":[]})
        page.wait_for_function("document.querySelector('.video-player-queue-track').scrollLeft > 0")
        assert frame.evaluate(same_context)
        expect_playing_id(page, clips[0]["video_id"])

    query.fill("vulnpocalypse")
    query.press("ArrowLeft")
    query.press("Enter")
    expect_playing_id(page, clips[0]["video_id"])
    assert frame.evaluate(same_context)
    expect(rail.get_by_role("button").first).to_be_visible()
    query.fill("")
    query.press("Escape")
    expect(player).to_be_visible()
    expect(player.get_by_role("button", name="Back")).to_be_focused()

    options = player.get_by_role("button", name="Search options")
    options.evaluate("""button => {
        for (const [type, y] of [['touchstart', 400], ['touchend', 320]]) {
          const event = new Event(type, {bubbles: true});
          Object.defineProperty(event, type === 'touchend' ? 'changedTouches' : 'touches',
            {value: [{clientX: 30, clientY: y}]});
          button.dispatchEvent(event);
        }
    }""")
    expect(player.get_by_role("dialog", name="Search options")).to_be_visible()
    page.keyboard.press("Escape")
    expect(player.get_by_role("dialog", name="Search options")).to_be_hidden()

    transcript = "Please show me the Move2Japan videos about the Vulnpocalypse in this queue."
    page.evaluate("value => { window.fixtureTranscript = value; }", transcript)
    page.evaluate("""() => {
      window.fixtureSpeech = {starts: 0, stops: 0, aborts: 0};
      window.SpeechRecognition = class {
        static available(options) { return options.processLocally ? 'available' : 'unavailable'; }
        set processLocally(value) { this.local = value; }
        start() { if (this.local) { fixtureSpeech.starts++; this.onstart(); } }
        stop() {
          fixtureSpeech.stops++;
          this.onresult({results: [[{transcript: fixtureTranscript}]]});
          this.onend();
        }
        abort() { fixtureSpeech.aborts++; }
      };
    }""")
    dog = player.get_by_role("button", name="Open Red Dog")
    dog_position = dog.bounding_box()
    idle_height = query.bounding_box()["height"]
    dog.dispatch_event("pointerdown", {"isPrimary":True,"button":0})
    stop = player.get_by_role("button", name="Stop dictation")
    expect(stop).to_be_visible()
    expect(stop.locator(".mall-dictation-stop")).to_be_visible()
    assert abs(stop.bounding_box()["x"] - dog_position["x"]) <= 1
    assert abs(stop.bounding_box()["y"] - dog_position["y"]) <= 1
    assert dog.evaluate("el => { const r = el.getBoundingClientRect(); return el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); }")
    dog.dispatch_event("pointerup", {"isPrimary":True,"button":0})
    expect(query).to_have_value(transcript)
    assert query.bounding_box()["height"] > idle_height
    assert page.evaluate("fixtureSpeech.starts === 1 && fixtureSpeech.stops === 1")
    assert frame.evaluate(same_context)
    mic = player.get_by_role("button", name="Dictate search")
    mic.tap()
    expect(mic).to_have_attribute("aria-pressed", "true")
    expect(dog).to_be_hidden()
    assert stop.bounding_box()["x"] > mic.bounding_box()["x"]
    stop.tap()
    page.wait_for_function("fixtureSpeech.starts === 2 && fixtureSpeech.stops === 2")
    expect(dog).to_be_visible()
    expect(query).to_have_value(transcript)
    expect_playing_id(page, clips[0]["video_id"])
    query.press("End")
    query.press("Backspace")
    expect(query).to_have_value(transcript[:-1])
    dog.dispatch_event("pointerdown", {"isPrimary":True,"button":0})
    expect(stop).to_be_visible()
    dog.dispatch_event("pointercancel", {"isPrimary":True,"button":0})
    expect(stop).to_be_hidden()
    assert page.evaluate("fixtureSpeech.aborts === 1")
    assert frame.evaluate(same_context)

    for width, height in [(320, 640), (430, 932), (844, 390)]:
        page.set_viewport_size({"width":width, "height":height})
        expect(query).to_be_in_viewport()
        expect(rail).to_be_in_viewport()
        assert frame.evaluate(same_context)
        frame_box = frame.bounding_box()
        assert min(frame_box["width"], frame_box["height"]) >= 200
        assert query.bounding_box()["y"] < rail.bounding_box()["y"]
    page.set_viewport_size({"width":390, "height":844})
    expect(query).to_be_in_viewport()
    expect(rail).to_be_in_viewport()
    query.fill("")
    assert query.bounding_box()["height"] == idle_height
    player.get_by_role("button", name="Back").tap()
    expect(player).to_be_hidden()
    expect(tile).to_be_focused()
    expect_position(page, start_scroll)
    assert page.locator("iframe").count() == 0

    anchor = page.locator('#redDogAnchor')
    page.evaluate("redDog.openModes()")
    anchor.locator('[data-reddog-mode="listen"]').tap()
    anchor.get_by_role("button", name="Stop dictation").tap()
    expect(anchor.get_by_role("textbox", name="Search the Mall")).to_have_value(transcript)
    assert page.evaluate("fixtureSpeech.starts === 4 && fixtureSpeech.stops === 3")
    expect(anchor.get_by_role("button", name="Open Red Dog")).to_be_visible()

    # Phone patch-load (mounts only visible screenful patches out of 594 clips) & touch press-hold OSP flip
    page.evaluate("mallTileField.searchCatalog(''); mallTileField.expandFoundUp(0)")
    patched_count = field.locator(".mall-tile").count()
    assert 9 <= patched_count < len(clips), f"Expected phone patch-load < {len(clips)}, got {patched_count}"
    expect(field.get_by_role("button", name="Load more videos")).to_be_attached()
    page.evaluate("mallTileField.collapseFoundUp()")
    first_tile = field.locator('.mall-tile[data-foundup-id="move2japan"]')
    first_tile.scroll_into_view_if_needed()
    first_tile.evaluate("""el => {
      const ev = new Event('touchstart', { bubbles: true, cancelable: true });
      Object.defineProperty(ev, 'touches', { value: [{ clientX: 60, clientY: 60 }] });
      el.dispatchEvent(ev);
    }""")
    page.wait_for_timeout(520)
    first_tile.evaluate("""el => {
      const ev = new Event('touchend', { bubbles: true, cancelable: true });
      Object.defineProperty(ev, 'touches', { value: [] });
      el.dispatchEvent(ev);
    }""")
    expect(first_tile).to_have_class(re.compile(r"\bis-card-flipped\b"))
    expect(first_tile.locator(".mall-card-back")).to_have_count(1)
    for label in ("Outcome", "Solution", "Pain"):
        expect(first_tile.locator(".mall-tile-osp-kicker",has_text=label)).to_have_count(1)
    first_tile.locator(".mall-card-flip-back").tap()
    expect(first_tile).not_to_have_class(re.compile(r"\bis-card-flipped\b"))

    print(json.dumps({"member_phone_inline_and_immersive": True,
                      "horizontal_touch_scroll": supports_cdp,
                      "foreground_dictation_hold_and_stop": True,
                      "red_dog_mode_sheet_stop": True,
                      "multiline_editing_and_stop_in_red_dog_slot": True,
                      "queue_search_portrait_and_landscape": True}))


def member_fixture_route(account_lookup, requested):
    """Reuse modeled Clerk/Firestore admission; never real account auth."""
    def route_member(route):
        url = urlsplit(route.request.url)
        requested.append(url.path)
        if url.hostname and url.hostname.endswith(".clerk.accounts.dev") and url.path.endswith("/clerk.browser.js"):
            account_data = json.dumps(account_lookup())
            body = f"""window.fixtureMemberAccount = {account_data};
                window.Clerk = {{user: window.fixtureMemberAccount && {{id:'fixture-member'}}, load: async () => {{}}}};"""
        elif url.hostname == "www.gstatic.com" and url.path.endswith("/firebase-app.js"):
            body = "export const initializeApp = () => ({});"
        elif url.hostname == "www.gstatic.com" and url.path.endswith("/firebase-firestore.js"):
            body = """export const getFirestore = () => ({}), doc = () => ({});
                export const getDoc = async () => ({exists: () => true, data: () => window.fixtureMemberAccount});"""
        elif url.path == "/js/firebase-runtime-config.js":
            body = "export const loadFirebaseRuntimeConfig = async () => ({});"
        elif url.hostname == "foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app" and url.path == "/":
            route.fulfill(status=200, content_type="text/html", body="<h1>AutoPost fixture</h1>")
            return
        elif url.hostname in {"foundups.com", "play.foundups.com"} and url.path == "/" and url.query == "signin=required":
            route.fulfill(status=200, content_type="text/html", body="<h1>Member sign-in destination</h1>")
            return
        else:
            return route_local(route)
        route.fulfill(status=200, content_type="text/javascript", body=body,
                      headers={"Access-Control-Allow-Origin": "*"})

    return route_member


def verify_member_entry(browser_type):
    browser = browser_type.launch()
    context = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block",
                                  reduced_motion="reduce")
    context.add_init_script(provider)
    account = None
    requested = []

    route_member = member_fixture_route(lambda: account, requested)

    context.route("**/*", route_member)
    page = context.new_page()
    page.set_default_timeout(10000)

    # 1. play.foundups.com is the open discovery landing for ALL FoundUps (zero Clerk/Firestore gate)
    ordinary_catalog = json.loads((public / "member/mall-video-catalog.json").read_text(encoding="utf-8"))
    page.goto("https://play.foundups.com/", wait_until="domcontentloaded")
    page.wait_for_url("https://play.foundups.com/member/")
    expect(page.get_by_role("textbox", name="Search the Mall")).to_be_visible()
    # Native viewport observation may append a screenful. Entry tests do not
    # require every catalog record to be mounted before the first interaction.
    expect(page.locator("#mallTileField .mall-tile").first).to_be_visible()
    initial_count=page.locator("#mallTileField .mall-tile").count()
    assert 6<=initial_count<=len(ordinary_catalog),initial_count
    assert not any("clerk" in path or "firebase" in path for path in requested), requested
    expect(page.locator("#mallUserHandle")).to_have_text("Member Portal ↗")
    expect(page.locator(".mall-brand-minimal img")).to_have_attribute("src", "/logo-foundups.svg")
    expect(page.locator("a.mall-brand-ln")).to_have_attribute("href", "https://www.linkedin.com/company/foundups/")
    expect(page.locator('#mallTileField .mall-tile[data-foundup-id^="linkedin_"]')).to_have_count(0)
    materialize_public_cards(page,len(ordinary_catalog))
    for identifier in ('voteballots','trade','magadoom_001','kids_episodes'):
        expect(page.locator('#mallTileField .mall-tile[data-foundup-id="'+identifier+'"]')).to_have_count(1)

    # Desktop mouse hover-and-hold flips tile to reveal Outcome, Solution, Pain
    gotjunk_tile = page.locator('#mallTileField .mall-tile[data-foundup-id="gotjunk_001"]')
    gotjunk_tile.dispatch_event("pointerenter", {"pointerType": "mouse"})
    page.wait_for_timeout(720)
    expect(gotjunk_tile).to_have_class(re.compile(r"\bis-card-flipped\b"))
    expect(gotjunk_tile.locator(".mall-card-back")).to_have_count(1)
    for label in ("Outcome", "Solution", "Pain"):
        expect(gotjunk_tile.locator(".mall-tile-osp-kicker",has_text=label)).to_have_count(1)
    gotjunk_tile.dispatch_event("pointerleave", {"pointerType": "mouse"})
    expect(gotjunk_tile).not_to_have_class(re.compile(r"\bis-card-flipped\b"))

    # Non-video FoundUp quick-view on play.foundups.com routes Enter FoundUp through foundups.com Member Portal
    page.locator('#mallTileField .mall-tile[data-foundup-id="gotjunk_001"]').click()
    expect(page.locator("#foundupViewPlane")).to_have_class("foundup-view-plane open")
    portal_cta = page.locator("#foundupViewPlane .fv-primary-cta")
    expect(portal_cta).to_contain_text("Enter FoundUp · Member Portal")
    expect(portal_cta).to_have_attribute("href", "https://foundups.com/member/?enter=gotjunk_001")
    portal_cta.click()
    page.wait_for_url("https://foundups.com/?signin=required")
    assert json.loads(page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')"))["filters"] == {"enter": "gotjunk_001"}

    # Uninvited account on foundups.com stops at #inviteGate without consuming FoundUp entry return
    account = {"username": "fixture"}
    page.goto("https://foundups.com/member/", wait_until="domcontentloaded")
    expect(page.locator("#inviteGate")).to_be_visible()
    assert page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')")

    # Admitted member on foundups.com completes FoundUp entry handoff to /member/foundup.html?id=gotjunk_001
    account = {"username": "fixture", "inviteValidated": True}
    page.goto("https://foundups.com/member/", wait_until="domcontentloaded")
    page.wait_for_url("https://foundups.com/member/foundup.html?id=gotjunk_001")
    expect(page.locator(".entry-hero-name")).to_have_text("GotJunk")
    assert page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')") is None

    # Video player Enter FoundUp on play.foundups.com also passes through foundups.com Member Portal
    account = None
    page.goto("https://play.foundups.com/member/", wait_until="domcontentloaded")
    page.locator('#mallTileField .mall-tile[data-foundup-id="move2japan"]').click()
    floating = page.get_by_role("region", name="Floating video player")
    expect(floating).to_be_visible()
    floating.get_by_role("button", name="Enter FoundUp").click()
    page.wait_for_url("https://foundups.com/?signin=required")
    assert json.loads(page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')"))["filters"] == {"enter": "move2japan"}
    page.evaluate("sessionStorage.removeItem('pfmall_product_return_v1')")

    # Direct play.foundups.com/member/foundup.html?id=... also redirects through foundups.com Member Portal
    page.goto("https://play.foundups.com/member/foundup.html?id=autopost", wait_until="domcontentloaded")
    page.wait_for_url("https://foundups.com/?signin=required")
    page.evaluate("sessionStorage.removeItem('pfmall_product_return_v1')")

    # 2. Scoped ?foundup=hpc on foundups.com retains its member admission + sign-in return contract
    requested.clear()
    scoped = "https://foundups.com/member/?foundup=hpc"
    page.goto(scoped, wait_until="domcontentloaded")
    page.wait_for_url("https://foundups.com/?signin=required")
    assert page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')")
    assert not any(path.endswith("catalog.json") for path in requested)

    account = {"username": "fixture"}
    page.goto("https://foundups.com/member/", wait_until="domcontentloaded")
    expect(page.locator("#inviteGate")).to_be_visible()
    assert page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')")
    assert not any(path.endswith("catalog.json") for path in requested)

    account = {"username": "fixture", "inviteValidated": True}
    requested.clear()
    page.goto("https://foundups.com/member/", wait_until="domcontentloaded")
    page.wait_for_url(scoped)
    expect(page.get_by_role("dialog", name="WikiTube viewer")).to_be_visible()
    page.wait_for_function("mallVideoPlayer.getPlaybackSnapshot()?.state==='manual-play'")
    player_menu_action(page, 'play')
    expect_playing(page, 0)
    assert page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')") is None
    assert requested.count("/member/mall-public-video-catalog.json") == 1
    assert "/member/mall-video-catalog.json" not in requested
    page.goto("https://foundups.com/f/hpc", wait_until="domcontentloaded")
    expect(page.get_by_role("link", name="Browse Shorts")).to_have_attribute(
        "href", "https://hpc.foundups.com/"
    )
    verify_member_poster_grid(page)
    touch = browser.new_context(viewport={"width": 1100, "height": 800}, has_touch=True,
                                is_mobile=True, service_workers="block")
    touch.route("**/*", route_member)
    touch_page = touch.new_page()
    touch_page.goto("https://foundups.com/member/", wait_until="domcontentloaded")
    expect(touch_page.locator("#mallTileField")).to_have_attribute("data-layout", "rows")
    phone = browser.new_context(viewport={"width":390, "height":844}, has_touch=True,
                                is_mobile=True, service_workers="block", reduced_motion="reduce")
    phone.add_init_script(provider)
    phone.route("**/*", route_member)
    verify_member_phone(phone.new_page(), phone, browser_type.name == "chromium")
    browser.close()
    print(json.dumps({"member_sign_in_return": True, "uninvited_blocked": True,
                      "admitted_desktop_wikitube": True, "public_discovery_destination": True,
                      "member_wide_touch_rows": True}))


def verify_desktop(browser_type):
    """Current canonical three-view behavior, with the existing controlled provider."""
    browser = browser_type.launch()
    context = browser.new_context(viewport={"width":1440,"height":900}, service_workers="block")
    context.add_init_script(provider)
    context.route("**/*", route_local)
    page = context.new_page()
    page.set_default_timeout(8000)
    page.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
    player = page.get_by_role("dialog", name="WikiTube viewer")
    expect(player).to_be_visible()
    page.wait_for_function("mallVideoPlayer.getPlaybackSnapshot()?.state==='manual-play'")
    assert page.evaluate("!mallVideoPlayer.isTheater()&&!history.state?.pfmallScopedPlayer")
    player_menu_action(page, 'play')
    expect_playing(page, 0)
    rail = player.locator('.video-player-queue-rail')
    cards = rail.get_by_role('button')
    search = page.locator('.mall-member-search-dock:visible textarea')
    expect(cards).to_have_count(fixture_total)
    page.evaluate("window.originalFrame=document.querySelector('.video-player-stage iframe')")
    search.fill('theater topic')
    expect(cards).to_have_count(2)
    expect_playing(page, 0)
    search.press('Enter')
    expect_playing(page, 2)
    page.evaluate('window.fixturePlayback.finishCurrent()')
    expect_playing(page, 20)
    cards.first.press('Enter')
    expect_playing(page, 2)
    search.fill('no matching clip')
    search.press('Enter')
    expect(rail.get_by_role('status')).to_have_text('No videos match your search.')
    expect_playing(page, 2)
    search.fill('theater selection')
    search.press('Enter')
    expect_playing(page, 24)
    assert page.evaluate("originalFrame===document.querySelector('.video-player-stage iframe')")
    # Resize preserves the selected presentation and provider; it does not choose
    # a different product view. Explicit legacy Theater APIs are tested elsewhere.
    for size in [{'width':899,'height':844}, {'width':1440,'height':900}]:
        page.set_viewport_size(size)
        assert page.evaluate("mallVideoPlayer.isWikiTube()&&originalFrame===document.querySelector('.video-player-stage iframe')")
        expect_playing(page, 24)
    def content_view(view):
        page.locator('.mall-member-search-dock:visible .mall-search-plus').click()
        picker = page.locator('.mall-tile-type-picker[open]')
        picker.locator('[data-hud-view="' + view + '"]').click()
        expect(picker).not_to_be_visible()
    for _ in range(3):
        content_view('canvas')
        expect(page.locator('.video-player-canvas .fv-about-content')).to_be_visible()
        page.wait_for_function("mallVideoPlayer.getPlaybackSnapshot()?.state==='paused'")
        identity = page.evaluate("({context:mallVideoPlayer.getContentContext(),time:mallVideoPlayer.getPlaybackSnapshot().positionSeconds})")
        player_menu_action(page, 'fullscreen')
        assert page.evaluate("document.getElementById('videoPlayerFullscreen').classList.contains('video-player-full-video')&&mallVideoPlayer.getContentView()==='canvas'")
        player_menu_action(page, 'back')
        assert page.evaluate("mallVideoPlayer.isWikiTube()&&mallVideoPlayer.getContentView()==='canvas'")
        after = page.evaluate("({context:mallVideoPlayer.getContentContext(),time:mallVideoPlayer.getPlaybackSnapshot().positionSeconds})")
        assert after['context'] == identity['context'] and abs(after['time']-identity['time']) <= .2
        assert page.evaluate("originalFrame===document.querySelector('.video-player-stage iframe')")
        content_view('tv')
        expect_playing(page, 24)
    player_menu_action(page, 'return')
    expect(video(page, 0)).to_be_visible()
    assert page.evaluate("mallVideoPlayer.getCurrentIndex()===24&&mallVideoPlayer.getPlaybackSnapshot()?.state==='paused'")
    assert page.evaluate("mallStateRestore.getScopedPresentation()==='grid'")
    expect_hpc_banner_header(page)
    expect(page.locator('#videoScopeVoice')).to_have_attribute('href', 'https://vote.mtrout.com/contact')
    page.reload(wait_until='domcontentloaded')
    page.wait_for_function("document.documentElement.dataset.mallVideoLayout==='grid'")
    assert page.evaluate('!mallVideoPlayer.isOpen()')
    for size in [{'width':899,'height':844}, {'width':1440,'height':900}]:
        page.set_viewport_size(size)
        assert page.evaluate('!mallVideoPlayer.isOpen()')
    context.close()
    verify_explicit_legacy_scoped_filter(browser_type, browser)
    touch = browser.new_context(viewport={"width":1024,"height":768}, is_mobile=True, has_touch=True, service_workers="block")
    touch.add_init_script(provider)
    touch.route("**/*", route_local)
    phone = touch.new_page()
    phone.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
    expect(video(phone, 0)).to_be_visible()
    assert phone.evaluate('!mallVideoPlayer.isOpen()')
    browser.close()
    print(json.dumps({"canonical_desktop_wikitube": True, "explicit_play": True,
                      "filtered_queue_advance": True, "canvas_fullscreen_back_three_cycles": True,
                      "resize_kept_provider_and_presentation": True,
                      "persisted_mall_and_coarse_pointer_grid": True,
                      "provider": "CONTROLLED_MODEL", "physical_device": "UNEXECUTED"}, sort_keys=True))


def verify_explicit_legacy_scoped_filter(browser_type, browser):
    """Preserve scoped active-tile injection coverage, using explicit legacy APIs.

    Automatic viewport switching into Theater is no longer the product contract.
    This compatibility check keeps the distinct Mall and player query owners.
    """
    context = browser.new_context(viewport={"width":899,"height":844}, service_workers="block")
    context.add_init_script(provider)
    context.route("**/*", route_local)
    page = context.new_page()
    page.set_default_timeout(8000)
    try:
        page.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
        dock = page.locator('#videoScopePhoneDock')
        search = dock.locator('textarea')
        search.fill('fixture clip 25')
        search.press('Enter')
        expect(page.locator('.mall-tile[data-video-id]')).to_have_count(1)
        video(page, 25).click(position={"x":25,"y":90})
        expect_playing(page, 25)
        page.evaluate("window.legacyScopedFrame=document.querySelector('.video-player-stage iframe');mallTileField.setScopedTheater(true)")
        page.wait_for_function('mallVideoPlayer.isTheater()')
        search.fill('theater topic')
        search.press('Enter')
        expect_playing(page, 2)
        assert page.evaluate("mallTileField.getScopedPhoneQuery()==='fixture clip 25'&&mallVideoPlayer.getQueueQuery()==='theater topic'")
        page.evaluate('mallTileField.setScopedTheater(false)')
        page.wait_for_function('mallVideoPlayer.isFloating()')
        expect(video(page, 2)).to_have_attribute('aria-current', 'true')
        expect(page.locator('.mall-tile[data-video-id]')).to_have_count(2)
        assert page.evaluate("legacyScopedFrame===document.querySelector('.video-player-stage iframe')")
        page.locator('#videoPlayerFullscreen').get_by_role('button', name='Close player', exact=True).click()
        expect(page.locator('.mall-tile[data-video-id]')).to_have_count(1)
        expect(video(page, 25)).to_be_visible()
        assert page.evaluate("mallTileField.getScopedPhoneQuery()==='fixture clip 25'")
    finally:
        context.close()


def player_menu_action(page, action):
    """Use the current shared single-pointer alternative, keeping native input free."""
    if page.evaluate('window.mallVideoPlayer.isFloating()'):
        page.locator('#videoPlayerFullscreen .video-player-gesture-grip').click()
    else:
        page.locator('.mall-member-search-dock:visible .mall-search-plus').click()
    picker = page.locator('.mall-tile-type-picker[open]')
    if picker.count():
        picker.locator('[data-hud-options]').click()
    dialog = page.locator('.mall-member-search-options[open]').filter(has=page.locator('[data-video-commands]'))
    commands = dialog.locator('[data-video-commands]')
    if action in ('fullscreen', 'back'):
        dialog.locator('[data-hud-player="' + action + '"]').click()
        return
    if commands.is_visible() and not commands.evaluate('el=>el.open'):
        commands.locator('summary').click()
    dialog.locator('[data-player-action="' + action + '"]').click()


def app_gesture_target(page):
    selector = '.video-player-gesture-grip' if page.locator('#videoPlayerFullscreen .video-player-gesture-grip').is_visible() else '.video-player-top-bar'
    target = page.locator('#videoPlayerFullscreen ' + selector)
    expect(target).to_be_visible()
    return target


def dispatch_pinch(locator, start_dist, end_dist):
    locator.evaluate("""(el, [d0, d1]) => {
      for (const [type, dist] of [['touchstart', d0], ['touchmove', d1]]) {
        const ev = new Event(type, { bubbles: true, cancelable: true });
        Object.defineProperty(ev, 'touches', {
          value: [{ clientX: 60, clientY: 80 }, { clientX: 60 + dist, clientY: 80 }]
        });
        el.dispatchEvent(ev);
      }
      const end = new Event('touchend', { bubbles: true, cancelable: true });
      Object.defineProperty(end, 'touches', { value: [] });
      Object.defineProperty(end, 'changedTouches', { value: [{ clientX: 60 + d1, clientY: 80 }] });
      el.dispatchEvent(end);
    }""", [start_dist, end_dist])


def dispatch_swipe(locator, dx, dy=4):
    locator.evaluate("""(el, [dx, dy]) => {
      const start = new Event('touchstart', { bubbles: true, cancelable: true });
      Object.defineProperty(start, 'touches', { value: [{ clientX: 120, clientY: 60 }] });
      el.dispatchEvent(start);
      const move = new Event('touchmove', { bubbles: true, cancelable: true });
      Object.defineProperty(move, 'touches', { value: [{ clientX: 120 + dx, clientY: 60 + dy }] });
      el.dispatchEvent(move);
      const end = new Event('touchend', { bubbles: true, cancelable: true });
      Object.defineProperty(end, 'touches', { value: [] });
      Object.defineProperty(end, 'changedTouches', { value: [{ clientX: 120 + dx, clientY: 60 + dy }] });
      el.dispatchEvent(end);
    }""", [dx, dy])


def verify_phone_muted_autoplay_retry(browser_type):
    """Controlled browser-policy rejection, not a YouTube challenge bypass."""
    browser = browser_type.launch()
    try:
        for outcome in ("muted-allowed", "all-blocked", "provider-error"):
            context = browser.new_context(
                viewport={"width": 390, "height": 844}, is_mobile=True,
                has_touch=True, service_workers="block", reduced_motion="reduce"
            )
            try:
                context.add_init_script(provider)
                context.route("**/*", route_local)
                page = context.new_page()
                page.set_default_timeout(10000)
                page.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
                page.evaluate("""outcome => Object.assign(window.fixturePlayback, {
                    blockUnmuted: outcome === 'muted-allowed',
                    block: outcome === 'all-blocked',
                    error: outcome === 'provider-error' ? 150 : null,
                    // Isolate the app's play requests from the fixture's extra
                    // simulated iframe-URL autoplay attempt after READY.
                    suppressReadyAutoplay: true
                })""", outcome)
                tile_box = video(page, 0).bounding_box()
                assert tile_box["width"] >= 120 and tile_box["height"] >= 70, tile_box
                video(page, 0).tap(position={"x": 30, "y": 80})
                player = page.locator("#videoPlayerFullscreen")
                if outcome == "provider-error":
                    page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'embedding-disabled'")
                    assert page.evaluate("window.fixturePlayback.playAttempts") == 0
                    assert page.evaluate("window.fixturePlayback.mutes") == 0
                    assert page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().code") == 150
                    page.evaluate("window.fixturePlayback.forceAutoplayBlocked()")
                    assert page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().state") == "embedding-disabled"
                    continue
                if outcome == "all-blocked":
                    page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'autoplay-blocked'")
                    assert page.evaluate("window.fixturePlayback.playAttempts") == 2
                    assert page.evaluate("window.fixturePlayback.autoplayBlocks") == 2
                    assert page.evaluate("window.fixturePlayback.mutes") == 1
                    snapshot = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot()")
                    assert snapshot["queueHalted"] is True and snapshot["queueIndex"] == 0, snapshot
                    expect(player.get_by_role("button", name="Play video", exact=True)).not_to_be_visible()
                    page.locator('.mall-member-search-dock:visible .mall-search-plus').click()
                    expect(page.locator('.mall-member-search-options[open] [data-player-action="play"]')).to_be_enabled()
                    page.locator('.mall-member-search-options[open]').get_by_role('button', name='Close', exact=True).click()
                    page.wait_for_timeout(180)
                    assert page.evaluate("window.fixturePlayback.playAttempts") == 2
                    assert page.evaluate("window.fixturePlayback.loadedIds") == []
                    page.evaluate("window.fixturePlayback.block = false")
                    player_menu_action(page, 'play')
                    expect_playing(page, 0)
                    assert page.evaluate("window.fixturePlayback.created") == 1
                    continue

                expect_playing(page, 0)
                assert page.evaluate("window.fixturePlayback.playAttempts") == 2
                assert page.evaluate("window.fixturePlayback.autoplayBlocks") == 1
                assert page.evaluate("window.fixturePlayback.mutes") == 1
                assert page.evaluate("window.fixturePlayback.isMuted()") is True
                page.evaluate("window.fixturePlayback.forceAutoplayBlocked()")
                expect_playing(page, 0)
                assert page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().queueHalted") is False
                assert page.evaluate("window.fixturePlayback.playAttempts") == 2
                page.evaluate("window.retryFrame = document.querySelector('#videoPlayerFullscreen iframe')")
                top_y = player.bounding_box()["y"]
                wrapper = page.locator(".mall-tile-field-wrapper")
                clearance = wrapper.evaluate("""el => ({
                    actual: parseFloat(getComputedStyle(el).scrollPaddingTop),
                    expected: parseFloat(document.documentElement.style.getPropertyValue('--floating-player-clearance'))
                })""")
                assert clearance["expected"] > 0 and abs(clearance["actual"] - clearance["expected"]) <= 1, clearance
                wrapper.evaluate("el => el.scrollTop = 520")
                page.wait_for_function("document.querySelector('.mall-tile-field-wrapper').scrollTop > 0")
                lower_tile = video(page, 11)
                lower_tile.evaluate("el => el.scrollIntoView({block: 'start', behavior: 'instant'})")
                page.wait_for_function("""() => {
                    const tile = document.querySelector('#mallTileField .mall-tile[data-index="11"]');
                    const player = document.querySelector('#videoPlayerFullscreen');
                    return tile && tile.getBoundingClientRect().top >= player.getBoundingClientRect().bottom;
                }""")
                assert wrapper.evaluate("el => el.scrollTop") > 0
                assert abs(player.bounding_box()["y"] - top_y) <= 1
                lower_tile.tap(position={"x": 30, "y": 80})
                expect_playing(page, 11)
                page.evaluate("window.fixturePlayback.finishCurrent()")
                expect_playing(page, 12)
                assert page.evaluate("window.retryFrame === document.querySelector('#videoPlayerFullscreen iframe')")
                assert page.evaluate("window.fixturePlayback.created") == 1
                assert page.evaluate("window.fixturePlayback.autoplayBlocks") == 1

                player_menu_action(page, "hide")
                assert wrapper.evaluate("el => parseFloat(getComputedStyle(el).scrollPaddingTop)") == 0
                attempts = page.evaluate("window.fixturePlayback.playAttempts")
                page.evaluate("window.fixturePlayback.forceAutoplayBlocked()")
                assert page.evaluate("window.fixturePlayback.playAttempts") == attempts
                assert page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().state") == "paused"
                page.evaluate("window.mallVideoPlayer.close()")
                assert wrapper.evaluate("el => parseFloat(getComputedStyle(el).scrollPaddingTop)") == 0
                page.evaluate("window.fixturePlayback.forceAutoplayBlocked()")
                assert page.evaluate("window.fixturePlayback.playAttempts") == attempts
            finally:
                context.close()
    finally:
        browser.close()
    print(json.dumps({
        "engine": browser_type.name, "one_tap_390px_muted_retry": True,
        "blocked_retry_bounded": True, "provider_errors_unchanged": True,
        "floating_scroll_clearance": True, "physical_iPhone": "UNEXECUTED"
    }, sort_keys=True))


def verify_floating_and_wikitube_gestures(browser_type):
    browser = browser_type.launch()
    try:
        context = browser.new_context(
            viewport={"width": 375, "height": 812},
            is_mobile=True,
            has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
            service_workers="block",
            reduced_motion="reduce"
        )
        context.add_init_script(provider)
        context.route("**/*", route_local)
        page = context.new_page()
        page.set_default_timeout(10000)
        page.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
        page.evaluate("window.__pfmallWikiTubeSkipDelayMs = 40")

        # 1. 375px iPhone one-tap playback & top-anchored floating position
        tile0_box = video(page, 0).bounding_box()
        assert tile0_box["width"] >= 120 and tile0_box["height"] >= 70, tile0_box
        video(page, 0).tap(position={"x": 30, "y": 80})
        expect_playing(page, 0)
        player = page.locator("#videoPlayerFullscreen")
        expect(player).to_have_attribute("aria-label", "Floating video player")
        top_anchor_y = player.bounding_box()["y"]
        header_box = page.locator("#videoScopeHeader").bounding_box()
        assert top_anchor_y >= header_box["y"] + header_box["height"], (top_anchor_y, header_box)

        # 2. Grid scrolls freely beneath floating player; lower clicked tile opens at SAME top anchor
        wrapper = page.locator(".mall-tile-field-wrapper")
        wrapper.evaluate("el => el.scrollTop = 520")
        page.wait_for_function("document.querySelector('.mall-tile-field-wrapper').scrollTop >= 400")
        assert abs(player.bounding_box()["y"] - top_anchor_y) <= 1
        lower_tile = video(page, 11)
        lower_tile.scroll_into_view_if_needed()
        lower_tile_y = lower_tile.bounding_box()["y"]
        assert lower_tile_y > 150
        page.evaluate("window.floatingFrameRef = document.querySelector('#videoPlayerFullscreen iframe')")
        lower_tile.tap(position={"x": 30, "y": 80})
        expect_playing(page, 11)
        assert abs(player.bounding_box()["y"] - top_anchor_y) <= 1
        assert page.evaluate("window.floatingFrameRef === document.querySelector('#videoPlayerFullscreen iframe')")
        assert page.evaluate("window.fixturePlayback.created") == 1

        # 3. Hidden tuck must pause; restoring is visible and paused until explicit Play.
        dispatch_swipe(app_gesture_target(page), 95, 4)
        assert page.evaluate("window.mallVideoPlayer.isTucked() === true")
        handle = page.locator(".video-player-tuck-handle")
        expect(handle).to_be_visible()
        handle_box = handle.bounding_box()
        assert handle_box["x"] + handle_box["width"] >= 370, handle_box
        assert page.evaluate("document.documentElement.style.getPropertyValue('--floating-player-clearance')") == "0px"
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot().state === 'paused'")
        pos_tucked = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds")
        page.wait_for_timeout(160)
        assert abs(page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds") - pos_tucked) <= .02
        wrapper.evaluate("el => el.scrollTop = 200")
        assert page.evaluate("window.mallVideoPlayer.isTucked() === true && window.mallVideoPlayer.getPlaybackSnapshot().state === 'paused'")
        # Swipe-left on edge handle restores player
        dispatch_swipe(handle, -45, 2)
        assert page.evaluate("window.mallVideoPlayer.isTucked() === false")
        expect(handle).to_be_hidden()
        assert page.evaluate("window.floatingFrameRef === document.querySelector('#videoPlayerFullscreen iframe')")
        assert page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().state === 'paused'")
        player_menu_action(page, "play")
        expect_playing(page, 11)
        # Accessible Tuck button + tap on Restore handle
        player_menu_action(page, "hide")
        assert page.evaluate("window.mallVideoPlayer.isTucked() === true")
        expect(handle).to_be_visible()
        handle.tap()
        assert page.evaluate("window.mallVideoPlayer.isTucked() === false")
        assert page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().state === 'paused'")
        player_menu_action(page, "play")
        expect_playing(page, 11)

        # 4. Gesture disambiguation: tiny 2-finger jitter (<26px delta) must NOT trigger pinch
        dispatch_pinch(app_gesture_target(page), 45, 53)
        assert page.evaluate("window.mallVideoPlayer.isFloating() === true && window.mallVideoPlayer.isOpen() === true")
        page.wait_for_timeout(100)

        # 5. Autoplay-blocked truth + Pinch-out into WikiTube immediately attempts playback
        player_menu_action(page, "close")
        expect(player).to_be_hidden()
        page.evaluate("window.fixturePlayback.block = true")
        video(page, 1).tap(position={"x": 30, "y": 80})
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'autoplay-blocked'")
        expect(player.get_by_role("button", name="Play video", exact=True)).not_to_be_visible()
        page.evaluate("window.fixturePlayback.block = false")
        dispatch_pinch(app_gesture_target(page), 40, 105)
        expect(player).to_have_attribute("aria-label", "WikiTube viewer")
        expect_playing(page, 1)
        assert page.evaluate("window.mallVideoPlayer.getCurrentIndex()") == 1
        assert page.evaluate("window.mallVideoPlayer.getQueueLength()") == fixture_total

        # Horizontal swipe on WikiTube queue rail must NOT dismiss or exit WikiTube
        dispatch_swipe(player.locator(".video-player-queue-track"), -120, 3)
        assert page.evaluate("window.mallVideoPlayer.isWikiTube() === true")

        # The existing app collapse action returns to the actual Mall, retaining
        # the same provider paused. A deliberate same-video tile tap resumes it.
        page.evaluate("window.gestureReturnFrame = document.querySelector('#videoPlayerFullscreen iframe')")
        player_menu_action(page, "collapse")
        page.wait_for_function("window.mallVideoPlayer.isMallHidden() && window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'paused'")
        expect(player).to_be_hidden()
        assert page.evaluate("window.mallVideoPlayer.isOpen() && window.mallVideoPlayer.getCurrentIndex() === 1")
        assert page.evaluate("window.gestureReturnFrame === document.querySelector('#videoPlayerFullscreen iframe')")
        mall_position = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds")
        page.wait_for_timeout(130)
        assert abs(page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds") - mall_position) <= .02
        video(page, 1).tap(position={"x": 30, "y": 80})
        expect(player).to_have_attribute("aria-label", "Floating video player")
        expect_playing(page, 1)
        assert page.evaluate("!window.mallVideoPlayer.isMallHidden() && window.gestureReturnFrame === document.querySelector('#videoPlayerFullscreen iframe')")

        # Pinch-out back to WikiTube, then Pinch-in on WikiTube returns directly to grid
        dispatch_pinch(app_gesture_target(page), 40, 105)
        expect(player).to_have_attribute("aria-label", "WikiTube viewer")
        page.wait_for_timeout(100)
        dispatch_pinch(app_gesture_target(page), 120, 48)
        expect(player).to_be_hidden()
        assert page.evaluate("window.mallVideoPlayer.isOpen() === false")
        expect(player.locator("iframe")).to_have_count(0)

        # Pinch-in on Floating player closes to grid
        wrapper.evaluate("el => el.scrollTop = 0")
        video(page, 2).tap(position={"x": 30, "y": 80})
        expect_playing(page, 2)
        page.wait_for_timeout(100)
        dispatch_pinch(app_gesture_target(page), 120, 48)
        expect(player).to_be_hidden()

        # 6. WikiTube sequential auto-advance + bounded error skip & halt recovery (zero infinite loops)
        video(page, 0).tap(position={"x": 30, "y": 80})
        expect_playing(page, 0)
        player_menu_action(page, "expand")
        expect(player).to_have_attribute("aria-label", "WikiTube viewer")
        page.evaluate("window.wikitubeFrameRef = document.querySelector('#videoPlayerFullscreen iframe')")
        page.evaluate("window.fixturePlayback.finishCurrent()")
        expect_playing(page, 1)
        assert page.evaluate("window.wikitubeFrameRef === document.querySelector('#videoPlayerFullscreen iframe')")

        #Unavailable (100) at index 2 and Restricted (150) at index 3 skip cleanly to playable index 4
        page.evaluate("""() => {
          window.fixturePlayback.errorsByVideo = { HPC00000002: 100, HPC00000003: 150 };
        }""")
        page.evaluate("window.fixturePlayback.finishCurrent()")
        expect_playing(page, 4)
        failed = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().failedIndices")
        assert 2 in failed and 3 in failed, failed

        # All remaining videos failing halts cleanly after MAX_CONSECUTIVE_AUTO_SKIPS (5)
        page.evaluate("window.fixturePlayback.errorsByVideo = {}; window.fixturePlayback.error = 150;")
        page.evaluate("window.fixturePlayback.finishCurrent()")
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.queueHalted === true")
        halted_snap = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot()")
        assert halted_snap["state"] == "embedding-disabled" and halted_snap["queueIndex"] == 10, halted_snap
        expect(player.locator(".video-player-status")).to_contain_text("Queue stopped")

        # Autoplay-blocked in WikiTube halts immediately and offers the shared
        # menu's manual Play action (never auto-skips or restores app chrome).
        page.evaluate("window.fixturePlayback.error = null; window.fixturePlayback.block = true;")
        player.locator('.video-player-queue-item[data-index="12"]').tap()
        page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'autoplay-blocked'")
        blocked_snap = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot()")
        assert blocked_snap["queueIndex"] == 12 and blocked_snap["queueHalted"] is True, blocked_snap
        page.locator('.mall-member-search-dock:visible .mall-search-plus').click()
        menu = page.locator('.mall-member-search-options[open]')
        commands = menu.locator('[data-video-commands]')
        if not commands.evaluate('el=>el.open'):
            commands.locator('summary').click()
        resume = menu.locator('[data-player-action="play"]')
        expect(resume).to_be_visible()
        expect(resume).to_be_enabled()
        page.evaluate("window.fixturePlayback.block = false")
        resume.tap()
        expect_playing(page, 12)

        # Orientation rotation (portrait 375x812 -> landscape 844x390 -> portrait) keeps playback & stage >= 200px
        page.set_viewport_size({"width": 844, "height": 390})
        assert min(player.locator(".video-player-stage").bounding_box()["width"],
                   player.locator(".video-player-stage").bounding_box()["height"]) >= 200
        expect_playing(page, 12)
        page.set_viewport_size({"width": 375, "height": 812})
        player_menu_action(page, "close")
        expect(player).to_be_hidden()
    finally:
        browser.close()
    print(json.dumps({
        "engine": browser_type.name,
        "one_tap_375px_autoplay": True,
        "top_anchored_floating_scroll": True,
        "swipe_tuck_pauses_and_explicit_visible_restore": True,
        "wikitube_return_mall_paused_and_same_video_tap_resumes": True,
        "pinch_transitions_and_jitter_guard": True,
        "wikitube_sequential_and_bounded_recovery": True
    }, sort_keys=True))


def verify_filtered_player_and_admitted_entry(browser_type):
    """API integration state plus real entry bytes with mocked admission.

    Clerk/Firestore use the existing fixture helper; this is not a real sign-in
    or proof that YouTube recognizes an authenticated Google session. Normal
    TV tap/pinch is qualified separately; this adversarial API sequence keeps
    the Mall grid visible beside the player to preserve the filter/Escape cases.
    """
    records=json.loads((public/'member/mall-video-catalog.json').read_text(encoding='utf-8'))
    by_id={item['foundup_id']:item for item in records}
    account=None
    requested=[]
    browser=browser_type.launch()
    context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,
        has_touch=True,service_workers='block',reduced_motion='reduce')
    observed={}
    try:
        context.add_init_script(provider)
        context.add_init_script('window.IntersectionObserver=undefined')
        context.route('**/*',member_fixture_route(lambda:account,requested))
        page=context.new_page()
        page.set_default_timeout(7000)
        page.goto('https://play.foundups.com/member/',wait_until='domcontentloaded')
        field=page.locator('#mallTileField')
        player=page.locator('#videoPlayerFullscreen')
        expect(field.locator('.mall-tile')).to_have_count(6)
        materialize_public_cards(page,len(records))

        # Bounded public metadata quick-view must retain the admitted doorway
        # without describing the unfinished Vote application as a launched app.
        page.evaluate("window.mallPlanes.openFoundUpById('voteballots')")
        view=page.locator('#foundupViewPlane')
        expect(view.locator('a.fv-primary-cta')).not_to_contain_text('Open App')
        expect(view.locator('a.fv-primary-cta')).to_have_attribute('href','https://foundups.com/member/?enter=voteballots')
        page.evaluate('window.mallPlanes.closeView()')

        for identifier,canonical in [('undaodu',None),('antifafm','antifafm_001')]:
            page.evaluate("""async id=>{
              await window.mallTileField.searchCatalog('');
              const record=window.mallTileField.getCatalog().find(item=>item.foundup_id===id);
              if(!record?.video_pages?.catalog) throw new Error('Real bounded source metadata missing');
              const session=await window.mallDiscoveryPager.openVideos(record,'catalog');
              const queue=session.items.slice();session.close();
              if(queue.length!==6) throw new Error('Expected only one six-video page');
              window.mallVideoPlayer.open(id,queue,0,{floating:true,autoplay:true,
                returnFocusTo:document.querySelector('#mallTileField [data-foundup-id="'+id+'"]')});
            }""",identifier)
            first_video=by_id[identifier]['videos'][0]['video_id']
            try:
                page.wait_for_function("['playing','manual-play'].includes(window.mallVideoPlayer.getPlaybackSnapshot()?.state)")
                # Ordinary small source portraits currently cue for explicit Play;
                # this oracle qualifies entry identity and Escape, not one-tap.
                if page.evaluate('window.mallVideoPlayer.getPlaybackSnapshot().state')=='manual-play':
                    player.get_by_role('button',name='Play video',exact=True).tap()
                expect_playing_id(page,first_video)
            except Exception as exc:
                actual=page.evaluate("""() => {const p=document.querySelector('#videoPlayerFullscreen'),s=p?.querySelector('.video-player-stage'),f=s?.querySelector('iframe');return {snapshot:window.mallVideoPlayer.getPlaybackSnapshot(),current:window.mallVideoPlayer.getCurrentVideoId(),frame:f?.src,stage:s?.getBoundingClientRect().toJSON(),player:p?.getBoundingClientRect().toJSON(),trace:window.fixturePlayback}}""")
                raise AssertionError({'case':'initial public source playback fixture','id':identifier,'expected':first_video,'actual':actual}) from exc
            page.evaluate('window.filteredEntryFrame=document.querySelector("#videoPlayerFullscreen iframe")')
            page.evaluate('window.mallVideoPlayer.tuck()')
            page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state==='paused'")
            page.evaluate("window.mallTileField.searchCatalog('MAGADOOM')")
            assert page.evaluate("id=>!window.mallTileField.getCatalog().some(x=>(x.foundup_id||x.id)===id)",identifier)
            assert page.evaluate('window.mallVideoPlayer.isOpen()&&window.mallVideoPlayer.isTucked()')
            page.evaluate('window.mallVideoPlayer.openWikiTube()')
            expect(player).to_have_attribute('aria-label','WikiTube viewer')
            enter=player.locator('[data-action="enter"]')
            if canonical is None: expect(enter).to_be_hidden()
            else: expect(enter).to_be_visible()
            page.evaluate('window.mallVideoPlayer.collapseToFloating();window.mallVideoPlayer.openWikiTube();window.mallVideoPlayer.collapseToFloating()')
            assert page.evaluate('window.filteredEntryFrame===document.querySelector("#videoPlayerFullscreen iframe")')
            assert page.evaluate('window.mallVideoPlayer.getFoundUpId()')==identifier
            assert page.evaluate('window.mallVideoPlayer.getCurrentVideoId()')==first_video
            if canonical is None:
                expect(enter).to_be_hidden()
                page.wait_for_function("['playing','manual-play','paused'].includes(window.mallVideoPlayer.getPlaybackSnapshot()?.state)")
                if page.evaluate('window.mallVideoPlayer.getPlaybackSnapshot().state')!='playing':
                    player.get_by_role('button',name='Play video',exact=True).tap()
                expect_playing_id(page,first_video)
                other=field.locator('.mall-tile[data-foundup-id="magadoom_001"]')
                other.locator('.mall-card-flip').tap()
                expect(other.locator('.mall-card-back')).to_be_visible()
                before=page.evaluate('window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds')
                page.keyboard.press('Escape')
                expect(other.locator('.mall-card-back')).to_be_hidden()
                expect(other.locator('.mall-card-flip')).to_be_focused()
                assert page.evaluate('window.mallVideoPlayer.isOpen()&&window.filteredEntryFrame===document.querySelector("#videoPlayerFullscreen iframe")')
                page.wait_for_function('before=>window.mallVideoPlayer.getPlaybackSnapshot()?.state==="playing"&&window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds>before+.1',arg=before)
                page.keyboard.press('Escape')
                expect(player).to_be_hidden()
                observed['live_player_escape_closes_about_first_then_player']=True
            else:
                expect(enter).to_be_visible()
                enter.click()
                page.wait_for_url('https://foundups.com/?signin=required')
                stored=json.loads(page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')"))
                assert stored['filters']=={'enter':canonical}
                account={'username':'fixture','inviteValidated':True}
                page.goto('https://foundups.com/member/',wait_until='domcontentloaded')
                page.wait_for_url('https://foundups.com/member/foundup.html?id='+canonical)
                expect(page.locator('.entry-hero-name')).to_have_text(by_id[identifier].get('name') or by_id[identifier]['title'])
                expect(page.locator('.entry-not-found')).to_have_count(0)
                expect(page.locator('.entry-detail-row').filter(has_text='Target Route').locator('.entry-detail-value')).to_have_text('/f/'+canonical)
                assert page.evaluate("sessionStorage.getItem('pfmall_product_return_v1')") is None
                observed['filtered_alias_reaches_full_admitted_entry_title']=True
        observed['filtered_source_and_alias_keep_explicit_identity_across_modes']=True

        # The second alias and unfinished cards traverse the actual index gate
        # and real foundup.html; only account/provider services are fixtures.
        entries=[('science_swarm','science_swarm_hub'),('voteballots','voteballots'),
                 ('trade','trade'),('magadoom_001','magadoom_001')]
        for identifier,canonical in entries:
            page.goto('https://foundups.com/member/?enter='+canonical,wait_until='domcontentloaded')
            page.wait_for_url('https://foundups.com/member/foundup.html?id='+canonical)
            item=by_id[identifier]
            expect(page.locator('.entry-hero-name')).to_have_text(item.get('name') or item['title'])
            expect(page.locator('.entry-not-found')).to_have_count(0)
            expect(page.locator('.entry-detail-row').filter(has_text='Target Route').locator('.entry-detail-value')).to_have_text('/f/'+canonical)
            if identifier!='science_swarm':
                expect(page.locator('.entry-readiness-copy')).to_have_text(item['entry_copy'])
                expect(page.locator('.entry-readiness-label')).to_have_text('Discoverable Only')
                expect(page.get_by_role('link',name=re.compile('^Open App',re.I))).to_have_count(0)
                page.locator('#entryRedDog').click()
                expect(page.get_by_role('button',name=re.compile('^Open App',re.I))).to_have_count(0)
                expect(page.locator('#entryRecsBody')).not_to_contain_text('Open App')
                page.keyboard.press('Escape')
                expect(page.locator('#conciergeSheet')).not_to_have_class(re.compile(r'\bopen\b'))
        observed['second_alias_and_three_unfinished_admitted_entry_truth']=True
        # The admitted ordinary Mall uses the raw catalog; the source action
        # must use readiness there as well as in bounded public metadata.
        page.goto('https://foundups.com/member/',wait_until='domcontentloaded')
        expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()
        page.evaluate("window.mallPlanes.openFoundUpById('voteballots')")
        view=page.locator('#foundupViewPlane')
        expect(view.locator('a.fv-primary-cta')).to_contain_text('View project information')
        expect(view.locator('a.fv-primary-cta')).to_have_attribute('href',by_id['voteballots']['external_url'])
        expect(view.get_by_role('link',name=re.compile('^Open App',re.I))).to_have_count(0)
        observed['vote_quickview_metadata_and_admitted_raw_catalog_no_false_app']=True
    finally:
        context.close()
        browser.close()
    print(json.dumps({'engine':browser_type.name,'filtered_player_and_entry':observed,
        'account_and_provider':'existing controlled fixtures','real_signin':'UNEXECUTED',
        'physical_iPhone':'UNEXECUTED'},sort_keys=True))


def verify_hidden_playback_policy(browser_type):
    """Real shell + adversarial provider fixtures; no real/device playback claim.

    Geometry edits and document.hidden overrides below are explicitly synthetic
    inputs. Media-time advancement is supplied by the existing YT API fixture.
    """
    browser = browser_type.launch()
    context = browser.new_context(viewport={"width":390,"height":844},
        is_mobile=True, has_touch=True, service_workers="block", reduced_motion="reduce")
    observed = {}
    try:
        context.add_init_script(provider)
        context.route("**/*", route_local)
        page = context.new_page()
        page.set_default_timeout(6000)
        page.goto("https://hpc.foundups.com/member/", wait_until="domcontentloaded")
        player = page.locator("#videoPlayerFullscreen")
        video(page, 0).tap(position={"x":30,"y":80})
        expect_playing(page, 0)
        page.evaluate("window.policyFrame = document.querySelector('#videoPlayerFullscreen iframe')")

        def stable_paused():
            page.wait_for_function("window.mallVideoPlayer.getPlaybackSnapshot()?.state === 'paused'")
            before = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds")
            page.wait_for_timeout(130)
            after = page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().positionSeconds")
            assert abs(after-before) <= .02, (before,after)

        def manual_play(index):
            player_menu_action(page, "play")
            expect_playing(page,index)

        def visible_geometry():
            return page.evaluate("""() => {
              const p=document.querySelector('#videoPlayerFullscreen'),s=p.querySelector('.video-player-stage'),f=p.querySelector('iframe');
              const r=f.getBoundingClientRect(),v=Math.max(0,Math.min(r.right,innerWidth)-Math.max(r.left,0))*Math.max(0,Math.min(r.bottom,innerHeight)-Math.max(r.top,0));
              const overlap=[...p.querySelectorAll('.video-player-top-bar button,.video-player-top-bar a,.video-player-manual-play')].filter(e=>!e.hidden&&e.getClientRects().length).filter(e=>{const b=e.getBoundingClientRect();return Math.min(r.right,b.right)>Math.max(r.left,b.left)&&Math.min(r.bottom,b.bottom)>Math.max(r.top,b.top)});
              return {width:r.width,height:r.height,visibleRatio:v/(r.width*r.height),overlappingControls:overlap.length};
            }""")

        geometry=visible_geometry()
        assert min(geometry["width"],geometry["height"])>=200 and geometry["visibleRatio"]>.5,geometry
        assert geometry["overlappingControls"]==0,geometry
        observed["visible_iframe_and_external_controls"]=geometry

        # Reverses the old hidden-audio acceptance. Tuck does not destroy/reload.
        page.evaluate("window.mallVideoPlayer.tuck()")
        stable_paused()
        plays=page.evaluate("window.fixturePlayback.plays")
        page.evaluate("window.mallVideoPlayer.next()")
        page.wait_for_function("window.mallVideoPlayer.getCurrentIndex()===1")
        page.wait_for_timeout(70)
        assert page.evaluate("window.fixturePlayback.plays")==plays
        assert page.evaluate("window.fixturePlayback.cuedIds.at(-1)")==videos[1]["video_id"]
        assert page.evaluate("window.fixturePlayback.playedIds.includes('HPC00000001')") is False
        page.evaluate("window.fixturePlayback.finishCurrent();window.fixturePlayback.forceError(150)")
        page.wait_for_timeout(80)
        assert page.evaluate("window.mallVideoPlayer.getCurrentIndex()===1")
        assert page.evaluate("window.fixturePlayback.plays")==plays
        page.evaluate("window.fixturePlayback.forcePlaying()")
        stable_paused()
        plays=page.evaluate("window.fixturePlayback.plays")
        page.locator('.video-player-tuck-handle').tap()
        page.wait_for_timeout(100)
        stable_paused()
        assert page.evaluate("window.fixturePlayback.plays")==plays
        manual_play(1)
        assert page.evaluate("window.policyFrame===document.querySelector('#videoPlayerFullscreen iframe')")
        observed["tuck_cancels_hidden_play_and_queue_intent"]=True
        observed["restore_requires_visible_manual_play_same_iframe"]=True

        # Synthetic background wake-up cannot restart a hidden or restored page.
        page.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))")
        stable_paused()
        page.evaluate("window.fixturePlayback.forcePlaying()")
        stable_paused()
        plays=page.evaluate("window.fixturePlayback.plays")
        page.evaluate("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
        stable_paused()
        assert page.evaluate("window.fixturePlayback.plays")==plays
        manual_play(1)
        observed["synthetic_document_hidden_late_play_pause"]=True

        # Scripted starts require >=200 each dimension and strictly >half visible.
        # Ongoing playback may remain partially visible; only fully hidden pauses.
        for case,changes in [
            ("width199", "s.style.setProperty('min-width','0','important');s.style.setProperty('flex','0 0 auto','important');s.style.setProperty('width','199px','important')"),
            ("height199", "s.style.setProperty('min-height','0','important');s.style.setProperty('height','199px','important')"),
            ("half_visible", "p.style.setProperty('transform',`translateX(${innerWidth-r.left-r.width/2}px)`,'important')"),
            ("display_none", "p.style.setProperty('display','none','important')"),
            ("fully_offscreen", "p.style.setProperty('transform','translateX(200vw)','important')"),
        ]:
            page.evaluate("window.mallVideoPlayer.tuck();window.mallVideoPlayer.untuck()")
            stable_paused()
            page.evaluate("""() => { const p=document.querySelector('#videoPlayerFullscreen'),s=p.querySelector('.video-player-stage');window.policyOriginalStyles={p:p.style.cssText,s:s.style.cssText}; }""")
            page.evaluate("() => { const p=document.querySelector('#videoPlayerFullscreen'),s=p.querySelector('.video-player-stage'),r=s.getBoundingClientRect();p.style.setProperty('transition','none','important');"+changes+";window.dispatchEvent(new Event('resize')); }")
            page.wait_for_timeout(100)
            actual=visible_geometry()
            if case=="width199": assert actual["width"]<200,actual
            if case=="height199": assert actual["height"]<200,actual
            if case=="half_visible": assert 0<actual["visibleRatio"]<=.501,actual
            if case in ("display_none","fully_offscreen"): assert actual["visibleRatio"]==0 or actual["width"]==0,actual
            plays=page.evaluate("window.fixturePlayback.plays")
            player.locator('.video-player-manual-play').evaluate("el=>el.click()")
            page.wait_for_timeout(80)
            assert page.evaluate("window.fixturePlayback.plays")==plays,(case,actual)
            assert page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot().state")!="playing",(case,actual)
            page.evaluate("""() => { const p=document.querySelector('#videoPlayerFullscreen'),s=p.querySelector('.video-player-stage');p.style.cssText=window.policyOriginalStyles.p;s.style.cssText=window.policyOriginalStyles.s;window.dispatchEvent(new Event('resize')); }""")
            page.wait_for_timeout(100)
            manual_play(1)
            observed["synthetic_start_guard_"+case]=True

        # Real IntersectionObserver/resize observation of an offscreen stage.
        page.evaluate("document.querySelector('#videoPlayerFullscreen').style.setProperty('transform','translateX(200vw)','important');window.dispatchEvent(new Event('resize'))")
        stable_paused()
        page.evaluate("document.querySelector('#videoPlayerFullscreen').style.removeProperty('transform');window.dispatchEvent(new Event('resize'))")
        stable_paused()
        manual_play(1)
        observed["fully_offscreen_event_driven_pause"]=True

        # A provider refusal may have armed a delayed WikiTube skip before the
        # page becomes hidden. Backgrounding cancels that pending intention.
        player_menu_action(page, "expand")
        expect_playing(page,1)
        before_recovery=page.evaluate("""() => {
          window.__pfmallWikiTubeSkipDelayMs=250;
          window.fixturePlayback.forceError(150);
          const pending=window.mallVideoPlayer.getPlaybackSnapshot();
          const loaded=window.fixturePlayback.loadedIds.length;
          Object.defineProperty(document,'hidden',{value:true,configurable:true});
          document.dispatchEvent(new Event('visibilitychange'));
          return {pending,loaded};
        }""")
        assert before_recovery['pending']['state']=='embedding-disabled',before_recovery
        assert before_recovery['pending']['queueHalted'] is False,before_recovery
        stable_paused()
        page.wait_for_timeout(350)
        assert page.evaluate('window.mallVideoPlayer.getCurrentIndex()')==1
        assert page.evaluate('window.fixturePlayback.loadedIds.length')==before_recovery['loaded']
        page.evaluate('window.fixturePlayback.forceError(100);window.fixturePlayback.finishCurrent()')
        page.wait_for_timeout(300)
        assert page.evaluate('window.mallVideoPlayer.getCurrentIndex()')==1
        assert page.evaluate('window.fixturePlayback.loadedIds.length')==before_recovery['loaded']
        page.evaluate("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
        stable_paused()
        manual_play(1)
        player_menu_action(page, "collapse")
        page.wait_for_function("window.mallVideoPlayer.isMallHidden()")
        expect(player).to_be_hidden()
        stable_paused()
        assert page.evaluate("window.mallVideoPlayer.isOpen() && window.mallVideoPlayer.getCurrentIndex() === 1")
        assert page.evaluate("window.policyFrame === document.querySelector('#videoPlayerFullscreen iframe')")
        # Return is reversible rather than final Close. Use a real same-video
        # tile tap before testing explicit dismissal and a fresh held-READY open.
        video(page,1).tap(position={"x":30,"y":80})
        expect_playing(page,1)
        assert page.evaluate("!window.mallVideoPlayer.isMallHidden() && window.policyFrame === document.querySelector('#videoPlayerFullscreen iframe')")
        observed['synthetic_background_cancels_pending_wikitube_recovery']=True
        observed['late_hidden_wikitube_error_and_ended_do_not_advance']=True
        observed['mall_return_paused_retains_same_provider_and_tile_tap_resumes']=True

        # onReady and provider-autoplay can arrive after a user has tucked.
        player_menu_action(page, "close")
        page.evaluate("window.fixturePlayback.holdReady=true")
        video(page,2).tap(position={"x":30,"y":80})
        page.wait_for_function("window.fixturePlayback.created===2")
        page.evaluate("window.mallVideoPlayer.tuck();window.fixturePlayback.deliverReady()")
        stable_paused()
        page.locator('.video-player-tuck-handle').tap()
        stable_paused()
        manual_play(2)
        observed["late_ready_and_provider_autoplay_cannot_play_tucked"]=True

        # Stale callback delivery after dismissal may not recreate or navigate.
        player_menu_action(page, "close")
        events=page.evaluate("window.fixturePlayback.events.length")
        page.evaluate("window.fixturePlayback.forcePlaying();window.fixturePlayback.finishCurrent();window.fixturePlayback.forceError(150);window.fixturePlayback.deliverReady()")
        page.wait_for_timeout(120)
        expect(player).to_be_hidden()
        expect(player.locator('iframe')).to_have_count(0)
        assert page.evaluate("!window.mallVideoPlayer.isOpen()")
        assert page.evaluate("window.fixturePlayback.events.length")==events
        observed["dismissal_rejects_stale_provider_callbacks"]=True

        # Provider failures stay distinct; error150 is embedding refusal, not a
        # manufactured assertion that a bot/login challenge has been solved.
        page.evaluate("window.fixturePlayback.holdReady=false")
        errors={2:"configuration",5:"playback-error",100:"unavailable",
                101:"embedding-disabled",150:"embedding-disabled",
                153:"client-identification",999:"provider-unknown"}
        for code,state in errors.items():
            page.evaluate("code=>window.fixturePlayback.error=code",code)
            video(page,0).tap(position={"x":30,"y":80})
            page.wait_for_function("expected=>window.mallVideoPlayer.getPlaybackSnapshot()?.state===expected",arg=state)
            snapshot=page.evaluate("window.mallVideoPlayer.getPlaybackSnapshot()")
            assert snapshot["code"]==code,snapshot
            expect(player.locator('.video-player-source')).to_have_attribute('href',videos[0]['source_url'])
            player_menu_action(page, "close")
        observed['provider_error_classification']=errors
    finally:
        context.close()
        browser.close()
    print(json.dumps({"engine":browser_type.name,"player_policy":observed,
        "provider":"controlled YT API fixture","physical_iPhone":"UNEXECUTED"},sort_keys=True))


def verify_public_entry(browser_type):
    """Current public guest/CTA boundary; no live auth or provider requests."""
    browser=browser_type.launch()
    observed=[]
    try:
        for width,height in [(390,844),(414,896),(402,874),(1366,900)]:
            context,transport=offline_fixture_context(browser,viewport={'width':width,'height':height},
                is_mobile=width<760,has_touch=width<760,
                service_workers='block',reduced_motion='reduce')
            requested=[]
            def routes(route):
                requested.append(route.request.url)
                route_local(route)
            def private_requests(start):
                return [url for url in requested[start:] if 'clerk' in url or 'firebase' in url]
            def settled_guest_requests():
                # The first tile can paint before discovery posters, async
                # footer assets, and WebKit blob requests arrive. Measure the
                # disabled click only after the guest collection, images, and
                # intercepted requests have settled across animation frames.
                page.evaluate("""async () => {
                  await window.mallWelcomeMounted;
                  if (!document.documentElement.dataset.mallVideoScope) {
                    const deadline = Date.now() + 1500;
                    while (!document.getElementById('mallApprovedFooter') && Date.now() < deadline) {
                      await new Promise(resolve => setTimeout(resolve, 25));
                    }
                  }
                  const pendingImages = Array.from(document.images, img =>
                    img.complete ? Promise.resolve() : new Promise(resolve => {
                      const timer = setTimeout(resolve, 1500);
                      const done = () => { clearTimeout(timer); resolve(); };
                      img.addEventListener('load', done, { once: true });
                      img.addEventListener('error', done, { once: true });
                    })
                  );
                  await Promise.all(pendingImages);
                  await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                }""")
                page.wait_for_load_state('networkidle')
                stable = 0
                previous = len(requested)
                for _ in range(15):
                    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                    page.wait_for_load_state('networkidle')
                    current = len(requested)
                    if current == previous:
                        stable += 1
                        if stable >= 2:
                            break
                    else:
                        stable = 0
                        previous = current
                assert private_requests(guest_start)==[],private_requests(guest_start)
                return list(requested)
            try:
                context.add_init_script(provider)
                context.add_init_script('window.IntersectionObserver=undefined')
                context.route('**/*',routes)
                page=context.new_page();page.set_default_timeout(6000)
                page.goto('https://foundups.com/',wait_until='domcontentloaded')
                cta=page.locator('#playFoundupsCta')
                cta.scroll_into_view_if_needed()
                expect(cta).to_be_visible()
                expect(cta).to_have_attribute('href','https://play.foundups.com/')
                box=cta.bounding_box()
                assert box and box['width']>=44 and box['height']>=44,box
                assert 0<=box['x'] and box['x']+box['width']<=width,box
                expect(page.locator('#enterBtn')).to_have_count(1)
                guest_start=len(requested)
                cta.press('Enter')
                expect(page).to_have_url('https://play.foundups.com/member/')
                expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()
                expect(page.get_by_role('textbox',name='Search the Mall',exact=True)).to_be_visible()
                add=page.locator('.mall-search-add')
                expect(add).to_be_hidden();expect(add).to_be_disabled()
                expect(page.locator('.mall-grid-add-video')).to_have_count(0)
                assert private_requests(guest_start)==[],private_requests(guest_start)
                before=settled_guest_requests()
                add.evaluate("el=>el.dispatchEvent(new MouseEvent('click',{bubbles:true}))")
                expect(page.locator('#mallContributionReview')).to_have_count(0)
                assert page.evaluate('window.mallStateRestore.peekAdmissionIntent()') is None
                assert requested==before,requested
                assert page.url=='https://play.foundups.com/member/'
                if width<760:
                    guest_start=len(requested)
                    page.goto('https://play.foundups.com/member/?foundup=hpc',wait_until='domcontentloaded')
                    expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()
                    expect(page.locator('.mall-search-add')).to_be_hidden()
                    expect(page.locator('.mall-search-add')).to_be_disabled()
                    expect(page.locator('.mall-grid-add-video')).to_have_count(0)
                    before=settled_guest_requests()
                    page.locator('.mall-search-add').evaluate("el=>el.dispatchEvent(new MouseEvent('click',{bubbles:true}))")
                    expect(page.locator('#mallContributionReview')).to_have_count(0)
                    assert page.evaluate('window.mallStateRestore.peekAdmissionIntent()') is None
                    assert requested==before,requested
                    assert private_requests(guest_start)==[],private_requests(guest_start)
                    page.goto('https://hpc.foundups.com/member/',wait_until='domcontentloaded')
                    expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()
                    expect(page.locator('.mall-search-add')).to_be_enabled()
                    expect(page.get_by_role('button',name='Add Video to HPC',exact=True)).to_be_visible()
                    guest_start=len(requested)
                    page.goto('https://play.foundups.com/member/?enter=gotjunk_001',wait_until='domcontentloaded')
                    expect(page).to_have_url('https://play.foundups.com/member/foundup.html?id=gotjunk_001')
                    expect(page.locator('.entry-hero-name')).to_be_visible()
                    assert private_requests(guest_start)==[],private_requests(guest_start)
                    page.goto('https://play.foundups.com/member/?admission=resume',wait_until='domcontentloaded')
                    expect(page.locator('#inviteGate')).to_be_visible()
                    expect(page.locator('#mallTileField .mall-tile')).to_have_count(0)
                    assert page.url=='https://play.foundups.com/member/?admission=resume'
                    guest_start=len(requested)
                    preview='https://foundupscom--play-wave5-phone-20261127-fixture.web.app'
                    # A fulfilled redirect can bypass route interception. Stay hard
                    # offline and render the exact member document directly.
                    page.goto(preview+'/member/',wait_until='domcontentloaded')
                    expect(page).to_have_url(preview+'/member/')
                    expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()
                    expect(page.locator('.mall-search-add')).to_be_hidden()
                    expect(page.locator('.mall-search-add')).to_be_disabled()
                    assert private_requests(guest_start)==[],private_requests(guest_start)
                observed.append({'viewport':[width,height],'cta_box':box,
                    'mobile_touch':width<760,'hard_offline':True,
                    'transport':transport,
                    'keyboard_to_public_guest':True,'guest_auth_requests':0,
                    'guest_add_hidden_disabled_no_synthetic_effect':True,
                    'scoped_hpc_dedicated_hpc_detail_admission_preview':width<760})
                assert transport['websockets_blocked']==0,transport
            finally:
                context.close()
    finally:
        browser.close()
    print(json.dumps({'engine':browser_type.name,'public_entry':observed,
        'network':'local route fixtures; unmatched requests aborted','real_auth':'UNEXECUTED',
        'editor_authority':'UNEXECUTED','physical_iPhone':'UNEXECUTED'},sort_keys=True))


def public_navigation_catalog():
    paths, cards = [], []
    path = '/member/discovery/catalog.json'
    while path:
        assert path.startswith('/member/discovery/') and path not in paths, path
        data = json.loads((public / path.lstrip('/')).read_text(encoding='utf-8'))
        assert data['page'] == len(paths) and 0 < len(data['items']) <= 6, path
        paths.append(path)
        cards.extend(data['items'])
        path = data['next']
    assert len(cards) > 6 and len({card['foundup_id'] for card in cards}) == len(cards)
    return paths, cards


def public_browse_position(page):
    return page.evaluate("""() => {
      const field=document.querySelector('#mallTileField'), wrapper=field.parentElement;
      const dock=document.querySelector('.mall-member-search-dock');
      const overlay=dock.closest('.red-dog-anchor') || dock.querySelector('.mall-member-search-bar');
      const rect=overlay.getBoundingClientRect(), fieldRect=wrapper.getBoundingClientRect();
      const box=r=>({x:r.x,y:r.y,width:r.width,height:r.height});
      return {top:wrapper.scrollTop,max:wrapper.scrollHeight-wrapper.clientHeight,field:box(fieldRect),
        ids:[...field.querySelectorAll('.mall-tile')].map(tile=>tile.dataset.foundupId),
        selection:document.activeElement?.dataset.foundupId ?? null,
        dock:box(rect),dockPosition:getComputedStyle(overlay).position,
        cardsUnderDock:[...field.querySelectorAll('.mall-tile')].filter(tile=>{
          const card=tile.getBoundingClientRect();
          return Math.min(card.right,rect.right)>Math.max(card.left,rect.left) &&
            Math.min(card.bottom,rect.bottom,fieldRect.bottom)>Math.max(card.top,rect.top,fieldRect.top);
        }).length};
    }""")


def scroll_public_catalog(page, phone, touch, expected_ids):
    initial = public_browse_position(page)
    wrapper = initial['field']
    x = round(wrapper['x'] + wrapper['width'] * .5)
    y = round(wrapper['y'] + wrapper['height'] * .5)
    scrolls = []
    if phone and not touch:
        # Mobile WebKit exposes tap and keyboard input, but no wheel API.
        page.locator('#mallTileField .mall-tile').first.focus()
    else:
        page.mouse.move(x,y)
    for _ in range(len(expected_ids)):
        if scrolls and public_browse_position(page)['ids'] == expected_ids:
            break
        if touch:
            start = round(wrapper['y'] + wrapper['height'] * .72)
            end = round(wrapper['y'] + wrapper['height'] * .22)
            touch.send('Input.dispatchTouchEvent', {
                'type':'touchStart','touchPoints':[{'x':x,'y':start}],
            })
            for point in range(start-32,end,-32):
                touch.send('Input.dispatchTouchEvent', {
                    'type':'touchMove','touchPoints':[{'x':x,'y':point}],
                })
                page.wait_for_timeout(20)
            touch.send('Input.dispatchTouchEvent', {'type':'touchEnd','touchPoints':[]})
        elif phone:
            page.keyboard.press('PageDown')
        else:
            page.mouse.wheel(0,450)
        # Let the browser apply the input and intersection notification.
        page.wait_for_timeout(150)
        after = public_browse_position(page)
        scrolls.append({'top':after['top'],'range':after['max'],'cards':len(after['ids'])})
    final = public_browse_position(page)
    assert final['ids'] == expected_ids, {'initial':initial,'scrolls':scrolls,'final':final}
    expect(page.locator('.mall-video-grid-tail')).to_have_text('End of catalog')
    assert any(step['top'] > 0 for step in scrolls), scrolls
    assert final['dockPosition'] == 'fixed' and final['dock']['height'] <= 80, final
    assert abs(final['dock']['y'] - initial['dock']['y']) <= 1, {'initial':initial,'final':final}
    assert max(initial['cardsUnderDock'],final['cardsUnderDock']) > 0, {'initial':initial,'final':final}
    return {'first_cards':len(initial['ids']),'initial_scroll_range':initial['max'],
        'scrolls':scrolls,'final_cards':len(final['ids']),'dock':final['dock'],
        'cards_under_dock':[initial['cardsUnderDock'],final['cardsUnderDock']]}


def verify_public_navigation(browser_type, screenshot_dir=None):
    """Render current Play sources with a closed-network clean browser context."""
    paths, items = public_navigation_catalog()
    ids = [card['foundup_id'] for card in items]
    assert ids.count('hpc') == 1 and ids.count('voteballots') == 1
    poster_urls = {
        card.get('channel_avatar_url') or card.get('poster_url') for card in items
    }
    art = (public / 'logo-dog.png').read_bytes()
    play = 'https://play.foundups.com'
    targets = {'hpc':'https://hpc.foundups.com/','voteballots':play+'/member/?foundup=voteballots'}
    sizes = {'desktop':(1366,900),'iphone11':(414,896),'iphone12':(390,844),'iphone16pro':(402,874)}
    observed = []
    browser = browser_type.launch()
    try:
        for label, (width,height) in sizes.items():
            phone = label != 'desktop'
            context,transport = offline_fixture_context(browser,viewport={'width':width,'height':height},
                is_mobile=phone,has_touch=phone,service_workers='block',reduced_motion='reduce')
            documents, page_requests, auth_requests = [], [], []
            def routes(route):
                request = route.request
                url = urlsplit(request.url)
                if request.resource_type == 'document':
                    documents.append(request.url)
                if request.resource_type == 'image' and url.scheme == 'https' and request.url in poster_urls and url.hostname != 'play.foundups.com':
                    route.fulfill(status=200,content_type='image/png',body=art)
                    return
                if url.path in paths and url.hostname == 'play.foundups.com':
                    page_requests.append(url.path)
                if url.hostname and ('clerk' in url.hostname or 'firebase' in url.hostname):
                    auth_requests.append(request.url)
                route_local(route)
            try:
                context.add_init_script(provider)
                context.add_init_script("addEventListener('pageshow', event => { window.fixturePagePersisted = event.persisted; });")
                context.route('**/*',routes)
                page = context.new_page()
                page.set_default_timeout(6000)
                touch = context.new_cdp_session(page) if phone and browser_type.name == 'chromium' else None
                page.goto(play+'/',wait_until='domcontentloaded')
                expect(page).to_have_url(play+'/member/')
                field = page.locator('#mallTileField')
                expect(field.locator('.mall-tile').first).to_be_visible()
                expect(page.get_by_role('textbox',name='Search the Mall',exact=True)).to_be_visible()
                expect(page.locator('.mall-search-add')).to_be_hidden()
                expect(page.locator('.mall-search-add')).to_be_disabled()
                expect(page.locator('.mall-grid-add-video')).to_have_count(0)
                assert not auth_requests, auth_requests
                browse = scroll_public_catalog(page,phone,touch,ids)
                assert page_requests == paths, page_requests
                routes_seen = {}
                for identifier, target in targets.items():
                    card = field.locator(f'.mall-tile[data-foundup-id="{identifier}"]')
                    expect(card).to_have_count(1)
                    # Catalog paging above uses real input. Center the caller for
                    # this separate Back check even when its whole tile is already
                    # visible at scrollTop 0 in a browser's desktop layout.
                    card.evaluate("""async tile => {
                      tile.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
                      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
                    }""")
                    before = public_browse_position(page)
                    assert before['top'] > 0, before
                    if identifier == 'hpc' and screenshot_dir:
                        page.screenshot(path=screenshot_dir/f'{browser_type.name}-{label}-browse.png')
                    # Record what native activation actually leaves behind.
                    # Pointer focus and actionability scrolling can follow a screenshot.
                    card.evaluate("""tile => {
                      const key='public-navigation-fixture-click';
                      sessionStorage.removeItem(key);
                      tile.addEventListener('click', event => {
                        const wrapper=tile.closest('.mall-tile-field-wrapper');
                        sessionStorage.setItem(key, JSON.stringify({
                          id:tile.dataset.foundupId,top:wrapper.scrollTop,trusted:event.isTrusted,
                          box:tile.getBoundingClientRect().toJSON()
                        }));
                      }, {capture:true,once:true});
                    }""")
                    start = len(documents)
                    action = card.tap if phone else card.click
                    action(position={'x':20,'y':60})
                    expect(page.locator('html')).to_have_attribute('data-mall-video-scope',identifier)
                    expect(page.locator('#videoScopeHeader')).to_be_visible()
                    expect(page.locator('#mallTileField .mall-tile').first).to_be_attached()
                    assert documents[start] == target, documents[start:]
                    child = page.url
                    page.go_back(wait_until='domcontentloaded')
                    expect(page).to_have_url(play+'/member/')
                    expect(card).to_be_focused()
                    expect(page.get_by_role('textbox',name='Search the Mall',exact=True)).to_be_visible()
                    departure = page.evaluate("JSON.parse(sessionStorage.getItem('public-navigation-fixture-click'))")
                    assert departure and departure['id'] == identifier and departure['trusted'] and departure['top'] > 0, departure
                    navigation = page.evaluate("""() => ({
                      type:performance.getEntriesByType('navigation')[0]?.type,
                      persisted:window.fixturePagePersisted ?? null,
                      savedTop:history.state?.pfmallMallBrowse?.scrollTop ?? null
                    })""")
                    assert navigation['savedTop'] == departure['top'], {'departure':departure,'navigation':navigation}
                    # The root uses native proximity snapping. WebKit can settle
                    # a few CSS pixels away from the exact saved browser offset.
                    tolerance = 8
                    try:
                        page.wait_for_function("""([expected,tolerance]) =>
                            Math.abs(document.querySelector('#mallTileField').parentElement.scrollTop-expected) <= tolerance
                        """,arg=[departure['top'],tolerance],timeout=4000)
                    except Exception as error:
                        raise AssertionError({'scope':identifier,'before':before,'departure':departure,
                            'after':public_browse_position(page),'navigation':navigation}) from error
                    after = public_browse_position(page)
                    caller_box = card.bounding_box()
                    assert abs(caller_box['y']-departure['box']['y']) <= tolerance, {
                        'departure':departure,'caller':caller_box,'after':after,'navigation':navigation}
                    assert after['dock'] == before['dock'], {'before':before,'after':after}
                    if identifier == 'hpc' and screenshot_dir:
                        page.screenshot(path=screenshot_dir/f'{browser_type.name}-{label}-back.png')
                    routes_seen[identifier] = {'first_request':target,'child':child,
                        'before_top':before['top'],'departure':departure,'after_top':after['top'],
                        'selection':after['selection'],'navigation':navigation,'caller_box':caller_box}
                observed.append({'viewport':[width,height],'label':label,'browse':browse,
                    'input':'Chromium touch scroll' if touch else 'PageDown' if phone else 'browser wheel',
                    'routes':routes_seen,'root_catalog_requests':paths,'transport':transport})
            finally:
                context.close()
    finally:
        browser.close()
    source_files = [*paths,'/index.html','/member/index.html','/member/js/mall-tile-field.js',
        '/member/js/mall-video-projection.js','/member/js/mall-state-restore.js',
        '/member/css/mall-tile-field.css','/member/css/mall-video-projection.css']
    print(json.dumps({'engine':browser_type.name,'physical_iPhone':'UNEXECUTED','public_navigation':observed,
        'network':'closed-network source fixtures, neutral external poster replacement',
        'source_sha256':{path:hashlib.sha256((public/path.lstrip('/')).read_bytes()).hexdigest()
            for path in source_files}},sort_keys=True),flush=True)


def verify_public_discovery_cards(browser_type):
    """Card identity, accessible About, canonical entry and planning-only House.

    All destination documents are route fixtures, not live portal/plan checks.
    Synthetic hostile/missing metadata is never added to the catalog on disk.
    """
    records=json.loads((public/'member/mall-video-catalog.json').read_text(encoding='utf-8'))
    by_id={item['foundup_id']:item for item in records}
    approved={'voteballots','trade','magadoom_001'}
    assert len(records)==17 and approved<=by_id.keys()
    assert by_id['kids_episodes']['canonical_foundup_id']=='kids_episodes'
    assert not any(identifier.startswith('linkedin_') for identifier in by_id)
    for identifier in approved:
        item=by_id[identifier]
        assert item['canonical_foundup_id']==identifier
        assert item['lifecycle_stage']=='incubating' and item['launch_readiness']=='discoverable_only'
        assert item['videos']==[] and item['video_count']==0 and not item.get('entry_url')
    house=by_id['foundups_house_project']
    plan='https://github.com/FOUNDUPS/Foundups-Agent/blob/72a3182c70974f0523be91d5ce4bd32808d824bc/modules/foundups/docs/PFMALL_OPPORTUNITY_INSTANCE_MODEL.md'
    assert house['canonical_foundup_id'] is None and house['discovery_kind']=='candidate'
    assert house['lifecycle_stage']=='Specified' and house['launch_readiness']=='planning_only'
    assert house['public_plan_url']==plan and house['videos']==[]
    destinations=[]
    def routes(route):
        url=urlsplit(route.request.url)
        if url.hostname=='foundups.com' and url.path=='/member/' and url.query.startswith('enter='):
            destinations.append(route.request.url)
            route.fulfill(status=200,content_type='text/html',body='<h1>Member Portal destination fixture</h1>')
        elif route.request.url==plan:
            destinations.append(route.request.url)
            route.fulfill(status=200,content_type='text/html',body='<h1>Public plan destination fixture</h1>')
        else: route_local(route)
    browser=browser_type.launch()
    context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,
        has_touch=True,service_workers='block',reduced_motion='reduce')
    observed={}
    try:
        context.add_init_script(provider)
        context.add_init_script('window.IntersectionObserver=undefined')
        context.route('**/*',routes)
        page=context.new_page()
        page.set_default_timeout(6000)
        page.goto('https://play.foundups.com/member/',wait_until='domcontentloaded')
        field=page.locator('#mallTileField')
        expect(field.locator('.mall-tile')).to_have_count(6)
        materialize_public_cards(page,len(records))
        expect(field.locator('.mall-tile')).to_have_count(17)
        expect(field.locator('[data-catalog-kind="foundup"]')).to_have_count(14)
        expect(field.locator('[data-catalog-kind="source"]')).to_have_count(2)
        expect(field.locator('[data-catalog-kind="candidate"]')).to_have_count(1)
        expect(field.locator('[data-catalog-kind="source"] .mall-card-enter')).to_have_count(0)
        assert page.evaluate('window.fixturePlayback.created===0&&window.fixturePlayback.plays===0')
        expect(page.locator('.mall-brand-minimal img')).to_have_attribute('src','/logo-foundups.svg')
        expect(page.locator('a.mall-brand-ln')).to_have_attribute('href','https://www.linkedin.com/company/foundups/')

        # Native press-hold is retained on the single accessible About face.
        # These are synthetic gesture events, not physical touchscreen proof.
        held=field.locator('.mall-tile[data-foundup-id="move2japan"]')
        held.scroll_into_view_if_needed()
        held.evaluate("""el=>{const e=new Event('touchstart',{bubbles:true,cancelable:true});Object.defineProperty(e,'touches',{value:[{clientX:60,clientY:60}]});el.dispatchEvent(e)}""")
        expect(held).to_have_class(re.compile(r'\bis-card-flipped\b'))
        held.evaluate("""el=>{const e=new Event('touchend',{bubbles:true,cancelable:true});Object.defineProperty(e,'touches',{value:[]});el.dispatchEvent(e);el.dispatchEvent(new MouseEvent('click',{bubbles:true}))}""")
        expect(held.locator('.mall-card-back')).to_have_count(1)
        expect(held.locator('.mall-tile-osp-back')).to_have_count(0)
        for label in ('Outcome','Solution','Pain'):
            expect(held.locator('.mall-tile-osp-kicker',has_text=label)).to_have_count(1)
        assert page.evaluate('window.fixturePlayback.created===0&&window.fixturePlayback.plays===0')
        held.locator('.mall-card-flip-back').tap()
        expect(held.locator('.mall-card-front')).to_be_visible()
        held.evaluate("""el=>{const e=new Event('touchstart',{bubbles:true,cancelable:true});Object.defineProperty(e,'touches',{value:[{clientX:60,clientY:60}]});el.dispatchEvent(e);el.dispatchEvent(new Event('touchcancel',{bubbles:true}))}""")
        page.wait_for_timeout(520)
        expect(held.locator('.mall-card-front')).to_be_visible()
        observed['native_touch_hold_osp_single_face_cancel_no_play']=True

        def card(identifier): return field.locator('.mall-tile[data-foundup-id="'+identifier+'"]')
        def assert_front(tile):
            expect(tile.locator('.mall-card-front')).to_be_visible()
            expect(tile.locator('.mall-card-back')).to_be_hidden()
            assert tile.locator('.mall-card-back').evaluate('el=>el.inert')
            assert not tile.locator('.mall-card-front').evaluate('el=>el.inert')
            expect(tile.locator('.mall-card-flip')).to_have_attribute('aria-expanded','false')
        for identifier in sorted(approved):
            tile=card(identifier)
            assert_front(tile)
            flip=tile.locator('.mall-card-flip')
            flip.press('Enter')
            back=tile.locator('.mall-card-back')
            expect(back).to_be_visible()
            expect(tile.locator('.mall-card-flip-back')).to_be_focused()
            assert tile.locator('.mall-card-front').evaluate('el=>el.inert')
            expect(flip).to_have_attribute('aria-expanded','true')
            assert flip.get_attribute('aria-controls')==back.get_attribute('id')
            expect(back.locator('.mall-card-stage')).to_contain_text('incubating')
            expect(back.locator('.mall-card-stage')).to_contain_text('discoverable only')
            expect(back).to_contain_text(by_id[identifier]['entry_copy'])
            expect(back.locator('.mall-card-enter')).to_have_attribute('data-canonical-foundup-id',identifier)
            # Hidden front and flipped tile border must never bubble into play.
            tile.evaluate("el=>{el.focus();el.dispatchEvent(new MouseEvent('click',{bubbles:true}));}")
            page.keyboard.press('Enter')
            expect(back).to_be_visible()
            page.keyboard.press('Escape')
            assert_front(tile)
            expect(flip).to_be_focused()
            # WebKit does not mark programmatic focus following our synthetic
            # border-focus probe as keyboard-visible. Establish real Tab input;
            # do not change native keyboard preferences or fake the CSS state.
            page.keyboard.press('Tab')
            page.keyboard.press('Shift+Tab')
            expect(flip).to_be_focused()
            assert flip.evaluate("el=>el.matches(':focus-visible')")
            assert flip.bounding_box()['width']>=44 and flip.bounding_box()['height']>=44
            flip.press('Space')
            expect(back).to_be_visible()
            assert tile.locator('.mall-card-flip-back').bounding_box()['height']>=44
            tile.locator('.mall-card-flip-back').tap()
            assert_front(tile)
            expect(flip).to_be_focused()
        assert page.evaluate('window.fixturePlayback.created===0&&window.fixturePlayback.plays===0')
        observed['approved_three_about_keyboard_touch_escape_no_play']=True

        # House is a project plan, with no fake join, listing, or portal doorway.
        tile=card('foundups_house_project')
        for activation in ('tap','Enter','Space'):
            if activation=='tap': tile.tap(position={'x':15,'y':20})
            else: tile.focus();page.keyboard.press(activation)
            back=tile.locator('.mall-card-back')
            expect(back).to_be_visible()
            expect(back.locator('.mall-card-kind')).to_contain_text('canonical registration unverified')
            expect(back.locator('.mall-card-stage')).to_contain_text('Specified')
            expect(back.locator('.mall-card-stage')).to_contain_text('planning only')
            expect(back.locator('.mall-card-enter')).to_have_count(0)
            expect(back.get_by_role('button',name=re.compile('Join',re.I))).to_have_count(0)
            expect(back.locator('.mall-card-plan')).to_have_attribute('href',plan)
            page.keyboard.press('Escape')
            assert_front(tile)
        tile.locator('.mall-card-flip').tap()
        link=tile.locator('.mall-card-plan')
        expect(link).to_have_attribute('target','_blank')
        assert {'noopener','noreferrer'}<=set(link.get_attribute('rel').split())
        with page.expect_popup() as event: link.click()
        popup=event.value
        try:
            popup.wait_for_load_state('domcontentloaded')
            assert popup.url==plan and popup.evaluate('window.opener===null')
        finally: popup.close()
        page.keyboard.press('Escape')
        assert page.url=='https://play.foundups.com/member/'
        assert page.evaluate('window.fixturePlayback.created===0&&window.fixturePlayback.plays===0')
        observed['house_planning_only_portrait_keys_and_pinned_plan_fixture']=True

        # Quick-view and player cannot fabricate a FoundUp doorway for a source.
        page.evaluate("window.mallPlanes.openFoundUpById('undaodu')")
        view=page.locator('#foundupViewPlane')
        expect(view.locator('a[href*="?enter="]')).to_have_count(0)
        expect(view).to_contain_text('not a separate FoundUp')
        page.evaluate('window.mallPlanes.closeView()')
        page.evaluate("window.mallPlanes.openFoundUpById('foundups_house_project')")
        expect(view.locator('a[href*="?enter="]')).to_have_count(0)
        expect(view).to_contain_text('Join / submissions are not available')
        expect(view.locator('a.fv-primary-cta')).to_have_attribute('href',plan)
        page.evaluate('window.mallPlanes.closeView()')
        page.evaluate('records=>window.mallTileField.updateCatalog(records)',[by_id['undaodu']])
        field.locator('.mall-tile').first.tap(position={'x':15,'y':20})
        expect(page.locator('#videoPlayerFullscreen')).to_be_visible()
        expect(page.locator('#videoPlayerFullscreen [data-action="enter"]')).to_be_hidden()
        page.locator('#videoPlayerFullscreen').get_by_role('button',name='Close player',exact=True).tap()
        observed['source_quickview_and_player_have_no_canonical_entry']=True

        # Real browser navigations, each fulfilled with an explicit local fixture.
        for identifier,canonical in [('antifafm','antifafm_001'),('science_swarm','science_swarm_hub')]:
            page.evaluate('records=>window.mallTileField.updateCatalog(records)',[by_id[identifier]])
            tile=field.locator('.mall-tile')
            tile.locator('.mall-card-flip').tap()
            tile.locator('.mall-card-enter').click()
            expect(page).to_have_url('https://foundups.com/member/?enter='+canonical)
            expect(page.get_by_role('heading')).to_have_text('Member Portal destination fixture')
            page.go_back(wait_until='domcontentloaded')
            expect(page).to_have_url('https://play.foundups.com/member/')
            expect(field.locator('.mall-tile').first).to_be_visible()
        observed['canonical_alias_member_portal_navigation_and_browser_back']=True

        # Hostile/missing copy must remain text, with truthful fallback labels.
        hostile=deepcopy(house)
        hostile.update(foundup_id='metadata_fixture',title='<img src=x onerror="window.fixtureInjected=1">',
            tagline='<script>window.fixtureInjected=2</script>',description='<svg onload="window.fixtureInjected=3">',
            entry_copy='A & B <button>Join</button>',public_plan_url='javascript:alert(1)')
        page.evaluate('records=>window.mallTileField.updateCatalog(records)',[hostile])
        tile=field.locator('.mall-tile')
        tile.locator('.mall-card-flip').tap()
        expect(tile.locator('h3')).to_have_text(hostile['title'])
        expect(tile.locator('.mall-card-pitch')).to_contain_text(hostile['tagline'])
        expect(tile.locator('img,script,svg')).to_have_count(0)
        expect(tile.locator('.mall-card-plan,.mall-card-enter')).to_have_count(0)
        assert page.evaluate('window.fixtureInjected===undefined')
        missing=deepcopy(hostile)
        missing.update(tagline='',one_sentence_pitch='',description='')
        page.evaluate('records=>window.mallTileField.updateCatalog(records)',[missing])
        tile=field.locator('.mall-tile')
        tile.locator('.mall-card-flip').tap()
        expect(tile.locator('.mall-card-pitch')).to_contain_text('No public pitch provided.')
        expect(tile.locator('.mall-card-back')).to_contain_text('No public description provided.')
        observed['escaped_metadata_missing_copy_and_unapproved_plan_url']=True

        # Legacy player-absent rendering retains canonical alias admission only.
        page.evaluate('records=>{window.mallVideoPlayer=null;window.mallTileField.updateCatalog(records)}',
            [by_id['antifafm'],by_id['undaodu'],house])
        expect(card('antifafm').locator('.mall-tile-enter')).to_have_count(1)
        expect(card('undaodu').locator('.mall-tile-enter,.mall-card-enter')).to_have_count(0)
        tile=card('foundups_house_project')
        tile.focus();page.keyboard.press('Enter')
        expect(tile.locator('.mall-card-back')).to_be_visible()
        page.keyboard.press('Escape')
        tile.focus();page.keyboard.press('Space')
        expect(tile.locator('.mall-card-back')).to_be_visible()
        page.keyboard.press('Escape')
        card('antifafm').locator('.mall-tile-enter').click()
        expect(page).to_have_url('https://foundups.com/member/?enter=antifafm_001')
        observed['legacy_source_and_house_guards_and_alias_entry']=True
        # Separate fine-pointer context preserves native hover without stealing
        # focus; the mobile context above does not stand in for mouse policy.
        desktop=browser.new_context(viewport={'width':1366,'height':900},service_workers='block',reduced_motion='reduce')
        try:
            desktop.add_init_script(provider)
            desktop.add_init_script('window.IntersectionObserver=undefined')
            desktop.route('**/*',routes)
            d=desktop.new_page();d.set_default_timeout(6000)
            d.goto('https://play.foundups.com/member/',wait_until='domcontentloaded')
            materialize_public_cards(d,len(records))
            hovered=d.locator('#mallTileField .mall-tile[data-foundup-id="gotjunk_001"]')
            hovered.scroll_into_view_if_needed()
            d.locator('body').evaluate('el=>{el.tabIndex=-1;el.focus();window.hoverFocusBefore=document.activeElement}')
            hovered.dispatch_event('pointerenter',{'pointerType':'mouse'})
            expect(hovered).to_have_class(re.compile(r'\bis-card-flipped\b'))
            assert d.evaluate('document.activeElement===window.hoverFocusBefore')
            expect(hovered.locator('.mall-card-back')).to_have_count(1)
            for label in ('Outcome','Solution','Pain'):
                expect(hovered.locator('.mall-tile-osp-kicker',has_text=label)).to_have_count(1)
            hovered.dispatch_event('pointerleave',{'pointerType':'mouse'})
            expect(hovered.locator('.mall-card-front')).to_be_visible()
            assert d.evaluate('window.fixturePlayback.created===0&&window.fixturePlayback.plays===0')
        finally: desktop.close()
        observed['native_desktop_hover_osp_no_focus_theft']=True
    finally:
        context.close()
        browser.close()
    print(json.dumps({'engine':browser_type.name,'discovery_cards':observed,
        'catalog_records':17,'canonical_foundups':14,'sources':2,'project_candidates':1,
        'destinations':destinations,'live_destinations_verified':False,'physical_iPhone':'UNEXECUTED'},sort_keys=True))


def verify_public_entity_slice(browser_type):
    """Mixed public catalog + synthetic144 capacity; no FoundUp-count claim.

    Reuses route_local/provider. This selection does not run the focused
    player-policy suite or qualify real provider/account/physical-device behavior.
    """
    real = json.loads((public / "member/mall-video-catalog.json").read_text(encoding="utf-8"))
    expected_ids = {item["foundup_id"] for item in real}
    assert len(real) == len(expected_ids) == 17
    expected_kinds={item['foundup_id']:('foundup' if item.get('canonical_foundup_id') else
        'candidate' if item.get('discovery_kind')=='candidate' else 'source') for item in real}
    assert list(expected_kinds.values()).count('foundup')==14
    assert list(expected_kinds.values()).count('source')==2
    assert list(expected_kinds.values()).count('candidate')==1
    requested_images = []
    capacity_diagnostics = []

    def route_entity(route):
        url = urlsplit(route.request.url)
        if url.hostname == "play.foundups.com" and url.path.startswith("/__entity_fixture__/"):
            requested_images.append(url.path)
            route.fulfill(status=200, content_type="image/svg+xml", body="<svg xmlns='http://www.w3.org/2000/svg' width='32' height='48'><rect width='32' height='48' fill='#a11f38'/></svg>")
        else:
            route_local(route)

    browser = browser_type.launch()
    try:
        for disable_io in (False, True):
            context = browser.new_context(viewport={"width":390,"height":844},
                is_mobile=True,has_touch=True,service_workers="block",reduced_motion="reduce")
            try:
                context.add_init_script(provider)
                if disable_io:
                    context.add_init_script("window.IntersectionObserver = undefined")
                context.route("**/*", route_entity)
                page = context.new_page()
                page.set_default_timeout(7000)
                page.goto("https://play.foundups.com/member/",wait_until="domcontentloaded")
                field = page.locator("#mallTileField")
                expect(field).to_have_class(re.compile(r"mall-entity-portrait-grid"))
                expect(field.locator(".mall-tile").first).to_be_visible()
                if disable_io:
                    expect(field.locator(".mall-tile")).to_have_count(6)
                    page.get_by_role("button",name="Load more cards",exact=True).click()
                    expect(field.locator(".mall-tile")).to_have_count(12)
                for _ in range(4):
                    count = field.locator(".mall-tile").count()
                    if count == len(real): break
                    if disable_io:
                        page.get_by_role("button",name="Load more cards",exact=True).click()
                        page.wait_for_function("n=>document.querySelectorAll('#mallTileField .mall-tile').length>n",arg=count)
                    else:
                        maximum=field.evaluate('el=>el.parentElement.scrollHeight-el.parentElement.clientHeight')
                        if maximum<=1:
                            # Six initial metadata cards may not fill a tall
                            # viewport. Explicit More makes scrolling possible;
                            # an idle intersection must not drain remote pages.
                            page.get_by_role('button',name='Load more cards',exact=True).click()
                        else:
                            field.evaluate("el=>{el.parentElement.scrollTop=el.parentElement.scrollHeight}")
                        page.wait_for_function("n=>document.querySelectorAll('#mallTileField .mall-tile').length>n",arg=count)
                actual = field.locator(".mall-tile").evaluate_all("els=>els.map(x=>({id:x.dataset.foundupId,type:x.dataset.tileType,name:x.querySelector('.mall-tile-name').textContent.trim()}))")
                assert len(actual) == len({x["id"] for x in actual}) == 17
                assert {x["id"] for x in actual} == expected_ids
                assert all(x["type"] == expected_kinds[x['id']] for x in actual)
                names = {x["foundup_id"]:x.get("name",x.get("title","")) for x in real}
                assert all(x["name"] == names[x["id"]] for x in actual)
                for width,height in ((320,700),(390,844),(844,390),(1366,900)):
                    page.set_viewport_size({"width":width,"height":height})
                    geometry=field.evaluate("el=>{const r=el.querySelector('.mall-tile').getBoundingClientRect();return {ratio:r.width/r.height,centered:[...el.querySelectorAll('.mall-tile-name')].every(x=>getComputedStyle(x).textAlign==='center'),overflow:document.documentElement.scrollWidth>innerWidth+1}}")
                    assert abs(geometry["ratio"]-9/16)<.03 and geometry["centered"] and not geometry["overflow"],geometry
                page.set_viewport_size({"width":390,"height":844})
                assert page.evaluate("window.mallTileField.setLayoutMode('rows')===false")
                page.evaluate("window.mallTileField.searchCatalog('GotJunk')")
                expect(field.locator(".mall-tile")).to_have_count(1)
                field.locator(".mall-tile").click()
                expect(page.locator("#foundupViewPlane .fv-primary-cta")).to_have_attribute("href","https://foundups.com/member/?enter=gotjunk_001")
                page.evaluate("window.mallPlanes.closeView();window.mallTileField.searchCatalog('')")
                if not disable_io: continue
                expect(field.locator(".mall-tile")).to_have_count(6)

                # API integration: keep the ordinary entity field behind one
                # real bounded queue. Normal selected-TV append is separate.
                page.evaluate("""async()=>{
                  const record=window.mallTileField.getCatalog().find(x=>x.foundup_id==='move2japan');
                  const session=await window.mallDiscoveryPager.openVideos(record,'catalog');
                  const queue=session.items.slice();session.close();
                  window.mallVideoPlayer.open(record.foundup_id,queue,0,{floating:true,autoplay:true});
                }""")
                player=page.get_by_role("region",name="Floating video player",exact=True)
                expect(player).to_be_visible()
                page.evaluate("window.entityAppendFrame=document.querySelector('#videoPlayerFullscreen iframe')")
                page.get_by_role("button",name="Load more cards",exact=True).click()
                assert page.evaluate("window.mallVideoPlayer.isOpen()&&window.entityAppendFrame===document.querySelector('#videoPlayerFullscreen iframe')")
                player.get_by_role("button",name="Close player",exact=True).click()

                # Explicitly synthetic local-image capacity input, not new FoundUps.
                template=deepcopy(next(x for x in real if x["foundup_id"]=="gotjunk_001"))
                capacity=[]
                for i in range(144):
                    item=deepcopy(template)
                    item.update(foundup_id=f"capacity_fixture_{i:03}",canonical_foundup_id=f"capacity_fixture_{i:03}",title=f"Capacity fixture {i:03}",name=f"Capacity fixture {i:03}",
                        videos=[],video_count=0,true_video_count=0,channel_avatar_url=f"/__entity_fixture__/{i:03}.svg",poster_url=f"/__entity_fixture__/{i:03}.svg")
                    capacity.append(item)
                capacity[-1].update(videos=[deepcopy(videos[0])],video_count=1,true_video_count=1)
                page.evaluate("records=>{window.entityCapacityFixture=records;window.mallTileField.updateCatalog(records)}",capacity)
                expect(field.locator(".mall-tile")).to_have_count(6)
                assert "/__entity_fixture__/143.svg" not in requested_images
                materialize_public_cards(page,144)
                expect(field.locator('.mall-tile[data-index="143"]')).to_have_count(1)
                field.evaluate("el=>{el.parentElement.scrollTop=el.parentElement.scrollHeight-el.parentElement.clientHeight-120}")
                page.wait_for_function("document.querySelector('#mallTileField').parentElement.scrollTop>1000")
                saved_state=page.evaluate("()=>{window.mallStateRestore.save();return window.mallStateRestore.peek()}")
                saved=saved_state['scrollTop']
                before_restore=page.evaluate("""()=>{const f=document.querySelector('#mallTileField'),w=f.parentElement,s=getComputedStyle(w);return {top:w.scrollTop,max:w.scrollHeight-w.clientHeight,height:w.clientHeight,dom:f.querySelectorAll('.mall-tile').length,loaded:window.mallTileField.getLoadedCatalog().length,scope:window.mallTileField.getFieldScope(),expanded:window.mallTileField.isExpanded(),activeVideo:window.mallTileField.getActiveVideo(),snap:s.scrollSnapType,behavior:s.scrollBehavior,paddingTop:s.paddingTop,scrollPaddingTop:s.scrollPaddingTop,clearance:document.documentElement.style.getPropertyValue('--floating-player-clearance'),wrapper:w.getBoundingClientRect().toJSON(),header:document.querySelector('.mall-header')?.getBoundingClientRect().toJSON()}}""")
                assert saved>1000,saved
                # Model initialization's same-stack catalog -> restore order;
                # yielding here lets the already-bound autosave replace saved state.
                reset = page.evaluate("()=>{window.mallTileField.updateCatalog(window.entityCapacityFixture);const count=document.querySelectorAll('#mallTileField .mall-tile').length;return {count,restored:window.mallStateRestore.restore()}}")
                assert reset["count"] == 6 and reset["restored"], reset
                try:
                    page.wait_for_function("top=>Math.abs(document.querySelector('#mallTileField').parentElement.scrollTop-top)<=2",arg=saved)
                except Exception as exc:
                    actual=page.evaluate("""()=>{const f=document.querySelector('#mallTileField'),w=f.parentElement,s=getComputedStyle(w);return {top:w.scrollTop,max:w.scrollHeight-w.clientHeight,height:w.clientHeight,dom:f.querySelectorAll('.mall-tile').length,loaded:window.mallTileField.getLoadedCatalog().length,catalog:window.mallTileField.getCatalog().length,scope:window.mallTileField.getFieldScope(),expanded:window.mallTileField.isExpanded(),activeVideo:window.mallTileField.getActiveVideo(),snap:s.scrollSnapType,behavior:s.scrollBehavior,paddingTop:s.paddingTop,scrollPaddingTop:s.scrollPaddingTop,clearance:document.documentElement.style.getPropertyValue('--floating-player-clearance'),wrapper:w.getBoundingClientRect().toJSON(),header:document.querySelector('.mall-header')?.getBoundingClientRect().toJSON(),savedNow:window.mallStateRestore.peek()}}""")
                    raise AssertionError({'case':'144 synthetic ordinary browse restore','savedState':saved_state,'before':before_restore,'reset':reset,'actual':actual}) from exc
                for motion in ("reduce","no-preference"):
                    page.emulate_media(reduced_motion=motion)
                    page.evaluate("top=>window.mallTileField.restoreBrowsePosition(top,0)",saved)
                    page.wait_for_function("top=>Math.abs(document.querySelector('#mallTileField').parentElement.scrollTop-top)<=2",arg=saved)
                    before=page.evaluate("document.querySelector('#mallTileField').parentElement.scrollTop")
                    page.evaluate("window.mallTileField.expandFoundUp(143)")
                    assert page.evaluate("window.mallTileField.isExpanded()")
                    page.wait_for_function("!document.querySelector('#mallTileField').classList.contains('transitioning')")
                    page.evaluate("window.mallTileField.collapseFoundUp()")
                    try:
                        page.wait_for_function("top=>Math.abs(document.querySelector('#mallTileField').parentElement.scrollTop-top)<=2",arg=before)
                    except Exception as exc:
                        details=page.evaluate("()=>{const w=document.querySelector('#mallTileField').parentElement,s=getComputedStyle(w);return {top:w.scrollTop,max:w.scrollHeight-w.clientHeight,snap:s.scrollSnapType,behavior:s.scrollBehavior,count:document.querySelectorAll('#mallTileField .mall-tile').length,expanded:window.mallTileField.isExpanded()}}")
                        raise AssertionError({"case":"far collapse return","motion":motion,"expected":before,"actual":details}) from exc
                    expect(field.locator('.mall-tile[data-index="143"]')).to_have_count(1)
                    page.wait_for_function("!document.querySelector('#mallTileField').classList.contains('transitioning')")
                    field.locator('.mall-tile[data-index="143"]').scroll_into_view_if_needed()
                    selected_browse_before=page.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(document.querySelector('#mallTileField').parentElement.scrollTop))))")
                    page.evaluate("""()=>{
                      const player=window.mallVideoPlayer;
                      window.entityOriginalOpenMethods ||= {open:player.open,openDesktopVideo:player.openDesktopVideo};
                      window.entityOpenCalls=0;
                      for(const method of ['open','openDesktopVideo']) player[method]=function(...args){
                        window.entityOpenCalls++;return window.entityOriginalOpenMethods[method].apply(this,args);
                      };
                    }""")
                    field.locator('.mall-tile[data-index="143"]').click()
                    expect(player).to_be_visible()
                    assert page.evaluate("window.entityOpenCalls===1"),page.evaluate("window.entityOpenCalls")
                    player.get_by_role("button",name="Close player",exact=True).click()
                    # Close intentionally leaves the selected TV + Watch view.
                    # Back to Mall, rather than Close, restores ordinary browse.
                    closed=page.evaluate("""top=>{const f=document.querySelector('#mallTileField'),w=f.parentElement,s=getComputedStyle(w);return {top:w.scrollTop,max:w.scrollHeight-w.clientHeight,height:w.clientHeight,dom:f.querySelectorAll('.mall-tile').length,loaded:window.mallTileField.getLoadedCatalog().length,scope:window.mallTileField.getFieldScope(),expanded:window.mallTileField.isExpanded(),activeVideo:window.mallTileField.getActiveVideo(),restoreReturned:window.mallTileField.restoreBrowsePosition(top,0),snap:s.scrollSnapType,behavior:s.scrollBehavior,wrapper:w.getBoundingClientRect().toJSON()}}""",saved)
                    assert closed['expanded'] and closed['restoreReturned'] is False,closed
                    page.locator('.mall-selected-controls [data-selected-back]').click()
                    page.wait_for_function('!window.mallTileField.isExpanded()')
                    page.wait_for_function("top=>Math.abs(document.querySelector('#mallTileField').parentElement.scrollTop-top)<=2",arg=selected_browse_before)
                    returned=page.evaluate("""()=>{const f=document.querySelector('#mallTileField'),w=f.parentElement;return {top:w.scrollTop,max:w.scrollHeight-w.clientHeight,dom:f.querySelectorAll('.mall-tile').length,loaded:window.mallTileField.getLoadedCatalog().length,scope:window.mallTileField.getFieldScope(),expanded:window.mallTileField.isExpanded(),activeVideo:window.mallTileField.getActiveVideo()}}""")
                    capacity_diagnostics.append({'motion':motion,'savedState':saved_state,'beforeInitialRestore':before_restore,'initialRestoreReturn':reset['restored'],'afterClose':closed,'expectedBackTop':selected_browse_before,'afterBack':returned})
            finally:
                context.close()
    finally:
        browser.close()
    print(json.dumps({"engine":browser_type.name,"catalog_records":17,"canonical_foundups":14,"source_cards":2,"project_candidates":1,"synthetic_capacity_fixture":144,"native_io_and_manual_fallback":True,"far_state_and_both_collapse_branches":True,"single_click_and_append_continuity":True,"capacity_return_diagnostics":capacity_diagnostics,"canonical_member_portal_url":True,"physical_iPhone":"UNEXECUTED"},sort_keys=True))


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["--public-navigation"]:
        assert len(sys.argv) in (2,3)
        screenshot_dir = Path(sys.argv[2]) if len(sys.argv) == 3 else None
        if screenshot_dir:
            screenshot_dir.mkdir(parents=True,exist_ok=True)
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                verify_public_navigation(engine,screenshot_dir)
        raise SystemExit(0)
    if sys.argv[1:] == ["--public-entry"]:
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                verify_public_entry(engine)
        raise SystemExit(0)
    if sys.argv[1:] == ["--header-entities"]:
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                verify_hpc_banner_header(engine)
                verify_public_entity_slice(engine)
        raise SystemExit(0)
    if sys.argv[1:] == ["--header-only"]:
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                verify_hpc_banner_header(engine)
        raise SystemExit(0)
    if sys.argv[1:] == ["--player-policy"]:
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                verify_phone_muted_autoplay_retry(engine)
                verify_hidden_playback_policy(engine)
                verify_floating_and_wikitube_gestures(engine)
        raise SystemExit(0)
    if sys.argv[1:] == ["--discovery-cards"]:
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                verify_public_discovery_cards(engine)
                verify_public_entity_slice(engine)
        raise SystemExit(0)
    if sys.argv[1:] == ["--entry-regressions"]:
        with sync_playwright() as p:
            for engine in (p.chromium,p.webkit):
                verify_filtered_player_and_admitted_entry(engine)
        raise SystemExit(0)
    if sys.argv[1:] == ["--entity-diagnostic"]:
        with sync_playwright() as p:
            verify_public_entity_slice(p.chromium)
        raise SystemExit(0)
    main()
    verify_diagnostics()
    with sync_playwright() as p:
        verify_hpc_banner_header(p.chromium)
        verify_hpc_banner_header(p.webkit)
        verify_desktop(p.chromium)
        verify_member_entry(p.chromium)
        verify_phone_muted_autoplay_retry(p.chromium)
        verify_phone_muted_autoplay_retry(p.webkit)
        verify_floating_and_wikitube_gestures(p.chromium)
        verify_floating_and_wikitube_gestures(p.webkit)
        verify_desktop(p.webkit)
