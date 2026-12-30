"""Pre-flight validation and SHA-256 duplicate/unknown ledger for Studio DOM uploads."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, Optional

from modules.infrastructure.shared_utilities.runtime_artifact_safety import (
    runtime_operation_lock,
)

from . import channel_config
from .video_policy import metadata_audit_issues

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_LEDGER_PATH = REPO_ROOT / "memory" / "studio_dom_uploads.json"
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".webm"}
ALLOWED_VISIBILITY = {"unlisted", "private", "public"}
ALLOWED_CONTENT_TYPES = {"upload", "short"}
CHANNEL_ID_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


class StudioUploadError(RuntimeError):
    """Base error for YouTube Studio DOM uploads."""


class StudioUploadValidationError(StudioUploadError):
    """Pre-flight validation failed before touching Studio upload controls."""


class StudioUploadBlocked(StudioUploadError):
    """Browser lease, channel identity, or automation gate refused upload."""


class StudioUploadDuplicateBlocked(StudioUploadBlocked):
    """Artifact SHA-256 already uploaded or unresolved for target channel."""


class StudioUploadOutcomeUnknown(StudioUploadError):
    """File transfer started; retain durable unknown claim and Studio hold."""


@dataclass(frozen=True)
class StudioDomUploadResult:
    """Verified outcome receipt from a YouTube Studio DOM upload."""

    video_id: str
    channel_key: str
    channel_id: str
    visibility: str
    content_type: str
    artifact_sha256: str
    watch_url: str
    studio_edit_url: str
    catalog_readback_verified: bool
    dae_lease_released: bool


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def compute_stable_file_sha256(video_path: Path) -> tuple[str, int]:
    """Hash ``video_path`` while verifying size and mtime remain unchanged."""
    if not video_path.is_file():
        raise StudioUploadValidationError(f"video_file_not_found:{video_path}")
    ext = video_path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise StudioUploadValidationError(f"unsupported_video_extension:{ext}")
    before = video_path.stat()
    if before.st_size <= 0:
        raise StudioUploadValidationError("video_file_empty")
    digest = hashlib.sha256()
    with video_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    after = video_path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise StudioUploadValidationError("video_file_changed_during_hashing")
    return digest.hexdigest(), after.st_size


class StudioUploadLedger:
    """Atomic SHA-256 ledger preventing duplicate or retried-unknown uploads."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path or DEFAULT_LEDGER_PATH).resolve()
        self._lock_id = os.path.normcase(str(self.path))

    def _read_unlocked(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {"version": 1, "uploads": {}}
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or raw.get("version") != 1 or not isinstance(raw.get("uploads"), dict):
            raise StudioUploadBlocked("upload_ledger_corrupt")
        return raw

    def _write_unlocked(self, data: Dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8")
        tmp = self.path.with_suffix(f"{self.path.suffix}.tmp")
        with tmp.open("wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        tmp.replace(self.path)

    @staticmethod
    def make_key(channel_id: str, sha256: str) -> str:
        return f"{channel_id}:{sha256}"

    def assert_not_claimed(self, channel_id: str, sha256: str) -> None:
        key = self.make_key(channel_id, sha256)
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            existing = self._read_unlocked()["uploads"].get(key)
            if isinstance(existing, dict) and existing.get("status") in {
                "in_progress",
                "submitted",
                "verified",
                "unknown",
            }:
                raise StudioUploadDuplicateBlocked(
                    f"duplicate_or_unresolved_upload:{existing.get('status')}:{existing.get('video_id') or 'none'}"
                )

    def claim_in_progress(
        self,
        *,
        channel_key: str,
        channel_id: str,
        sha256: str,
        video_path: Path,
        title: str,
        visibility: str,
        content_type: str,
    ) -> None:
        key = self.make_key(channel_id, sha256)
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            existing = state["uploads"].get(key)
            if isinstance(existing, dict) and existing.get("status") in {
                "in_progress",
                "submitted",
                "verified",
                "unknown",
            }:
                raise StudioUploadDuplicateBlocked(
                    f"duplicate_or_unresolved_upload:{existing.get('status')}:{existing.get('video_id') or 'none'}"
                )
            now = utc_now()
            state["uploads"][key] = {
                "channel_key": channel_key,
                "channel_id": channel_id,
                "artifact_sha256": sha256,
                "filename": video_path.name,
                "title": title,
                "visibility": visibility,
                "content_type": content_type,
                "status": "in_progress",
                "video_id": None,
                "catalog_readback_verified": False,
                "claimed_at": now,
                "updated_at": now,
            }
            self._write_unlocked(state)

    def update(self, channel_id: str, sha256: str, **fields: Any) -> None:
        key = self.make_key(channel_id, sha256)
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            entry = dict(state["uploads"].get(key) or {})
            entry.update(fields)
            entry["updated_at"] = utc_now()
            state["uploads"][key] = entry
            self._write_unlocked(state)


def validate_studio_upload_request(
    *,
    channel_key: str,
    video_path: str | Path,
    title: str,
    description: str,
    made_for_kids: bool,
    visibility: str = "unlisted",
    content_type: str = "upload",
    allow_public: bool = False,
    get_channel_config_fn: Any = None,
    configured_audience_fn: Any = None,
) -> Dict[str, Any]:
    """Validate channel, media bytes, metadata completeness, and audience."""
    cfg_fn = get_channel_config_fn or channel_config.get_channel_config
    aud_fn = configured_audience_fn or channel_config.configured_audience
    config = cfg_fn(channel_key)
    if not isinstance(config, dict):
        raise StudioUploadValidationError(f"unknown_channel_key:{channel_key}")
    channel_id = str(config.get("id") or "").strip()
    if not CHANNEL_ID_RE.fullmatch(channel_id):
        raise StudioUploadValidationError(f"invalid_channel_id:{channel_id}")
    if type(made_for_kids) is not bool:
        raise StudioUploadValidationError("made_for_kids_must_be_bool")
    try:
        declared_audience = aud_fn(channel_id)
    except ValueError as exc:
        raise StudioUploadValidationError(f"audience_config_error:{exc}") from exc
    if declared_audience is not None and declared_audience is not made_for_kids:
        raise StudioUploadValidationError("audience_policy_conflict")

    norm_vis = (visibility or "").strip().lower()
    if norm_vis not in ALLOWED_VISIBILITY:
        raise StudioUploadValidationError(f"unsupported_visibility:{visibility}")
    if norm_vis == "public" and allow_public is not True:
        raise StudioUploadValidationError("public_visibility_requires_explicit_release_gate")

    norm_type = (content_type or "").strip().lower()
    if norm_type not in ALLOWED_CONTENT_TYPES:
        raise StudioUploadValidationError(f"unsupported_content_type:{content_type}")

    if not isinstance(title, str) or not isinstance(description, str):
        raise StudioUploadValidationError("title_and_description_must_be_str")
    if "<" in title or ">" in title or "<" in description or ">" in description:
        raise StudioUploadValidationError("angle_brackets_forbidden_by_youtube")
    issues = metadata_audit_issues(title, description)
    if issues:
        raise StudioUploadValidationError(f"metadata_audit_failed:{','.join(issues)}")

    resolved_path = Path(video_path).resolve()
    sha256, size_bytes = compute_stable_file_sha256(resolved_path)
    return {
        "channel_key": channel_key.lower().strip(),
        "channel_id": channel_id,
        "config": config,
        "video_path": resolved_path,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "title": title.strip(),
        "description": description.strip(),
        "made_for_kids": made_for_kids,
        "visibility": norm_vis,
        "content_type": norm_type,
    }
