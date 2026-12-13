"""Cross-surface dynamic score propagation tests: Simulator + Member Popup + Overview Deck."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import pytest

from modules.foundups.pfmall.score_overlay import (
    FoundUpScoreCatalog,
    FoundUpScoreRecord,
    RUBRIC_VERSION,
    export_public_scores_file,
)
from modules.foundups.simulator.adapters.pfmall_state_provider import SimulatorStateProvider
from modules.foundups.simulator.state_store import FoundUpTile as SimTile, SimulatorState


REPO_ROOT = Path(__file__).resolve().parents[4]
OVERVIEW_DIR = REPO_ROOT / "public" / "overview"
MEMBER_DIR = REPO_ROOT / "public" / "member"


class _FakeStateStore:
    def __init__(self, state: SimulatorState) -> None:
        self._state = state

    def get_state(self) -> SimulatorState:
        return self._state


def _assessed_inputs(a: int, b: int, c: int, d: int) -> dict:
    return {
        "scope_clarity": a,
        "ecosystem_fit": b,
        "build_readiness": c,
        "evidence_strength": d,
        "total": a + b + c + d,
    }


def test_overview_decks_wire_dynamic_score_loader_without_hardcoded_scores():
    index_html = (OVERVIEW_DIR / "index.html").read_text(encoding="utf-8")
    chuck_html = (OVERVIEW_DIR / "chuck-chuck-chickens" / "index.html").read_text(encoding="utf-8")
    deck_score_js = (OVERVIEW_DIR / "deck-score.js").read_text(encoding="utf-8")
    player_js = (OVERVIEW_DIR / "player.js").read_text(encoding="utf-8")
    deck_js = (OVERVIEW_DIR / "deck.js").read_text(encoding="utf-8")

    assert 'data-foundup-id="pfmall"' in index_html
    assert 'src="deck-score.js"' in index_html
    assert 'data-foundup-id="cc_chicken"' in chuck_html
    assert 'src="../deck-score.js?v=flip1"' in chuck_html
    assert "/member/discovery/foundup-scores.json" in deck_score_js
    assert "private_hold" in deck_score_js
    assert "foundupDeckScore" in player_js
    assert "foundupDeckScore" in deck_js

    for content in (index_html, chuck_html, deck_score_js, player_js, deck_js):
        assert '"wsp15_mps":' not in content
        assert '"assessed_inputs":' not in content


def test_single_score_update_propagates_across_simulator_popup_and_deck(tmp_path):
    score_file = tmp_path / "score_catalog.json"
    public_export = tmp_path / "foundup-scores.json"

    sim_state = SimulatorState(
        tick=10,
        daemon_running=True,
        foundups={
            "cc_chicken": SimTile(
                foundup_id="cc_chicken",
                name="Chuck Chuck Chickens",
                token_symbol="CHUCK",
                owner_id="012",
                lifecycle_stage="incubating",
                cabr_score=0.35,
                last_activity_tick=10,
            )
        },
    )

    updated = FoundUpScoreCatalog(
        schema_version="1.0.0",
        rubric_version=RUBRIC_VERSION,
        as_of="2026-12-14",
        records=(
            FoundUpScoreRecord(
                foundup_id="cc_chicken",
                eligibility="public_catalog",
                wsp15_mps=16,
                assessed_inputs=_assessed_inputs(4, 4, 4, 4),
                cabr_score=0.35,
                f_stage="F0_DAE",
                reviewer="012",
                as_of="2026-12-14",
                status="assessed",
            ),
            FoundUpScoreRecord(
                foundup_id="trade",
                eligibility="private_hold",
                wsp15_mps=19,
                assessed_inputs=_assessed_inputs(5, 5, 5, 4),
                reviewer="012",
                as_of="2026-12-14",
                status="assessed",
            ),
        ),
    )
    score_file.write_text(json.dumps(updated.to_dict()), encoding="utf-8")
    exported = export_public_scores_file(score_file, public_export, reference_date="2026-12-14")

    provider = SimulatorStateProvider(
        state_store=_FakeStateStore(sim_state),
        score_catalog_path=score_file,
        reference_date="2026-12-14",
    )
    sim_overlay = provider.get_foundup_state("cc_chicken")
    assert sim_overlay is not None
    assert sim_overlay.score_overlay["status"] == "assessed"
    assert sim_overlay.score_overlay["assessed_inputs"]["total"] == 16
    assert sim_overlay.score_overlay["wsp15_mps"] == 16
    assert "trade" not in exported["scores"]

    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js runtime not found on PATH")

    vm_check = (
        "import assert from 'node:assert/strict';"
        "import { readFileSync } from 'node:fs';"
        "import { createContext, runInContext } from 'node:vm';"
        f"const deckScoreSrc = readFileSync({json.dumps(str(OVERVIEW_DIR / 'deck-score.js'))}, 'utf8');"
        f"const planesSrc = readFileSync({json.dumps(str(MEMBER_DIR / 'js' / 'mall-planes.js'))}, 'utf8');"
        f"const payload = JSON.parse(readFileSync({json.dumps(str(public_export))}, 'utf8'));"
        "const el = () => ({ _h: '', className: '', set innerHTML(v){this._h=v;}, get innerHTML(){return this._h;}, set textContent(v){this._h=String(v);}, addEventListener(){}, removeAttribute(){}, setAttribute(){} });"
        "const doc = { getElementById: () => el(), createElement: () => el(), addEventListener(){} };"
        "const deckCtx = createContext({ window: {}, document: doc, CustomEvent: function(n,o){this.type=n;this.detail=o?.detail;} });"
        "deckCtx.window = deckCtx;"
        "runInContext(deckScoreSrc, deckCtx);"
        "deckCtx.foundupDeckScore.setScores(payload);"
        "const deckHtml = deckCtx.foundupDeckScore.formatBadgeHtml('cc_chicken');"
        "assert.ok(deckHtml.includes('Assessed (16)'));"
        "assert.ok(deckHtml.includes('WSP15 MPS</b> 16'));"
        "assert.ok(deckCtx.foundupDeckScore.formatBadgeHtml('trade').includes('Unrated'));"
        "const planeCtx = createContext({ window: {}, document: doc, URL, CustomEvent: function(n,o){this.type=n;this.detail=o?.detail;} });"
        "runInContext(planesSrc, planeCtx);"
        "planeCtx.window.mallPlanes.setFoundUpScores(payload);"
        "const about = planeCtx.window.mallPlanes.createAboutContent({ foundupId: 'cc_chicken', name: 'Chuck Chuck Chickens' });"
        "assert.ok(about.innerHTML.includes('Assessed (16)'));"
        "assert.ok(planeCtx.window.mallPlanes.formatScoreSummaryHtml('trade').includes('Unknown'));"
    )
    proc = subprocess.run(
        [node, "--input-type=module", "-e", vm_check],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr


def test_overview_deck_score_overlay_vm_suite():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js runtime not found on PATH")
    script = OVERVIEW_DIR / "tests" / "deck_score_overlay_vm.mjs"
    proc = subprocess.run(
        [node, str(script)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert "deck_score_overlay_vm.mjs: 4 passed." in proc.stdout
