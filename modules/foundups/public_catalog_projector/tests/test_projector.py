"""Tests for the scope-free Public FoundUp Catalog projector (Phase 1).

Proves the load-bearing safety properties:
  - generator produces a scope-free projection (allowlist-only) from a registry.
  - validator REJECTS a projection containing a member-scoped field (the core
    fail-closed leak guard).
  - validator confirms derived-from-registry (entries/values match; rejects an
    invented entry and a drifted value).
  - round-trip: generate -> validate passes on the committed real artifact.
  - the projection path does NOT read the member runtime catalog.
"""

from __future__ import annotations

import json
from itertools import product
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from modules.foundups.public_catalog_projector.src.projector import (
    KNOWN_MEMBER_SCOPED_FIELDS,
    PUBLIC_ALLOWLIST,
    PUBLIC_ALLOWLIST_SET,
    DEFAULT_PROJECTION_PATH,
    SourceError,
    find_repo_root,
    generate_projection,
    load_registry,
    rule_A_allowlist_only,
    rule_B_derived_from_registry,
    rule_B_filter_completeness,
    validate_projection,
)


# --- Synthetic fixtures ---------------------------------------------------


def _registry() -> dict:
    """A registry with two eligible entries + one not_portfolio entry."""
    return {
        "schema_version": "1.0.0",
        "last_updated": "2026-06-13T00:00:00Z",
        "entities": [
            {
                "foundup_id": "alpha",
                "display_name": "Alpha",
                "stage": "incubating",
                "public_surface_status": "discoverable",
                "mall_entry_status": "discoverable_only",
                "entity_type": "foundup",
                "module_path": "modules/foundups/alpha",
                "implementation_status": "IMPLEMENTED",
                "token_status": "EXISTS",
                "token_symbol": "ALPHA",
                "portfolio_status": "portfolio_candidate",
                "poc_landing_status": "functional",
                "website_url": None,
                "poc_url": "https://example.com/alpha",
                "app_url": None,
                "github_url": None,
                "docs_url": None,
                "screenshot_url": None,
                "public_summary": "Alpha foundup",
                "portfolio_priority": 1,
                "portfolio_ready": False,
            },
            {
                "foundup_id": "holoindex_prod_01",
                "display_name": "HoloIndex",
                "stage": "proto",
                "public_surface_status": "listed",
                "mall_entry_status": "listed",
                "entity_type": "infra_service",
                "module_path": "modules/foundups/holoindex_prod_01",
                "implementation_status": "IMPLEMENTED",
                "token_status": "TOKEN_DEFERRED",
                "token_symbol": None,
                "portfolio_status": "portfolio_candidate",
                "poc_landing_status": "polished",
                "website_url": "https://foundups.com/holoindex",
                "poc_url": None,
                "app_url": None,
                "github_url": None,
                "docs_url": None,
                "screenshot_url": None,
                "public_summary": "HoloIndex dual identity surface",
                "portfolio_priority": 3,
                "portfolio_ready": False,
            },
            {
                "foundup_id": "hidden",
                "display_name": "Hidden",
                "stage": "incubating",
                "public_surface_status": "hidden",
                "mall_entry_status": "not_listed",
                "entity_type": "foundup",
                "module_path": "modules/foundups/hidden",
                "implementation_status": "IMPLEMENTED",
                "token_status": "NOT_APPLICABLE",
                "token_symbol": None,
                "portfolio_status": "not_portfolio",
                "poc_landing_status": "none",
                # member-scoped-looking runtime data that must NEVER be projected
                "subscriber_count": 9999,
            },
        ],
    }


# --- Generator: scope-free projection -------------------------------------


def test_generator_produces_scope_free_projection():
    projection = generate_projection(_registry())
    # Only the two eligible entries are projected.
    ids = {e["foundup_id"] for e in projection["entities"]}
    assert ids == {"alpha", "holoindex_prod_01"}
    # Every field on every entry is on the public allowlist (scope-free).
    for entity in projection["entities"]:
        for key in entity:
            assert key in PUBLIC_ALLOWLIST_SET, f"non-allowlisted field leaked: {key}"
    # No member-scoped key appears anywhere in the projection.
    for entity in projection["entities"]:
        for member_key in KNOWN_MEMBER_SCOPED_FIELDS:
            assert member_key not in entity


