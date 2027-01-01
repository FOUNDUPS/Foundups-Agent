"""YouTube video publisher backed by the hardened YouTubeAuth boundary.

The uploader owns media validation and YouTube write operations. Credential
loading, refresh, account pinning and quota rotation stay in ``youtube_auth``.
No caller-facing API returns an OAuth credential or token path.
"""

from __future__ import annotations

import logging
import hashlib
import io
import json
import mimetypes
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import parse_qs, urlsplit

from googleapiclient.http import MediaFileUpload

logger = logging.getLogger(__name__)


class YouTubeUploadError(Exception):
    """YouTube publishing failed without returning a verified video identity."""


class YouTubeUploadPolicyBlocked(YouTubeUploadError):
    """No upload started; a fresh private directive or public gate refused it."""


class YouTubeUploadOutcomeUnknown(YouTubeUploadError):
    """An upload started; retain its durable claim and never automatically retry."""


@dataclass(frozen=True)
class YouTubePublishResult:
    """Authoritative identities returned by a completed YouTube write.

    ``requested_publish_at`` echoes the normalized request parameter when
    scheduled private upload was accepted; ``schedule_readback_verified``
    remains ``False`` until an independent ``videos.list(part='status')``
    readback confirms persisted privacy/publishAt on YouTube.
    """

    video_id: str
    channel_id: str
    privacy_status: str
    watch_url: str
    shorts_url: str
    playlist_id: Optional[str] = None
    playlist_item_id: Optional[str] = None
    requested_publish_at: Optional[str] = None
    schedule_readback_verified: bool = False
    contains_synthetic_media_echo: Optional[bool] = None


def _synthetic_echo(response: dict) -> Optional[bool]:
    """YouTube returns this only on writes. Never substitute a request value."""
    status = response.get("status")
    echo = status.get("containsSyntheticMedia") if isinstance(status, dict) else None
    return echo if type(echo) is bool else None


@dataclass(frozen=True)
class ChannelPolicy:
    credential_set: int
    expected_channel_env: str
    default_tags: tuple[str, ...]
    require_expected_channel: bool = False
    credential_set_env: Optional[str] = None
    canonical_channel_id: Optional[str] = None
    isolated_token_env: Optional[str] = None


ANTIFAFM_CANONICAL_CHANNEL_ID = "UCVSmg5aOhP4tnQ9KFUg97qA"


CHANNEL_POLICIES = {
    "move2japan": ChannelPolicy(
        1, "YT_UPLOAD_CHANNEL_ID_MOVE2JAPAN", ("Shorts", "Japan", "Move2Japan"),
        isolated_token_env="YT_UPLOAD_ISOLATED_TOKEN_FILE_MOVE2JAPAN",
    ),
    "undaodu": ChannelPolicy(
        1, "YT_UPLOAD_CHANNEL_ID_UNDAODU", ("Shorts", "UnDaoDu"),
        isolated_token_env="YT_UPLOAD_ISOLATED_TOKEN_FILE_UNDAODU",
    ),
    "foundups": ChannelPolicy(10, "YT_UPLOAD_CHANNEL_ID_FOUNDUPS", ("Shorts", "FoundUps")),
    "antifafm": ChannelPolicy(
        10,
        "YT_UPLOAD_CHANNEL_ID_ANTIFAFM",
        ("Shorts", "antifaFM"),
        require_expected_channel=True,
        credential_set_env="YT_UPLOAD_CREDENTIAL_SET_ANTIFAFM",
        canonical_channel_id=ANTIFAFM_CANONICAL_CHANNEL_ID,
        isolated_token_env="YT_UPLOAD_ISOLATED_TOKEN_FILE_ANTIFAFM",
    ),
    "us_story_time": ChannelPolicy(
        10,
        "YT_UPLOAD_CHANNEL_ID_US_STORY_TIME",
        ("Us_Story_Time", "FoundUps", "StoryTime"),
        require_expected_channel=True,
        credential_set_env="YT_UPLOAD_CREDENTIAL_SET_US_STORY_TIME",
    ),
    "foundups-mall": ChannelPolicy(
        10,
        "YT_UPLOAD_CHANNEL_ID_FOUNDUPS_MALL",
        ("FoundUps", "FoundupsMall"),
        require_expected_channel=True,
    ),
}

