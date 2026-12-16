"""Public payload visibility acceptance gate (PLAY-CA-ROOT-ACCEPTANCE-20261203).

Verifies every actual emitted public payload against the pinned FoundUp registry
(modules/foundups/foundup_registry.json) with explicit hidden negatives,
missing-row guards, and discoverable non-portfolio positives.
"""
from __future__ import annotations

import json
from pathlib import Path

from modules.foundups.pfmall.guest_directory import (
    APPROVED_PUBLIC_SURFACE_STATUSES,
    DISALLOWED_MALL_ENTRY_STATUSES,
    build_guest_directory,
)


REPO_ROOT = Path(__file__).resolve().parents[4]
REGISTRY_PATH = REPO_ROOT / "modules/foundups/foundup_registry.json"
PUBLIC_ROOT = REPO_ROOT / "public"

# Pre-existing origin/main non-FoundUp public media channels / project candidates
# in mall-video-catalog.json and its paginated discovery output.
PREEXISTING_NON_REGISTRY_VIDEO_SOURCES = frozenset({
    "undaodu",
    "foundups_main",
    "antifafm",
    "science_swarm",
    "foundups_house_project",
})


def _load_registry() -> dict[str, dict]:
    raw = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return {e["foundup_id"]: e for e in raw["entities"]}


def _load_discovery_items() -> list[dict]:
    root = json.loads((PUBLIC_ROOT / "member/discovery/catalog.json").read_text(encoding="utf-8"))
    items = list(root["items"])
    nxt = root.get("next")
    while nxt:
        page = json.loads((PUBLIC_ROOT / nxt.lstrip("/")).read_text(encoding="utf-8"))
        items.extend(page["items"])
        nxt = page.get("next")
    return items


def test_hidden_registry_foundups_absent_from_all_emitted_public_payloads():
    """Hidden negatives: zero public_surface_status=='hidden' rows may appear in any public payload."""
    reg = _load_registry()
    hidden_ids = {fid for fid, row in reg.items() if row.get("public_surface_status") == "hidden"}
    assert len(hidden_ids) >= 12, f"Expected >=12 hidden registry rows, observed {sorted(hidden_ids)}"

    guest_dir = json.loads((PUBLIC_ROOT / "member/foundup-directory.json").read_text(encoding="utf-8"))
    guest_ids = {
        guest_dir["tiles"][tid]["metadata"]["foundup_id"]
        for tid in guest_dir["tiles"][guest_dir["root_tile_id"]]["children_tile_ids"]
    }
    discovery_ids = {item["foundup_id"] for item in _load_discovery_items()}
    video_catalog_ids = {
        item["foundup_id"]
        for item in json.loads((PUBLIC_ROOT / "member/mall-video-catalog.json").read_text(encoding="utf-8"))
    }
    mall_catalog_ids = {
        item["foundup_id"]
        for item in json.loads((PUBLIC_ROOT / "member/mall-catalog.json").read_text(encoding="utf-8"))
    }
    public_catalog_ids = {
        item["foundup_id"]
        for item in json.loads((PUBLIC_ROOT / "f/public_catalog.json").read_text(encoding="utf-8"))["entities"]
    }

    for label, emitted in [
        ("public/member/foundup-directory.json", guest_ids),
        ("public/member/discovery/*", discovery_ids),
        ("public/member/mall-video-catalog.json", video_catalog_ids),
        ("public/member/mall-catalog.json", mall_catalog_ids),
        ("public/f/public_catalog.json", public_catalog_ids),
    ]:
        leaked = hidden_ids & emitted
        assert not leaked, f"Hidden FoundUp(s) leaked into {label}: {sorted(leaked)}"


