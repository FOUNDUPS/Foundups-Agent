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


def test_asset_claim_one_winner_and_separate_durable_ack(campaign):
    package = prepare(campaign)
    assert campaign.owner.run_campaign(package, campaign.source, campaign.store, uploader_factory=FakeUploader)["success"]
    claim = campaign.store.campaign_lookup(*binding(campaign))
    key = (claim, package["revision"], "attach_captions")
    asset = {"sha256": "1" * 64, "bytes": 30, "language": "en", "name": "English"}
    barrier = threading.Barrier(4)
    def claim_once(_):
        import sqlite3
        barrier.wait(timeout=5)
        try:
            return campaign.store.campaign_begin_asset(*key, asset)
        except sqlite3.IntegrityError:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        attempts = list(pool.map(claim_once, range(4)))
    assert attempts.count(None) == 3
    row = campaign.store.campaign_asset_lookup(*key)
    assert row["attempt"] in attempts and row["ack_json"] is None
    with pytest.raises(RuntimeError):
        campaign.store.campaign_asset_lookup(claim, "another-revision", key[2])
    with pytest.raises(RuntimeError):
        campaign.store.campaign_asset_observe(claim, row, receipt={"verified": True})
    with pytest.raises(RuntimeError):
        campaign.store.campaign_asset_observe(claim, {**row, "attempt": "other"}, ack={"id": "wrong"})
    campaign.store.campaign_asset_observe(claim, row, ack={"id": "track"})
    row = campaign.store.campaign_asset_lookup(*key)
    assert json.loads(row["ack_json"]) == {"id": "track"} and row["receipt_json"] is None
    with pytest.raises(RuntimeError):
        campaign.store.campaign_asset_observe(claim, row, ack={"id": "other"})
    campaign.store.campaign_asset_observe(claim, row, receipt={"id": "track"})
    assert campaign.store.campaign_asset_lookup(*key)["verified_at"] >= row["ack_at"]


