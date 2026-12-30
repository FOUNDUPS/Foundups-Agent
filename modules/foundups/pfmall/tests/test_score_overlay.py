"""Tests for FoundUp score overlay schema, reconciliation, fail-closed public export, and simulator/shell integration."""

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
    reconcile_foundup_roster,
)
from modules.foundups.pfmall.shell_core import (
    FoundUpManifest,
    FoundUpStateOverlay,
    PfmallShell,
    ShellConfig,
    build_foundup_tile,
)
from modules.foundups.simulator.adapters.pfmall_state_provider import SimulatorStateProvider
from modules.foundups.simulator.state_store import FoundUpTile as SimTile, SimulatorState


REPO_ROOT = Path(__file__).resolve().parents[4]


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


def test_score_record_rejects_fabricated_inputs_and_distinguishes_zero_from_unreviewed_stale_unknown():
    zero_rec = FoundUpScoreRecord(
        foundup_id="eduit",
        eligibility="member_catalog",
        wsp15_mps=15,
        assessed_inputs=_assessed_inputs(0, 0, 0, 0),
        reviewer="012",
        as_of="2026-12-13",
        status="assessed",
    )
    unrev_rec = FoundUpScoreRecord(
        foundup_id="gotjunk_001",
        eligibility="public_catalog",
        wsp15_mps=14,
        assessed_inputs=None,
        status="unreviewed",
    )
    expired_rec = FoundUpScoreRecord(
        foundup_id="hpc",
        eligibility="public_catalog",
        wsp15_mps=17,
        assessed_inputs=_assessed_inputs(4, 4, 4, 4),
        reviewer="012",
        as_of="2026-01-01",
        ttl_days=30,
        status="assessed",
    )

    catalog = FoundUpScoreCatalog(records=(zero_rec, unrev_rec, expired_rec))

    zero_view = catalog.get_public_safe("eduit", reference_date="2026-12-13")
    unrev_view = catalog.get_public_safe("gotjunk_001", reference_date="2026-12-13")
    stale_view = catalog.get_public_safe("hpc", reference_date="2026-12-13")
    unknown_view = catalog.get_public_safe("missing_foundup", reference_date="2026-12-13")

    assert zero_view["status"] == "assessed"
    assert zero_view["assessed_inputs"]["total"] == 0
    assert zero_view["display_status"] == "Assessed (0)"

    assert unrev_view["status"] == "unreviewed"
    assert unrev_view["assessed_inputs"] is None
    assert unrev_view["display_status"] == "Unreviewed"

    assert stale_view["status"] == "stale"
    assert stale_view["display_status"] == "Stale"

    assert unknown_view["status"] == "unknown"
    assert unknown_view["assessed_inputs"] is None
    assert unknown_view["display_status"] == "Unknown"

    with pytest.raises(ValueError):
        FoundUpScoreRecord(
            foundup_id="bad_unrev",
            status="unreviewed",
            assessed_inputs=_assessed_inputs(1, 1, 1, 1),
        )


def test_catalog_rejects_duplicate_ids_and_colliding_aliases():
    r1 = FoundUpScoreRecord(foundup_id="hpc", eligibility="public_catalog")
    r2 = FoundUpScoreRecord(foundup_id="hpc", eligibility="public_catalog")
    with pytest.raises(ValueError, match="Duplicate foundup_id"):
        FoundUpScoreCatalog(records=(r1, r2))

    a1 = FoundUpScoreRecord(foundup_id="antifafm_001", aliases=("antifafm",))
    a2 = FoundUpScoreRecord(foundup_id="other_001", aliases=("antifafm",))
    with pytest.raises(ValueError, match="Duplicate alias"):
        FoundUpScoreCatalog(records=(a1, a2))


def test_public_export_excludes_private_hold_and_registry_only_fail_closed():
    cat_path = REPO_ROOT / "modules/foundups/pfmall/foundup_score_catalog.json"
    pub_path = REPO_ROOT / "public/member/discovery/foundup-scores.json"

    catalog = FoundUpScoreCatalog.from_json(cat_path)
    exported = catalog.export_public_safe_view(reference_date="2026-12-13")
    disk_public = json.loads(pub_path.read_text(encoding="utf-8"))

    assert disk_public["record_count"] == exported["record_count"]
    assert set(disk_public["scores"].keys()) == set(exported["scores"].keys())

    for forbidden in ("trade", "hentai-toys", "mimics", "drone", "teachme", "pfmall", "getk", "cc_chicken", "hapticsign"):
        assert forbidden not in disk_public["scores"]

    for rec in disk_public["records"]:
        assert rec["eligibility"] in ("public_catalog", "member_catalog")
        assert rec["evidence_scope"] == "public_safe"
        assert rec["advisory_only"] is True
        assert rec["grants_promotion"] is False
        assert rec["grants_token_or_access"] is False


