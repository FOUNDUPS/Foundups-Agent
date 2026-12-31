"""One-shot video campaign execution in the existing SOCIAL owner.

Preparation imports no providers or storage. Live execution requires a separately
provisioned host approval bound to the exact manifest, then authenticated provider
identity. This module creates no daemon and never retries an unknown write.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                    separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def compile_campaign(manifest):
    """Validate an explicit source and individually selected destinations, without effects."""
    if not isinstance(manifest, dict) or set(manifest) != {
        "schema", "campaign_id", "asset_sha256", "asset_bytes", "cta_url", "destinations"
    } or manifest["schema"] != "social_video_campaign.v1":
        raise ValueError("video_manifest_invalid")
    if not isinstance(manifest["asset_sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", manifest["asset_sha256"]):
        raise ValueError("asset_hash_invalid")
    if type(manifest["asset_bytes"]) is not int or manifest["asset_bytes"] <= 0:
        raise ValueError("asset_size_invalid")
    if not isinstance(manifest["campaign_id"], str) or not manifest["campaign_id"].strip():
        raise ValueError("campaign_id_missing")
    if manifest["cta_url"] != "https://foundups.com/":
        raise ValueError("campaign_cta_not_approved")
    destinations, seen = manifest["destinations"], set()
    if not isinstance(destinations, list) or not 1 <= len(destinations) <= 20:
        raise ValueError("destinations_invalid")
    for item in destinations:
        if not isinstance(item, dict) or set(item) != {
            "platform", "account_id", "account_key", "mode", "title", "description",
            "tags", "privacy", "publish_at", "contains_synthetic_media", "existing_url"
        }:
            raise ValueError("destination_invalid")
        if not all(isinstance(item[k], str) for k in (
            "platform", "account_id", "account_key", "mode", "title", "description", "privacy", "existing_url"
        )) or not all(item[k].strip() for k in ("platform", "account_id", "account_key")):
            raise ValueError("destination_identity_invalid_or_duplicate")
        key = (item["platform"], item["account_id"])
        if key in seen:
            raise ValueError("duplicate_destination")
        seen.add(key)
        if item["mode"] not in {"upload", "share", "hold"}:
            raise ValueError("destination_mode_invalid")
        if item["privacy"] not in {"private", "unlisted", "public"}:
            raise ValueError("privacy_invalid")
        if type(item["contains_synthetic_media"]) is not bool:
            raise ValueError("synthetic_disclosure_required")
        if (not isinstance(item["tags"], list) or len(item["tags"]) > 30
                or not all(isinstance(t, str) and t.strip() for t in item["tags"])
                or sum(len(t) + 1 for t in item["tags"]) > 450
                or any(t.lower().lstrip("#") == "shorts" for t in item["tags"])):
            raise ValueError("tags_invalid")
        if not item["title"].strip() or len(item["title"]) > 100 or len(item["description"]) > 5000:
            raise ValueError("video_copy_invalid")
        if manifest["cta_url"] not in item["description"]:
            raise ValueError("website_cta_missing")
        # Public releases use the existing future-scheduling policy, never Publish now.
        if item["privacy"] != "private" or item["publish_at"] is not None:
            if item["privacy"] != "private" or not isinstance(item["publish_at"], str):
                raise ValueError("future_private_schedule_required")
        if item["publish_at"] is not None:
            if _timestamp(item["publish_at"]).microsecond:
                raise ValueError("publish_at_second_precision_required")
    manifest = json.loads(json.dumps(manifest))
    return {"manifest": manifest, "revision": digest(manifest),
            "status": "preview_requires_identity_permission_and_release",
            "no_publication_performed": True}


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("offset_timestamp_required")
    when = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if when.tzinfo is None:
        raise ValueError("offset_timestamp_required")
    return when


def _future(value):
    when = _timestamp(value)
    if when <= datetime.now(timezone.utc):
        raise ValueError("future_offset_timestamp_required")
    return when


def _provider_gate():
    from modules.communication.livechat.src.automation_gates import gate_snapshot
    gates = gate_snapshot()
    if gates.get("stop_active") or gates.get("yt_automation") is not True:
        raise ValueError("youtube_automation_gate_closed")


def _host_approval(package, item, source_path, store_path):
    """Read a private, operator-provisioned approval; command JSON grants no authority."""
    if os.environ.get("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED") != "true":
        raise ValueError("video_campaign_host_gate_closed")
    _provider_gate()
    if digest(package["manifest"]) != package["revision"]:
        raise ValueError("manifest_changed")
    path = Path(os.environ["SOCIAL_VIDEO_CAMPAIGN_APPROVAL_FILE"])
    if path.stat().st_size > 65536:
        raise ValueError("approval_too_large")
    approval = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    if approval.get("manifest_revision") != package["revision"]:
        raise ValueError("approval_revision_mismatch")
    for key, actual in (("source_path", source_path), ("publication_store", store_path)):
        approved = approval.get(key)
        if (not isinstance(approved, str) or not approved.strip()
                or not isinstance(actual, (str, Path))
                or os.path.normcase(os.path.abspath(actual)) != os.path.normcase(os.path.abspath(approved))):
            raise ValueError("host_path_not_admitted")
    _future(approval["expires_at"])
    for field in ("decision_ref", "independent_review_ref", "rights_ref"):
        if not isinstance(approval.get(field), str) or not approval[field].strip():
            raise ValueError("approval_evidence_missing")
    matches = [a for a in approval.get("destinations", []) if
               (a.get("platform"), a.get("account_id"), a.get("mode")) ==
               (item["platform"], item["account_id"], item["mode"])]
    if len(matches) != 1 or not all(isinstance(matches[0].get(k), str) and matches[0][k].strip()
            for k in ("permission_ref", "ownership_ref", "relevance_ref", "prior_receipts_checked_ref")):
        raise ValueError("destination_permission_evidence_missing")
    if item["publish_at"]:
        _future(item["publish_at"])
        if (os.environ.get("YT_ALLOW_SCHEDULED_PUBLISH_AT") != "true" or
                not all(isinstance(approval.get(k), str) and approval[k].strip()
                        for k in ("website_readback_ref", "spoken_hostname_readback_ref"))):
            raise ValueError("public_release_evidence_missing")
    return approval


def _uploader(item):
    if item["platform"] != "youtube" or item["mode"] != "upload":
        raise ValueError("qualified_transport_unavailable")
    from modules.communication.youtube_shorts.src.youtube_uploader import YouTubeShortsUploader
    return YouTubeShortsUploader(channel=item["account_key"])


def _readback(uploader, item, provider_id):
    data = uploader.youtube.videos().list(part="snippet,status", id=provider_id).execute()
    rows = data.get("items", [])
    if len(rows) != 1:
        return None
    video = rows[0]
    snippet, status = video.get("snippet", {}), video.get("status", {})
    if status.get("uploadStatus") != "processed" or status.get("failureReason") or status.get("rejectionReason"):
        return None
    if (video.get("id") != provider_id or snippet.get("channelId") != item["account_id"]
            or snippet.get("title") != item["title"]
            or snippet.get("description") != item["description"]
            or sorted(snippet.get("tags", [])) != sorted(item["tags"])
            or status.get("containsSyntheticMedia") is not item["contains_synthetic_media"]
            or status.get("selfDeclaredMadeForKids") is not False):
        return None
    requested = item["publish_at"]
    if requested:
        scheduled = _timestamp(requested)
        if status.get("privacyStatus") == "private":
            if scheduled <= datetime.now(timezone.utc) or _timestamp(status.get("publishAt")) != scheduled:
                return None
        elif status.get("privacyStatus") != "public" or scheduled > datetime.now(timezone.utc):
            return None
    elif status.get("privacyStatus") != "private" or status.get("publishAt"):
        return None
    return {"provider_id": provider_id, "account_id": item["account_id"],
            "visibility": status["privacyStatus"], "publish_at": status.get("publishAt"),
            "provider_url": "https://www.youtube.com/watch?v=" + provider_id,
            "live_permalink_verified": False,
            "observed_at": datetime.now(timezone.utc).isoformat()}


def _check_stream(stream, manifest):
    before = os.fstat(stream.fileno())
    if not stat.S_ISREG(before.st_mode) or before.st_size != manifest["asset_bytes"]:
        raise ValueError("source_artifact_changed")
    stream.seek(0)
    observed = hashlib.file_digest(stream, "sha256").hexdigest()
    stream.seek(0)
    after = os.fstat(stream.fileno())
    if observed != manifest["asset_sha256"] or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("source_artifact_changed")


class CampaignUploadGuard:
    """Internal owner capability checked against host admission and durable claim."""

    def __init__(self, package, item, claim, store, source_path):
        self.package, self.item, self.claim = package, item, claim
        self.store, self.source_path = store, source_path

    def expected_body(self):
        d = self.item
        status = dict(privacyStatus="private", selfDeclaredMadeForKids=False,
                      containsSyntheticMedia=d["contains_synthetic_media"])
        if d["publish_at"]:
            status["publishAt"] = _timestamp(d["publish_at"]).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return dict(snippet=dict(title=d["title"], description=d["description"],
                                tags=d["tags"], categoryId="22"), status=status)

    def authorize(self, media, channel_id, body):
        package, item, claim = self.package, self.item, self.claim
        manifest = package["manifest"]
        if (compile_campaign(manifest)["revision"] != package["revision"]
                or item not in manifest["destinations"] or item["platform"] != "youtube"
                or item["mode"] != "upload" or item["privacy"] != "private"
                or item["existing_url"] or channel_id != item["account_id"]
                or body != self.expected_body()):
            raise ValueError("campaign_upload_binding_changed")
        current = self.store.campaign_lookup("youtube", channel_id, manifest["asset_sha256"], digest(item))
        if (not current or current["decision"] != "outcome_unknown"
                or current["status"] != "publishing" or current["claim_token"] != claim["claim_token"]):
            raise ValueError("campaign_claim_not_admitted")
        _check_stream(media.stream(), manifest)
        self.store.campaign_begin(claim)
        _host_approval(package, item, self.source_path, self.store.path)

    def __call__(self, media):
        self.authorize(media, self.item["account_id"], self.expected_body())

    def check_current_admission(self):
        item, manifest = self.item, self.package["manifest"]
        current = self.store.campaign_lookup("youtube", item["account_id"], manifest["asset_sha256"], digest(item))
        if (not current or current["status"] != "in_flight" or current["provider_id"]
                or current["claim_token"] != self.claim["claim_token"]):
            raise ValueError("campaign_in_flight_binding_changed")
        _host_approval(self.package, item, self.source_path, self.store.path)


def run_campaign(package, source_path, store, *, action="execute", uploader_factory=_uploader):
    """Execute each eligible destination independently; retained claims allow readback only."""
    manifest = package["manifest"]
    if action not in {"execute", "reconcile"} or compile_campaign(manifest)["revision"] != package["revision"]:
        raise ValueError("launch_action_or_revision_invalid")
    outcomes = []
    items = sorted(manifest["destinations"], key=lambda d: not (
        d["platform"] == "youtube" and d["account_key"] == "foundups"))
    for item in items:
        outcome = {"platform": item["platform"], "account_id": item["account_id"]}
        outcomes.append(outcome)
        if item["existing_url"] or item["mode"] == "hold":
            outcome.update(status="held_existing_receipt_readback" if item["existing_url"] else "held",
                           provider_url=item["existing_url"] or None)
            continue
        try:
            binding = (item["platform"], item["account_id"], manifest["asset_sha256"], digest(item))
            claim = store.campaign_lookup(*binding)
            if claim and claim["decision"] != "readback":
                outcome["status"] = claim["decision"]
                continue
            if not claim:
                if action == "reconcile":
                    outcome["status"] = "no_existing_receipt"
                    continue
                _host_approval(package, item, source_path, store.path)
                with Path(source_path).open("rb") as stream:
                    _check_stream(stream, manifest)
            uploader = uploader_factory(item)
            if uploader.get_channel_info()["id"] != item["account_id"]:
                raise ValueError("authenticated_channel_mismatch")
            if not claim:
                claim = store.campaign_claim(*binding)
            if claim["decision"] in {"content_conflict", "outcome_unknown"}:
                outcome["status"] = claim["decision"]
                continue
            provider_id = claim.get("provider_id")
            if claim["decision"] == "claimed":
                guard = CampaignUploadGuard(package, item, claim, store, source_path)
                try:
                    result = uploader.publish_video(str(source_path), item["title"], item["description"],
                        tags=item["tags"], privacy=item["privacy"], made_for_kids=False,
                        contains_synthetic_media=item["contains_synthetic_media"],
                        publish_at=item["publish_at"], policy_surface="video_campaign", campaign_guard=guard)
                    provider_id = result.video_id
                    store.campaign_observe(claim, provider_id=provider_id)
                except BaseException:
                    store.campaign_observe(claim)
                    raise
            receipt = _readback(uploader, item, provider_id)
            store.campaign_observe(claim, provider_id=provider_id, receipt=receipt, verified=bool(receipt))
            outcome.update(status="public_metadata_verified" if receipt and receipt["visibility"] == "public" else
                           "scheduled_verified" if receipt and item["publish_at"] else
                           "private_upload_verified" if receipt else "readback_required", receipt=receipt)
        except Exception as exc:
            outcome.update(status="held_or_unknown", error=type(exc).__name__)
    return {"campaign_id": manifest["campaign_id"], "manifest_revision": package["revision"],
            "outcomes": outcomes, "success": bool(outcomes) and all(
                o["status"] in {"scheduled_verified", "private_upload_verified", "public_metadata_verified"} for o in outcomes)}


async def execute_video_campaign(params):
    try:
        if not isinstance(params, dict) or set(params) - {"manifest", "action", "dry_run", "source_path"}:
            raise ValueError("launch_parameters_invalid")
        raw = params.get("manifest", "")
        if not isinstance(raw, str) or len(raw.encode()) > 65536:
            raise ValueError("launch_manifest_too_large")
        package = compile_campaign(json.loads(raw, object_pairs_hook=_unique))
        if params.get("dry_run", "true") == "true" and params.get("action", "preview") == "preview":
            return package
        if params.get("action") not in {"execute", "reconcile"} or params.get("dry_run") != "false":
            raise ValueError("launch_action_invalid")
    except (ValueError, KeyError, TypeError):
        return {"success": False, "status": "launch_input_rejected", "no_publication_performed": True}
    from ..core.publication_store import PublicationStore
    store_path = os.environ.get("SOCIAL_VIDEO_CAMPAIGN_STORE_FILE")
    return run_campaign(package, params.get("source_path"), PublicationStore(store_path), action=params["action"])