@pytest.fixture
def assets(campaign, monkeypatch, tmp_path):
    import io
    from urllib.parse import parse_qs, urlsplit
    from google.auth.credentials import AnonymousCredentials
    from google_auth_httplib2 import AuthorizedHttp
    from googleapiclient.discovery import build_from_document
    from googleapiclient.discovery_cache import get_static_doc
    from googleapiclient.http import HttpMockSequence
    from PIL import Image

    pkg = prepare(campaign)
    assert campaign.owner.run_campaign(pkg, campaign.source, campaign.store, uploader_factory=FakeUploader)["success"]
    parent = campaign.store.campaign_lookup(*binding(campaign))
    video = FakeUploader(campaign.manifest["destinations"][0]).response
    video["status"].update(license="youtube", embeddable=True, publicStatsViewable=True, madeForKids=False)
    video["contentDetails"] = {"hasCustomThumbnail": False, "caption": "false"}
    video["snippet"]["thumbnails"] = {"default": {"url": f"https://i.ytimg.com/vi/{_VIDEO}/default.jpg"}}
    track = {"id": "manual", "snippet": dict(videoId=_VIDEO, trackKind="standard", language="en",
                                            name="English", isDraft=False, status="serving")}
    auto = {"id": "auto", "snippet": dict(track["snippet"], trackKind="asr", name="")}
    raw = b"WEBVTT\n\n1\n00:00:00.000 --> 00:00:01.100\nHello &amp; world!\n"
    jpg = io.BytesIO()
    Image.new("RGB", (160, 90)).save(jpg, format="JPEG")
    d = types.SimpleNamespace(video=video, tracks=[auto], manual=track, writes=[], code=200,
        received=b"WEBVTT\nKind: captions\n\n00:00.000 --> 00:01.100 align:start\nHello &\nworld!\n",
        channel=_CHANNEL, pkg=pkg, parent=parent, c=campaign, jpg=jpg.getvalue(), raw=raw)

    class Reads(HttpMockSequence):
        def request(self, uri, method="GET", *args, **kwargs):
            assert method == "GET"
            path = urlsplit(uri).path
            if path.endswith("/channels"):
                result = {"items": [{"id": d.channel}]}
            elif path.endswith("/videos"):
                result = {"items": [video]}
            elif path.endswith("/captions"):
                assert parse_qs(urlsplit(uri).query)["part"] == ["id,snippet"]
                result = {"items": d.tracks}
            else:
                assert path.endswith("/captions/manual") and "tfmt=vtt" in uri and "tlang" not in uri
                result = d.received
            self._iterable.append(({"status": "200"}, result if isinstance(result, bytes) else json.dumps(result)))
            return super().request(uri, method, *args, **kwargs)

    class Connection:
        def __init__(self, host, timeout):
            assert host == "youtube.googleapis.com" and timeout <= 60
        def connect(self):
            assert self.auto_open is False
            d.connected = True
            getattr(d, "during_connect", lambda: None)()
        def request(self, method, path, body, headers):
            assert method == "POST"
            assert headers["accept-encoding"] == "identity" and int(headers["content-length"]) == len(body)
            d.writes.append((path, body))
        def getresponse(self):
            if isinstance(d.code, Exception):
                raise d.code
            if d.code != 200:
                reply = getattr(d, "failure_body", {})
            elif "/thumbnails/set" in d.writes[-1][0]:
                video["contentDetails"]["hasCustomThumbnail"] = True
                reply = {"kind": "youtube#thumbnailSetResponse", "items": [video["snippet"]["thumbnails"]]}
            else:
                d.tracks.append(d.manual)
                reply = getattr(d, "caption_reply", d.manual)
            class Response(dict):
                def read(self, limit):
                    return json.dumps(reply).encode()
            return Response(status=str(d.code), private_header="sensitive-value")
        def close(self):
            pass

    monkeypatch.setattr("http.client.HTTPSConnection", Connection)
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS", _CHANNEL)
    spec = importlib.util.spec_from_file_location("asset_publisher", _ROOT / "modules/communication/youtube_shorts/src/youtube_uploader.py")
    owner = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, owner)
    spec.loader.exec_module(owner)
    http = AuthorizedHttp(AnonymousCredentials(), http=Reads([]))
    service = build_from_document(get_static_doc("youtube", "v3"), http=http)
    d.uploader = owner.YouTubeShortsUploader("foundups", youtube_service=service)

    def approve(action="attach_captions"):
        captions = action == "attach_captions"
        d.path = tmp_path / ("file.vtt" if captions else "file.jpg")
        payload = raw if captions else d.jpg
        d.path.write_bytes(payload)
        asset = dict(path=str(d.path), bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
        if captions:
            asset.update(language="en", name="English")
        grant = campaign.approve(pkg, allowed_action=action, attachment=asset)
        grant["destinations"][0]["provider_id"] = _VIDEO
        d.grant = campaign.approve(pkg, **grant)

    def run(action="attach_captions"):
        result = campaign.owner.run_campaign(pkg, campaign.source, campaign.store, action=action,
                                             uploader_factory=lambda _: d.uploader)
        return result["outcomes"][0]
    d.run, d.approve = run, approve
    d.lookup = lambda action="attach_captions": campaign.store.campaign_asset_lookup(parent, pkg["revision"], action)
    approve()
    return d


def _approve_public_asset(d, operation="attach_captions"):
    d.approve(operation)
    d.video["status"]["privacyStatus"] = "public"
    d.video["snippet"]["title"] = "Owner's current title"
    snippet = d.video["snippet"]
    snapshot = {"provider_id": _VIDEO, "account_id": _CHANNEL, "title": snippet["title"],
                "description": snippet["description"], "tags": sorted(snippet["tags"]), "status": d.video["status"]}
    grant = d.grant
    grant.pop("website_readback_ref")
    grant.pop("spoken_hostname_readback_ref")
    grant["allowed_action"] = operation.replace("attach_", "attach_public_")
    grant["public_asset"] = {
        "authority_ref": "operator-approved-public-accessibility-and-image",
        "asset_sha256": d.parent["asset_sha256"], "payload_hash": d.parent["payload_hash"],
        "parent_receipt_sha256": d.c.owner.digest(json.loads(d.parent["receipt_json"])),
        "snapshot_sha256": d.c.owner.digest(snapshot)}
    d.c.approval_path.write_text(json.dumps(grant), encoding="utf-8")
    return grant["allowed_action"]


def test_public_assets_preserve_owner_edit_and_private_history(assets, monkeypatch):
    d = assets
    immutable = deepcopy(d.pkg)
    d.video["snippet"]["description"] += "\n\n#Foundups #AIAgents #OpenSource #Bitcoin #DistributedCompute"
    d.video["snippet"]["tags"] = ["Edited", "Tag", "Edited"]
    action = _approve_public_asset(d)
    d.video["snippet"]["tags"] = ["Tag", "Edited", "Edited"]
    monkeypatch.delenv("YT_ALLOW_SCHEDULED_PUBLISH_AT")
    original = deepcopy(d.video)
    automatic = deepcopy(d.tracks)
    def timestamp(ms):
        return f"00:{ms // 60000:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"
    cues = [f"{i + 1}\n{timestamp(i * 3000)} --> {timestamp((i + 1) * 3000 if i < 145 else 447943)}\nLine {i}"
            for i in range(146)]
    d.received = ("WEBVTT\n\n" + "\n\n".join(cues) + "\n").encode()
    d.path.write_bytes(d.received)
    d.grant["attachment"].update(sha256=hashlib.sha256(d.received).hexdigest(), bytes=len(d.received))
    d.c.approval_path.write_text(json.dumps(d.grant), encoding="utf-8")
    caption = d.run(action)
    assert caption["status"] == "public_captions_verified", caption
    assert caption["visibility"] == "public" and caption["action"] == action
    assert d.tracks == automatic + [d.manual]
    assert d.video == original and d.received in d.writes[0][1]
    assert d.lookup()["ack_at"] <= d.lookup()["verified_at"]
    assert d.lookup(action) is None  # no second provider key
    assert d.run(action)["status"] == "public_captions_verified"
    assert d.run("attach_captions")["status"] == "attachment_context_conflict"
    action = _approve_public_asset(d, "attach_thumbnail")
    result = d.c.owner.run_campaign(d.pkg, d.c.source, d.c.store, action=action, uploader_factory=lambda _: d.uploader)
    thumb = result["outcomes"][0]
    assert result["success"] and thumb["status"] == "thumbnail_acknowledged_metadata_verified"
    assert thumb["visibility"] == "public" and thumb["visual_verification_required"]
    original["contentDetails"]["hasCustomThumbnail"] = True
    assert d.video == original and d.jpg == d.writes[1][1]
    d.c.approval_path.unlink()
    d.c.source.unlink()
    d.path.unlink()
    readback = d.run("reconcile_assets")["assets"]
    assert readback["attach_captions"]["status"] == caption["status"]
    assert readback["attach_thumbnail"]["status"] == thumb["status"]
    assert all(row["visibility"] == "public" for row in readback.values())
    assert d.pkg == immutable and d.c.store.campaign_lookup(*binding(d.c)) == d.parent
    assert len(d.writes) == 2


@pytest.mark.parametrize("change", [
    "private_grant", "private_action", "no_context", "authority", "rights", "wrong_grant", "snapshot",
    "source_hash", "payload", "receipt", "other_video", "other_owner", "other_channel", "private", "unlisted",
    "scheduled", "processing", "title", "description", "duplicate_tag", "license", "stats", "embed", "disclosure",
    "audience", "no_audience", "unknown_status", "manual", "thumbnail", "thumbnail_unknown",
])
def test_public_attachment_requires_exact_authority_and_current_fields(assets, change):
    d = assets
    operation = "attach_thumbnail" if change.startswith("thumbnail") else "attach_captions"
    action = _approve_public_asset(d, operation)
    proof, status, snippet = d.grant["public_asset"], d.video["status"], d.video["snippet"]
    if change == "private_action":
        action = operation
    else:
        {
            "private_grant": lambda: d.grant.update(allowed_action=operation),
            "no_context": lambda: d.grant.pop("public_asset"),
            "authority": lambda: proof.update(authority_ref=" "),
            "rights": lambda: d.grant.update(rights_ref=""),
            "wrong_grant": lambda: d.grant.update(allowed_action="attach_public_thumbnail"),
            "snapshot": lambda: proof.update(snapshot_sha256="e" * 64),
            "source_hash": lambda: proof.update(asset_sha256="a" * 64),
            "payload": lambda: proof.update(payload_hash="b" * 64),
            "receipt": lambda: proof.update(parent_receipt_sha256="c" * 64),
            "other_video": lambda: d.grant["destinations"][0].update(provider_id="b" * 11),
            "other_owner": lambda: snippet.update(channelId="other"),
            "other_channel": lambda: setattr(d, "channel", "other"),
            "private": lambda: status.update(privacyStatus="private"),
            "unlisted": lambda: status.update(privacyStatus="unlisted"),
            "scheduled": lambda: status.update(publishAt="2099-01-01T00:00:00Z"),
            "processing": lambda: status.update(uploadStatus="uploaded"),
            "title": lambda: snippet.update(title="Another edit"),
            "description": lambda: snippet.update(description="changed"),
            "duplicate_tag": lambda: snippet.update(tags=["Foundups", "Foundups"]),
            "license": lambda: status.update(license="creativeCommon"),
            "stats": lambda: status.update(publicStatsViewable=False),
            "embed": lambda: status.update(embeddable=False),
            "disclosure": lambda: status.update(containsSyntheticMedia=False),
            "audience": lambda: status.update(selfDeclaredMadeForKids=True),
            "no_audience": lambda: status.pop("madeForKids"),
            "unknown_status": lambda: status.update(unrecognized=True),
            "manual": lambda: d.tracks.append(d.manual),
            "thumbnail": lambda: d.video["contentDetails"].update(hasCustomThumbnail=True),
            "thumbnail_unknown": lambda: d.video["contentDetails"].pop("hasCustomThumbnail"),
        }[change]()
    d.c.approval_path.write_text(json.dumps(d.grant), encoding="utf-8")
    assert d.run(action)["status"] == "held_or_unknown"
    assert not d.writes and d.lookup(operation) is None
    assert d.c.store.campaign_lookup(*binding(d.c)) == d.parent


@pytest.mark.parametrize("change", [
    "title", "visibility", "audience", "stats", "description", "tags", "channel", "manual", "thumbnail",
    "source", "source_at_wait", "grant", "db_receipt", "during_list",
])
def test_public_attachment_final_checks_after_wait_and_tls(assets, change, monkeypatch):
    d = assets
    operation = "attach_thumbnail" if change == "thumbnail" else "attach_captions"
    action = _approve_public_asset(d, operation)
    status, snippet = d.video["status"], d.video["snippet"]

    def during_connection():
        if change == "during_list":
            state = d.uploader.campaign_asset_state
            def inventory(*args):
                result = state(*args)
                snippet["title"] = "Changed during inventory"
                return result
            monkeypatch.setattr(d.uploader, "campaign_asset_state", inventory)
            return
        {
            "title": lambda: snippet.update(title="Another edit"),
            "visibility": lambda: status.update(privacyStatus="private"),
            "audience": lambda: status.update(madeForKids=True),
            "stats": lambda: status.update(publicStatsViewable=False),
            "description": lambda: snippet.update(description="different"),
            "tags": lambda: snippet.update(tags=[]),
            "channel": lambda: setattr(d, "channel", "other"),
            "manual": lambda: d.tracks.append(d.manual),
            "thumbnail": lambda: d.video["contentDetails"].update(hasCustomThumbnail=True),
            "source": lambda: d.c.source.write_bytes(b"modified"),
            "grant": lambda: d.c.approval_path.unlink(),
        }[change]()

    if change in {"source_at_wait", "db_receipt"}:
        begin = d.c.store.campaign_begin_asset
        def after_reservation(*args):
            attempt = begin(*args)
            if change == "db_receipt":
                receipt = json.loads(d.parent["receipt_json"])
                receipt["observed_at"] = "changed"
                d.c.store.campaign_observe(d.parent, provider_id=_VIDEO, receipt=receipt, verified=True)
            else:
                d.c.source.write_bytes(b"changed")
            return attempt
        monkeypatch.setattr(d.c.store, "campaign_begin_asset", after_reservation)
    else:
        d.during_connect = during_connection
    assert d.run(action)["status"] == "attachment_outcome_unknown"
    assert not d.writes
    assert d.run(action)["status"] == "attachment_outcome_unknown"
    assert not d.writes


@pytest.mark.parametrize("public_first", [True, False])
@pytest.mark.parametrize("operation", ["attach_captions", "attach_thumbnail"])
def test_lost_reply_never_admits_a_new_visibility_or_file(assets, operation, public_first):
    import http.client
    d = assets
    d.code = http.client.RemoteDisconnected()
    if public_first:
        action = _approve_public_asset(d, operation)
    else:
        action = operation
        d.approve(action)
    assert d.run(action)["status"] == "attachment_outcome_unknown"
    original = d.lookup(operation)
    d.code = 200
    if public_first:
        action = operation
        d.approve(action)
        d.video["status"]["privacyStatus"] = "private"
        d.video["snippet"]["title"] = d.c.manifest["destinations"][0]["title"]
    else:
        action = _approve_public_asset(d, operation)
    d.path.write_bytes(b"changed")
    d.grant["attachment"].update(sha256=hashlib.sha256(b"changed").hexdigest(), bytes=7)
    d.c.approval_path.write_text(json.dumps(d.grant), encoding="utf-8")
    assert d.run(action)["status"] == "attachment_outcome_unknown"
    pending = d.run("reconcile_assets")["assets"][operation]
    assert pending["status"] == "attachment_outcome_unknown" and "visibility" not in pending
    if public_first:
        assert pending["expected_visibility"] == "public"
    assert d.lookup(operation) == original and len(d.writes) == 1
    assert d.c.store.campaign_lookup(*binding(d.c)) == d.parent


@pytest.mark.parametrize("change", ["timestamp", "text", "new_title", "private", "thumbnail"])
def test_public_asset_ack_persists_before_readback_and_drift_holds(assets, change, monkeypatch):
    d = assets
    operation = "attach_thumbnail" if change == "thumbnail" else "attach_captions"
    action = _approve_public_asset(d, operation)
    observe = d.c.store.campaign_asset_observe

    def after_write(*args, **kwargs):
        result = observe(*args, **kwargs)
        if "ack" in kwargs:
            assert json.loads(d.lookup(operation)["ack_json"]) == kwargs["ack"]
            if change == "thumbnail":
                d.video["contentDetails"]["hasCustomThumbnail"] = False
            elif change == "timestamp":
                d.received = d.received.replace(b"01.100", b"01.101")
            elif change == "text":
                d.received = d.received.replace(b"Hello", b"hello")
            elif change == "private":
                d.video["status"]["privacyStatus"] = "private"
            else:
                d.video["snippet"]["title"] = "New edit"
        return result

    monkeypatch.setattr(d.c.store, "campaign_asset_observe", after_write)
    assert d.run(action)["status"] == "readback_required"
    assert d.lookup(operation)["ack_json"] and not d.lookup(operation)["receipt_json"]
    d.c.approval_path.unlink()
    pending = d.run("reconcile_assets")["assets"][operation]
    assert pending["status"] == "readback_required"
    assert pending["expected_visibility"] == "public" and "visibility" not in pending
    assert len(d.writes) == 1


def test_private_assets_manual_track_alongside_asr_and_metadata_only_thumbnail(assets):
    d = assets
    caption = d.run()
    assert caption["status"] == "private_captions_verified", caption
    assert d.tracks[0]["snippet"]["trackKind"] == "asr" and len(d.tracks) == 2
    assert d.lookup()["ack_at"] <= d.lookup()["verified_at"]
    assert d.run()["status"] == "private_captions_verified" and len(d.writes) == 1
    d.approve("attach_thumbnail")
    thumb = d.run("attach_thumbnail")
    assert thumb["status"] == "thumbnail_acknowledged_metadata_verified" and thumb["visual_verification_required"]
    assert len(d.writes) == 2 and d.writes[-1][1] == d.jpg
    assert d.raw in d.writes[0][1] and "sync=" not in d.writes[0][0]
    d.c.source.unlink()
    d.path.unlink()
    d.c.approval_path.unlink()
    result = d.run("reconcile_assets")["assets"]
    assert result["attach_captions"]["status"] == caption["status"]
    assert result["attach_thumbnail"]["status"] == thumb["status"]
    assert len(d.writes) == 2 and d.c.store.campaign_lookup(*binding(d.c)) == d.parent


@pytest.mark.parametrize("failure,reason,expected", [
    (401, "authError", "authError"), (403, "insufficientPermissions", "insufficientPermissions"),
    (403, "quotaExceeded", "quotaExceeded"), (403, None, "PERMISSION_DENIED"),
    (403, "https://sensitive.invalid/private", None), (403, "sensitive_value", None),
    (307, "x" * 81, None), (503, {}, None), ("lost_response", None, None),
])
def test_attachment_failed_once_never_retries_and_other_action_remains_eligible(assets, failure, reason, expected):
    from http.client import RemoteDisconnected
    d = assets
    d.code = RemoteDisconnected() if failure == "lost_response" else failure
    d.failure_body = {"error": {"message": "sensitive-value", "errors": [{"reason": reason}],
                                "status": "PERMISSION_DENIED" if reason is None else "invalid value"}}
    failed = d.run()
    assert failed["status"] == "attachment_outcome_unknown"
    assert failed.get("provider_http_status") == (failure if type(failure) is int else None)
    assert failed.get("provider_reason") == expected and "sensitive" not in json.dumps(failed)
    assert failed["error"] == ("HttpError" if type(failure) is int else "RemoteDisconnected")
    assert d.lookup()["ack_json"] is None and len(d.writes) == 1
    d.code = 200
    d.path.write_bytes(b"different")
    assert d.run()["status"] == "attachment_outcome_unknown"
    assert d.run("reconcile_assets")["assets"]["attach_captions"]["status"] == "attachment_outcome_unknown"
    d.approve("attach_thumbnail")
    assert d.run("attach_thumbnail")["status"] == "thumbnail_acknowledged_metadata_verified"
    assert len(d.writes) == 2


@pytest.mark.parametrize("change", [
    "private", "schedule", "copy", "audience", "channel", "identity", "asset_path", "asset_hash", "provider_id",
    "action", "source", "store", "grant", "existing_en", "en-US", "unknown_track", "other_video",
    "thumbnail_unknown", "thumbnail_present",
])
def test_attachment_needs_unchanged_private_parent_exact_grant_and_empty_inventory(assets, change):
    d = assets
    action = "attach_thumbnail" if change.startswith("thumbnail") else "attach_captions"
    d.approve(action)
    def manual(**changes):
        d.tracks.append(dict(d.manual, snippet=dict(d.manual["snippet"], **changes)))
    {
        "private": lambda: d.video["status"].update(privacyStatus="public"),
        "schedule": lambda: d.video["status"].update(publishAt="2099-01-01T00:00:00Z"),
        "copy": lambda: d.video["snippet"].update(title="different"),
        "audience": lambda: d.video["status"].update(madeForKids=True),
        "channel": lambda: setattr(d, "channel", "other"), "identity": lambda: d.video.update(id="other"),
        "asset_path": lambda: d.grant["attachment"].update(path=str(d.c.source)),
        "asset_hash": lambda: d.grant["attachment"].update(sha256="0" * 64),
        "provider_id": lambda: d.grant["destinations"][0].update(provider_id="other"),
        "action": lambda: d.grant.update(allowed_action="execute"), "grant": lambda: d.grant.update(rights_ref=""),
        "store": lambda: d.grant.update(publication_store=str(d.path)),
        "source": lambda: d.c.source.write_bytes(b"modified video"),
        "thumbnail_present": lambda: d.video["contentDetails"].update(hasCustomThumbnail=True),
        "thumbnail_unknown": lambda: d.video["contentDetails"].pop("hasCustomThumbnail"),
        "existing_en": manual, "en-US": lambda: manual(language="en-US", isDraft=True),
        "unknown_track": lambda: manual(trackKind=None), "other_video": lambda: manual(videoId="other"),
    }[change]()
    d.c.approval_path.write_text(json.dumps(d.grant), encoding="utf-8")
    assert d.run(action)["status"] == "held_or_unknown"
    assert not d.writes and d.lookup(action) is None


@pytest.mark.parametrize("change", [
    "stop", "source", "replacement", "approval", "inventory", "channel", "private", "body", "uri", "method",
    "thumbnail_body", "tls_stop", "tls_expiry", "tls_private", "tls_inventory", "tls_thumbnail", "tls_channel",
])
def test_attachment_rechecks_after_database_wait(assets, change, monkeypatch):
    d = assets
    action = "attach_thumbnail" if "thumbnail" in change else "attach_captions"
    d.approve(action)
    owner = sys.modules["asset_publisher"]
    original, begin = owner._check_asset_request, d.c.store.campaign_begin_asset
    captured = []
    def snapshot(request, *args):
        captured.append(request)
        original(request, *args)
    def delayed(*args):
        attempt = begin(*args)
        request = captured[0]
        if change.startswith("tls_"):
            d.during_connect = lambda: mutate(change[4:], request)
        else:
            mutate(change, request)
        return attempt
    def mutate(change, request):
        if change == "replacement":
            d.path.unlink()
            d.path.write_bytes(d.raw)
            return
        {
            "stop": lambda: monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "false"),
            "expiry": lambda: d.c.approve(d.pkg, **dict(d.grant, expires_at="2020-01-01T00:00:00Z")),
            "thumbnail": lambda: d.video["contentDetails"].update(hasCustomThumbnail=True),
            "source": lambda: d.c.source.write_bytes(b"changed"), "approval": d.c.approval_path.unlink,
            "inventory": lambda: d.tracks.append(d.manual), "channel": lambda: setattr(d, "channel", "wrong"),
            "private": lambda: d.video["status"].update(privacyStatus="unlisted"),
            "uri": lambda: setattr(request, "uri", request.uri + "&extra=1"),
            "method": lambda: setattr(request, "method", "PUT"),
            "body": lambda: setattr(request, "body", request.body + b"x"),
        }["body" if change == "thumbnail_body" else change]()
    monkeypatch.setattr(owner, "_check_asset_request", snapshot)
    monkeypatch.setattr(d.c.store, "campaign_begin_asset", delayed)
    assert d.run(action)["status"] == "attachment_outcome_unknown"
    assert not d.writes and d.lookup(action)["ack_json"] is None
    assert getattr(d, "connected", False) == change.startswith("tls_")


