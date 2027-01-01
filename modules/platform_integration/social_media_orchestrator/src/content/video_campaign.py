"""One-shot video campaign execution in the existing SOCIAL owner.

Preparation imports no providers or storage. Live execution requires a separately
provisioned host approval bound to the exact manifest, then authenticated provider
identity. This module creates no daemon and never retries an unknown write.
"""
from datetime import datetime, timezone
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import stat
import unicodedata

_ATTACH = ("attach_captions", "attach_thumbnail")
_PUBLIC_ATTACH = {"attach_public_captions": "attach_captions", "attach_public_thumbnail": "attach_thumbnail"}
_ACTIONS = {"execute", "reconcile", "confirm_disclosure", *_ATTACH, *_PUBLIC_ATTACH, "reconcile_assets"}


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


def _host_approval(package, item, source_path, store_path, *, action="execute", provider_id=None):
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
    # Pre-existing grants admit only the original upload operation.
    if approval.get("allowed_action", "execute") != action:
        raise ValueError("approval_action_mismatch")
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
    if action in ("confirm_disclosure", *_ATTACH, *_PUBLIC_ATTACH) and (
            len(approval["destinations"]) != 1 or not provider_id
            or matches[0].get("provider_id") != provider_id):
        raise ValueError("existing_upload_target_not_admitted")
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


def _matching_video(uploader, item, provider_id, *, parts="snippet,status", public_snapshot=None):
    """Validate the independent API fields available from videos.list."""
    data = uploader.youtube.videos().list(part=parts, id=provider_id).execute()
    rows = data.get("items", [])
    if len(rows) != 1:
        return None
    video = rows[0]
    snippet, status = video.get("snippet", {}), video.get("status", {})
    if status.get("uploadStatus") != "processed" or status.get("failureReason") or status.get("rejectionReason"):
        return None
    if (video.get("id") != provider_id or snippet.get("channelId") != item["account_id"]
            or (public_snapshot is None and (
                snippet.get("title") != item["title"] or snippet.get("description") != item["description"]
                or sorted(snippet.get("tags", [])) != sorted(item["tags"])))
            or ("containsSyntheticMedia" in status
                and status["containsSyntheticMedia"] is not item["contains_synthetic_media"])
            or status.get("madeForKids", False) is not False
            or status.get("selfDeclaredMadeForKids") is not False):
        return None
    requested = item["publish_at"]
    if public_snapshot is not None:
        # Public attachment authority binds the owner's current edit separately
        # from the immutable copy and private visibility of the original upload.
        if (requested is not None or status.get("privacyStatus") != "public" or "publishAt" in status
                or not isinstance(snippet.get("title"), str) or not snippet["title"].strip()
                or not isinstance(snippet.get("description"), str)
                or not isinstance(snippet.get("tags", []), list)
                or not all(isinstance(tag, str) and tag.strip() for tag in snippet.get("tags", []))
                or digest({"provider_id": provider_id, "account_id": snippet["channelId"],
                           "title": snippet["title"], "description": snippet["description"],
                           "tags": sorted(snippet.get("tags", [])), "status": status}) != public_snapshot):
            return None
    elif requested:
        scheduled = _timestamp(requested)
        if status.get("privacyStatus") == "private":
            if scheduled <= datetime.now(timezone.utc) or _timestamp(status.get("publishAt")) != scheduled:
                return None
        elif (status.get("privacyStatus") != "public" or scheduled > datetime.now(timezone.utc)
              or "publishAt" in status):
            return None
    elif status.get("privacyStatus") != "private" or "publishAt" in status:
        return None
    return video


def _disclosure_body(video, item):
    """All writable status properties must survive both the update and reconciliation."""
    status = video["status"]
    writable = {"privacyStatus", "license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids"}
    required = writable | {"uploadStatus", "madeForKids"}
    if (not required <= status.keys() or status.keys() - required - {"containsSyntheticMedia"}
            or status["license"] not in {"youtube", "creativeCommon"}
            or type(status["embeddable"]) is not bool or type(status["publicStatsViewable"]) is not bool):
        return None
    update = {key: status[key] for key in writable}
    update["containsSyntheticMedia"] = item["contains_synthetic_media"]
    return {"id": video["id"], "status": update}