ALLOWED_PRIVACY = {"private", "unlisted", "public"}
ALLOWED_VIDEO_MIME = {"video/mp4", "video/webm", "video/quicktime"}


def _execute_asset_once(request, check_request, final_check):
    """Isolate a single POST. The default HTTP connection can resend a lost status line."""
    from contextlib import closing
    from http.client import HTTPSConnection
    import httplib2
    from google_auth_httplib2 import AuthorizedHttp

    if not isinstance(request.http, AuthorizedHttp) or not request.http.credentials.valid:
        raise YouTubeUploadPolicyBlocked("Authenticated service unavailable")
    credentials = request.http.credentials

    class SinglePostHttp:
        sent = False

        def request(self, uri, method, body, headers):
            if (self.sent or method != "POST" or uri != request.uri or body != request.body
                    or headers != request.headers or not credentials.valid):
                raise YouTubeUploadPolicyBlocked("Unexpected asset dispatch")
            self.sent = True
            destination = urlsplit(uri)
            check_request()
            with closing(HTTPSConnection(destination.netloc, timeout=60)) as conn:
                conn.auto_open = False
                conn.connect()
                final_check()
                if request.http.credentials is not credentials or not credentials.valid:
                    raise YouTubeUploadPolicyBlocked("Service credential changed or expired")
                outgoing = dict(headers)
                credentials.apply(outgoing)
                conn.request(method, destination.path + "?" + destination.query, body, outgoing)
                response = conn.getresponse()
                return httplib2.Response(response), response.read(1024 * 1024)

    return request.execute(http=SinglePostHttp(), num_retries=0)


def _check_asset_request(request, video_id, media, snippet):
    """Verify the serialized SDK request, including the bytes inside multipart."""
    from email import policy
    from email.parser import BytesParser
    uri = urlsplit(request.uri)
    query = parse_qs(uri.query, strict_parsing=True, keep_blank_values=True)
    if (request.method != "POST" or uri.scheme != "https" or uri.fragment
            or uri.netloc not in {"youtube.googleapis.com", "www.googleapis.com"}
            or query.pop("alt", ["json"]) != ["json"]):
        raise YouTubeUploadPolicyBlocked("Unexpected asset endpoint")
    mime = request.headers.get("content-type", "")
    if snippet is None:
        if (uri.path != "/upload/youtube/v3/thumbnails/set" or mime != "image/jpeg"
                or query != {"uploadType": ["media"], "videoId": [video_id]} or request.body != media):
            raise YouTubeUploadPolicyBlocked("Thumbnail request changed")
        return
    if (uri.path != "/upload/youtube/v3/captions"
            or query != {"uploadType": ["multipart"], "part": ["snippet"]}):
        raise YouTubeUploadPolicyBlocked("Caption target changed")
    envelope = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + mime.encode("ascii") + b"\r\n\r\n" + request.body)
    parts = list(envelope.iter_parts())
    if (envelope.get_content_type() != "multipart/related" or envelope.defects or len(parts) != 2
            or parts[0].get_content_type() != "application/json"
            or json.loads(parts[0].get_payload(decode=True)) != {"snippet": snippet}
            or parts[1].get_content_type() != "application/octet-stream"
            or parts[1].get_payload(decode=True) != media):
        raise YouTubeUploadPolicyBlocked("Caption request changed")


