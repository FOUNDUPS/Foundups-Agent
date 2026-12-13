#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Teach Me manifest + registry-entry contract tests."""

from __future__ import annotations

import json
from pathlib import Path

from modules.foundups.agent.src.foundup_manifest_validator import (
    validate_manifest_file,
)
from modules.foundups.public_catalog_projector.src.projector import (
    generate_projection,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
MANIFEST = REPO_ROOT / "modules/foundups/teachme/foundup_manifest.json"
REGISTRY = REPO_ROOT / "modules/foundups/foundup_registry.json"


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def _registry_entry() -> dict:
    entries = [e for e in _registry()["entities"] if e["foundup_id"] == "teachme"]
    assert len(entries) == 1, "exactly one teachme registry entry expected"
    return entries[0]


def test_teachme_manifest_validates():
    result = validate_manifest_file(MANIFEST)
    assert result.ok, result.errors


def test_teachme_manifest_identity_and_namespaces():
    m = _manifest()
    assert m["foundup_id"] == "teachme"
    assert m["project_ticker"] == "TEACHME"
    assert m["token_status"] == "TOKEN_DEFERRED"
    assert m["token_symbol"] is None
    assert m["routing_prefix"] == "/f/teachme"
    assert m["data_namespace"] == "idb_teachme"
    assert m["entry_url"] == ""
    assert m["build_contract"]["foundup_id"] == "teachme"
    assert m["build_contract"]["module_path"] == "modules/foundups/teachme"


def test_teachme_readiness_flags_all_false():
    r = _manifest()["build_contract"]["readiness"]
    assert r["manifest_ready"] is False
    assert r["build_ready"] is False
    assert r["autonomous_execution_ready"] is False


def test_teachme_execution_routing_locked_down():
    er = _manifest()["execution_routing"]
    assert er["external_agent_allowed"] is False
    assert er["declarative_only"] is True
    assert er["can_self_authorize"] is False
    assert _manifest()["build_contract"]["dry_run"]["default"] is True


def test_teachme_registry_entry_is_hidden_incubating_no_overclaim():
    e = _registry_entry()
    assert e["entity_type"] == "foundup"
    assert e["project_ticker"] == "TEACHME"
    assert e["module_path"] == "modules/foundups/teachme"
    assert e["manifest_path"] == "modules/foundups/teachme/foundup_manifest.json"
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


def test_teachme_hidden_candidate_absent_from_public_projection():
    projection = generate_projection(_registry())
    assert all(entry["foundup_id"] != "teachme" for entry in projection["entities"])