def _readback(uploader, item, claim):
    provider_id = claim["provider_id"]
    video = _matching_video(uploader, item, provider_id)
    if not video or claim["disclosure_echo"] is not item["contains_synthetic_media"]:
        return None
    if claim["disclosure_attempt"]:
        body = _disclosure_body(video, item)
        if not body or digest(body) != claim["disclosure_status_digest"]:
            return None
    status = video["status"]
    return {"provider_id": provider_id, "account_id": item["account_id"],
            "contains_synthetic_media_echo": claim["disclosure_echo"],
            "disclosure_source": "videos.update" if claim["disclosure_attempt"] else "videos.insert",
            "disclosure_ack_at": datetime.fromtimestamp(claim["disclosure_ack_at"], timezone.utc).isoformat(),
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


class CampaignDisclosureGuard:
    """One separately admitted status correction on an already stored private ID."""

    def __init__(self, package, item, claim, store, source_path):
        self.package, self.item, self.claim = package, item, claim
        self.store, self.source_path = store, source_path

    def _check(self, channel_id, attempt):
        manifest, item = self.package["manifest"], self.item
        provider_id = self.claim["provider_id"]
        if (item not in manifest["destinations"] or item["platform"] != "youtube"
                or item["mode"] != "upload" or item["existing_url"]
                or item["privacy"] != "private" or item["publish_at"] is not None
                or channel_id != item["account_id"] or not re.fullmatch(r"[\w-]{11}", provider_id, re.ASCII)):
            raise ValueError("disclosure_binding_changed")
        current = self.store.campaign_lookup("youtube", channel_id, manifest["asset_sha256"], digest(item))
        if (not current or current["decision"] != "readback" or current["status"] != "outcome_unknown"
                or current["provider_id"] != provider_id or current["claim_token"] != self.claim["claim_token"]
                or current["disclosure_echo"] is not None or current["disclosure_attempt"] != attempt
                or (attempt and current["disclosure_status_digest"] != self.body_hash)):
            raise ValueError("disclosure_claim_not_admitted")
        _host_approval(self.package, item, self.source_path, self.store.path,
                       action="confirm_disclosure", provider_id=provider_id)

    @staticmethod
    def _strong_etag(video):
        etag = video.get("etag")
        if not isinstance(etag, str) or not re.fullmatch(r'([A-Za-z0-9_.+-]+|"[A-Za-z0-9_.+-]+")', etag):
            raise ValueError("strong_video_etag_required")
        return etag if etag.startswith('"') else f'"{etag}"'

    def prepare(self, uploader):
        """Construct the entire writable status from a fresh matching video."""
        self._check(uploader.get_channel_info()["id"], None)
        provider_id = self.claim["provider_id"]
        video = _matching_video(uploader, self.item, provider_id)
        if not video:
            raise ValueError("disclosure_video_mismatch")
        body = _disclosure_body(video, self.item)
        if not body:
            raise ValueError("disclosure_status_ambiguous")
        # YouTube ETags vary by part. Match the update's status-only representation
        # and require its complete typed snapshot to agree with the metadata check.
        self._strong_etag(video)
        snapshot = digest(video["status"])
        data = uploader.youtube.videos().list(part="status", id=provider_id).execute()
        rows = data.get("items", [])
        if (len(rows) != 1 or rows[0].get("id") != provider_id
                or digest(rows[0].get("status")) != snapshot):
            raise ValueError("disclosure_status_changed")
        self.etag = self._strong_etag(rows[0])
        self.body_hash = digest(body)
        return body, self.etag

    def _check_request(self, request):
        if (request.headers.get("If-Match") != self.etag
                or digest(json.loads(request.body, object_pairs_hook=_unique)) != self.body_hash):
            raise ValueError("disclosure_request_changed")

    def authorize(self, uploader, request):
        """Check the actual serialized request and recheck revocation after the DB wait."""
        self._check(uploader.get_channel_info()["id"], None)
        self._check_request(request)
        self.attempt = self.store.campaign_begin_disclosure(self.claim, self.body_hash)
        channel_id = uploader._verify_authorized_channel()["id"]
        with Path(self.source_path).open("rb") as stream:
            _check_stream(stream, self.package["manifest"])
        self._check(channel_id, self.attempt)
        self._check_request(request)


def _cue_digest(data):
    """Compare authored cue text and exact milliseconds, independent of WebVTT layout."""
    if not 0 < len(data) <= 1024 * 1024:
        raise ValueError("caption_size_invalid")
    blocks = re.split(r"\n[ \t]*\n+", data.decode("utf-8-sig").replace("\r\n", "\n").strip())
    if not re.match(r"^WEBVTT(?:\s|$)", blocks[0]) or "-->" in blocks[0]:
        raise ValueError("caption_header_invalid")

    def millis(value):
        match = re.fullmatch(r"(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})", value, re.ASCII)
        if not match:
            raise ValueError("caption_time_invalid")
        hours, minutes, seconds, ms = map(int, match.groups("0"))
        return ((hours * 60 + minutes) * 60 + seconds) * 1000 + ms

    cues = []
    for block in blocks[1:]:
        lines = block.splitlines()
        if "-->" not in lines[0]:
            lines.pop(0)
        if len(lines) < 2:
            raise ValueError("caption_cue_invalid")
        start, sep, end, *settings = lines[0].split()
        if sep != "-->" or any(":" not in setting for setting in settings):
            raise ValueError("caption_timing_invalid")
        start, end = millis(start), millis(end)
        text = unicodedata.normalize("NFC", html.unescape(" ".join(lines[1:])))
        text = " ".join(text.split())
        if not text or "-->" in text or end <= start or (cues and start < cues[-1][0]):
            raise ValueError("caption_sequence_invalid")
        cues.append([start, end, text])
    if not cues:
        raise ValueError("captions_missing")
    return digest(cues)


def _asset_file(path, size, sha, *, read=False):
    """Validate the open descriptor and its pathname, retaining only small attachment bytes."""
    with Path(path).open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size != size:
            raise ValueError("asset_size_changed")
        data = stream.read(size + 1) if read else None
        observed = hashlib.sha256(data) if read else hashlib.file_digest(stream, "sha256")
        after = os.fstat(stream.fileno())
        if (observed.hexdigest() != sha or before.st_mtime_ns != after.st_mtime_ns
                or before.st_size != after.st_size or not os.path.samestat(after, os.stat(path))):
            raise ValueError("asset_binding_changed")
        return data, (after.st_dev, after.st_ino, after.st_mtime_ns)


def _asset_spec(attachment, action):
    caption = action == "attach_captions"
    fields = {"path", "sha256", "bytes"} | ({"language", "name"} if caption else set())
    if (not isinstance(attachment, dict) or set(attachment) != fields
            or not re.fullmatch("[a-f0-9]{64}", attachment["sha256"])
            or type(attachment["bytes"]) is not int
            or not 0 < attachment["bytes"] <= (1 if caption else 2) * 1024 * 1024
            or not Path(attachment["path"]).is_absolute()):
        raise ValueError("attachment_invalid")
    asset = {k: attachment[k] for k in fields - {"path"}}
    data, identity = _asset_file(attachment["path"], asset["bytes"], asset["sha256"], read=True)
    if caption:
        if asset["language"] != "en" or asset["name"] != "English":
            raise ValueError("english_captions_only")
        asset["cue_digest"] = _cue_digest(data)
    else:
        from PIL import Image
        with Image.open(io.BytesIO(data), formats=["JPEG"]) as image:
            if image.width * image.height > 16_000_000:
                raise ValueError("thumbnail_too_large")
            image.load()
    return asset, data, identity


def _attachment_context(approval, action, claim):
    if action not in _PUBLIC_ATTACH:
        if "public_asset" in approval:
            raise ValueError("unexpected_public_asset_grant")
        return {}
    proof = approval["public_asset"]
    if (not isinstance(proof, dict) or set(proof) != {
            "authority_ref", "asset_sha256", "payload_hash", "parent_receipt_sha256", "snapshot_sha256"}
            or not isinstance(proof["authority_ref"], str) or not proof["authority_ref"].strip()
            or proof["asset_sha256"] != claim["asset_sha256"] or proof["payload_hash"] != claim["payload_hash"]
            or proof["parent_receipt_sha256"] != digest(json.loads(claim["receipt_json"]))
            or not re.fullmatch("[a-f0-9]{64}", proof["snapshot_sha256"])):
        raise ValueError("public_asset_grant_mismatch")
    return {"public_asset": {"snapshot_sha256": proof["snapshot_sha256"],
                             "parent_receipt_sha256": proof["parent_receipt_sha256"],
                             "approval_sha256": digest(approval), "action": action}}


def _asset_video(uploader, item, claim, asset):
    if uploader._verify_authorized_channel()["id"] != item["account_id"]:
        raise ValueError("asset_channel_mismatch")
    public = "public_asset" in asset
    snapshot = asset["public_asset"]["snapshot_sha256"] if public else None
    if public and (not snapshot or asset["public_asset"]["parent_receipt_sha256"] != digest(json.loads(claim["receipt_json"]))):
        raise ValueError("public_asset_parent_changed")
    video = _matching_video(uploader, item, claim["provider_id"], parts="snippet,status,contentDetails",
                            public_snapshot=snapshot)
    body = _disclosure_body(video, item) if video else None
    if (not body or "publishAt" in video["status"]
            or (not public and claim["disclosure_attempt"] and digest(body) != claim["disclosure_status_digest"])):
        raise ValueError("public_upload_changed" if public else "private_upload_changed")
    return video


class CampaignAssetGuard:
    """Pin one approved file and the existing upload through the final transport check."""

    def __init__(self, package, item, claim, store, source_path, action):
        self.package, self.item, self.claim = package, item, claim
        self.store, self.source_path, self.requested_action = store, source_path, action
        self.action = _PUBLIC_ATTACH.get(action, action)
        self.attempt = self.row = None
        approval = self._approval()
        self.approval_digest = digest(approval)
        self.asset, self.data, self.file_identity = self._spec(approval)
        self.source_identity = self._source()
        self.db_identity = os.stat(store.path)

    def _spec(self, approval):
        context = _attachment_context(approval, self.requested_action, self.claim)
        asset, data, identity = _asset_spec(approval["attachment"], self.action)
        return {**asset, **context}, data, identity

    def _approval(self):
        manifest, item, claim = self.package["manifest"], self.item, self.claim
        if (self.action not in _ATTACH or self.action != _PUBLIC_ATTACH.get(self.requested_action, self.requested_action)
                or item not in manifest["destinations"]
                or item["platform"] != "youtube" or item["mode"] != "upload" or item["existing_url"]
                or item["privacy"] != "private" or item["publish_at"] is not None
                or not re.fullmatch(r"[\w-]{11}", claim["provider_id"], re.ASCII)
                or claim["platform"] != "youtube" or item["account_id"] != claim["account_id"]
                or digest(item) != claim["payload_hash"] or manifest["asset_sha256"] != claim["asset_sha256"]
                or claim["disclosure_echo"] is not item["contains_synthetic_media"]):
            raise ValueError("asset_target_not_admitted")
        return _host_approval(self.package, self.item, self.source_path, self.store.path,
                              action=self.requested_action, provider_id=self.claim["provider_id"])

    def _source(self):
        manifest = self.package["manifest"]
        return _asset_file(self.source_path, manifest["asset_bytes"], manifest["asset_sha256"])[1]

    def check_admission(self):
        approval = self._approval()
        if digest(approval) != self.approval_digest:
            raise ValueError("asset_approval_changed")
        asset, data, identity = self._spec(approval)
        if (asset != self.asset or data != self.data or identity != self.file_identity
                or self._source() != self.source_identity or not os.path.samestat(self.db_identity, os.stat(self.store.path))):
            raise ValueError("attachment_identity_changed")
        row = self.store.campaign_asset_lookup(self.claim, self.package["revision"], self.action)
        if (row != self.row or (self.attempt is not None and (
                not row or row["attempt"] != self.attempt or row["ack_json"] is not None
                or json.loads(row["asset_json"]) != dict(self.asset, status_digest=self.status_digest)))):
            raise ValueError("asset_attempt_changed")
        if digest(self._approval()) != self.approval_digest:
            raise ValueError("asset_approval_changed")

    def _absent(self, uploader):
        video = _asset_video(uploader, self.item, self.claim, self.asset)
        uploader.campaign_asset_state(self.action, video)
        if "public_asset" in self.asset and self.action == "attach_captions":
            # A title or visibility edit may occur during the separate track listing.
            _asset_video(uploader, self.item, self.claim, self.asset)
        return digest(video["status"])

    def prepare(self, uploader):
        self.check_admission()
        self.status_digest = self._absent(uploader)
        provider_id = self.claim["provider_id"]
        snippet = (dict(videoId=provider_id, language="en", name="English", isDraft=False)
                   if self.action == "attach_captions" else None)
        return provider_id, self.data, snippet

    def consume(self, uploader):
        self.check_admission()
        key = self.claim, self.package["revision"], self.action
        self.attempt = self.store.campaign_begin_asset(*key, dict(self.asset, status_digest=self.status_digest))
        self.row = self.store.campaign_asset_lookup(*key)
        self.check_admission()
        if self._absent(uploader) != self.status_digest:
            raise ValueError("asset_video_status_changed")


def _asset_failure(exc):
    """Keep only bounded, recognized API diagnostics. Never stringify provider exceptions."""
    from googleapiclient.errors import HttpError
    result = {"error": type(exc).__name__}
    if not isinstance(exc, HttpError):
        return result
    code = getattr(exc.resp, "status", None)
    if type(code) is int and 100 <= code <= 599:
        result["provider_http_status"] = code
    if not isinstance(exc.content, bytes) or len(exc.content) > 65536:
        return result
    try:
        error = json.loads(exc.content, object_pairs_hook=_unique)["error"]
    except (KeyError, TypeError, ValueError, RecursionError):
        return result
    if not isinstance(error, dict):
        return result
    known = {
        "authError", "invalidCredentials", "unauthorized", "insufficientPermissions",
        "insufficientAuthenticationScopes", "forbidden", "accountDelegationForbidden",
        "youtubeSignupRequired", "quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded",
        "userRateLimitExceeded", "uploadLimitExceeded", "captionExists", "videoNotFound",
        "invalidMetadata", "invalidValue", "mediaBodyRequired", "backendError", "accessNotConfigured",
        "ACCESS_TOKEN_SCOPE_INSUFFICIENT", "UNAUTHENTICATED", "PERMISSION_DENIED",
        "RESOURCE_EXHAUSTED", "INVALID_ARGUMENT", "NOT_FOUND", "ALREADY_EXISTS",
        "FAILED_PRECONDITION", "UNAVAILABLE", "INTERNAL", "DEADLINE_EXCEEDED",
    }
    entries = error.get("errors")
    reasons = [row.get("reason") for row in entries if isinstance(row, dict)] if isinstance(entries, list) else []
    for reason in [*reasons, error.get("status")]:
        if isinstance(reason, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}", reason) and reason in known:
            result["provider_reason"] = reason
            break
    return result


def _asset_readback(uploader, item, claim, store, row):
    if row is None:
        return {"status": "no_existing_receipt"}
    action, asset = row["action"], json.loads(row["asset_json"])
    result = {"status": "attachment_outcome_unknown", "action": action, "provider_id": claim["provider_id"],
              "attachment_sha256": asset["sha256"]}
    if "public_asset" in asset:
        public = asset["public_asset"]
        if _PUBLIC_ATTACH.get(public["action"]) != action:
            raise ValueError("public_asset_action_mismatch")
        result.update(action=public["action"], expected_visibility="public", snapshot_sha256=public["snapshot_sha256"])
    if not row["ack_json"]:
        return result
    result.update(status="readback_required", acknowledged_at=row["ack_at"])
    try:
        video = _asset_video(uploader, item, claim, asset)
        if digest(video["status"]) != asset["status_digest"]:
            return result
        observed = uploader.campaign_asset_state(action, video, json.loads(row["ack_json"]))
        if action == "attach_captions":
            if not observed or _cue_digest(observed) != asset["cue_digest"]:
                return result
            status = "public_captions_verified" if "public_asset" in asset else "private_captions_verified"
        elif observed is True:
            status = "thumbnail_acknowledged_metadata_verified"
            result["visual_verification_required"] = True
        else:
            return result
        if "public_asset" in asset and action == "attach_captions":
            _asset_video(uploader, item, claim, asset)
        receipt = dict(result, status=status, observed_at=datetime.now(timezone.utc).isoformat())
        if "public_asset" in asset:
            receipt["visibility"] = video["status"]["privacyStatus"]
        store.campaign_asset_observe(claim, row, receipt=receipt)
        return receipt
    except Exception as exc:
        return dict(result, **_asset_failure(exc))


def _assets(package, item, claim, store, source_path, action, uploader_factory):
    if (item["platform"] != "youtube" or item["mode"] != "upload" or item["publish_at"] is not None
            or not re.fullmatch(r"[\w-]{11}", claim["provider_id"], re.ASCII)
            or claim["disclosure_echo"] is not item["contains_synthetic_media"]):
        raise ValueError("private_asset_target_invalid")
    key = claim, package["revision"]
    if action == "reconcile_assets":
        rows = {name: store.campaign_asset_lookup(*key, name) for name in _ATTACH}
        uploader = uploader_factory(item) if any(row and row["ack_json"] for row in rows.values()) else None
        return {"status": "asset_readback", "assets": {
            name: _asset_readback(uploader, item, claim, store, row) for name, row in rows.items()}}
    operation = _PUBLIC_ATTACH.get(action, action)
    row = store.campaign_asset_lookup(*key, operation)
    if row:
        previous = json.loads(row["asset_json"])
        if row["ack_json"] and ("public_asset" in previous) != (action in _PUBLIC_ATTACH):
            return {"status": "attachment_context_conflict", "action": action}
        if row["ack_json"] and source_path and os.environ.get("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED") == "true":
            grant = _host_approval(package, item, source_path, store.path, action=action, provider_id=claim["provider_id"])
            context = _attachment_context(grant, action, claim)
            if (context.get("public_asset", {}).get("snapshot_sha256") != previous.get("public_asset", {}).get("snapshot_sha256")
                    or any(grant["attachment"].get(k) != previous.get(k) for k in ("sha256", "bytes", "language", "name"))):
                return {"status": "attachment_conflict", "action": action}
        return _asset_readback(uploader_factory(item) if row["ack_json"] else None, item, claim, store, row)
    guard = CampaignAssetGuard(package, item, claim, store, source_path, action)
    uploader = uploader_factory(item)
    try:
        response = uploader.attach_campaign_asset(campaign_guard=guard)
        ack = uploader.campaign_asset_ack(operation, claim["provider_id"], response)
        store.campaign_asset_observe(claim, guard.row, ack=ack)
    except Exception as exc:
        status = "attachment_outcome_unknown" if guard.attempt else "held_or_unknown"
        return {"status": status, "action": action, **_asset_failure(exc)}
    row = store.campaign_asset_lookup(*key, operation)
    return _asset_readback(uploader, item, claim, store, row)


def run_campaign(package, source_path, store, *, action="execute", uploader_factory=_uploader):
    """Execute each eligible destination independently, never reupload a known video."""
    manifest = package["manifest"]
    if action not in _ACTIONS or compile_campaign(manifest)["revision"] != package["revision"]:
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
            if not claim and action != "execute":
                outcome["status"] = "no_existing_receipt"
                continue
            if action in (*_ATTACH, *_PUBLIC_ATTACH, "reconcile_assets"):
                outcome.update(_assets(package, item, claim, store, source_path, action, uploader_factory))
                continue
            confirm = (action == "confirm_disclosure" and claim["disclosure_echo"] is None
                       and claim["disclosure_attempt"] is None)
            if not claim or confirm:
                _host_approval(package, item, source_path, store.path, action=action,
                               provider_id=claim["provider_id"] if confirm else None)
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
                    store.campaign_record_upload(claim, provider_id, getattr(result, "contains_synthetic_media_echo", None))
                except BaseException:
                    store.campaign_observe(claim)
                    raise
            elif confirm:
                guard = CampaignDisclosureGuard(package, item, claim, store, source_path)
                try:
                    returned_id, echo = uploader.confirm_campaign_disclosure(campaign_guard=guard)
                    store.campaign_record_disclosure(claim, guard.attempt, returned_id, echo)
                except Exception:
                    if getattr(guard, "attempt", None):
                        outcome["reason"] = "disclosure_outcome_unknown"
                    raise
            stored = store.campaign_lookup(*binding)
            if (not stored or stored["decision"] != "readback" or stored["provider_id"] != provider_id
                    or stored["claim_token"] != claim["claim_token"]):
                raise ValueError("campaign_receipt_binding_changed")
            receipt = _readback(uploader, item, stored)
            if stored["disclosure_echo"] is None:
                outcome["reason"] = ("disclosure_outcome_unknown" if stored["disclosure_attempt"]
                                     else "disclosure_ack_required")
            elif stored["disclosure_echo"] is not item["contains_synthetic_media"]:
                outcome["reason"] = "disclosure_ack_mismatch"
            store.campaign_observe(claim, provider_id=provider_id, receipt=receipt, verified=bool(receipt))
            outcome.update(status="public_metadata_verified" if receipt and receipt["visibility"] == "public" else
                           "scheduled_verified" if receipt and item["publish_at"] else
                           "private_upload_verified" if receipt else "readback_required", receipt=receipt)
        except Exception as exc:
            outcome.update(status="held_or_unknown", error=type(exc).__name__)
    return {"campaign_id": manifest["campaign_id"], "manifest_revision": package["revision"],
            "outcomes": outcomes, "success": bool(outcomes) and all(
                o["status"] in {"scheduled_verified", "private_upload_verified", "public_metadata_verified",
                                "private_captions_verified", "public_captions_verified"}
                or (o["status"] == "thumbnail_acknowledged_metadata_verified"
                    and o.get("action") == "attach_public_thumbnail") for o in outcomes)}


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
        if params.get("action") not in _ACTIONS or params.get("dry_run") != "false":
            raise ValueError("launch_action_invalid")
    except (ValueError, KeyError, TypeError):
        return {"success": False, "status": "launch_input_rejected", "no_publication_performed": True}
    from ..core.publication_store import PublicationStore
    store_path = os.environ.get("SOCIAL_VIDEO_CAMPAIGN_STORE_FILE")
    return run_campaign(package, params.get("source_path"), PublicationStore(store_path), action=params["action"])
