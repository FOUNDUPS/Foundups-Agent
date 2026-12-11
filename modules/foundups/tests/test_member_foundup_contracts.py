"""Keep member project metadata and proposed services consistent with the registry."""
import json
import re
from pathlib import Path

import pytest

from modules.foundups.agent.src.foundup_manifest_validator import validate_manifest_file
from modules.foundups.public_catalog_projector.src.projector import generate_projection

ROOT = Path(__file__).resolve().parents[3]
REGISTRY = json.loads((ROOT / "modules/foundups/foundup_registry.json").read_text("utf8"))
PROJECT_TYPES = {"foundup", "skeleton_candidate", "external_foundup"}


def test_project_tickers_are_unique_and_match_existing_manifests():
    seen = set()
    for project in REGISTRY["entities"]:
        if project["entity_type"] not in PROJECT_TYPES:
            continue
        ticker = project["project_ticker"]
        assert re.fullmatch(r"[A-Z][A-Z0-9]{1,15}", ticker)
        assert ticker not in seen, (ticker, project["foundup_id"])
        seen.add(ticker)
        path = project.get("manifest_path") or ""
        if path.endswith(".json"):
            manifest = json.loads((ROOT / path).read_text("utf8"))
            assert (manifest.get("project_ticker") or manifest.get("token_symbol")) == ticker


@pytest.mark.parametrize("key", ["ride", "shop"])
def test_proposed_member_project_has_declarative_gates(key):
    project = next(row for row in REGISTRY["entities"] if row["foundup_id"] == key)
    manifest_path = ROOT / project["manifest_path"]
    manifest = json.loads(manifest_path.read_text("utf8"))
    assert validate_manifest_file(manifest_path.as_posix()).ok
    assert manifest["proposed_hostname"] == key + ".foundups.com"
    assert manifest["token_status"] == project["token_status"] == "TOKEN_DEFERRED"
    assert manifest["entry_url"] == ""
    readiness = manifest["build_contract"]["readiness"]
    assert all(readiness[gate] is False for gate in ("manifest_ready", "build_ready", "autonomous_execution_ready"))
    assert project["public_surface_status"] == "hidden"
    assert project["public_url_or_route"] is None
    assert all(entry["foundup_id"] != key for entry in generate_projection(REGISTRY)["entities"])