def test_generator_marks_holoindex_dual_identity():
    projection = generate_projection(_registry())
    holo = next(e for e in projection["entities"] if e["foundup_id"] == "holoindex_prod_01")
    assert holo.get("is_dual_identity") is True


def test_generator_excludes_not_portfolio_entries():
    projection = generate_projection(_registry())
    ids = {e["foundup_id"] for e in projection["entities"]}
    assert "hidden" not in ids


def test_generator_output_self_validates():
    registry = _registry()
    projection = generate_projection(registry)
    report = validate_projection(projection, registry)
    assert report.is_safe, [v.to_dict() for v in report.violations]
    assert report.error_count == 0


# --- Leak guard: validator REJECTS member-scoped fields (CORE GUARD) -------


@pytest.mark.parametrize("member_field", list(KNOWN_MEMBER_SCOPED_FIELDS))
def test_validator_rejects_each_known_member_scoped_field(member_field):
    """Fail-closed proof: ANY known member-scoped field rejects the projection."""
    registry = _registry()
    projection = generate_projection(registry)
    # Inject a member-scoped field into the first projection entry.
    projection["entities"][0][member_field] = "LEAKED_MEMBER_DATA"
    report = validate_projection(projection, registry)
    assert not report.is_safe, f"leak guard failed to trip for {member_field}"
    a_hits = [
        v for v in report.violations
        if v.rule_id == "A" and v.field == member_field
    ]
    assert len(a_hits) == 1
    assert a_hits[0].severity == "error"
    assert "MEMBER-SCOPED" in a_hits[0].message


def test_validator_rejects_arbitrary_non_allowlisted_field():
    """Allowlist-only is structural: even an unknown junk field rejects."""
    registry = _registry()
    projection = generate_projection(registry)
    projection["entities"][0]["totally_new_internal_field"] = "x"
    violations = rule_A_allowlist_only(projection)
    assert any(v.field == "totally_new_internal_field" for v in violations)
    report = validate_projection(projection, registry)
    assert not report.is_safe


def test_validator_rejects_videos_payload_specifically():
    """Explicit canonical leak case: the runtime 'videos' array must reject."""
    registry = _registry()
    projection = generate_projection(registry)
    projection["entities"][1]["videos"] = [{"id": "abc", "private": True}]
    report = validate_projection(projection, registry)
    assert not report.is_safe
    assert any(v.rule_id == "A" and v.field == "videos" for v in report.violations)


# --- Derived-from-registry: invented entry + drift ------------------------


def test_validator_rejects_invented_entry():
    registry = _registry()
    projection = generate_projection(registry)
    projection["entities"].append(
        {
            "foundup_id": "phantom",
            "display_name": "Phantom",
            "portfolio_status": "portfolio_candidate",
            "poc_landing_status": "functional",
            "portfolio_ready": False,
        }
    )
    violations = rule_B_derived_from_registry(projection, registry)
    assert any(v.field == "foundup_id" and v.entity == "phantom" for v in violations)
    report = validate_projection(projection, registry)
    assert not report.is_safe


def test_validator_rejects_drifted_value():
    registry = _registry()
    projection = generate_projection(registry)
    # Drift a value away from its registry-derived expected value.
    projection["entities"][0]["display_name"] = "Tampered Name"
    violations = rule_B_derived_from_registry(projection, registry)
    drift = [v for v in violations if v.field == "display_name"]
    assert len(drift) == 1
    assert drift[0].expected == "Alpha"
    assert drift[0].actual == "Tampered Name"
    report = validate_projection(projection, registry)
    assert not report.is_safe


