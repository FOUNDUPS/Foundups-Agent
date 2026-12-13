"""Mobile and desktop Playwright checks for Play FoundUps Mall navigation and catalog reconciliation.

Runs strictly against closed local route fixtures (Chromium Android Chrome emulation
and WebKit iOS Safari emulation). Physical mobile hardware, live Clerk/Firebase auth,
safe-area keyboard metrics, and production deployment remain UNEXECUTED.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode = True

parser = argparse.ArgumentParser()
parser.add_argument('--root', type=Path, default=Path.cwd())
parser.add_argument('--out', type=Path)
parser.add_argument('--screenshot-dir', type=Path)
args = parser.parse_args()

ROOT = args.root.resolve()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'public/member/tests'))

import mall_scoped_video_browser as fixture
from playwright.sync_api import expect, sync_playwright

OUT = args.out.resolve() if args.out else (ROOT.parent / 'mall-mobile-catalog-qa.json')
OUT.parent.mkdir(parents=True, exist_ok=True)
SHOT_DIR = args.screenshot_dir.resolve() if args.screenshot_dir else None
if SHOT_DIR:
    if (ROOT / 'public') in SHOT_DIR.parents or SHOT_DIR == (ROOT / 'public'):
        raise ValueError(f'Refusing to write screenshots inside public/: {SHOT_DIR}')
    SHOT_DIR.mkdir(parents=True, exist_ok=True)

VIEWPORTS = [
    {'label': 'phone-320', 'width': 320, 'height': 568, 'is_mobile': True, 'has_touch': True},
    {'label': 'phone-390', 'width': 390, 'height': 844, 'is_mobile': True, 'has_touch': True},
    {'label': 'phone-430', 'width': 430, 'height': 932, 'is_mobile': True, 'has_touch': True},
    {'label': 'desktop-1440', 'width': 1440, 'height': 900, 'is_mobile': False, 'has_touch': False},
]


def hashes():
    files = [
        p for p in sorted((ROOT / 'public').rglob('*'))
        if p.is_file() and '/tests/' not in p.as_posix() and '__pycache__' not in p.parts
    ]
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def assert_true(cond, detail):
    if not cond:
        raise AssertionError(detail)


def measure_layout(page):
    return page.evaluate("""() => {
      const vw = window.innerWidth, vh = window.innerHeight;
      const docOverflow = document.documentElement.scrollWidth - vw;
      const bodyOverflow = document.body.scrollWidth - vw;
      const targets = Array.from(document.querySelectorAll(
        '.mall-header a, .mall-header button, .mall-member-search-dock button, .mall-empty-reset, .entry-back, .entry-return-btn'
      )).filter(el => {
        const s = getComputedStyle(el);
        const r = el.getBoundingClientRect();
        return s.display !== 'none' && s.visibility !== 'hidden' && !el.closest('[hidden]') && r.width > 0;
      }).map(el => {
        const r = el.getBoundingClientRect();
        return {
          cls: el.className,
          text: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 32),
          w: Math.round(r.width * 10) / 10,
          h: Math.round(r.height * 10) / 10,
          x: Math.round(r.x * 10) / 10,
          right: Math.round(r.right * 10) / 10,
        };
      });
      const small = targets.filter(t => t.w < 43.5 || t.h < 43.5);
      const clipped = targets.filter(t => t.x < -1 || t.right > vw + 1);
      const dock = document.querySelector('.mall-member-search-dock:not([hidden])');
      const dockRect = dock ? dock.getBoundingClientRect() : null;
      return {
        vw, vh, docOverflow, bodyOverflow,
        dockInsideViewport: !dockRect || (dockRect.left >= -1 && dockRect.right <= vw + 1 && dockRect.bottom <= vh + 1),
        small, clipped,
      };
    }""")


def assert_clean_layout(page, tag):
    m = measure_layout(page)
    assert_true(m['docOverflow'] <= 1 and m['bodyOverflow'] <= 1, {tag: 'overflow', 'metrics': m})
    assert_true(m['dockInsideViewport'], {tag: 'dock_bounds', 'metrics': m})
    assert_true(not m['small'], {tag: 'small_touch_targets', 'metrics': m})
    assert_true(not m['clipped'], {tag: 'clipped_controls', 'metrics': m})
    return m


def collapse_player(page):
    """Collapse/close active video player using the same visible control paths a person uses."""
    if page.evaluate('window.mallVideoPlayer?.isFloating?.() && !window.mallVideoPlayer?.isTucked?.()'):
        page.locator('#videoPlayerFullscreen .video-player-gesture-grip').click()
    elif page.locator('.mall-member-search-dock:visible .mall-search-plus').count():
        page.locator('.mall-member-search-dock:visible .mall-search-plus').click()
    else:
        page.locator('#videoPlayerFullscreen .video-player-gesture-grip').click()
    opened = page.locator('.mall-member-search-options[open]')
    expect(opened).to_be_visible()
    if opened.locator('[data-hud-options]').count():
        opened.get_by_role('button', name='Options', exact=True).click()
    menu = page.locator('.mall-member-search-options[open]').filter(has=page.locator('[data-video-commands]'))
    expect(menu).to_be_visible()
    details = menu.locator('[data-video-commands]')
    if details.get_attribute('open') is None:
        details.locator(':scope > summary').click()
    menu.locator('[data-player-action="collapse"]').click()


def load_all_cards(page, total):
    """Scroll or tap Load more cards cleanly without racing IntersectionObserver."""
    field = page.locator('#mallTileField')
    expect(field.locator('.mall-tile').first).to_be_visible()
    for _ in range((total + 5) // 6 + 3):
        count = field.locator('.mall-tile').count()
        assert_true(count <= total, {'actual': count, 'expected': total})
        if count == total:
            return
        btn = page.get_by_role('button', name='Load more cards', exact=True)
        if btn.count():
            try:
                btn.click(timeout=1500)
            except Exception:
                pass
        page.locator('.mall-tile-field-wrapper').evaluate('el => { el.scrollTop = el.scrollHeight; }')
        page.wait_for_function('n => document.querySelectorAll("#mallTileField .mall-tile").length >= n', arg=count, timeout=3000)
        page.wait_for_timeout(120)
    assert_true(field.locator('.mall-tile').count() == total, {'actual': field.locator('.mall-tile').count(), 'expected': total})


def run_viewport(browser, engine_name, vp):
    label = vp['label']
    emulation = 'Android Chrome mobile emulation' if engine_name == 'chromium' else 'iOS Safari mobile emulation'
    if not vp['is_mobile']:
        emulation = f'{engine_name} desktop emulation'

    ctx, transport = fixture.offline_fixture_context(
        browser,
        viewport={'width': vp['width'], 'height': vp['height']},
        is_mobile=vp['is_mobile'],
        has_touch=vp['has_touch'],
        service_workers='block',
        reduced_motion='reduce',
    )
    account = None
    requested = []
    ctx.add_init_script(fixture.provider)
    ctx.route('**/*', fixture.member_fixture_route(lambda: account, requested))
    page = ctx.new_page()
    page.set_default_timeout(10000)

    try:
        # 1. Guest /member/ root load & discovery paging / touch scroll
        page.goto('https://play.foundups.com/member/', wait_until='domcontentloaded')
        expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()
        root_metrics = assert_clean_layout(page, f'{engine_name}-{label}-root')
        if SHOT_DIR:
            page.screenshot(path=SHOT_DIR / f'{engine_name}-{label}-guest-root.png')

        # Scroll / materialize all 18 public cards and confirm zero blocked/duplicate leaks
        ordinary_catalog = json.loads((fixture.public / 'member/mall-video-catalog.json').read_text(encoding='utf-8'))
        load_all_cards(page, len(ordinary_catalog))
        rendered_ids = page.evaluate("""() => Array.from(document.querySelectorAll('#mallTileField .mall-tile')).map(t => t.dataset.foundupId)""")
        assert_true(len(rendered_ids) == len(ordinary_catalog) == len(set(rendered_ids)), rendered_ids)
        for blocked_id in ('layer_command', 'labs', 'agent_market', 'simulator', 'social_twin', 'getk', 'pqn_portal', 'shield', 'detect_ai', 'memory_horizon', 'the_affair', 'hentai-toys', 'mimics', 'drone'):
            assert_true(blocked_id not in rendered_ids, {'leaked_blocked_id': blocked_id})

        # Touch/wheel scroll clearance above bottom dock
        wrapper = page.locator('.mall-tile-field-wrapper')
        if vp['has_touch']:
            fixture.app_touch(page, wrapper, dy=-120)
        wrapper.evaluate('el => { el.scrollTop = el.scrollHeight; }')
        page.wait_for_timeout(80)
        last_box = page.locator('#mallTileField .mall-tile').last.bounding_box()
        dock_box = page.locator('.mall-member-search-dock:visible').bounding_box()
        assert_true(last_box and dock_box and last_box['y'] + last_box['height'] <= dock_box['y'] + 2,
                    {'last_box': last_box, 'dock_box': dock_box})

        # 2. Search across canonical aliases, child links & zero-match Clear search reset
        tb = page.get_by_role('textbox', name='Search the Mall')
        for query, expected_tile in [
            ('antifafm_001', 'antifafm'),
            ('science_swarm_hub', 'science_swarm'),
            ('storytime', 'eduit'),
            ('sumophonics', 'eduit'),
            ('oversight', 'voteballots'),
            ('yumori-me', 'esingularity_001'),
        ]:
            tb.fill(query)
            tb.press('Enter')
            expect(page.locator(f'#mallTileField .mall-tile[data-foundup-id="{expected_tile}"]')).to_be_visible()

        tb.fill('zzzz_nonexistent_tile_query')
        tb.press('Enter')
        empty_reset = page.locator('.mall-tile-field-empty .mall-empty-reset')
        expect(empty_reset).to_be_visible()
        assert_clean_layout(page, f'{engine_name}-{label}-empty-search')
        (empty_reset.tap() if vp['has_touch'] else empty_reset.click())
        expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()
        expect(tb).to_have_value('')

        # 3. Tile open (video + non-video + scoped) & Back
        m2j = page.locator('#mallTileField .mall-tile[data-foundup-id="move2japan"]')
        m2j.scroll_into_view_if_needed()
        (m2j.tap() if vp['has_touch'] else m2j.click())
        expect(page.locator('#videoPlayerFullscreen')).to_be_visible()
        collapse_player(page)
        expect(page.locator('#videoPlayerFullscreen')).not_to_be_visible()

        # Non-video card flip + quick-view open & close
        load_all_cards(page, len(ordinary_catalog))
        gj = page.locator('#mallTileField .mall-tile[data-foundup-id="gotjunk_001"]')
        gj.scroll_into_view_if_needed()
        (gj.tap() if vp['has_touch'] else gj.click())
        expect(gj).to_have_class(re.compile(r'\bis-card-flipped\b'))
        flip_back = gj.locator('.mall-card-flip-back')
        (flip_back.tap() if vp['has_touch'] else flip_back.click())
        expect(gj).not_to_have_class(re.compile(r'\bis-card-flipped\b'))
        expand_detail = gj.locator('.mall-card-front .mall-card-expand-detail')
        if expand_detail.count():
            (expand_detail.tap() if vp['has_touch'] else expand_detail.click())
            expect(page.locator('#foundupViewPlane')).to_have_class('foundup-view-plane open')
            close_btn = page.locator('#foundupViewClose')
            (close_btn.tap() if vp['has_touch'] else close_btn.click())
            expect(page.locator('#foundupViewPlane')).not_to_have_class('foundup-view-plane open')

        # Scoped HPC tile open -> browser Back -> restores Mall root
        hpc = page.locator('#mallTileField .mall-tile[data-foundup-id="hpc"]')
        hpc.scroll_into_view_if_needed()
        (hpc.tap() if vp['has_touch'] else hpc.click())
        expect(page.locator('html')).to_have_attribute('data-mall-video-scope', 'hpc')
        assert_clean_layout(page, f'{engine_name}-{label}-scoped-hpc')
        page.go_back(wait_until='domcontentloaded')
        expect(page).to_have_url('https://play.foundups.com/member/')
        expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()

        # 4. Deep links (video alias, non-video alias, unavailable + Browse all FoundUps)
        page.goto('https://play.foundups.com/member/?foundup=antifafm_001', wait_until='domcontentloaded')
        expect(page.locator('#videoPlayerFullscreen')).to_be_visible()
        assert_true(page.evaluate('window.mallVideoPlayer?.getFoundUpId?.()') == 'antifafm', 'antifafm_001 deep link failed')

        page.goto('https://play.foundups.com/member/?foundup=science_swarm_hub', wait_until='domcontentloaded')
        swarm = page.locator('#mallTileField .mall-tile[data-foundup-id="science_swarm"]')
        expect(swarm).to_have_class(re.compile(r'\bis-card-flipped\b'))
        assert_true(page.locator('#mallUnavailableBanner').count() == 0, 'valid zero-video deep link showed unavailable banner')

        page.goto('https://play.foundups.com/member/?foundup=nonexistent_tile_404', wait_until='domcontentloaded')
        banner = page.locator('#mallUnavailableBanner')
        expect(banner).to_be_visible()
        assert_clean_layout(page, f'{engine_name}-{label}-unavailable-banner')
        if SHOT_DIR and label in ('phone-320', 'phone-390', 'desktop-1440'):
            page.screenshot(path=SHOT_DIR / f'{engine_name}-{label}-unavailable.png')
        browse_btn = banner.locator('.mall-empty-reset')
        (browse_btn.tap() if vp['has_touch'] else browse_btn.click())
        expect(banner).to_have_count(0)
        assert_true('foundup=' not in page.url, page.url)

        # foundup.html detail & unavailable check (foundups.com member entry host)
        account = {'username': 'devmember', 'inviteValidated': True}
        page.goto('https://foundups.com/member/foundup.html?id=antifafm_001', wait_until='domcontentloaded')
        expect(page.locator('.entry-hero-name')).to_have_text('antifaFM')
        assert_clean_layout(page, f'{engine_name}-{label}-foundup-alias')

        page.goto('https://foundups.com/member/foundup.html?id=nonexistent_tile_404', wait_until='domcontentloaded')
        expect(page.locator('.entry-not-found[role="status"]')).to_be_visible()
        assert_clean_layout(page, f'{engine_name}-{label}-foundup-404')
        if SHOT_DIR and label in ('phone-320', 'phone-390'):
            page.screenshot(path=SHOT_DIR / f'{engine_name}-{label}-foundup-404.png')

        # 5. Deep ?enter= link & sign-in return (?admission=resume blocked while uninvited; admitted completes return)
        account = None
        page.goto('https://play.foundups.com/member/?enter=gotjunk_001', wait_until='domcontentloaded')
        expect(page).to_have_url('https://play.foundups.com/member/foundup.html?id=gotjunk_001')
        expect(page.locator('.entry-hero-name')).to_have_text('GotJunk')
        assert_clean_layout(page, f'{engine_name}-{label}-enter-guest')

        page.goto('https://foundups.com/member/?enter=gotjunk_001', wait_until='domcontentloaded')
        expect(page).to_have_url('https://foundups.com/?signin=required')

        page.goto('https://play.foundups.com/member/?admission=resume', wait_until='domcontentloaded')
        expect(page).to_have_url('https://play.foundups.com/?signin=required')

        account = {'username': 'pending'}
        page.goto('https://foundups.com/member/?admission=resume', wait_until='domcontentloaded')
        expect(page.locator('#inviteGate')).to_be_visible()
        assert_true(page.locator('#mallTileField .mall-tile').count() == 0, 'admission=resume exposed tiles')

        # 6. Separate Authorized Member View (@devmember): completes pending entry return, then shows member grid
        account = {'username': 'devmember', 'inviteValidated': True}
        page.goto('https://foundups.com/member/', wait_until='domcontentloaded')
        expect(page).to_have_url('https://foundups.com/member/foundup.html?id=gotjunk_001')
        expect(page.locator('.entry-hero-name')).to_have_text('GotJunk')

        page.goto('https://foundups.com/member/', wait_until='domcontentloaded')
        expect(page.locator('#mallTileField .mall-tile').first).to_be_visible()
        expect(page.locator('#mallUserHandle')).to_have_text('@devmember')
        hints = page.locator('#gestureHints')
        if hints.count() and hints.is_visible():
            (hints.tap() if vp['has_touch'] else hints.click())
            expect(hints).not_to_be_visible()
        member_metrics = assert_clean_layout(page, f'{engine_name}-{label}-member')
        if SHOT_DIR and label in ('phone-320', 'phone-390', 'phone-430', 'desktop-1440'):
            page.screenshot(path=SHOT_DIR / f'{engine_name}-{label}-member-root.png')

        return {
            'engine': engine_name,
            'emulation': emulation,
            'viewport': [vp['width'], vp['height']],
            'root_metrics': root_metrics,
            'member_metrics': member_metrics,
            'catalog_tiles_verified': len(rendered_ids),
            'guest_and_member_verified_separately': True,
            'passed': True,
            'transport': transport,
        }
    finally:
        ctx.close()


def main():
    before = hashes()
    report = {
        'device_qualification': 'Headless Playwright browser emulation only; physical iOS Safari, Android Chrome, notch safe-area, and OS keyboard UNEXECUTED.',
        'physical_devices': 'UNEXECUTED',
        'real_auth': 'UNEXECUTED',
        'playwright': importlib.metadata.version('playwright'),
        'started_epoch': time.time(),
        'runs': [],
    }
    with sync_playwright() as p:
        for eng in (p.chromium, p.webkit):
            browser = eng.launch()
            try:
                for vp in VIEWPORTS:
                    res = run_viewport(browser, eng.name, vp)
                    print(json.dumps({k: res[k] for k in ('engine', 'emulation', 'viewport', 'catalog_tiles_verified', 'passed')}))
                    report['runs'].append(res)
            finally:
                browser.close()
    after = hashes()
    report['source_stable'] = before == after
    assert_true(report['source_stable'], 'public/ source mutated during test run')
    report['elapsed_seconds'] = round(time.time() - report['started_epoch'], 3)
    report['status'] = 'PASS' if len(report['runs']) == 8 and all(r['passed'] for r in report['runs']) else 'FAIL'
    OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('STATUS:', report['status'], 'ELAPSED:', report['elapsed_seconds'])
    if report['status'] != 'PASS':
        sys.exit(1)


if __name__ == '__main__':
    main()