def test_reconcile_foundup_roster_handles_aliases_parent_edges_exclusions_and_duplicates():
    reg = json.loads((REPO_ROOT / "modules/foundups/foundup_registry.json").read_text(encoding="utf-8"))
    mvc = json.loads((REPO_ROOT / "public/member/mall-video-catalog.json").read_text(encoding="utf-8"))
    pub = json.loads((REPO_ROOT / "public/f/public_catalog.json").read_text(encoding="utf-8"))
    scores = FoundUpScoreCatalog.from_json(REPO_ROOT / "modules/foundups/pfmall/foundup_score_catalog.json")

    kitchen_rows = [
        {"key": "pfmall", "mps": 20},
        {"key": "eduit", "mps": 15},
        {"key": "sumophonics", "mps": 11, "parent_id": "eduit"},
        {"key": "cc-chicken", "mps": 14},
        {"key": "trade", "mps": 13},
        {"key": "mimics", "mps": 5, "decision": "HOLD"},
    ]
    report = reconcile_foundup_roster(
        kitchen_rows=kitchen_rows,
        registry_entities=reg["entities"],
        mall_catalog_items=mvc,
        public_catalog_entities=pub["entities"],
        simulator_ids=["gotjunk_001", "eduit", "trade"],
        score_catalog=scores,
        reference_date="2026-12-13",
    )

    by_id = {row.canonical_id: row for row in report.rows}
    assert by_id["cc_chicken"].match_kind == "alias"
    assert by_id["cc_chicken"].kitchen_keys == ("cc-chicken",)
    assert by_id["sumophonics"].parent_id == "eduit"
    assert by_id["trade"].eligibility == "private_hold"
    assert by_id["mimics"].eligibility == "private_hold"
    assert by_id["undaodu"].match_kind == "non_foundup_channel"

    with pytest.raises(ValueError, match="Duplicate foundup_id"):
        reconcile_foundup_roster(
            kitchen_rows=[],
            registry_entities=[{"foundup_id": "dup"}, {"foundup_id": "dup"}],
            mall_catalog_items=[],
            public_catalog_entities=[],
        )


def test_full_roster_parents_survive_reconciliation_and_safe_export(tmp_path):
    catalog_path = REPO_ROOT / "modules/foundups/pfmall/foundup_score_catalog.json"
    catalog = FoundUpScoreCatalog.from_json(catalog_path)
    registry_path = REPO_ROOT / "modules/foundups/foundup_registry.json"
    member_path = REPO_ROOT / "public/member/mall-video-catalog.json"
    public_path = REPO_ROOT / "public/f/public_catalog.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))["entities"]
    entities = {entity["foundup_id"]: entity for entity in registry}
    # Synthetic Kitchen input: one key per score record, no parent hints or private source rows.
    kitchen_keys = [
        "storytime" if record.foundup_id == "kids_episodes" else record.foundup_id
        for record in catalog.records
    ]
    report = reconcile_foundup_roster(
        kitchen_rows=[{"key": key} for key in kitchen_keys],
        registry_entities=registry,
        mall_catalog_items=json.loads(member_path.read_text(encoding="utf-8")),
        public_catalog_entities=json.loads(public_path.read_text(encoding="utf-8"))["entities"],
        score_catalog=catalog,
    )
    rows = {row.canonical_id: row for row in report.rows}
    assert {row.canonical_id for row in report.rows if row.kitchen_keys} == {
        record.foundup_id for record in catalog.records
    }
    assert rows["kids_episodes"].kitchen_keys == ("storytime",)
    assert rows["kids_episodes"].match_kind == "alias"
    expected_parents = {"hpc": "voteballots", "kids_episodes": "eduit"}
    assert {child: entities[child]["parent_foundup_id"] for child in expected_parents} == expected_parents
    assert {child: rows[child].parent_id for child in expected_parents} == expected_parents
    assert all(rows[parent].in_registry for parent in expected_parents.values())

    output = tmp_path / "foundup-scores.json"
    export_public_scores_file(catalog_path, output, reference_date=catalog.as_of)
    exported = json.loads(output.read_text(encoding="utf-8"))
    assert exported == json.loads((REPO_ROOT / "public/member/discovery/foundup-scores.json").read_text(encoding="utf-8"))
    scores = exported["scores"]
    assert {child: scores[child]["parent_id"] for child in expected_parents} == expected_parents
    assert scores["hpc"]["eligibility"] == "public_catalog"
    assert scores["kids_episodes"]["eligibility"] == "member_catalog"
    assert set(scores) == {
        record.foundup_id for record in catalog.records
        if record.evidence_scope == "public_safe" and record.eligibility in ("public_catalog", "member_catalog")
    }
    assert {entry["foundup_id"]: entry for entry in exported["records"]} == scores
    for entry in scores.values():
        assert entry["advisory_only"] is True
        assert entry["grants_promotion"] is False
        assert entry["grants_token_or_access"] is False