def test_validator_rejects_not_portfolio_entry_in_projection():
    registry = _registry()
    projection = generate_projection(registry)
    # Force a not-eligible entity into the projection with matching shape.
    projection["entities"].append(
        {
            "foundup_id": "hidden",
            "display_name": "Hidden",
            "portfolio_status": "not_portfolio",
            "poc_landing_status": "none",
            "portfolio_ready": False,
        }
    )
    violations = rule_B_filter_completeness(projection, registry)
    assert any(v.entity == "hidden" for v in violations)
    report = validate_projection(projection, registry)
    assert not report.is_safe


def test_clean_projection_passes_all_guards():
    registry = _registry()
    projection = generate_projection(registry)
    assert rule_A_allowlist_only(projection) == []
    assert rule_B_derived_from_registry(projection, registry) == []
    assert rule_B_filter_completeness(projection, registry) == []


# --- Purity: validation never mutates inputs ------------------------------


def test_validation_does_not_mutate_inputs():
    registry = _registry()
    projection = generate_projection(registry)
    reg_before = deepcopy(registry)
    proj_before = deepcopy(projection)
    validate_projection(projection, registry)
    assert registry == reg_before
    assert projection == proj_before


# --- Round-trip against the real committed artifact -----------------------


def test_round_trip_real_registry_generate_validate():
    repo_root = find_repo_root()
    registry = load_registry(repo_root)
    projection = generate_projection(registry)
    report = validate_projection(projection, registry)
    assert report.is_safe, [v.to_dict() for v in report.violations]


def test_registered_move2japan_public_housing_poc_projection():
    """The existing tenant exposes public housing without app or token promotion."""
    registry = load_registry(find_repo_root())
    entries = [e for e in registry["entities"] if e["foundup_id"] == "move2japan"]
    assert len(entries) == 1
    entry = entries[0]
    assert entry["entity_type"] == "foundup"
    assert entry["stage"] == "incubating"
    assert entry["poc_status"] == "poc"
    assert entry["public_surface_status"] == "discoverable"
    assert entry["mall_entry_status"] == "discoverable_only"
    assert entry["prototype_gate_status"] == "pending"
    assert entry["public_url_or_route"] == "/f/move2japan"
    assert entry["token_status"] == "TOKEN_DEFERRED"
    assert entry["token_symbol"] is None and entry["app_url"] is None
    assert entry["portfolio_ready"] is False

    projection = generate_projection(registry)
    projected = [e for e in projection["entities"] if e["foundup_id"] == "move2japan"]
    assert len(projected) == 1
    item = projected[0]
    assert item["poc_url"] == "https://foundups.com/member/?foundup=move2japan"
    assert item["poc_url"] == entry["poc_url"]
    assert "token_symbol" not in item and item["app_url"] is None
    assert set(item).issubset(PUBLIC_ALLOWLIST_SET)
    assert not set(item).intersection(KNOWN_MEMBER_SCOPED_FIELDS)
    assert validate_projection(projection, registry).is_safe


def test_move2japan_manifest_declares_same_shell_poc_and_isolated_namespace():
    """Registration is declarative; it cannot authorize publisher or agent work."""
    from modules.foundups.agent.src.foundup_manifest_validator import validate_manifest_file

    root = find_repo_root()
    registry = load_registry(root)
    entry = next(e for e in registry["entities"] if e["foundup_id"] == "move2japan")
    assert entry["manifest_status"] == "exists"
    path = root / entry["manifest_path"]
    manifest = json.loads(path.read_text(encoding="utf-8"))
    assert manifest["foundup_id"] == "move2japan"
    assert manifest["routing_prefix"] == entry["public_url_or_route"] == "/f/move2japan"
    assert manifest["data_namespace"] == "idb_move2japan"
    assert manifest["entry_url"] == entry["poc_url"]
    assert manifest["launch_readiness"] == "discoverable_only"
    assert manifest["required_subscription_tier"] == "free"
    assert manifest["is_invite_only"] is entry["invite_required"] is False
    assert manifest["token_status"] == "TOKEN_DEFERRED"
    assert manifest["token_symbol"] is None
    assert manifest["agent_routes"] == []
    assert manifest["signature"] == ""
    readiness = manifest["build_contract"]["readiness"]
    assert readiness["manifest_ready"] is False
    assert readiness["build_ready"] is False
    assert readiness["autonomous_execution_ready"] is False
    assert manifest["execution_routing"]["declarative_only"] is True
    assert manifest["execution_routing"]["can_self_authorize"] is False
    result = validate_manifest_file(path)
    assert result.ok, result.errors


