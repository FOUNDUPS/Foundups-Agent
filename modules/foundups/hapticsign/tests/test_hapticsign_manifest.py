#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HapticSign manifest, roster reconciliation, and exporter boundary tests."""

from __future__ import annotations

import json
from pathlib import Path

from modules.foundups.agent.src.foundup_manifest_validator import (
    validate_manifest_file,
)
from modules.foundups.hapticsign.src.hapticsign_trust_boundary import (
    reconcile_hapticsign_roster_snapshot,
)
from modules.foundups.pfmall.api import get_default_shell, get_foundup, reset_default_shell
from modules.foundups.pfmall.member_catalog_export import (
    _load_registry_by_id,
    build_mall_catalog,
    is_legacy_mall_eligible,
)
from modules.foundups.pfmall.score_overlay import (
    FoundUpScoreCatalog,
    load_safe_score_map,
    reconcile_foundup_roster,
)
from modules.foundups.public_catalog_projector.src.projector import (
    generate_projection,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
MANIFEST = REPO_ROOT / "modules/foundups/hapticsign/foundup_manifest.json"
REGISTRY = REPO_ROOT / "modules/foundups/foundup_registry.json"
SCORE_CATALOG = REPO_ROOT / "modules/foundups/pfmall/foundup_score_catalog.json"
PUBLIC_SCORES = REPO_ROOT / "public/member/discovery/foundup-scores.json"


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def _registry_entry() -> dict:
    entries = [e for e in _registry()["entities"] if e["foundup_id"] == "hapticsign"]
    assert len(entries) == 1, "exactly one hapticsign registry entry expected"
    return entries[0]


def _score_catalog_raw() -> dict:
    return json.loads(SCORE_CATALOG.read_text(encoding="utf-8"))


def _score_record_raw() -> dict:
    records = [r for r in _score_catalog_raw()["records"] if r["foundup_id"] == "hapticsign"]
    assert len(records) == 1, "exactly one hapticsign score record expected"
    return records[0]


def test_hapticsign_manifest_validates():
    result = validate_manifest_file(MANIFEST)
    assert result.ok, result.errors


def test_hapticsign_manifest_identity_and_namespaces():
    m = _manifest()
    assert m["foundup_id"] == "hapticsign"
    assert m["project_ticker"] == "HAPTIC"
    assert m["token_status"] == "TOKEN_DEFERRED"
    assert m["token_symbol"] is None
    assert m["routing_prefix"] == "/f/hapticsign"
    assert m["data_namespace"] == "idb_hapticsign"
    assert m["entry_url"] == ""
    assert m["build_contract"]["foundup_id"] == "hapticsign"
    assert m["build_contract"]["module_path"] == "modules/foundups/hapticsign"


def test_hapticsign_readiness_flags_all_false():
    r = _manifest()["build_contract"]["readiness"]
    assert r["manifest_ready"] is False
    assert r["build_ready"] is False
    assert r["autonomous_execution_ready"] is False


def test_hapticsign_execution_routing_locked_down():
    er = _manifest()["execution_routing"]
    assert er["external_agent_allowed"] is False
    assert er["declarative_only"] is True
    assert er["can_self_authorize"] is False
    assert _manifest()["build_contract"]["dry_run"]["default"] is True


def test_hapticsign_registry_entry_is_hidden_incubating_no_overclaim():
    e = _registry_entry()
    assert e["entity_type"] == "foundup"
    assert e["project_ticker"] == "HAPTIC"
    assert e["module_path"] == "modules/foundups/hapticsign"
    assert e["manifest_path"] == "modules/foundups/hapticsign/foundup_manifest.json"
    assert e["manifest_status"] == "exists"
    assert e["stage"] == "incubating"
    assert e["tier"] == "F0_DAE"
    assert e["implementation_status"] == "SPECIFIED"
    assert e["public_surface_status"] == "hidden"
    assert e["mall_entry_status"] == "not_listed"
    assert e["token_status"] == "TOKEN_DEFERRED"
    assert e["token_symbol"] is None
    assert e["public_url_or_route"] is None
    assert e["portfolio_ready"] is False


def test_hapticsign_hidden_candidate_absent_from_public_projection():
    projection = generate_projection(_registry())
    assert all(entry["foundup_id"] != "hapticsign" for entry in projection["entities"])


def test_hapticsign_revision_safe_roster_reconciliation_and_exporter_exclusions():
    manifest = _manifest()
    reg_entry = _registry_entry()
    score_record = _score_record_raw()

    snapshot = reconcile_hapticsign_roster_snapshot(manifest, reg_entry, score_record)
    assert snapshot.foundup_id == "hapticsign"
    assert snapshot.public_surface_status == "hidden"
    assert snapshot.score_eligibility == "registry_only"
    assert snapshot.is_public_excluded is True

    score_catalog = FoundUpScoreCatalog.from_json(SCORE_CATALOG)
    hs_score = score_catalog.get("hapticsign")
    assert hs_score is not None
    assert hs_score.eligibility == "registry_only"
    assert hs_score.is_public_safe() is False
    assert hs_score.to_public_dict() is None
    assert "hapticsign" not in score_catalog.export_public_safe_view()["scores"]
    assert "hapticsign" not in load_safe_score_map(SCORE_CATALOG)

    public_scores_file = json.loads(PUBLIC_SCORES.read_text(encoding="utf-8"))
    assert "hapticsign" not in public_scores_file.get("scores", {})

    registry_by_id = _load_registry_by_id(REGISTRY)
    assert is_legacy_mall_eligible("hapticsign", registry_by_id) is False
    reset_default_shell()
    try:
        shell = get_default_shell()
        internal_tile = get_foundup("hapticsign", shell=shell)
        assert internal_tile is not None
        assert internal_tile["foundup_id"] == "hapticsign"
        assert internal_tile["routing_prefix"] == "/f/hapticsign"

        mall_catalog = build_mall_catalog(shell=shell, registry_path=REGISTRY)
        assert all(item["foundup_id"] != "hapticsign" for item in mall_catalog)

        projection = generate_projection(_registry())
        report = reconcile_foundup_roster(
            kitchen_rows=[{"key": "hapticsign", "foundup_id": "hapticsign"}],
            registry_entities=_registry()["entities"],
            mall_catalog_items=mall_catalog,
            public_catalog_entities=projection["entities"],
            score_catalog=score_catalog,
        )
        hs_rows = [row for row in report.rows if row.canonical_id == "hapticsign"]
        assert len(hs_rows) == 1
        row = hs_rows[0]
        assert row.in_registry is True
        assert row.in_mall_catalog is False
        assert row.in_public_catalog is False
        assert row.eligibility == "registry_only"
        assert row.exclusion_reason
    finally:
        reset_default_shell()
