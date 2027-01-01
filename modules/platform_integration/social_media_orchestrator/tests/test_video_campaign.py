"""Inert campaign contracts: temporary media/SQLite, injected provider, no OAuth."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import threading
import types

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_BASE = "modules.platform_integration.social_media_orchestrator.src"
_CHANNEL, _VIDEO = "UCaaaaaaaaaaaaaaaaaaaaaa", "aaaaaaaaaaa"


def build_campaign_context(monkeypatch, tmp_path):
    for name in ("modules", "modules.platform_integration",
                 "modules.platform_integration.social_media_orchestrator",
                 _BASE, _BASE + ".core", _BASE + ".content"):
        package = types.ModuleType(name)
        package.__path__ = []
        monkeypatch.setitem(sys.modules, name, package)
    leaves = []
    for name in (_BASE + ".core.publication_store", _BASE + ".content.video_campaign"):
        spec = importlib.util.spec_from_file_location(name, _ROOT / (name.replace(".", "/") + ".py"))
        leaf = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, name, leaf)
        spec.loader.exec_module(leaf)
        leaves.append(leaf)
    store_owner, owner = leaves
    monkeypatch.setattr(owner, "_provider_gate", lambda: None)
    source = tmp_path / "presentation.mp4"
    source.write_bytes(b"approved video bytes")
    manifest = {
        "schema": "social_video_campaign.v1", "campaign_id": "test-campaign",
        "asset_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "asset_bytes": source.stat().st_size, "cta_url": "https://foundups.com/",
        "destinations": [{
            "platform": "youtube", "account_id": _CHANNEL, "account_key": "foundups",
            "mode": "upload", "title": "Foundups introduction",
            "description": "An introduction. Explore https://foundups.com/",
            "tags": ["Foundups", "AI agents"], "privacy": "private", "publish_at": None,
            "contains_synthetic_media": True, "existing_url": "",
        }],
    }
    approval_path = tmp_path / "host-approval.json"
    for key in ("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "SOCIAL_VIDEO_CAMPAIGN_APPROVAL_FILE", "YT_ALLOW_SCHEDULED_PUBLISH_AT"):
        monkeypatch.delenv(key, raising=False)

    def approve(package, **changes):
        approval = {
            "manifest_revision": package["revision"],
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "decision_ref": "test-private-decision", "independent_review_ref": "test-nonauthor-review",
            "rights_ref": "test-rights", "website_readback_ref": "test-live-site",
            "spoken_hostname_readback_ref": "test-spoken-hostname",
            "source_path": str(source), "publication_store": str(tmp_path / "receipts.sqlite3"),
            "destinations": [{
                "platform": d["platform"], "account_id": d["account_id"], "mode": d["mode"],
                "permission_ref": "test-permission", "ownership_ref": "test-ownership",
                "relevance_ref": "test-relevance", "prior_receipts_checked_ref": "test-prior-receipts",
            } for d in package["manifest"]["destinations"]],
        }
        approval.update(changes)
        approval_path.write_text(json.dumps(approval), encoding="utf-8")
        monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "true")
        monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_APPROVAL_FILE", str(approval_path))
        monkeypatch.setenv("YT_ALLOW_SCHEDULED_PUBLISH_AT", "true")
        return approval

    return types.SimpleNamespace(
        owner=owner, store_owner=store_owner, store=store_owner.PublicationStore(tmp_path / "receipts.sqlite3"),
        source=source, manifest=manifest, approve=approve, approval_path=approval_path,
    )


@pytest.fixture
def campaign(monkeypatch, tmp_path):
    return build_campaign_context(monkeypatch, tmp_path)


class FakeUploader:
    def __init__(self, item, *, events=None, on_auth=None, fail_create=False):
        self.item, self.events = item, events if events is not None else []
        self.on_auth, self.fail_create = on_auth, fail_create
        self.echo = item["contains_synthetic_media"]
        status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "uploadStatus": "processed"}
        if item["publish_at"]:
            status["publishAt"] = item["publish_at"]
        self.response = {"id": _VIDEO, "snippet": {
            "channelId": item["account_id"], "title": item["title"],
            "description": item["description"], "tags": item["tags"],
        }, "status": status}
        self.youtube = types.SimpleNamespace(videos=lambda: self)

    def get_channel_info(self):
        self.events.append(("identity", self.item["account_id"]))
        if self.on_auth:
            self.on_auth()
        return {"id": self.item["account_id"]}

    def publish_video(self, path, title, description, **kwargs):
        assert kwargs["policy_surface"] == "video_campaign" and kwargs["made_for_kids"] is False
        with Path(path).open("rb") as stream:
            kwargs["campaign_guard"](types.SimpleNamespace(stream=lambda: stream))
            self.events.append(("create", self.item["account_id"]))
            if self.fail_create:
                raise RuntimeError("provider outcome unknown")
        return types.SimpleNamespace(video_id=_VIDEO, contains_synthetic_media_echo=self.echo)

    def list(self, **kwargs):
        assert kwargs == {"part": "snippet,status", "id": _VIDEO}
        self.events.append(("read", self.item["account_id"]))
        return types.SimpleNamespace(execute=lambda: {"items": [deepcopy(self.response)]})


def prepare(campaign):
    package = campaign.owner.compile_campaign(campaign.manifest)
    campaign.approve(package)
    return package


def binding(campaign, item=None):
    item = item or campaign.manifest["destinations"][0]
    return (item["platform"], item["account_id"], campaign.manifest["asset_sha256"], campaign.owner.digest(item))


def test_preview_has_no_provider_storage_or_file_effects(campaign, monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("preview effect")
    monkeypatch.setattr(campaign.store_owner.PublicationStore, "__init__", denied)
    monkeypatch.setattr(Path, "open", denied)
    result = asyncio.run(campaign.owner.execute_video_campaign({"manifest": json.dumps(campaign.manifest)}))
    assert result["no_publication_performed"] is True
    assert result["revision"] == campaign.owner.digest(campaign.manifest)


@pytest.mark.parametrize("change", [
    {"asset_bytes": True}, {"asset_sha256": "bad"}, {"cta_url": "https://unapproved.invalid/"},
    {"extra": True}, {"destinations": []},
])
def test_manifest_rejects_invalid_contract(campaign, change):
    campaign.manifest.update(change)
    with pytest.raises(ValueError):
        campaign.owner.compile_campaign(campaign.manifest)
    assert not campaign.store.path.exists()


@pytest.mark.parametrize("change", [
    {"tags": ["#Shorts"]}, {"contains_synthetic_media": "true"}, {"privacy": "public"},
    {"publish_at": "2099-01-01T00:00:00"}, {"description": "No website"},
    {"publish_at": "2099-01-01T00:00:00.123Z"},
])
def test_destination_requires_explicit_truthful_contract(campaign, change):
    campaign.manifest["destinations"][0].update(change)
    with pytest.raises(ValueError):
        campaign.owner.compile_campaign(campaign.manifest)


def test_duplicate_json_keys_and_request_approval_are_rejected(campaign):
    for params in (
        {"manifest": '{"schema":"bad","schema":"social_video_campaign.v1"}'},
        {"manifest": json.dumps(campaign.manifest), "approved": "true"},
        {"manifest": json.dumps(campaign.manifest), "action": "confirm_disclosure", "dry_run": "false",
         "provider_id": _VIDEO},
        {"manifest": json.dumps(campaign.manifest), "action": "confirm_disclosure", "dry_run": "false",
         "allowed_action": "confirm_disclosure"},
    ):
        result = asyncio.run(campaign.owner.execute_video_campaign(params))
        assert result == {"success": False, "status": "launch_input_rejected", "no_publication_performed": True}
    assert not campaign.store.path.exists()


@pytest.mark.parametrize("evidence", ["permission_ref", "ownership_ref", "prior_receipts_checked_ref", "independent_review_ref"])
def test_host_evidence_missing_prevents_auth_and_claim(campaign, evidence):
    package = prepare(campaign)
    approval = json.loads(campaign.approval_path.read_text(encoding="utf-8"))
    if evidence == "independent_review_ref":
        approval.pop(evidence)
    else:
        approval["destinations"][0].pop(evidence)
    campaign.approval_path.write_text(json.dumps(approval), encoding="utf-8")
    authenticated = []
    def denied(item):
        authenticated.append(item)
        raise AssertionError("missing host evidence must not authenticate")
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=denied)
    assert result["outcomes"][0]["status"] == "held_or_unknown"
    assert authenticated == []
    assert not campaign.store.path.exists()


def test_upload_receipt_then_renamed_campaign_only_reads(campaign):
    package = prepare(campaign)
    uploader = FakeUploader(campaign.manifest["destinations"][0])
    first = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=lambda _: uploader)
    assert first["outcomes"][0]["status"] == "private_upload_verified"
    row = campaign.store.campaign_lookup(*binding(campaign))
    assert row["provider_id"] == _VIDEO and row["created_at"] <= row["updated_at"]
    campaign.manifest["campaign_id"] = "renamed-campaign"
    renamed = campaign.owner.compile_campaign(campaign.manifest)
    second = campaign.owner.run_campaign(renamed, None, campaign.store, uploader_factory=lambda _: uploader)
    assert second["success"] is True
    assert [e[0] for e in uploader.events].count("create") == 1
    assert [e[0] for e in uploader.events].count("read") == 2


def test_unknown_create_never_retries(campaign):
    package = prepare(campaign)
    uploader = FakeUploader(campaign.manifest["destinations"][0], fail_create=True)
    first = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=lambda _: uploader)
    assert first["outcomes"][0]["status"] == "held_or_unknown"
    second = campaign.owner.run_campaign(package, None, campaign.store, uploader_factory=lambda _: uploader)
    assert second["outcomes"][0]["status"] == "outcome_unknown"
    assert [e[0] for e in uploader.events] == ["identity", "create"]


def test_returned_id_is_durable_before_failed_readback(campaign):
    package = prepare(campaign)
    uploader = FakeUploader(campaign.manifest["destinations"][0])
    original = uploader.list
    def fail_read(**kwargs):
        row = campaign.store.campaign_lookup(*binding(campaign))
        assert row["provider_id"] == _VIDEO and row["disclosure_echo"] is True
        raise RuntimeError("readback unavailable")
    uploader.list = fail_read
    first = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=lambda _: uploader)
    assert first["outcomes"][0]["status"] == "held_or_unknown"
    uploader.list = original
    campaign.source.unlink()
    campaign.approve(package, expires_at="2020-01-01T00:00:00Z")
    second = campaign.owner.run_campaign(package, None, campaign.store, action="reconcile", uploader_factory=lambda _: uploader)
    assert second["outcomes"][0]["status"] == "private_upload_verified"
    assert [e[0] for e in uploader.events].count("create") == 1


def test_concurrent_asset_claim_has_one_winner(campaign):
    barrier = threading.Barrier(4)
    def claim(_):
        barrier.wait(timeout=5)
        return campaign.store.campaign_claim(*binding(campaign))["decision"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(claim, range(4)))
    assert results.count("claimed") == 1
    assert results.count("outcome_unknown") == 3


def test_identity_mismatch_creates_no_claim(campaign):
    package = prepare(campaign)
    uploader = FakeUploader(campaign.manifest["destinations"][0])
    uploader.get_channel_info = lambda: {"id": "UCbbbbbbbbbbbbbbbbbbbbbb"}
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=lambda _: uploader)
    assert result["outcomes"][0]["status"] == "held_or_unknown"
    assert not campaign.store.path.exists()
    assert uploader.events == []


@pytest.mark.parametrize("change", ["source", "gate", "approval", "stop"])
def test_final_guard_rechecks_source_and_host_admission_after_auth(campaign, monkeypatch, change):
    package = prepare(campaign)
    def stopped():
        raise ValueError("automation stopped")
    def mutate():
        if change == "source":
            campaign.source.write_bytes(b"different video data")
        elif change == "gate":
            monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "false")
        elif change == "approval":
            campaign.approve(package, expires_at="2020-01-01T00:00:00Z")
        else:
            monkeypatch.setattr(campaign.owner, "_provider_gate", stopped)
    uploader = FakeUploader(campaign.manifest["destinations"][0], on_auth=mutate)
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=lambda _: uploader)
    assert result["outcomes"][0]["status"] == "held_or_unknown"
    assert [e[0] for e in uploader.events] == ["identity"]
    assert campaign.store.campaign_lookup(*binding(campaign))["decision"] == "outcome_unknown"


@pytest.mark.parametrize("requested,echo,success", [
    (True, True, True), (False, False, True), (True, None, False), (False, None, False),
    (True, False, False), (False, True, False),
])
def test_disclosure_requires_matching_write_boolean_across_reconcile(campaign, requested, echo, success):
    item = campaign.manifest["destinations"][0]
    item["contains_synthetic_media"] = requested
    package = prepare(campaign)
    uploader = FakeUploader(item)
    uploader.echo = echo
    first = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=lambda _: uploader)
    assert first["success"] is success
    row = campaign.store.campaign_lookup(*binding(campaign))
    assert row["disclosure_echo"] is echo and row["provider_id"] == _VIDEO
    campaign.source.unlink()
    campaign.approval_path.unlink()
    # Even an unexpected matching list field is not a write acknowledgement.
    uploader.response["status"]["containsSyntheticMedia"] = requested
    again = campaign.owner.run_campaign(package, None, campaign.store, action="reconcile", uploader_factory=lambda _: uploader)
    assert again["success"] is success
    if success:
        receipt = again["outcomes"][0]["receipt"]
        assert receipt["disclosure_source"] == "videos.insert"
        assert receipt["contains_synthetic_media_echo"] is requested
        assert receipt["disclosure_ack_at"] == first["outcomes"][0]["receipt"]["disclosure_ack_at"]
    else:
        assert again["outcomes"][0]["reason"] == (
            "disclosure_ack_required" if echo is None else "disclosure_ack_mismatch")
    assert [event for event, _ in uploader.events].count("create") == 1


@pytest.mark.parametrize("field", ["account_id", "asset_sha256", "payload_hash", "claim_token", "provider_id"])
def test_disclosure_store_rejects_changed_binding_and_replayed_attempt(campaign, field):
    key = binding(campaign)
    claim = campaign.store.campaign_claim(*key)
    campaign.store.campaign_begin(claim)
    campaign.store.campaign_record_upload(claim, _VIDEO, None)
    row = campaign.store.campaign_lookup(*key)
    changed = {**row, field: "different"}
    with pytest.raises(RuntimeError):
        campaign.store.campaign_begin_disclosure(changed, campaign.owner.digest({}))
    attempt = campaign.store.campaign_begin_disclosure(row, campaign.owner.digest({}))
    with pytest.raises(RuntimeError):
        campaign.store.campaign_record_disclosure(changed, attempt, changed["provider_id"], True)
    with pytest.raises(RuntimeError):
        campaign.store.campaign_record_disclosure(row, "wrong", _VIDEO, True)
    campaign.store.campaign_record_disclosure(row, attempt, _VIDEO, True)
    with pytest.raises(RuntimeError):
        campaign.store.campaign_record_disclosure(row, attempt, _VIDEO, False)
    assert campaign.store.campaign_lookup(*key)["disclosure_echo"] is True


def test_disclosure_without_an_upload_does_not_claim_or_create(campaign):
    package = prepare(campaign)
    campaign.approve(package, allowed_action="confirm_disclosure")
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store, action="confirm_disclosure")
    assert result["outcomes"][0]["status"] == "no_existing_receipt"
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store)
    assert result["outcomes"][0]["status"] == "held_or_unknown"
    assert not campaign.store.path.exists()


@pytest.mark.parametrize("field", ["tags", "synthetic", "kids", "failed", "rejected", "uploaded", "failureReason", "rejectionReason"])
def test_provider_metadata_disagreement_stays_unverified(campaign, field):
    package = prepare(campaign)
    uploader = FakeUploader(campaign.manifest["destinations"][0])
    if field == "tags":
        uploader.response["snippet"]["tags"] = []
    elif field in {"synthetic", "kids"}:
        uploader.response["status"]["containsSyntheticMedia" if field == "synthetic" else "selfDeclaredMadeForKids"] = field == "kids"
    elif field in {"failed", "rejected", "uploaded"}:
        uploader.response["status"]["uploadStatus"] = field
    else:
        uploader.response["status"][field] = "provider-reason"
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=lambda _: uploader)
    assert result["outcomes"][0]["status"] == "readback_required"
    row = campaign.store.campaign_lookup(*binding(campaign))
    assert row["provider_id"] == _VIDEO and row["status"] != "verified"


def test_past_schedule_known_id_reconciles_without_source_or_write_approval(campaign, monkeypatch):
    campaign.manifest["destinations"][0]["publish_at"] = "2020-01-01T00:00:00Z"
    package = prepare(campaign)
    claim = campaign.store.campaign_claim(*binding(campaign))
    campaign.store.campaign_begin(claim)
    campaign.store.campaign_record_upload(claim, _VIDEO, True)
    campaign.source.unlink()
    campaign.approve(package, expires_at="2020-01-01T00:00:00Z")
    monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "false")
    uploader = FakeUploader(campaign.manifest["destinations"][0])
    uploader.response["status"]["privacyStatus"] = "public"
    uploader.response["status"].pop("publishAt")
    result = campaign.owner.run_campaign(package, None, campaign.store, action="reconcile", uploader_factory=lambda _: uploader)
    receipt = result["outcomes"][0]["receipt"]
    assert result["outcomes"][0]["status"] == "public_metadata_verified"
    assert receipt["live_permalink_verified"] is False
    assert [e[0] for e in uploader.events] == ["identity", "read"]


def test_read_only_reconcile_never_creates_new_claim(campaign):
    package = campaign.owner.compile_campaign(campaign.manifest)
    def denied(_):
        raise AssertionError("unclaimed destination must not authenticate")
    result = campaign.owner.run_campaign(package, None, campaign.store, action="reconcile", uploader_factory=denied)
    assert result["outcomes"][0]["status"] == "no_existing_receipt"
    assert not campaign.store.path.exists()


def test_entry_uses_host_pinned_store_without_request_override(campaign, monkeypatch):
    observed = []
    monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_STORE_FILE", str(campaign.store.path))
    def store_factory(path=None):
        observed.append(path)
        return campaign.store
    monkeypatch.setattr(campaign.store_owner, "PublicationStore", store_factory)
    result = asyncio.run(campaign.owner.execute_video_campaign({
        "manifest": json.dumps(campaign.manifest), "action": "reconcile", "dry_run": "false",
    }))
    assert observed == [str(campaign.store.path)]
    assert result["outcomes"][0]["status"] == "no_existing_receipt"
    assert not campaign.store.path.exists()


def test_unavailable_destination_does_not_stall_canonical_foundups(campaign):
    other = deepcopy(campaign.manifest["destinations"][0])
    other.update(platform="unavailable", account_id="different-account", account_key="other")
    campaign.manifest["destinations"].insert(0, other)
    package = prepare(campaign)
    events = []
    def factory(item):
        events.append(("factory", item["account_key"]))
        if item["platform"] == "unavailable":
            raise ValueError("qualified_transport_unavailable")
        return FakeUploader(item, events=events)
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=factory)
    assert events[0] == ("factory", "foundups")
    assert [o["status"] for o in result["outcomes"]] == ["private_upload_verified", "held_or_unknown"]
    assert result["success"] is False


@pytest.mark.parametrize("field", ["source_path", "publication_store"])
def test_host_path_mismatch_is_rejected_before_source_open(campaign, monkeypatch, field):
    package = prepare(campaign)
    campaign.approve(package, **{field: str(campaign.source.with_name("unapproved.mp4"))})
    original = Path.open
    opened = []
    def controlled_open(path, *args, **kwargs):
        opened.append(path)
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, "open", controlled_open)
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store)
    assert result["outcomes"][0]["status"] == "held_or_unknown"
    assert campaign.source not in opened
    assert not campaign.store.path.exists()


@pytest.mark.parametrize("scheduled", [False, True])
def test_unexpected_or_overdue_private_schedule_is_unverified(campaign, scheduled):
    item = campaign.manifest["destinations"][0]
    if scheduled:
        item["publish_at"] = "2020-01-01T00:00:00Z"
    package = prepare(campaign)
    claim = campaign.store.campaign_claim(*binding(campaign))
    campaign.store.campaign_begin(claim)
    campaign.store.campaign_record_upload(claim, _VIDEO, True)
    uploader = FakeUploader(item)
    uploader.response["status"]["publishAt"] = "2020-01-01T00:00:00Z"
    result = campaign.owner.run_campaign(package, None, campaign.store, action="reconcile", uploader_factory=lambda _: uploader)
    assert result["outcomes"][0]["status"] == "readback_required"


def test_exact_guard_consumes_claim_once_under_concurrent_replay(campaign, monkeypatch):
    package = prepare(campaign)
    item = campaign.manifest["destinations"][0]
    claim = campaign.store.campaign_claim(*binding(campaign))
    guard = campaign.owner.CampaignUploadGuard(package, item, claim, campaign.store, campaign.source)
    barrier, original = threading.Barrier(4), campaign.store.campaign_begin
    def consume(current):
        barrier.wait(timeout=5)
        original(current)
    monkeypatch.setattr(campaign.store, "campaign_begin", consume)
    def authorize(_):
        with campaign.source.open("rb") as stream:
            try:
                guard.authorize(types.SimpleNamespace(stream=lambda: stream), _CHANNEL, guard.expected_body())
                return True
            except (ValueError, RuntimeError):
                return False
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(authorize, range(4)))
    assert results.count(True) == 1 and results.count(False) == 3
    assert campaign.store.campaign_lookup(*binding(campaign))["status"] == "in_flight"


def test_revocation_during_claim_wait_is_checked_after_cas(campaign, monkeypatch):
    package = prepare(campaign)
    original = campaign.store.campaign_begin
    consumed = []
    def consume_and_revoke(claim):
        original(claim)
        consumed.append(claim["claim_token"])
        monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "false")
    monkeypatch.setattr(campaign.store, "campaign_begin", consume_and_revoke)
    uploader = FakeUploader(campaign.manifest["destinations"][0])
    result = campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=lambda _: uploader)
    assert len(consumed) == 1
    assert result["outcomes"][0]["status"] == "held_or_unknown"
    assert [e[0] for e in uploader.events] == ["identity"]
    assert campaign.store.campaign_lookup(*binding(campaign))["decision"] == "outcome_unknown"