def test_committed_artifact_is_safe_and_scope_free():
    """The committed public_catalog.json validates clean against the registry."""
    repo_root = find_repo_root()
    registry = load_registry(repo_root)
    artifact_path = repo_root / DEFAULT_PROJECTION_PATH
    assert artifact_path.exists(), "committed artifact public/f/public_catalog.json missing"
    projection = json.loads(artifact_path.read_text(encoding="utf-8"))
    report = validate_projection(projection, registry)
    assert report.is_safe, [v.to_dict() for v in report.violations]
    # Belt-and-braces: artifact keys are a subset of the allowlist.
    for entity in projection["entities"]:
        for key in entity:
            assert key in PUBLIC_ALLOWLIST_SET


def test_committed_artifact_matches_freshly_generated():
    """The committed artifact equals a fresh generation (DERIVED, not stale)."""
    repo_root = find_repo_root()
    registry = load_registry(repo_root)
    fresh = generate_projection(registry)
    artifact_path = repo_root / DEFAULT_PROJECTION_PATH
    committed = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert committed == fresh, "committed artifact drifted from registry generation"


# --- Projection path independence from the member runtime catalog ----------


def test_projection_path_never_reads_member_runtime_catalog():
    """Generation + validation must succeed even if the member runtime catalog
    is absent, proving the projection path does NOT depend on it (leak guard C).
    """
    registry = _registry()
    projection = generate_projection(registry)
    report = validate_projection(projection, registry)
    assert report.is_safe
    # No code path here touched mall-video-catalog.json; the member catalog is
    # not even loaded by load_registry. Asserting the public API surface does
    # not expose a runtime-catalog loader.
    from modules.foundups.public_catalog_projector.src import projector as mod
    public_loaders = [n for n in dir(mod) if n.startswith("load_")]
    assert public_loaders == ["load_registry"], public_loaders


# --- CLI fail-closed semantics --------------------------------------------


@pytest.mark.parametrize("alias", ["amibot", "constructor", "__proto__", "a_12"])
@pytest.mark.parametrize("visibility", ["discoverable", "listed", "promoted"])
def test_explicit_visible_alias_round_trip(alias, visibility):
    registry = _registry()
    registry["entities"][0].update(public_discovery_alias=alias, public_surface_status=visibility)
    projection = generate_projection(registry)
    assert projection["entities"][0]["public_discovery_alias"] == alias
    assert validate_projection(projection, registry).is_safe


@pytest.mark.parametrize("visibility", [None, "hidden", "unrecognized"])
def test_concealed_canonical_and_alias_rejected_independently(visibility):
    registry = _registry()
    entry = registry["entities"][0]
    entry["public_discovery_alias"] = "amibot"
    stale = generate_projection(registry)
    entry["public_surface_status"] = visibility
    fresh = generate_projection(registry)
    assert [item["foundup_id"] for item in fresh["entities"]] == ["holoindex_prod_01"]
    report = validate_projection(fresh, registry)
    assert report.is_safe and report.stats["registry_portfolio_eligible"] == 1
    assert not validate_projection(stale, registry).is_safe
    del stale["entities"][0]["public_discovery_alias"]
    assert not validate_projection(stale, registry).is_safe