def test_guest_directory_matches_approved_registry_visibility_exact():
    """public/member/foundup-directory.json emits only registry-approved public rows (0 hidden, 0 unregistered)."""
    reg = _load_registry()
    expected_approved = {
        fid
        for fid, row in reg.items()
        if row.get("public_surface_status") in APPROVED_PUBLIC_SURFACE_STATUSES
        and row.get("mall_entry_status") not in DISALLOWED_MALL_ENTRY_STATUSES
        and row.get("parent_foundup_id") != "classaction"
    }
    guest_dir = json.loads((PUBLIC_ROOT / "member/foundup-directory.json").read_text(encoding="utf-8"))
    root_children = guest_dir["tiles"][guest_dir["root_tile_id"]]["children_tile_ids"]
    emitted_ids = {guest_dir["tiles"][tid]["metadata"]["foundup_id"] for tid in root_children}

    assert emitted_ids == expected_approved
    assert len(emitted_ids) == 15
    # Verify unregistered codebase inventory names are never emitted
    for inventory_only in ("shop", "voice", "polyvoice", "hornet_hunter", "identity_shield"):
        assert inventory_only not in emitted_ids
    # Verify generator produces identical graph
    rebuilt = build_guest_directory(json.loads(REGISTRY_PATH.read_text(encoding="utf-8")))
    rebuilt_ids = {
        rebuilt["tiles"][tid]["metadata"]["foundup_id"]
        for tid in rebuilt["tiles"][rebuilt["root_tile_id"]]["children_tile_ids"]
    }
    assert rebuilt_ids == expected_approved


def test_discoverable_non_portfolio_positive_present_in_public_mall_payloads():
    """Discoverable non-portfolio positive: approved non-portfolio FoundUps stay discoverable in public Mall."""
    reg = _load_registry()
    discoverable_non_portfolio = {
        fid
        for fid, row in reg.items()
        if row.get("public_surface_status") == "discoverable"
        and row.get("portfolio_status") == "not_portfolio"
        and row.get("mall_entry_status") not in DISALLOWED_MALL_ENTRY_STATUSES
    }
    assert "voteballots" in discoverable_non_portfolio
    assert "eduit" in discoverable_non_portfolio

    discovery_ids = {item["foundup_id"] for item in _load_discovery_items()}
    mall_catalog_ids = {
        item["foundup_id"]
        for item in json.loads((PUBLIC_ROOT / "member/mall-catalog.json").read_text(encoding="utf-8"))
    }
    guest_dir = json.loads((PUBLIC_ROOT / "member/foundup-directory.json").read_text(encoding="utf-8"))
    guest_ids = {
        guest_dir["tiles"][tid]["metadata"]["foundup_id"]
        for tid in guest_dir["tiles"][guest_dir["root_tile_id"]]["children_tile_ids"]
    }

    for positive in ("voteballots", "eduit", "trade", "magadoom_001", "kids_episodes"):
        assert positive in discoverable_non_portfolio
        assert positive in discovery_ids, f"Discoverable non-portfolio positive missing from discovery: {positive}"
        assert positive in mall_catalog_ids, f"Discoverable non-portfolio positive missing from mall-catalog: {positive}"
        assert positive in guest_ids, f"Discoverable non-portfolio positive missing from foundup-directory: {positive}"


def test_discovery_payload_only_contains_approved_registry_or_preexisting_video_sources():
    """Paginated public discovery emits no hidden, non-listed, or unknown rows."""
    reg = _load_registry()
    discovery_items = _load_discovery_items()
    assert len(discovery_items) == 18
    for item in discovery_items:
        fid = item["foundup_id"]
        if fid in PREEXISTING_NON_REGISTRY_VIDEO_SOURCES:
            continue
        assert fid in reg, f"Unexpected unregistered discovery entry: {fid}"
        row = reg[fid]
        assert row.get("public_surface_status") in APPROVED_PUBLIC_SURFACE_STATUSES
        assert row.get("mall_entry_status") not in DISALLOWED_MALL_ENTRY_STATUSES
    assert any(item["foundup_id"] == "classaction" for item in discovery_items)
