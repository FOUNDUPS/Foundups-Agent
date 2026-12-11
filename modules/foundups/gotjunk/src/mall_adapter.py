"""Bounded, reversible GotJunk 2 -> Play FoundUps Mall adapter.

Preserves stable FoundUp identity ``gotjunk_001``, legacy Cloud Run fallback
``entry_url``, legacy IndexedDB storage identifiers (``got-junk-pwa`` /
``captured_items``), prior PR #2117 public listing projection rules, and prior
PR #2119 offline metadata-only migration inventory contracts.

Defaults to ``gotjunk1_fallback``; adapter activation is explicit and reversible
with zero live cloud calls or production writes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Mapping, Optional, Sequence

from modules.foundups.gotjunk.src.migration_inventory import (
    FOUNDUP_ID,
    plan_inventory,
)
from modules.foundups.pfmall.listing_discovery import (
    GOTJUNK_ID,
    ListingEvidence,
    ListingProviderUnavailable,
    PublicationApproval,
    SourceItem,
    search_gotjunk_public_listings,
)
from modules.foundups.pfmall.shell_core import RouteKind, create_pfmall_shell

LEGACY_IDB_DATABASE = "got-junk-pwa"
LEGACY_IDB_STORE = "captured_items"

MODE_LEGACY_FALLBACK = "gotjunk1_fallback"
MODE_ADAPTER_ACTIVE = "gotjunk2_adapter"
_VALID_MODES = frozenset({MODE_LEGACY_FALLBACK, MODE_ADAPTER_ACTIVE})

_ITEM_ID_RE = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
_SHA256_RE = re.compile(r"[a-f0-9]{64}\Z")
_SOURCE_SYSTEMS = frozenset({"gotjunk_firestore", "gotjunk_indexeddb", "gotjunk_storage"})
_RECORD_STATUSES = frozenset({
    "review",
    "kept",
    "deleted",
    "draft",
    "listed",
    "browsing",
    "in_cart",
    "skipped",
    "purchased",
    "sold",
    "auction",
})
_INVENTORY_COMPAT_STATUSES = frozenset({
    "review",
    "kept",
    "deleted",
    "draft",
    "listed",
    "browsing",
    "in_cart",
    "skipped",
    "purchased",
})

CLASSIFICATION_TO_MALL_CATEGORY: Mapping[str, str] = {
    "free": "reuse",
    "discount": "reuse",
    "bid": "reuse",
    "share": "share",
    "wanted": "share",
    "food": "mutual_aid",
    "soup_kitchen": "mutual_aid",
    "bbq": "mutual_aid",
    "dry_food": "mutual_aid",
    "pick": "mutual_aid",
    "garden": "mutual_aid",
    "couch": "mutual_aid",
    "camping": "mutual_aid",
    "housing": "mutual_aid",
    "ice": "alert",
    "police": "alert",
}

_EXCLUDED_PUBLIC_CATEGORIES = frozenset({"alert"})
_MODULE_DIR = Path(__file__).resolve().parents[1]
_MANIFEST_PATH = _MODULE_DIR / "foundup_manifest.json"


def load_gotjunk_manifest(manifest_path: Optional[Path] = None) -> dict[str, Any]:
    """Load canonical GotJunk manifest read-only without mutating defaults."""
    target = manifest_path or _MANIFEST_PATH
    data = json.loads(target.read_text(encoding="utf-8"))
    if data.get("foundup_id") != GOTJUNK_ID:
        raise ValueError(f"Expected manifest foundup_id={GOTJUNK_ID!r}, got {data.get('foundup_id')!r}")
    return data


def map_classification_to_category(classification: Optional[str]) -> str:
    """Map GotJunk 1 item classification onto a Mall discovery category."""
    if not isinstance(classification, str):
        return "reuse"
    return CLASSIFICATION_TO_MALL_CATEGORY.get(classification.strip().lower(), "reuse")


@dataclass(frozen=True)
class LegacyGotJunkRecord:
    """In-memory representation of a GotJunk 1 captured/synced item record."""

    item_id: str
    owner_uid: str
    foundup_id: str = GOTJUNK_ID
    source_system: str = "gotjunk_indexeddb"
    classification: str = "free"
    status: str = "draft"
    title: str = ""
    content_sha256: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    price: Optional[float] = None
    blob_ref: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "LegacyGotJunkRecord":
        """Construct a LegacyGotJunkRecord from a synthetic fixture mapping."""
        if not isinstance(data, Mapping):
            raise TypeError("LegacyGotJunkRecord expects a mapping")
        return cls(
            item_id=str(data.get("item_id", "")),
            owner_uid=str(data.get("owner_uid", "")),
            foundup_id=str(data.get("foundup_id", GOTJUNK_ID)),
            source_system=str(data.get("source_system", "gotjunk_indexeddb")),
            classification=str(data.get("classification", "free")),
            status=str(data.get("status", "draft")),
            title=str(data.get("title", "")),
            content_sha256=str(data.get("content_sha256", "")),
            latitude=data.get("latitude"),
            longitude=data.get("longitude"),
            price=data.get("price"),
            blob_ref=data.get("blob_ref"),
            updated_at=data.get("updated_at"),
        )


@dataclass(frozen=True)
class QueuedOfflineEntry:
    """Metadata-bounded offline capture queue entry."""

    idempotency_key: str
    record: LegacyGotJunkRecord
    state: str
    retry_count: int = 0


@dataclass
class GotJunkAdapterState:
    """Reversible rollout state defaulting to GotJunk 1 fallback."""

    mode: str = MODE_LEGACY_FALLBACK
    foundup_id: str = GOTJUNK_ID
    routing_prefix: str = f"/f/{GOTJUNK_ID}"
    legacy_entry_url: str = ""
    legacy_db_name: str = LEGACY_IDB_DATABASE
    legacy_store_name: str = LEGACY_IDB_STORE
    manifest_data_namespace: str = f"idb_{GOTJUNK_ID}"


class _RecordListingEvidenceProvider:
    """Server-side adapter bridging legacy records + independent approvals to #2117."""

    def __init__(
        self,
        records: Sequence[LegacyGotJunkRecord],
        approvals: Mapping[str, Mapping[str, Any]],
    ):
        self._records = list(records)
        self._approvals = approvals

    def list_publication_evidence(self, foundup_id: str, limit: int) -> list[ListingEvidence]:
        if foundup_id != GOTJUNK_ID:
            raise PermissionError("Cross-FoundUp evidence denied")
        if not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("Invalid evidence limit")

        evidence: list[ListingEvidence] = []
        for rec in self._records:
            if not isinstance(rec, LegacyGotJunkRecord):
                raise TypeError("Malformed GotJunk record")
            mall_category = map_classification_to_category(rec.classification)
            if mall_category in _EXCLUDED_PUBLIC_CATEGORIES:
                # Civic/emergency alerts never project into public marketplace listings.
                continue

            raw_approval = self._approvals.get(rec.item_id)
            approval_obj: Optional[PublicationApproval] = None
            if isinstance(raw_approval, Mapping):
                approved_foundup = str(raw_approval.get("foundup_id", GOTJUNK_ID))
                approved_owner = str(raw_approval.get("owner_uid", ""))
                approved_state = str(raw_approval.get("state", ""))
                public_title = str(raw_approval.get("public_title", ""))
                public_category = str(raw_approval.get("public_category", mall_category))
                if (
                    raw_approval.get("privacy_reviewed") is True
                    and raw_approval.get("field_allowlist_version") == "public_listing_v1"
                ):
                    approval_obj = PublicationApproval(
                        foundup_id=approved_foundup,
                        item_id=rec.item_id,
                        owner_uid=approved_owner,
                        state=approved_state,
                        public_title=public_title,
                        public_category=public_category,
                    )

            evidence.append(
                ListingEvidence(
                    source=SourceItem(
                        foundup_id=rec.foundup_id,
                        item_id=rec.item_id,
                        owner_uid=rec.owner_uid,
                        status=rec.status,
                    ),
                    approval=approval_obj,
                )
            )
            if len(evidence) >= limit:
                break
        return evidence