def test_visibility_matrix_matches_registry_schema_and_preserves_member_independence():
    from modules.foundups.pfmall.member_catalog_export import is_legacy_mall_eligible

    schema = json.loads((find_repo_root() / "modules/foundups/foundup_registry.schema.json")
                        .read_text(encoding="utf-8"))
    defs = schema["$defs"]
    registry = _registry()
    entry = registry["entities"][0]
    registry["entities"] = [entry]
    entry["public_discovery_alias"] = "amibot"
    for stage, surface, listing, portfolio in product(
        defs["LifecycleStage"]["enum"], defs["PublicSurfaceStatus"]["enum"],
        defs["RegistryEntry"]["properties"]["mall_entry_status"]["enum"], defs["PortfolioStatus"]["enum"],
    ):
        entry.update(stage=stage, public_surface_status=surface, mall_entry_status=listing,
                     portfolio_status=portfolio)
        projection = generate_projection(registry)
        report = validate_projection(projection, registry)
        public = surface != "hidden" and portfolio != "not_portfolio"
        member = surface != "hidden" and listing in {"listed", "discoverable_only"}
        assert report.is_safe and report.stats["registry_portfolio_eligible"] == int(public)
        assert [(row["foundup_id"], row["public_discovery_alias"]) for row in projection["entities"]] == (
            [("alpha", "amibot")] if public else []
        )
        assert is_legacy_mall_eligible("alpha", {"alpha": entry}) is member


@pytest.mark.parametrize("key", ["stage", "public_surface_status", "mall_entry_status", "portfolio_status"])
@pytest.mark.parametrize("value", [None, False, 1, [], {}, "", "unknown", "listed ", "MISSING"])
def test_invalid_decision_fails_closed_for_both_catalogs(key, value):
    from modules.foundups.pfmall.member_catalog_export import is_legacy_mall_eligible

    registry = _registry()
    entry = registry["entities"][0]
    entry["public_discovery_alias"] = "amibot"
    stale = generate_projection(registry)
    if value == "MISSING":
        del entry[key]
    else:
        entry[key] = value
    assert not is_legacy_mall_eligible("alpha", {"alpha": entry})
    assert [e["foundup_id"] for e in generate_projection(registry)["entities"]] == ["holoindex_prod_01"]
    assert not validate_projection(stale, registry).is_safe
    del stale["entities"][0]["public_discovery_alias"]
    assert not validate_projection(stale, registry).is_safe


@pytest.mark.parametrize("damage", ["duplicate", "missing", "extra", "typed", "id", "malformed", "envelope"])
def test_reject_forged_payload(damage):
    registry = _registry()
    projection = generate_projection(registry)
    rows = projection["entities"]
    if damage == "duplicate":
        rows.append(deepcopy(rows[0]))
    elif damage == "missing":
        del rows[0]["display_name"]
    elif damage == "extra":
        rows[0]["mission"] = None
    elif damage == "typed":
        rows[0]["portfolio_ready"] = 0
    elif damage == "id":
        rows[0]["foundup_id"] = []
    elif damage == "malformed":
        rows[0] = None
    else:
        projection["videos"] = ["private"]
    assert not validate_projection(projection, registry).is_safe


@pytest.mark.parametrize("alias", [None, "", 1, True, [], {}, "Upper", "two words", "a-b",
                                  "a/b", "a\\b", "%61", "a\n", "é", "a?b", "a#b"])
def test_alias_malformed_rejected_even_when_hidden(alias):
    registry = _registry()
    clean = generate_projection(registry)
    registry["entities"][-1]["public_discovery_alias"] = alias
    with pytest.raises(SourceError, match="public_discovery_alias"):
        generate_projection(registry)
    with pytest.raises(SourceError, match="public_discovery_alias"):
        validate_projection(clean, registry)


@pytest.mark.parametrize("alias", ["alpha", "hidden", "holoindex_prod_01"])
def test_alias_cannot_claim_any_canonical_id(alias):
    registry = _registry()
    registry["entities"][0].update(public_discovery_alias=alias, public_surface_status="listed")
    with pytest.raises(SourceError, match="collides"):
        generate_projection(registry)


@pytest.mark.parametrize("reverse", [False, True])
def test_hidden_alias_reserves_name_before_filtering(reverse):
    registry = _registry()
    registry["entities"][0]["public_discovery_alias"] = "same_alias"
    registry["entities"][-1]["public_discovery_alias"] = "same_alias"
    if reverse:
        registry["entities"].reverse()
    with pytest.raises(SourceError, match="collides"):
        generate_projection(registry)