def test_single_score_update_propagates_to_simulator_shell_and_js_without_promotion(tmp_path):
    score_file = tmp_path / "score_catalog.json"
    public_export = tmp_path / "foundup-scores.json"

    initial = FoundUpScoreCatalog(
        schema_version="1.0.0",
        rubric_version=RUBRIC_VERSION,
        as_of="2026-12-13",
        records=(
            FoundUpScoreRecord(
                foundup_id="eduit",
                eligibility="member_catalog",
                wsp15_mps=15,
                assessed_inputs=None,
                f_stage="F0_DAE",
                status="unreviewed",
            ),
            FoundUpScoreRecord(
                foundup_id="trade",
                eligibility="private_hold",
                wsp15_mps=13,
                assessed_inputs=_assessed_inputs(4, 4, 4, 4),
                reviewer="012",
                as_of="2026-12-13",
                status="assessed",
                evidence_scope="private_only",
            ),
        ),
    )
    score_file.write_text(json.dumps(initial.to_dict()), encoding="utf-8")
    export_public_scores_file(score_file, public_export, reference_date="2026-12-13")

    sim_state = SimulatorState(
        tick=10,
        daemon_running=True,
        foundups={
            "eduit": SimTile(
                foundup_id="eduit",
                name="EDUIT",
                token_symbol="EDUIT",
                owner_id="012",
                lifecycle_stage="PoC",
                cabr_score=0.65,
                last_activity_tick=10,
            ),
            "trade": SimTile(
                foundup_id="trade",
                name="Trade",
                token_symbol="TRADE",
                owner_id="012",
                lifecycle_stage="PoC",
                cabr_score=0.70,
                last_activity_tick=10,
            ),
        },
    )
    provider = SimulatorStateProvider(
        state_store=_FakeStateStore(sim_state),
        score_catalog_path=score_file,
        reference_date="2026-12-13",
    )

    shell = PfmallShell(ShellConfig(state_provider=provider))
    shell.register_manifest(
        FoundUpManifest(
            foundup_id="eduit",
            name="EDUIT",
            tier="F0_DAE",
            lifecycle_stage="incubating",
            token_symbol="",
            is_invite_only=True,
        )
    )

    assert provider.get_foundup_state("eduit").score_overlay["status"] == "unreviewed"
    assert provider.get_foundup_state("trade").score_overlay["status"] == "unknown"

    # Update ONE record dynamically on disk: no HTML, slide, or engine rewrite.
    updated = FoundUpScoreCatalog(
        schema_version="1.0.0",
        rubric_version=RUBRIC_VERSION,
        as_of="2026-12-13",
        records=(
            FoundUpScoreRecord(
                foundup_id="eduit",
                eligibility="member_catalog",
                wsp15_mps=15,
                assessed_inputs=_assessed_inputs(4, 5, 4, 4),
                cabr_score=0.72,
                f_stage="F0_DAE",
                reviewer="012",
                as_of="2026-12-13",
                status="assessed",
            ),
            initial.records[1],
        ),
    )
    score_file.write_text(json.dumps(updated.to_dict()), encoding="utf-8")
    exported_after = export_public_scores_file(score_file, public_export, reference_date="2026-12-13")

    sim_overlay = provider.get_foundup_state("eduit")
    tile = shell.build_foundup_tile("eduit")

    assert sim_overlay.score_overlay["status"] == "assessed"
    assert sim_overlay.score_overlay["assessed_inputs"]["total"] == 17
    assert tile.score_overlay["assessed_inputs"]["total"] == 17
    assert tile.score_overlay["wsp15_mps"] == 15
    assert tile.score_overlay["cabr_score"] == 0.72
    # Score never grants class promotion, token issuance, or access alone.
    assert tile.tier == "F0_DAE"
    assert tile.lifecycle_stage == "incubating"
    assert tile.token_symbol == ""
    assert tile.is_invite_only is True
    assert tile.score_overlay["grants_promotion"] is False
    assert tile.score_overlay["grants_token_or_access"] is False
    assert "trade" not in exported_after["scores"]

    node = shutil.which("node")
    if node:
        vm_check = (
            "import assert from 'node:assert/strict';"
            "import { readFileSync } from 'node:fs';"
            "import { createContext, runInContext } from 'node:vm';"
            f"const planesSrc = readFileSync({json.dumps(str(REPO_ROOT / 'public/member/js/mall-planes.js'))}, 'utf8');"
            f"const payload = JSON.parse(readFileSync({json.dumps(str(public_export))}, 'utf8'));"
            "const el = () => ({ _h: '', className: '', set innerHTML(v){this._h=v;}, get innerHTML(){return this._h;}, set textContent(v){this._h=String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');}, addEventListener(){}, removeAttribute(){}, setAttribute(){} });"
            "const body = el();"
            "const doc = { getElementById: id => id === 'foundupViewBody' ? body : el(), createElement: () => el(), addEventListener(){} };"
            "const ctx = createContext({ document: doc, window: {}, URL, CustomEvent: function(n,o){this.type=n;this.detail=o?.detail;} });"
            "runInContext(planesSrc, ctx);"
            "ctx.window.mallPlanes.setFoundUpScores(payload);"
            "const article = ctx.window.mallPlanes.createAboutContent({ foundupId: 'eduit', name: 'EDUIT' });"
            "assert.ok(article.innerHTML.includes('Assessed (17)'));"
            "assert.ok(article.innerHTML.includes('WSP15 MPS</b> 15'));"
            "assert.equal(ctx.window.mallPlanes.getFoundUpScore('trade').status, 'unknown');"
        )
        proc = subprocess.run(
            [node, "--input-type=module", "-e", vm_check],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
