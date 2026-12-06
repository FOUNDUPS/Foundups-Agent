"""Contract and Node VM E2E tests for PlayFoundups Mall Fractal Tile Graph (section 9.5 & 9.6)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

MEMBER_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = MEMBER_DIR.parent.parent
MODULE_PROJECTIONS_DIR = REPO_ROOT / "modules" / "foundups" / "pfmall" / "projections"
JS_DIR = MEMBER_DIR / "js"
CSS_DIR = MEMBER_DIR / "css"
TESTS_DIR = Path(__file__).resolve().parent


def _resolve_node() -> str | None:
    node = shutil.which("node")
    if node:
        return node
    win_default = Path(r"C:\Program Files\nodejs\node.exe")
    if win_default.exists():
        return str(win_default)
    return None


def test_index_html_preserves_shell_contracts_and_client_order():
    """The graph and field share the current worker version and preserve their load order."""
    html = (MEMBER_DIR / "index.html").read_text(encoding="utf-8")
    reddog = (JS_DIR / "red-dog-concierge.js").read_text(encoding="utf-8")
    version = re.search(r"const CACHE_NAME = 'pfmall-member-v(\d+)';", (MEMBER_DIR / "member-sw.js").read_text(encoding="utf-8")).group(1)
    assert int(version) >= 28

    assert f'href="css/mall-tile-field.css?v={version}"' in html
    assert f'src="js/mall-tile-field.js?v={version}"' in html
    assert f'src="js/mall-tile-graph-client.js?v={version}"' in html
    assert html.index(f'src="js/mall-tile-graph-client.js?v={version}"') < html.index(f'src="js/mall-tile-field.js?v={version}"')

    assert "mall-copy" not in html
    assert "mall-carousel-shell" not in html
    assert "speechrecognition" not in reddog.lower()
    assert 'class="mall-skeleton-grid"' in html
    assert html.count('class="mall-tile-skeleton"') == 6


def test_member_sw_fractal_assets_and_patch_isolation():
    """The current worker precaches the versioned client and excludes gated member APIs."""
    sw_text = (MEMBER_DIR / "member-sw.js").read_text(encoding="utf-8")

    version = re.search(r"const CACHE_NAME = 'pfmall-member-v(\d+)';", sw_text).group(1)
    assert int(version) >= 28
    assert f"'/member/js/mall-tile-graph-client.js?v={version}'" in sw_text
    assert "'/pfmall/tile-graph/patches'" in sw_text
    assert "'/pfmall/tile-graph'" in sw_text
    assert "'/pfmall/source-files'" in sw_text
    assert "'/member/fractal_tile_graph.public.json'" in sw_text
    assert "'/member/fractal_source_files.public.json'" in sw_text
    fetch_section = sw_text.split("addEventListener('fetch'")[1].split("addEventListener('message'")[0]
    assert "networkFirst(event.request, CACHE_NAME, FRACTAL_GRAPH_URL" not in fetch_section
    assert "networkFirst(event.request, CACHE_NAME, FRACTAL_SOURCE_FILES_URL" not in fetch_section


def test_fractal_css_responsive_square_pack_touch_targets_and_badges():
    """mall-tile-field.css enforces square pack, zero overflow, >=44px touch targets, badges, and WikiTube bar."""
    css = (CSS_DIR / "mall-tile-field.css").read_text(encoding="utf-8")

    assert ".fractal-lens-bar" in css
    assert "min-height: 44px;" in css
    assert "aspect-ratio: 1 / 1;" in css
    assert "grid-template-columns: repeat(3, minmax(0, 1fr));" in css
    assert "overflow-x: hidden;" in css
    assert ".fractal-badge-green" in css
    assert ".fractal-badge-amber" in css
    assert ".fractal-badge-blue" in css
    assert "dashed" in css
    assert ".fractal-badge-gray" in css
    assert ".fractal-badge-red" in css
    assert ".fractal-wikitube-bar" in css
    assert ".fractal-wikitube-recover" in css
    assert ".fractal-leaf-surface" in css
    assert ".fractal-more-callers-btn" in css
    assert "scroll-padding-bottom:" in css
    assert "padding-bottom:" in css
    assert "env(safe-area-inset-bottom" in css
    assert ".mall-desktop-block-nav" in css
    assert ".mall-card-front" in css
    assert ".mall-card-back" in css
    assert ".mall-tile-osp-row" in css
    assert ".mall-card-expand-detail" in css
    assert ".mall-card-public-launch" in css
    assert ".mall-skeleton-grid" in css
    assert ".fractal-element-bar" in css
    assert ".fractal-kind-chip" in css
    assert ".fractal-document-reader" in css
    assert ".fractal-source-blob-preview" in css
    assert ".mall-tile.fractal-tile[data-fractal-flipped=\"true\"] {\n  display: none;" not in css
    # Ensure no two-finger pinch A-Z index list collapse rule was added
    assert "pinch-az" not in css.lower()


def test_fractal_exports_and_lens_schema_present():
    """Verify exported APIs on mall-tile-graph-client.js, mall-tile-field.js, and dispatcher."""
    client_js = (JS_DIR / "mall-tile-graph-client.js").read_text(encoding="utf-8")
    field_js = (JS_DIR / "mall-tile-field.js").read_text(encoding="utf-8")
    dispatcher_js = (JS_DIR / "pfmall-control-dispatcher.js").read_text(encoding="utf-8")

    for lens in (
        "ALL",
        "MODE_1_COBUILD",
        "MODE_2_USER_FRACTAL",
        "MODE_3_INVESTOR_LICENSE",
        "MODE_4_MARKET_OVERRIDE",
        "MODE_5_WIKITUBE_STREAM",
    ):
        assert lens in client_js

    for fn in (
        "assertPublicProjection",
        "getTypedNeighbors",
        "resolveNavigationIntent",
        "submitGraphPatch",
        "retryLastPatch",
        "getPublicGraphEtag",
        "verifyPublicGraphEtag",
        "resolveUsedByTileId",
        "ELEMENT_MODES",
        "ELEMENT_MODE_LABELS",
        "deriveFoundupKind",
        "deriveElementMediaStatus",
    ):
        assert fn in client_js

    for fn in (
        "loadFractalGraph",
        "explodeTile",
        "navigateBack",
        "setFractalLens",
        "setFractalElementMode",
        "getFractalElementMode",
        "ELEMENT_MODES",
        "data-document-reader",
        "data-source-blob-preview",
        "openLeafSurface",
        "applyVoiceOrTextIntent",
        "startWikiTubePlaylist",
        "recoverWikiTubePlayback",
        "submitTilePatch",
        "verifyFractalPublicEtag",
        "quiesceFlatVideoPlaybackOnFractalEnter",
        "syncFractalDesktopBlockNav",
        "HOVER_FLIP_DELAY_MS",
        "HOLD_FLIP_DELAY_MS",
        "setCardFlipped",
        "renderCardBack",
        "renderFractalCardBack",
        "flipTile",
    ):
        assert fn in field_js
    assert "data-hpc-shortcut" not in field_js
    assert "{ group: 'shop', label: 'Shop' }" in field_js

    for token in (
        "entryMetrics",
        "clickAtMs",
        "fetchStartMs",
        "fetchEndMs",
        "parseEndMs",
        "renderEndMs",
        "networkMs",
        "parseMs",
        "renderMs",
        "fromLeafJump",
        "more callers",
        "collection_refs",
    ):
        assert token in field_js

    set_proj_block = field_js.split("function setProjection(")[1].split("function getProjection()")[0]
    assert "currentFieldScope = null" in set_proj_block
    update_cat_block = field_js.split("function updateCatalog(catalog, options)")[1].split("function configureGroups(options)")[0]
    assert "exitFractalMode" in update_cat_block

    for cmd in (
        "navigate_fractal",
        "set_fractal_lens",
        "voice_or_text_intent",
        "start_wikitube",
    ):
        assert cmd in dispatcher_js


def test_live_public_fractal_graph_json_boundaries():
    """Verify static public copies are removed and module data fractal JSONs obey public_mall isolation."""
    assert not (MEMBER_DIR / "fractal_tile_graph.public.json").exists(), "static graph must not exist in public/member/"
    assert not (MEMBER_DIR / "fractal_source_files.public.json").exists(), "static source index must not exist in public/member/"

    graph_path = MODULE_PROJECTIONS_DIR / "fractal_tile_graph.public.json"
    if not graph_path.exists():
        pytest.skip("modules/foundups/pfmall/projections/fractal_tile_graph.public.json not present in worktree")

    data = json.loads(graph_path.read_text(encoding="utf-8"))
    assert data.get("schema_version") == "fractal_tile_graph.v1"
    assert data.get("scope") == "public_mall"
    tiles = data.get("tiles")
    assert isinstance(tiles, dict) and len(tiles) > 0

    for tile_id, tile in tiles.items():
        assert tile.get("visibility_scope") == "public", f"non-public tile leaked: {tile_id}"
        assert (tile.get("lifecycle") or {}).get("state") != "RED", f"RED tile leaked: {tile_id}"
        assert not tile_id.startswith("tile:dup:"), f"duplicate cluster leaked into public: {tile_id}"
        stage = (tile.get("metadata") or {}).get("editorial_stage")
        assert stage not in ("DRAFT", "SCHEDULED_VERIFIED"), f"unapproved stage leaked: {tile_id}"

    # Sprint 2 Tools -> Benchmark projection assertions on live public graph
    assert "tile:tools:root" in tiles
    assert "tile:tools:benchmark" in tiles
    assert "tile:socket:benchmark.audit_packet_research_adapter" in tiles
    run_tiles = [tid for tid in tiles if tid.startswith("tile:benchrun:")]
    assert len(run_tiles) == 20


def test_mall_fractal_tile_graph_vm_suite():
    """Execute deterministic Node VM E2E suite against real frontend modules."""
    node = _resolve_node()
    if not node:
        pytest.skip("Node.js runtime not found on PATH")

    vm_script = TESTS_DIR / "mall_fractal_tile_graph_vm.mjs"
    proc = subprocess.run(
        [node, str(vm_script)],
        cwd=str(MEMBER_DIR.parent.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=45,
    )
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    match = re.search(r"mall_fractal_tile_graph_vm\.mjs: (\d+) passed\.", proc.stdout)
    assert match is not None, proc.stdout
    expected_min = 24 if (MODULE_PROJECTIONS_DIR / "fractal_tile_graph.public.json").exists() else 13
    assert int(match.group(1)) >= expected_min