class YouTubeShortsUploader:
    """Publish YouTube videos through a channel-pinned authenticated service."""

    DEFAULT_TAGS = {key: list(policy.default_tags) for key, policy in CHANNEL_POLICIES.items()}

    @classmethod
    def get_supported_channels(cls) -> list[str]:
        return sorted(CHANNEL_POLICIES)

    def __init__(
        self,
        channel: str = "move2japan",
        *,
        youtube_service: Any = None,
        service_factory: Optional[Callable[..., Any]] = None,
    ) -> None:
        if channel not in CHANNEL_POLICIES:
            supported = ", ".join(self.get_supported_channels())
            raise YouTubeUploadError(f"Unknown channel: {channel}. Use: {supported}")

        self.channel = channel
        self.policy = CHANNEL_POLICIES[channel]
        isolated = (self.policy.isolated_token_env is not None
                    and self.policy.isolated_token_env in os.environ)
        self.isolated_binding = isolated
        self._isolated_context = None
        if isolated:
            token_path = os.environ[self.policy.isolated_token_env]
            expected = os.getenv(self.policy.expected_channel_env, "")
            if (not token_path or token_path != token_path.strip()
                    or not re.fullmatch(r"UC[A-Za-z0-9_-]{22}", expected)
                    or youtube_service is not None or service_factory is not None
                    or (self.policy.credential_set_env
                        and self.policy.credential_set_env in os.environ)):
                raise YouTubeUploadError("Isolated channel binding configuration is ambiguous")
            self._isolated_context = (expected, token_path)
            from modules.platform_integration.youtube_auth.src.channel_credentials import (
                get_isolated_authenticated_service,
            )
            from modules.platform_integration.youtube_auth.src.channel_store_guard import (
                absolute_auth_environment, make_store_admission,
            )
            try:
                self.youtube = get_isolated_authenticated_service(
                    channel, expected, token_path, env=absolute_auth_environment(),
                    check_admission=make_store_admission(token_path, timeout_seconds=60),
                )
            except Exception as exc:
                raise YouTubeUploadError(
                    f"Isolated channel authentication held: {type(exc).__name__}"
                ) from None
        elif youtube_service is not None:
            self.youtube = youtube_service
        else:
            if service_factory is None:
                from modules.platform_integration.youtube_auth.src.youtube_auth import (
                    get_authenticated_service,
                )

                service_factory = get_authenticated_service
            credential_set = self.policy.credential_set
            if self.policy.credential_set_env:
                configured = os.getenv(self.policy.credential_set_env, "").strip()
                if configured:
                    if not configured.isascii() or not configured.isdecimal() or int(configured) < 1:
                        raise YouTubeUploadError(
                            f"{self.policy.credential_set_env} must select a positive OAuth set"
                        )
                    credential_set = int(configured)
            try:
                self.youtube = service_factory(token_index=credential_set)
            except Exception as exc:
                raise YouTubeUploadError(
                    f"Hardened YouTube authentication failed for {channel}: {exc}"
                ) from exc

        if self.youtube is None:
            raise YouTubeUploadError(f"No authenticated YouTube service returned for {channel}")

        if isolated:
            try:
                self.channel_info = self._verify_authorized_channel()
            except Exception as exc:
                raise YouTubeUploadError(
                    f"Isolated channel verification held: {type(exc).__name__}"
                ) from None
        else:
            self.channel_info = self._verify_authorized_channel()
        logger.info(
            "[UPLOAD-INIT] YouTube service initialized for %s (%s)",
            channel,
            self.channel_info["id"],
        )

    def _isolated_expected(self):
        context = getattr(self, "_isolated_context", None)
        if context is not None:
            expected, token_path = context
            if (os.environ.get(self.policy.expected_channel_env) != expected
                    or os.environ.get(self.policy.isolated_token_env) != token_path
                    or (self.policy.credential_set_env and self.policy.credential_set_env in os.environ)):
                raise YouTubeUploadError("Isolated channel binding configuration changed")
            return expected
        return None

    def _dispose_isolated_service(self):
        if getattr(self, "_isolated_context", None) is not None:
            try:
                self.youtube.close()
            except Exception:
                pass

    def _verify_authorized_channel(self) -> dict[str, str]:
        try:
            pinned = self._isolated_expected()
            response = self.youtube.channels().list(part="id,snippet", mine=True).execute()
            if pinned is not None:
                self._isolated_expected()
                if type(response) is not dict or "error" in response:
                    raise YouTubeUploadError("Isolated channel identity is ambiguous")
                page = response.get("pageInfo", {})
                if ("nextPageToken" in response or "prevPageToken" in response
                        or not isinstance(page, dict) or type(page.get("totalResults", 1)) is not int
                        or page.get("totalResults", 1) != 1
                        or type(page.get("resultsPerPage", 1)) is not int
                        or page.get("resultsPerPage", 1) < 1):
                    raise YouTubeUploadError("Isolated channel identity is ambiguous")
            items = response.get("items", [])
            if pinned is not None and (type(items) is not list or len(items) != 1
                    or type(items[0]) is not dict or type(items[0].get("id")) is not str
                    or items[0]["id"] != pinned):
                raise YouTubeUploadError("Isolated channel identity is ambiguous")
            if len(items) != 1:
                raise YouTubeUploadError(
                    f"Expected one authorized YouTube channel for {self.channel}; found {len(items)}"
                )
            item = items[0]
            channel_id = item.get("id", "").strip()
            title = item.get("snippet", {}).get("title", "").strip()
            if not channel_id:
                raise YouTubeUploadError("Authorized YouTube channel did not return an ID")

            expected = pinned if pinned is not None else os.getenv(self.policy.expected_channel_env, "").strip()
            if self.policy.require_expected_channel and not expected:
                raise YouTubeUploadError(
                    f"{self.policy.expected_channel_env} must pin the {self.channel} channel before publishing"
                )
            if self.policy.canonical_channel_id:
                if expected and expected != self.policy.canonical_channel_id:
                    raise YouTubeUploadError(
                        f"{self.policy.expected_channel_env} does not match canonical {self.channel} channel ID"
                    )
                if channel_id != self.policy.canonical_channel_id:
                    raise YouTubeUploadError(
                        f"Authorized channel mismatch for {self.channel}; canonical channel required"
                    )
            if expected and channel_id != expected:
                raise YouTubeUploadError(
                    f"Authorized channel mismatch for {self.channel}; refusing to publish"
                )
            if not expected:
                logger.warning(
                    "[UPLOAD-AUTH] %s is not configured; channel was observed but not policy-pinned",
                    self.policy.expected_channel_env,
                )
            return {"id": channel_id, "title": title}
        except YouTubeUploadError:
            if getattr(self, "_isolated_context", None) is not None:
                self._dispose_isolated_service()
                raise YouTubeUploadError("Isolated channel identity validation held") from None
            raise
        except Exception as exc:
            if getattr(self, "_isolated_context", None) is not None:
                self._dispose_isolated_service()
                raise YouTubeUploadError("Isolated channel identity readback failed") from None
            raise YouTubeUploadError(f"Unable to verify authorized YouTube channel: {exc}") from exc

    @staticmethod
    def _media_type(video_path: str) -> str:
        guessed, _ = mimetypes.guess_type(video_path)
        if guessed not in ALLOWED_VIDEO_MIME:
            raise YouTubeUploadError(
                f"Unsupported upload media type: {guessed or 'unknown'}; use MP4, WebM, or QuickTime"
            )
        return guessed

    def publish_story_episode(
        self,
        video_path: str,
        title: str,
        description: str,
        *,
        contains_synthetic_media: bool,
    ) -> YouTubePublishResult:
        """Upload a reviewed preschool episode to Us_Story_Time for private review.

        Callers own artifact/rights review. The disclosure is a separate explicit
        decision; this helper never schedules, activates a worker, or goes public.
        """
        if self.channel != "us_story_time":
            raise YouTubeUploadError("Story episodes require the us_story_time channel")
        if not isinstance(contains_synthetic_media, bool):
            raise YouTubeUploadError("contains_synthetic_media must be an explicit boolean")
        return self.publish_video(
            video_path, title, description,
            privacy="unlisted", made_for_kids=True,
            contains_synthetic_media=contains_synthetic_media,
        )

    @staticmethod
    def _normalize_publish_at(publish_at: str, privacy: str) -> str:
        """Validate future RFC3339/ISO-8601 publishAt timestamp for private scheduled uploads."""
        if privacy != "private":
            raise YouTubeUploadError("Scheduled publish_at requires privacy='private'")
        if not isinstance(publish_at, str) or not publish_at.strip():
            raise YouTubeUploadError("publish_at must be a non-empty ISO-8601 UTC timestamp")
        raw = publish_at.strip()
        iso_candidate = raw[:-1] + "+00:00" if raw.endswith(("Z", "z")) else raw
        try:
            parsed = datetime.fromisoformat(iso_candidate)
        except ValueError as exc:
            raise YouTubeUploadError(f"Invalid publish_at timestamp: {publish_at}") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise YouTubeUploadError("publish_at must include an explicit timezone offset or 'Z'")
        utc_dt = parsed.astimezone(timezone.utc)
        if utc_dt <= datetime.now(timezone.utc) + timedelta(minutes=5):
            raise YouTubeUploadError("publish_at must be at least 5 minutes in the future")
        return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    def publish_video(
        self,
        video_path: str,
        title: str,
        description: str,
        *,
        tags: Optional[list[str]] = None,
        privacy: str = "unlisted",
        playlist_id: Optional[str] = None,
        made_for_kids: bool = False,
        contains_synthetic_media: bool = False,
        publish_at: Optional[str] = None,
        policy_surface: Optional[str] = None,
        policy_fingerprint: Optional[str] = None,
        campaign_guard: Optional[Callable[..., Any]] = None,
    ) -> YouTubePublishResult:
        """Upload one verified media file and optionally attach it to a playlist."""
        path = Path(video_path)
        if not path.is_file():
            raise YouTubeUploadError(f"Video file not found: {video_path}")
        if not title.strip():
            raise YouTubeUploadError("A YouTube title is required")
        if len(title) > 100:
            raise YouTubeUploadError("YouTube title exceeds 100 characters")
        if privacy not in ALLOWED_PRIVACY:
            raise YouTubeUploadError(f"Unsupported YouTube privacy status: {privacy}")
        if policy_surface == "video_campaign":
            from modules.platform_integration.social_media_orchestrator.src.content.video_campaign import CampaignUploadGuard
            if type(campaign_guard) is not CampaignUploadGuard or privacy != "private" or playlist_id:
                raise YouTubeUploadPolicyBlocked("Campaign requires its exact admitted guard, private privacy and no playlist")
        normalized_publish_at = (
            self._normalize_publish_at(publish_at, privacy)
            if publish_at is not None
            else None
        )
        if normalized_publish_at is not None:
            if policy_surface not in {"shorts", "video_campaign"}:
                raise YouTubeUploadPolicyBlocked(
                    "Scheduled publish_at requires policy_surface='shorts' for durable SHA256 claim and unknown-outcome tracking"
                )
            if os.getenv("YT_ALLOW_SCHEDULED_PUBLISH_AT", "").strip().lower() != "true":
                raise YouTubeUploadPolicyBlocked(
                    "Scheduled publish_at public-release gate is closed (YT_ALLOW_SCHEDULED_PUBLISH_AT!=true)"
                )

        mime_type = self._media_type(video_path)
        status_body: dict[str, Any] = {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": made_for_kids,
            "containsSyntheticMedia": contains_synthetic_media,
        }
        if normalized_publish_at is not None:
            status_body["publishAt"] = normalized_publish_at
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags if tags is not None else list(self.policy.default_tags),
                "categoryId": "22",
            },
            "status": status_body,
        }
        media = MediaFileUpload(
            video_path,
            mimetype=mime_type,
            resumable=True,
            chunksize=8 * 1024 * 1024,
        )
        policy, artifact = None, None
        if policy_surface == "shorts":
            policy, artifact = self._claim_shorts_upload(media, policy_fingerprint)
        elif policy_surface == "video_campaign":
            CampaignUploadGuard.authorize(campaign_guard, media, self.channel_info["id"], body)
        elif policy_surface is not None:
            raise YouTubeUploadPolicyBlocked("Unsupported upload policy surface")
        started = False
        try:
            started = True
            request = self.youtube.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media,
                notifySubscribers=False,
            )
            response = None
            last_logged = -10
            while response is None:
                if policy_surface == "video_campaign":
                    CampaignUploadGuard.check_current_admission(campaign_guard)
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    if progress >= last_logged + 10:
                        logger.info("[UPLOAD-PROGRESS] %s%%", progress)
                        last_logged = progress
            video_id = str(response.get("id", "")).strip()
            if not video_id:
                raise YouTubeUploadError("YouTube upload completed without a video ID")

            if policy is not None:
                self._observe_upload_accepted(
                    policy,
                    artifact,
                    video_id,
                    requested_publish_at=normalized_publish_at,
                )

            playlist_item_id = None
            if playlist_id:
                playlist_response = self.youtube.playlistItems().insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "playlistId": playlist_id,
                            "resourceId": {"kind": "youtube#video", "videoId": video_id},
                        }
                    },
                ).execute()
                playlist_item_id = str(playlist_response.get("id", "")).strip() or None

            return YouTubePublishResult(
                video_id=video_id,
                channel_id=self.channel_info["id"],
                privacy_status=privacy,
                watch_url=f"https://www.youtube.com/watch?v={video_id}",
                shorts_url=f"https://youtube.com/shorts/{video_id}",
                playlist_id=playlist_id,
                playlist_item_id=playlist_item_id,
                requested_publish_at=normalized_publish_at,
                schedule_readback_verified=False,
                contains_synthetic_media_echo=_synthetic_echo(response),
            )
        except Exception as exc:
            logger.error("[UPLOAD-ERROR] Upload outcome unknown (%s)", type(exc).__name__)
            if started:
                raise YouTubeUploadOutcomeUnknown("Upload started; independent readback required") from exc
            raise

    def confirm_campaign_disclosure(self, *, campaign_guard) -> tuple[str, Optional[bool]]:
        """Make one status-only request for an existing, admitted private upload."""
        from modules.platform_integration.social_media_orchestrator.src.content.video_campaign import (
            CampaignDisclosureGuard,
        )
        if type(campaign_guard) is not CampaignDisclosureGuard:
            raise YouTubeUploadPolicyBlocked("Campaign disclosure requires its admitted guard")
        body, etag = CampaignDisclosureGuard.prepare(campaign_guard, self)
        request = self.youtube.videos().update(part="status", body=body)
        request.headers["If-Match"] = etag
        CampaignDisclosureGuard.authorize(campaign_guard, self, request)
        response = request.execute(num_retries=0)
        return response.get("id"), _synthetic_echo(response)

    def attach_campaign_asset(self, *, campaign_guard):
        """Attach one asset under an explicit, visibility-bound campaign guard."""
        from modules.platform_integration.social_media_orchestrator.src.content.video_campaign import (
            CampaignAssetGuard,
        )
        if type(campaign_guard) is not CampaignAssetGuard:
            raise YouTubeUploadPolicyBlocked("Attachment requires the admitted guard")
        from googleapiclient.http import MediaIoBaseUpload

        guard = campaign_guard
        video_id, data, snippet = CampaignAssetGuard.prepare(guard, self)
        mime = "image/jpeg" if snippet is None else "application/octet-stream"
        upload = MediaIoBaseUpload(io.BytesIO(data), mimetype=mime, resumable=False)
        if snippet is None:
            request = self.youtube.thumbnails().set(videoId=video_id, media_body=upload)
        else:
            request = self.youtube.captions().insert(
                part="snippet", body={"snippet": dict(snippet)}, media_body=upload)
        _check_asset_request(request, video_id, data, snippet)
        request.headers["content-length"] = str(len(request.body))
        # The one-use HTTPS connection reads the response directly, without SDK decompression.
        request.headers["accept-encoding"] = "identity"
        snapshot = (request.uri, request.method, request.body, dict(request.headers), request.http)
        CampaignAssetGuard.consume(guard, self)

        def check_request():
            CampaignAssetGuard.check_admission(guard)
            if (request.http is not self.youtube._http or
                    (request.uri, request.method, request.body, dict(request.headers), request.http) != snapshot):
                raise YouTubeUploadPolicyBlocked("Asset request binding changed")

        def final_check():
            check_request()
            if CampaignAssetGuard._absent(guard, self) != guard.status_digest:
                raise YouTubeUploadPolicyBlocked("Asset target changed during connection")
            check_request()

        check_request()
        return _execute_asset_once(request, check_request, final_check)

    @staticmethod
    def _thumbnail_urls(details, video_id):
        urls = {}
        for size in ("default", "medium", "high", "standard", "maxres"):
            if size not in details:
                continue
            url = details[size]["url"]
            parsed = urlsplit(url)
            if (parsed.scheme != "https" or parsed.netloc not in {"i.ytimg.com", "i1.ytimg.com",
                    "i2.ytimg.com", "i3.ytimg.com", "i4.ytimg.com"}
                    or not parsed.path.startswith((f"/vi/{video_id}/", f"/vi_webp/{video_id}/"))):
                raise ValueError("thumbnail_identity_mismatch")
            urls[size] = url
        if not urls:
            raise ValueError("thumbnail_urls_missing")
        return urls

    def campaign_asset_ack(self, action, video_id, response):
        """Only retain a provider response associated with this exact attachment."""
        if action == "attach_thumbnail":
            if response.get("kind") != "youtube#thumbnailSetResponse" or len(response["items"]) != 1:
                raise ValueError("thumbnail_ack_missing")
            return {"thumbnail_urls": self._thumbnail_urls(response["items"][0], video_id)}
        track_id = response.get("id")
        if (not isinstance(track_id, str) or not 0 < len(track_id) <= 512
                or not track_id.isascii() or not track_id.isprintable() or track_id.strip() != track_id):
            raise ValueError("caption_id_missing")
        # An insert ID is durable even when optional echoed fields are absent.
        # An explicit contradiction cannot be cured by a later matching title.
        snippet = response.get("snippet")
        expected = dict(videoId=video_id, language="en", name="English", isDraft=False)
        binding = "incomplete"
        if isinstance(snippet, dict):
            if any(type(snippet[k]) is not type(v) or snippet[k] != v
                   for k, v in expected.items() if k in snippet):
                binding = "conflict"
            elif expected.keys() <= snippet.keys():
                binding = "matched"
        return {"caption_id": track_id, "response_binding": binding}

    def campaign_asset_state(self, action, video, ack=None):
        """Check absence before writing, or verify a specific acknowledged write."""
        video_id = video["id"]
        if action == "attach_thumbnail":
            custom = video.get("contentDetails", {}).get("hasCustomThumbnail")
            if ack is None:
                if custom is not False:
                    raise ValueError("thumbnail_not_empty")
                return None
            urls = self._thumbnail_urls(video["snippet"]["thumbnails"], video_id)
            return custom is True and any(
                key in urls and urlsplit(urls[key]).path == urlsplit(url).path
                for key, url in ack["thumbnail_urls"].items())
        data = self.youtube.captions().list(part="id,snippet", videoId=video_id).execute()
        if (not isinstance(data.get("items"), list) or data.get("nextPageToken")
                or data.get("pageInfo", {}).get("totalResults", len(data["items"])) != len(data["items"])):
            raise ValueError("caption_inventory_incomplete")
        english = []
        for row in data["items"]:
            info = row["snippet"]
            kind, language = info.get("trackKind"), info.get("language")
            if (info.get("videoId") != video_id or not row.get("id")
                    or kind not in {"standard", "forced", "ASR", "asr"} or not isinstance(language, str)
                    or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{1,8})*", language)
                    or type(info.get("isDraft")) is not bool or info.get("status") not in {"serving", "syncing", "failed"}):
                raise ValueError("caption_inventory_ambiguous")
            if kind.lower() != "asr" and language.lower().split("-")[0] == "en":
                english.append(row)
        if ack is None:
            if english:
                raise ValueError("english_caption_already_present")
            return None
        if (len(english) != 1 or english[0]["id"] != ack["caption_id"]
                or ack.get("response_binding") not in {"matched", "incomplete"}):
            return None
        info = english[0]["snippet"]
        if (info["trackKind"] != "standard" or info["language"] != "en" or info.get("name") != "English"
                or info.get("status") != "serving" or info.get("isDraft") is not False or info.get("failureReason")):
            return None
        return self.youtube.captions().download(id=ack["caption_id"], tfmt="vtt").execute()

    def get_shorts_policy(self):
        """Read only the authenticated uploader's actual receiving-channel scope."""
        from modules.communication.livechat.src.operator_command_queue import get_video_policy
        from modules.communication.livechat.src.automation_gates import gate_snapshot
        channel_id = self.channel_info.get("id") if isinstance(self.channel_info, dict) else None
        gates = gate_snapshot()
        if not isinstance(channel_id, str) or not channel_id or gates.get("stop_active") or gates.get("yt_automation") is not True:
            raise YouTubeUploadPolicyBlocked("Receiving identity or public gate unavailable")
        try:
            policy = get_video_policy(channel_id, surface="shorts")
        except Exception as exc:
            raise YouTubeUploadPolicyBlocked("Private upload policy unavailable") from exc
        if (not isinstance(policy, dict) or policy.get("available") is not True
                or policy.get("blocked") or policy.get("shorts_enabled") is False):
            raise YouTubeUploadPolicyBlocked("Shorts upload paused or policy unavailable")
        return policy

    def _claim_shorts_upload(self, media, expected_fingerprint=None):
        from modules.communication.livechat.src.operator_command_queue import claim_video_policy_upload
        # Hash the descriptor retained by MediaFileUpload, never a later path
        # lookup which may name different bytes after an atomic replacement.
        source = media.stream()
        before = os.fstat(source.fileno())
        position = source.tell()
        digest = hashlib.sha256()
        try:
            source.seek(0)
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        finally:
            source.seek(position)
        after = os.fstat(source.fileno())
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise YouTubeUploadPolicyBlocked("Upload artifact changed during hashing")
        policy = self.get_shorts_policy()  # final gate after generation/media preparation
        if expected_fingerprint is not None and policy["fingerprint"] != expected_fingerprint:
            raise YouTubeUploadPolicyBlocked("Generation directive changed before upload")
        artifact = digest.hexdigest()
        result = claim_video_policy_upload(self.channel_info["id"], artifact,
            command_ids=policy["matched_command_ids"], fingerprint=policy["fingerprint"])
        if not isinstance(result, dict) or result.get("claimed") is not True:
            raise YouTubeUploadPolicyBlocked("Upload already claimed or private claim unavailable")
        final = os.fstat(source.fileno())
        if (after.st_size, after.st_mtime_ns) != (final.st_size, final.st_mtime_ns):
            raise YouTubeUploadPolicyBlocked("Claimed upload stream changed; retain unknown claim")
        return policy, artifact

    def _observe_upload_accepted(self, policy, artifact, video_id, *, requested_publish_at=None):
        from modules.communication.livechat.src.operator_command_queue import record_video_policy_observation
        detail = {
            "artifact_sha256": artifact,
            "policy_fingerprint": policy["fingerprint"],
            "reason": "upload_accepted_independent_readback_required",
        }
        if requested_publish_at is not None:
            detail["requested_publish_at"] = requested_publish_at
        record_video_policy_observation(policy["matched_command_ids"], surface="shorts",
            channel_id=self.channel_info["id"], video_id=video_id, outcome="unknown",
            detail=detail)

    def publish_foundups_media(
        self,
        video_path: str,
        title: str,
        description: str,
        *,
        author_id: str,
        manifest_digest: str,
        playlist_id: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> YouTubePublishResult:
        """Publish a FoundUps-indexed unlisted video with a compact identity marker."""
        if not author_id.strip() or not manifest_digest.strip():
            raise YouTubeUploadError("FoundUps author ID and manifest digest are required")
        marker = (
            "\n\n[FOUNDUPS]\n"
            "schema=foundups.media.v1\n"
            f"author={author_id}\n"
            f"manifest={manifest_digest}"
        )
        foundups_tags = list(tags or self.policy.default_tags)
        if "FoundUps" not in foundups_tags:
            foundups_tags.append("FoundUps")
        return self.publish_video(
            video_path,
            title,
            description + marker,
            tags=foundups_tags,
            privacy="unlisted",
            playlist_id=playlist_id,
        )

    def upload_short(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: Optional[list[str]] = None,
        privacy: str = "public",
        *, policy_fingerprint: Optional[str] = None,
    ) -> str:
        """Backward-compatible Shorts helper returning only the Shorts URL."""
        if "#shorts" not in description.lower():
            description = f"{description} #Shorts"
        result = self.publish_video(
            video_path,
            title,
            description,
            tags=tags,
            privacy=privacy,
            policy_surface="shorts",
            policy_fingerprint=policy_fingerprint,
        )
        return result.shorts_url

    def schedule_short(
        self,
        video_path: str,
        title: str,
        description: str,
        *,
        publish_at: str,
        tags: Optional[list[str]] = None,
        policy_fingerprint: Optional[str] = None,
    ) -> YouTubePublishResult:
        """Schedule a private Short for future public release via admitted shorts policy."""
        if "#shorts" not in description.lower():
            description = f"{description} #Shorts"
        return self.publish_video(
            video_path,
            title,
            description,
            tags=tags,
            privacy="private",
            publish_at=publish_at,
            policy_surface="shorts",
            policy_fingerprint=policy_fingerprint,
        )

    def get_channel_info(self) -> dict[str, str]:
        return dict(self.channel_info)

    def list_recent_shorts(self, max_results: int = 10) -> list[dict[str, str]]:
        try:
            channel_response = self.youtube.channels().list(
                part="contentDetails", mine=True
            ).execute()
            uploads_playlist_id = channel_response["items"][0]["contentDetails"][
                "relatedPlaylists"
            ]["uploads"]
            playlist_response = self.youtube.playlistItems().list(
                part="snippet", playlistId=uploads_playlist_id, maxResults=max_results
            ).execute()
            return [
                {
                    "video_id": item["snippet"]["resourceId"]["videoId"],
                    "title": item["snippet"]["title"],
                    "url": (
                        "https://youtube.com/shorts/"
                        f"{item['snippet']['resourceId']['videoId']}"
                    ),
                    "published_at": item["snippet"]["publishedAt"],
                }
                for item in playlist_response.get("items", [])
            ]
        except Exception as exc:
            logger.error("[UPLOAD-LIST] Error listing Shorts: %s", exc)
            return []
