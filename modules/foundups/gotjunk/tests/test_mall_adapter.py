"""Synthetic tests for bounded, reversible GotJunk 2 -> Mall adapter slice."""

import json
from pathlib import Path

import pytest

from modules.foundups.gotjunk.src.mall_adapter import (
    GotJunkMallAdapter,
    LEGACY_IDB_DATABASE,
    LEGACY_IDB_STORE,
    LegacyGotJunkRecord,
    MODE_ADAPTER_ACTIVE,
    MODE_LEGACY_FALLBACK,
    OfflineAdapterQueue,
    get_owner_item,
    map_classification_to_category,
    project_owner_items,
    project_public_listings,
    verify_legacy_adapter_equivalence,
)
from modules.foundups.pfmall.listing_discovery import ListingProviderUnavailable

_FIXTURE_PATH = (
    Path(__file__).resolve().parent / "fixtures" / "gotjunk2_synthetic_fixture.json"
)


def _load_fixture():
    data = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
    records = [LegacyGotJunkRecord.from_mapping(row) for row in data["records"]]
    return records, data["approvals"]


def test_default_fallback_and_reversible_rollback():
    records, _ = _load_fixture()
    queue = OfflineAdapterQueue(online=False)
    queue.enqueue_capture(records[2])  # item-alice-offline-1

    adapter = GotJunkMallAdapter(offline_queue=queue)
    assert adapter.mode == MODE_LEGACY_FALLBACK
    assert adapter.is_adapter_active is False
    assert adapter.state.foundup_id == "gotjunk_001"
    assert adapter.state.routing_prefix == "/f/gotjunk_001"
    assert adapter.state.legacy_db_name == LEGACY_IDB_DATABASE == "got-junk-pwa"
    assert adapter.state.legacy_store_name == LEGACY_IDB_STORE == "captured_items"
    assert adapter.state.legacy_entry_url.startswith("https://")

    activated = adapter.enable_adapter()
    assert activated["previous_mode"] == MODE_LEGACY_FALLBACK
    assert activated["current_mode"] == MODE_ADAPTER_ACTIVE
    assert activated["writes"] == 0
    assert adapter.is_adapter_active is True

    rolled_back = adapter.rollback_to_legacy()
    assert rolled_back["previous_mode"] == MODE_ADAPTER_ACTIVE
    assert rolled_back["current_mode"] == MODE_LEGACY_FALLBACK
    assert rolled_back["legacy_entry_url"] == adapter.state.legacy_entry_url
    assert rolled_back["legacy_storage_preserved"] == "got-junk-pwa/captured_items"
    assert rolled_back["queued_offline_items_preserved"] == 1
    assert rolled_back["writes"] == 0
    assert adapter.is_adapter_active is False


def test_legacy_adapter_equivalence_with_mall_routes_and_prior_slices():
    records, approvals = _load_fixture()
    report = verify_legacy_adapter_equivalence(
        records,
        approvals,
        actor_principal_id="owner_alice",
    )
    assert report["equivalent"] is True
    assert report["foundup_id"] == "gotjunk_001"
    assert report["default_mode"] == MODE_LEGACY_FALLBACK
    assert report["manifest_preserved"] is True
    assert report["public_listing_parity"] is True
    assert report["public_listing_count"] == 2
    assert report["owner_item_parity"] is True
    assert report["owner_item_count"] == 4
    assert report["shell_route_parity"] is True
    assert report["inventory_parity"] is True
    assert report["legacy_storage"] == "got-junk-pwa/captured_items"
    assert all(check["ok"] for check in report["route_checks"])


def test_public_projection_excludes_private_alerts_cross_tenant_and_sensitive_fields():
    records, approvals = _load_fixture()
    public_rows = project_public_listings(records, approvals)
    assert [row["source_item_id"] for row in public_rows] == [
        "item-alice-desk",
        "item-bob-drill",
    ]
    for row in public_rows:
        assert set(row) == {
            "foundup_id",
            "source_item_id",
            "source_collection",
            "title",
            "category",
            "deep_link",
        }
        assert row["foundup_id"] == "gotjunk_001"
        assert row["deep_link"].startswith("/f/gotjunk_001/listings/")
        rendered = str(row)
        for sensitive in ("owner_alice", "owner_bob", "35.6", "139.6", "synthetic://", "price"):
            assert sensitive not in rendered


def test_owner_isolation_and_cross_foundup_denial():
    records, _ = _load_fixture()
    alice_items = project_owner_items(records, actor_principal_id="owner_alice")
    assert [item["source_item_id"] for item in alice_items] == [
        "item-alice-desk",
        "item-alice-draft",
        "item-alice-offline-1",
        "item-alice-alert",
    ]
    bob_items = project_owner_items(records, actor_principal_id="owner_bob")
    assert [item["source_item_id"] for item in bob_items] == [
        "item-bob-drill",
        "item-bob-private",
    ]

    with pytest.raises(PermissionError):
        get_owner_item(
            records,
            item_id="item-alice-draft",
            actor_principal_id="owner_bob",
        )
    with pytest.raises(PermissionError):
        get_owner_item(
            records,
            item_id="item-getk-1",
            actor_principal_id="owner_alice",
        )
    with pytest.raises(PermissionError):
        project_owner_items(
            records,
            actor_principal_id="owner_alice",
            foundup_id="getk_001",
        )
    with pytest.raises(PermissionError):
        project_owner_items(records, actor_principal_id="")


def test_offline_queue_dedupe_conflict_blocking_and_inventory_export():
    records, _ = _load_fixture()
    offline_rec = records[2]  # item-alice-offline-1
    queue = OfflineAdapterQueue(online=False)

    first = queue.enqueue_capture(offline_rec)
    assert first["action"] == "enqueued"
    assert first["state"] == "offline_queued"
    assert first["writes"] == 0
    assert len(queue) == 1

    retry = queue.enqueue_capture(offline_rec)
    assert retry["action"] == "deduped"
    assert retry["state"] == "offline_queued"
    assert retry["idempotency_key"] == first["idempotency_key"]
    assert retry["retry_count"] == 1
    assert len(queue) == 1

    conflicting = LegacyGotJunkRecord(
        item_id=offline_rec.item_id,
        owner_uid="owner_bob",
        foundup_id="gotjunk_001",
        source_system=offline_rec.source_system,
        classification="share",
        status="draft",
        title="Hijacked capture",
        content_sha256=offline_rec.content_sha256,
    )
    with pytest.raises(ValueError):
        queue.enqueue_capture(conflicting)

    with pytest.raises(PermissionError):
        queue.enqueue_capture(records[-1])  # getk_001 record

    summary = queue.run_inventory_dry_run()
    assert summary["dry_run"] is True
    assert summary["unique_candidates"] == 1
    assert summary["blocked_rows"] == 0
    assert summary["writes"] == 0
    assert summary["cutover_authorized"] is False


def test_fail_closed_when_source_or_approvals_missing():
    records, approvals = _load_fixture()
    with pytest.raises(ListingProviderUnavailable):
        project_public_listings(None, approvals)
    with pytest.raises(ListingProviderUnavailable):
        project_public_listings(records, None)


def test_classification_mapping_covers_pillars():
    assert map_classification_to_category("free") == "reuse"
    assert map_classification_to_category("share") == "share"
    assert map_classification_to_category("soup_kitchen") == "mutual_aid"
    assert map_classification_to_category("police") == "alert"
    assert map_classification_to_category("ice") == "alert"