@pytest.mark.parametrize("change", ["omit", "null", "different", "hidden", "absent"])
def test_alias_validator_checks_presence_and_value(change):
    registry = _registry()
    entry = registry["entities"][0]
    entry.update(public_discovery_alias="amibot", public_surface_status="listed")
    projection = generate_projection(registry)
    item = projection["entities"][0]
    if change == "omit":
        del item["public_discovery_alias"]
    elif change == "hidden":
        entry["public_surface_status"] = "hidden"
    elif change == "absent":
        del entry["public_discovery_alias"]
        item["public_discovery_alias"] = None
    else:
        item["public_discovery_alias"] = None if change == "null" else "other"
    report = validate_projection(projection, registry)
    assert not report.is_safe
    assert any(v.rule_id == "B_alias" for v in report.violations)


def test_hidden_eligible_alias_omitted_ineligible_entity_stays_excluded():
    registry = _registry()
    registry["entities"][-1].update(public_discovery_alias="hidden_alias", public_surface_status="listed")
    assert all(e["foundup_id"] != "hidden" for e in generate_projection(registry)["entities"])


@pytest.mark.parametrize("fid", ["bad/name", "bad\n", None, "alpha"])
def test_alias_rejects_invalid_or_duplicate_target_identity(fid):
    registry = _registry()
    registry["entities"][1].update(foundup_id=fid, public_discovery_alias="amibot")
    with pytest.raises(SourceError, match="canonical"):
        generate_projection(registry)


@pytest.mark.parametrize("alias,valid", [("amibot", True), ("__proto__", True), ("", False),
                                       (None, False), (1, False), ("A", False), ("a\n", False),
                                       ("a/b", False), ("%61", False)])
def test_registry_alias_schema_enforces_exact_slug(alias, valid):
    from jsonschema import Draft202012Validator
    schema = json.loads((find_repo_root() / "modules/foundups/foundup_registry.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema["$defs"]["RegistryEntry"]["properties"]["public_discovery_alias"])
    assert validator.is_valid(alias) is valid


def test_cli_rejects_stale_withdrawn_project_without_touching_artifact(tmp_path):
    registry = _registry()
    entry = registry["entities"][0]
    entry["public_discovery_alias"] = "amibot"
    stale = generate_projection(registry)
    entry["public_surface_status"] = "hidden"
    entry["mall_entry_status"] = "not_listed"
    source = tmp_path / "modules/foundups/foundup_registry.json"
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps(registry), encoding="utf-8")
    artifact = tmp_path / DEFAULT_PROJECTION_PATH
    artifact.parent.mkdir(parents=True)
    artifact.write_text(json.dumps(stale), encoding="utf-8")
    before = artifact.read_bytes()
    result = subprocess.run(
        [sys.executable, "-m", "modules.foundups.public_catalog_projector",
         "--validate", "--repo-root", str(tmp_path), "--json"],
        cwd=find_repo_root(), capture_output=True, text=True,
    )
    assert result.returncode == 1, result.stderr
    assert {v["rule_id"] for v in json.loads(result.stdout)["violations"]} == {"B", "B_alias"}
    assert artifact.read_bytes() == before


def test_cli_check_exit_0_against_real_repo():
    result = subprocess.run(
        [sys.executable, "-m", "modules.foundups.public_catalog_projector", "--check"],
        cwd=str(find_repo_root()),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "is SAFE" in result.stdout


def test_cli_validate_exit_0_against_committed_artifact():
    result = subprocess.run(
        [sys.executable, "-m", "modules.foundups.public_catalog_projector", "--validate"],
        cwd=str(find_repo_root()),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_cli_exit_2_when_registry_missing(tmp_path: Path):
    repo = tmp_path
    (repo / "modules/foundups").mkdir(parents=True)
    (repo / "WSP_framework").mkdir()
    (repo / "public/f").mkdir(parents=True)
    # registry intentionally NOT created.
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "modules.foundups.public_catalog_projector",
            "--check",
            "--repo-root",
            str(repo),
        ],
        cwd=str(find_repo_root()),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2, result.stderr