@pytest.mark.parametrize("change", ["text", "time", "processing", "missing", "thumbnail", "status"])
def test_attachment_accepted_needs_independent_readback(assets, change):
    d = assets
    action = "attach_thumbnail" if change == "thumbnail" else "attach_captions"
    d.approve(action)
    if change == "text":
        d.received = d.raw.replace(b"world", b"World")
    elif change == "time":
        d.received = d.raw.replace(b"1.100", b"1.101")
    elif change == "processing":
        d.manual["snippet"]["status"] = "syncing"
    else:
        d.run(action)
        if change == "missing":
            d.tracks.pop()
        elif change == "status":
            d.video["status"]["embeddable"] = False
        else:
            d.video["snippet"]["thumbnails"]["default"]["url"] += ".changed"
    assert d.run(action)["status"] == "readback_required"
    assert d.lookup(action)["ack_json"] and len(d.writes) == 1


@pytest.mark.parametrize("reply,verified", [
    ({"id": "manual"}, True), ({"id": "manual", "snippet": "invalid"}, True),
    ({"id": "wrong"}, False), ({"id": "manual", "snippet": {"videoId": "other"}}, False),
    ({"id": "manual", "snippet": {"isDraft": 0}}, False),
])
def test_attachment_retains_caption_id_before_requiring_independent_proof(assets, reply, verified):
    assets.caption_reply = reply
    result = assets.run()
    assert json.loads(assets.lookup()["ack_json"])["caption_id"] == reply["id"]
    assert result["status"] == ("private_captions_verified" if verified else "readback_required")
    assets.tracks.pop()
    assert assets.run()["status"] == "readback_required" and len(assets.writes) == 1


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