def project_public_listings(
    records: Optional[Sequence[LegacyGotJunkRecord]],
    approvals: Optional[Mapping[str, Mapping[str, Any]]],
    *,
    query: str = "",
    category: Optional[str] = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Project public-only listings via canonical #2117 discovery validation.

    Fails closed with ``ListingProviderUnavailable`` when records or approvals
    are absent or malformed. Never exposes owner UIDs, GPS, blobs, drafts, or alerts.
    """
    if records is None or approvals is None:
        raise ListingProviderUnavailable("Listing source or approval authority missing")
    if not isinstance(records, (list, tuple)) or not isinstance(approvals, Mapping):
        raise ListingProviderUnavailable("Malformed listing source or approval authority")

    provider = _RecordListingEvidenceProvider(records, approvals)
    return search_gotjunk_public_listings(
        provider,
        query=query,
        category=category,
        limit=limit,
    )


def project_owner_items(
    records: Sequence[LegacyGotJunkRecord],
    *,
    actor_principal_id: Optional[str],
    foundup_id: str = GOTJUNK_ID,
    legacy_entry_url: str = "",
) -> list[dict[str, Any]]:
    """Return owner-isolated private + listed item views for ``actor_principal_id``."""
    if foundup_id != GOTJUNK_ID:
        raise PermissionError("Cross-FoundUp item access denied")
    if not isinstance(actor_principal_id, str) or not actor_principal_id.strip():
        raise PermissionError("Authenticated owner principal required")

    actor = actor_principal_id.strip()
    projected: list[dict[str, Any]] = []
    for rec in records:
        if rec.foundup_id != GOTJUNK_ID or rec.owner_uid != actor:
            continue
        projected.append(
            {
                "foundup_id": GOTJUNK_ID,
                "source_item_id": rec.item_id,
                "source_system": rec.source_system,
                "owner_uid": rec.owner_uid,
                "title": rec.title,
                "status": rec.status,
                "classification": rec.classification,
                "mall_category": map_classification_to_category(rec.classification),
                "visibility": "owner_private",
                "deep_link": f"/f/{GOTJUNK_ID}/listings/{rec.item_id}",
                "legacy_fallback_url": legacy_entry_url,
            }
        )
    return projected


def get_owner_item(
    records: Sequence[LegacyGotJunkRecord],
    *,
    item_id: str,
    actor_principal_id: Optional[str],
    foundup_id: str = GOTJUNK_ID,
    legacy_entry_url: str = "",
) -> dict[str, Any]:
    """Fetch a single owner-scoped item; deny cross-owner or cross-FoundUp access."""
    if foundup_id != GOTJUNK_ID:
        raise PermissionError("Cross-FoundUp item access denied")
    if not isinstance(actor_principal_id, str) or not actor_principal_id.strip():
        raise PermissionError("Authenticated owner principal required")

    actor = actor_principal_id.strip()
    for rec in records:
        if rec.item_id != item_id:
            continue
        if rec.foundup_id != GOTJUNK_ID:
            raise PermissionError("Cross-FoundUp item access denied")
        if rec.owner_uid != actor:
            raise PermissionError("Cross-owner item access denied")
        return {
            "foundup_id": GOTJUNK_ID,
            "source_item_id": rec.item_id,
            "source_system": rec.source_system,
            "owner_uid": rec.owner_uid,
            "title": rec.title,
            "status": rec.status,
            "classification": rec.classification,
            "mall_category": map_classification_to_category(rec.classification),
            "visibility": "owner_private",
            "deep_link": f"/f/{GOTJUNK_ID}/listings/{rec.item_id}",
            "legacy_fallback_url": legacy_entry_url,
        }
    raise KeyError(f"Item not found: {item_id}")


class OfflineAdapterQueue:
    """Offline-capable capture queue aligned with #2119 idempotency rules.

    Never writes to live IndexedDB or Firebase and preserves legacy
    ``got-junk-pwa`` / ``captured_items`` naming boundaries.
    """

    def __init__(self, *, online: bool = True):
        self.online = bool(online)
        self._entries_by_source_key: dict[tuple[str, str], QueuedOfflineEntry] = {}

    def set_online(self, online: bool) -> None:
        self.online = bool(online)

    @staticmethod
    def compute_idempotency_key(record: LegacyGotJunkRecord) -> str:
        payload = "\0".join(
            (record.source_system, record.foundup_id, record.item_id, record.content_sha256)
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def enqueue_capture(self, record: LegacyGotJunkRecord) -> dict[str, Any]:
        if not isinstance(record, LegacyGotJunkRecord):
            raise TypeError("Expected LegacyGotJunkRecord")
        if record.foundup_id != GOTJUNK_ID:
            raise PermissionError("Cross-FoundUp offline capture rejected")
        if record.source_system not in _SOURCE_SYSTEMS:
            raise ValueError(f"Unsupported source_system: {record.source_system!r}")
        if not _ITEM_ID_RE.fullmatch(record.item_id):
            raise ValueError(f"Invalid item_id: {record.item_id!r}")
        if not _ITEM_ID_RE.fullmatch(record.owner_uid):
            raise ValueError(f"Invalid owner_uid: {record.owner_uid!r}")
        if not _SHA256_RE.fullmatch(record.content_sha256):
            raise ValueError("Invalid content_sha256")
        if record.status not in _RECORD_STATUSES:
            raise ValueError(f"Unsupported status: {record.status!r}")

        source_key = (record.source_system, record.item_id)
        idempotency_key = self.compute_idempotency_key(record)
        desired_state = "ready_for_sync" if self.online else "offline_queued"

        existing = self._entries_by_source_key.get(source_key)
        if existing is not None:
            if (
                existing.record.owner_uid != record.owner_uid
                or existing.record.content_sha256 != record.content_sha256
                or existing.record.status != record.status
            ):
                raise ValueError("Conflicting owner, digest, or status for existing capture")
            updated = QueuedOfflineEntry(
                idempotency_key=existing.idempotency_key,
                record=existing.record,
                state=desired_state,
                retry_count=existing.retry_count + 1,
            )
            self._entries_by_source_key[source_key] = updated
            return {
                "action": "deduped",
                "item_id": record.item_id,
                "state": updated.state,
                "idempotency_key": updated.idempotency_key,
                "retry_count": updated.retry_count,
                "writes": 0,
            }

        entry = QueuedOfflineEntry(
            idempotency_key=idempotency_key,
            record=record,
            state=desired_state,
            retry_count=0,
        )
        self._entries_by_source_key[source_key] = entry
        return {
            "action": "enqueued",
            "item_id": record.item_id,
            "state": entry.state,
            "idempotency_key": entry.idempotency_key,
            "retry_count": 0,
            "writes": 0,
        }

    def list_entries(self, *, actor_principal_id: Optional[str] = None) -> list[QueuedOfflineEntry]:
        entries = list(self._entries_by_source_key.values())
        if actor_principal_id is None:
            return entries
        return [e for e in entries if e.record.owner_uid == actor_principal_id]

    def __len__(self) -> int:
        return len(self._entries_by_source_key)

    def to_migration_inventory_rows(self) -> list[dict[str, str]]:
        """Export metadata-only rows compatible with #2119 ``plan_inventory``."""
        rows: list[dict[str, str]] = []
        for entry in self._entries_by_source_key.values():
            rec = entry.record
            status = rec.status if rec.status in _INVENTORY_COMPAT_STATUSES else "listed"
            rows.append(
                {
                    "source_system": rec.source_system,
                    "foundup_id": rec.foundup_id,
                    "source_item_id": rec.item_id,
                    "owner_uid": rec.owner_uid,
                    "content_sha256": rec.content_sha256,
                    "status": status,
                }
            )
        return rows

    def run_inventory_dry_run(self) -> dict[str, Any]:
        """Run #2119 dry-run inventory over queued entries with zero writes."""
        return plan_inventory(self.to_migration_inventory_rows())


class GotJunkMallAdapter:
    """Stateful coordinator for the reversible GotJunk 2 adapter slice."""

    def __init__(
        self,
        *,
        manifest_path: Optional[Path] = None,
        offline_queue: Optional[OfflineAdapterQueue] = None,
    ):
        manifest = load_gotjunk_manifest(manifest_path)
        self._manifest = manifest
        self.state = GotJunkAdapterState(
            mode=MODE_LEGACY_FALLBACK,
            foundup_id=manifest["foundup_id"],
            routing_prefix=manifest.get("routing_prefix", f"/f/{GOTJUNK_ID}"),
            legacy_entry_url=manifest.get("entry_url", ""),
            legacy_db_name=LEGACY_IDB_DATABASE,
            legacy_store_name=LEGACY_IDB_STORE,
            manifest_data_namespace=manifest.get("data_namespace", f"idb_{GOTJUNK_ID}"),
        )
        self.offline_queue = offline_queue or OfflineAdapterQueue(online=True)

    @property
    def mode(self) -> str:
        return self.state.mode

    @property
    def is_adapter_active(self) -> bool:
        return self.state.mode == MODE_ADAPTER_ACTIVE

    def enable_adapter(self) -> dict[str, Any]:
        """Activate GotJunk 2 adapter mode without mutating legacy stores."""
        previous = self.state.mode
        self.state.mode = MODE_ADAPTER_ACTIVE
        return {
            "previous_mode": previous,
            "current_mode": self.state.mode,
            "foundup_id": self.state.foundup_id,
            "legacy_entry_url": self.state.legacy_entry_url,
            "legacy_storage_preserved": f"{self.state.legacy_db_name}/{self.state.legacy_store_name}",
            "writes": 0,
        }

    def rollback_to_legacy(self) -> dict[str, Any]:
        """Revert immediately to GotJunk 1 fallback while retaining offline queue state."""
        previous = self.state.mode
        self.state.mode = MODE_LEGACY_FALLBACK
        return {
            "previous_mode": previous,
            "current_mode": self.state.mode,
            "foundup_id": self.state.foundup_id,
            "legacy_entry_url": self.state.legacy_entry_url,
            "legacy_storage_preserved": f"{self.state.legacy_db_name}/{self.state.legacy_store_name}",
            "queued_offline_items_preserved": len(self.offline_queue),
            "writes": 0,
        }

    def project_public_listings(
        self,
        records: Optional[Sequence[LegacyGotJunkRecord]],
        approvals: Optional[Mapping[str, Mapping[str, Any]]],
        *,
        query: str = "",
        category: Optional[str] = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        return project_public_listings(
            records,
            approvals,
            query=query,
            category=category,
            limit=limit,
        )

    def project_owner_items(
        self,
        records: Sequence[LegacyGotJunkRecord],
        *,
        actor_principal_id: Optional[str],
        foundup_id: str = GOTJUNK_ID,
        include_offline_queue: bool = True,
    ) -> list[dict[str, Any]]:
        combined = list(records)
        if include_offline_queue:
            seen_ids = {r.item_id for r in combined}
            for entry in self.offline_queue.list_entries(actor_principal_id=actor_principal_id):
                if entry.record.item_id not in seen_ids:
                    combined.append(entry.record)
        return project_owner_items(
            combined,
            actor_principal_id=actor_principal_id,
            foundup_id=foundup_id,
            legacy_entry_url=self.state.legacy_entry_url,
        )

    def get_owner_item(
        self,
        records: Sequence[LegacyGotJunkRecord],
        *,
        item_id: str,
        actor_principal_id: Optional[str],
        foundup_id: str = GOTJUNK_ID,
    ) -> dict[str, Any]:
        combined = list(records)
        seen_ids = {r.item_id for r in combined}
        for entry in self.offline_queue.list_entries():
            if entry.record.item_id not in seen_ids:
                combined.append(entry.record)
        return get_owner_item(
            combined,
            item_id=item_id,
            actor_principal_id=actor_principal_id,
            foundup_id=foundup_id,
            legacy_entry_url=self.state.legacy_entry_url,
        )


def verify_legacy_adapter_equivalence(
    records: Sequence[LegacyGotJunkRecord],
    approvals: Mapping[str, Mapping[str, Any]],
    *,
    actor_principal_id: str,
    offline_queue: Optional[OfflineAdapterQueue] = None,
    manifest_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Compare GotJunk 1 contracts, #2117 discovery, #2119 inventory, and Mall routing."""
    adapter = GotJunkMallAdapter(manifest_path=manifest_path, offline_queue=offline_queue)
    manifest = adapter._manifest

    # 1. Public discovery parity with canonical #2117 search_gotjunk_public_listings
    public_rows = adapter.project_public_listings(records, approvals, limit=50)
    direct_provider = _RecordListingEvidenceProvider(records, approvals)
    baseline_public_rows = search_gotjunk_public_listings(direct_provider, limit=50)
    public_parity = public_rows == baseline_public_rows

    # 2. Owner-scoped count parity vs raw GotJunk 1 records
    legacy_owner_ids = sorted(
        rec.item_id
        for rec in records
        if rec.foundup_id == GOTJUNK_ID and rec.owner_uid == actor_principal_id
    )
    adapter_owner_rows = adapter.project_owner_items(
        records,
        actor_principal_id=actor_principal_id,
        include_offline_queue=False,
    )
    adapter_owner_ids = sorted(row["source_item_id"] for row in adapter_owner_rows)
    owner_parity = legacy_owner_ids == adapter_owner_ids

    # 3. Mall shell_core route resolution parity for every projected deep link
    repo_foundups_dir = (_MANIFEST_PATH.parents[1]).resolve()
    shell = create_pfmall_shell(search_paths=[repo_foundups_dir])
    shell.boot()
    route_checks: list[dict[str, Any]] = []
    routes_ok = True
    for row in public_rows + adapter_owner_rows:
        deep_link = row["deep_link"]
        target = shell.resolve_route(deep_link)
        expected_subpath = f"/listings/{row['source_item_id']}"
        ok = (
            target.kind == RouteKind.FOUNDUP
            and target.foundup_id == GOTJUNK_ID
            and target.foundup_path == expected_subpath
        )
        if not ok:
            routes_ok = False
        route_checks.append(
            {
                "deep_link": deep_link,
                "kind": target.kind.value,
                "foundup_id": target.foundup_id,
                "foundup_path": target.foundup_path,
                "ok": ok,
            }
        )

    # 4. #2119 metadata-only inventory digest parity
    inv_queue = OfflineAdapterQueue(online=False)
    for rec in records:
        if rec.foundup_id == GOTJUNK_ID and _SHA256_RE.fullmatch(rec.content_sha256):
            inv_queue.enqueue_capture(rec)
    inventory_summary = inv_queue.run_inventory_dry_run()
    expected_rows = inv_queue.to_migration_inventory_rows()
    baseline_inventory = plan_inventory(expected_rows)
    inventory_parity = (
        inventory_summary == baseline_inventory
        and inventory_summary["writes"] == 0
        and inventory_summary["cutover_authorized"] is False
    )

    manifest_preserved = (
        manifest.get("foundup_id") == GOTJUNK_ID
        and manifest.get("routing_prefix") == f"/f/{GOTJUNK_ID}"
        and bool(manifest.get("entry_url"))
        and manifest.get("data_namespace") == f"idb_{GOTJUNK_ID}"
        and adapter.state.legacy_db_name == LEGACY_IDB_DATABASE
        and adapter.state.legacy_store_name == LEGACY_IDB_STORE
    )

    equivalent = all([public_parity, owner_parity, routes_ok, inventory_parity, manifest_preserved])
    return {
        "equivalent": equivalent,
        "foundup_id": GOTJUNK_ID,
        "default_mode": adapter.mode,
        "manifest_preserved": manifest_preserved,
        "public_listing_parity": public_parity,
        "public_listing_count": len(public_rows),
        "owner_item_parity": owner_parity,
        "owner_item_count": len(adapter_owner_rows),
        "shell_route_parity": routes_ok,
        "route_checks": route_checks,
        "inventory_parity": inventory_parity,
        "inventory_digest": inventory_summary["idempotency_set_sha256"],
        "legacy_entry_url": manifest.get("entry_url", ""),
        "legacy_storage": f"{LEGACY_IDB_DATABASE}/{LEGACY_IDB_STORE}",
    }


__all__ = [
    "CLASSIFICATION_TO_MALL_CATEGORY",
    "GotJunkAdapterState",
    "GotJunkMallAdapter",
    "LEGACY_IDB_DATABASE",
    "LEGACY_IDB_STORE",
    "LegacyGotJunkRecord",
    "MODE_ADAPTER_ACTIVE",
    "MODE_LEGACY_FALLBACK",
    "OfflineAdapterQueue",
    "QueuedOfflineEntry",
    "get_owner_item",
    "load_gotjunk_manifest",
    "map_classification_to_category",
    "project_owner_items",
    "project_public_listings",
    "verify_legacy_adapter_equivalence",
]
