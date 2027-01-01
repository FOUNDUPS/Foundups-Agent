from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import threading
from types import SimpleNamespace

import pytest

# Load the publisher owner without importing unrelated generation SDKs.
import importlib.util
import sys


@pytest.fixture(autouse=True)
def publisher_owner(monkeypatch, tmp_path):
    monkeypatch.setenv("YT_012_MANIFEST_FILE", str(tmp_path / "012_manifest.json"))
    monkeypatch.setenv("YT_012_MANIFEST_ACK_FILE", str(tmp_path / "012_manifest_ack.json"))
    monkeypatch.setenv("YT_012_MANIFEST_STATE_FILE", str(tmp_path / "012_manifest_state.json"))
    spec = importlib.util.spec_from_file_location(
        "story_publisher_under_test", Path(__file__).parents[1] / "src/youtube_uploader.py"
    )
    owner = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, owner)
    spec.loader.exec_module(owner)
    monkeypatch.setitem(globals(), "YouTubeShortsUploader", owner.YouTubeShortsUploader)
    monkeypatch.setitem(globals(), "YouTubeUploadError", owner.YouTubeUploadError)
    monkeypatch.setitem(globals(), "YouTubeUploadPolicyBlocked", owner.YouTubeUploadPolicyBlocked)



class ExecuteCall:
    def __init__(self, response):
        self.response = response

    def execute(self):
        return self.response


class UploadCall:
    def next_chunk(self):
        return None, {"id": "aaaaaaaaaaa"}


class Channels:
    def __init__(self, channel_id="UCaaaaaaaaaaaaaaaaaaaaaa"):
        self.channel_id = channel_id

    def list(self, **kwargs):
        if kwargs["part"] == "contentDetails":
            return ExecuteCall({"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "uploads"}}}]})
        return ExecuteCall({"items": [{"id": self.channel_id, "snippet": {"title": "Foundups"}}]})


class Videos:
    def __init__(self):
        self.insert_args = None

    def insert(self, **kwargs):
        self.insert_args = kwargs
        return UploadCall()


class PlaylistItems:
    def __init__(self):
        self.insert_args = None

    def insert(self, **kwargs):
        self.insert_args = kwargs
        return ExecuteCall({"id": "playlist-item-1"})

    def list(self, **kwargs):
        return ExecuteCall({"items": []})


class FakeYouTube:
    def __init__(self, channel_id="UCaaaaaaaaaaaaaaaaaaaaaa"):
        self._channels = Channels(channel_id)
        self._videos = Videos()
        self._playlist_items = PlaylistItems()

    def channels(self):
        return self._channels

    def videos(self):
        return self._videos

    def playlistItems(self):
        return self._playlist_items


def video_file(tmp_path: Path, suffix=".mp4") -> str:
    path = tmp_path / f"capture{suffix}"
    path.write_bytes(b"video")
    return str(path)


def test_uses_hardened_pinned_auth_factory(monkeypatch):
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS", "UCaaaaaaaaaaaaaaaaaaaaaa")
    calls = []

    def factory(**kwargs):
        calls.append(kwargs)
        return FakeYouTube()

    uploader = YouTubeShortsUploader("foundups", service_factory=factory)

    assert calls == [{"token_index": 10}]
    assert uploader.get_channel_info() == {"id": "UCaaaaaaaaaaaaaaaaaaaaaa", "title": "Foundups"}


def test_rejects_authorized_channel_mismatch(monkeypatch):
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS", "expected")

    with pytest.raises(YouTubeUploadError, match="channel mismatch"):
        YouTubeShortsUploader("foundups", youtube_service=FakeYouTube("other"))


def test_foundups_mall_requires_explicit_channel_pin(monkeypatch):
    monkeypatch.delenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS_MALL", raising=False)

    with pytest.raises(YouTubeUploadError, match="must pin"):
        YouTubeShortsUploader("foundups-mall", youtube_service=FakeYouTube())


def test_publishes_unlisted_and_attaches_playlist(tmp_path, monkeypatch):
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS_MALL", "UCaaaaaaaaaaaaaaaaaaaaaa")
    service = FakeYouTube()
    uploader = YouTubeShortsUploader("foundups-mall", youtube_service=service)

    result = uploader.publish_foundups_media(
        video_file(tmp_path),
        "AutoPost capture",
        "A test capture",
        author_id="fup_author",
        manifest_digest="abc123",
        playlist_id="playlist-1",
    )

    body = service._videos.insert_args["body"]
    assert body["status"]["privacyStatus"] == "unlisted"
    assert body["snippet"]["description"].endswith("manifest=abc123")
    assert service._videos.insert_args["notifySubscribers"] is False
    assert service._playlist_items.insert_args["body"]["snippet"] == {
        "playlistId": "playlist-1",
        "resourceId": {"kind": "youtube#video", "videoId": "aaaaaaaaaaa"},
    }
    assert result.video_id == "aaaaaaaaaaa"
    assert result.playlist_item_id == "playlist-item-1"
    assert result.privacy_status == "unlisted"


def test_upload_short_keeps_backward_compatible_url(tmp_path, monkeypatch):
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS", "UCaaaaaaaaaaaaaaaaaaaaaa")
    service = FakeYouTube()
    uploader = YouTubeShortsUploader("foundups", youtube_service=service)

    url = uploader.upload_short(video_file(tmp_path), "Short", "Description")

    assert url == "https://youtube.com/shorts/aaaaaaaaaaa"
    assert service._videos.insert_args["body"]["status"]["privacyStatus"] == "public"
    assert service._videos.insert_args["body"]["snippet"]["description"].endswith("#Shorts")


def test_rejects_non_video_file(tmp_path, monkeypatch):
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS", "UCaaaaaaaaaaaaaaaaaaaaaa")
    uploader = YouTubeShortsUploader("foundups", youtube_service=FakeYouTube())

    with pytest.raises(YouTubeUploadError, match="Unsupported upload media type"):
        uploader.publish_video(video_file(tmp_path, ".txt"), "Title", "Description")


@pytest.mark.parametrize("configured", ["0", "-1", "abc"])
def test_story_channel_rejects_invalid_oauth_override(monkeypatch, configured):
    monkeypatch.delenv("YT_UPLOAD_CREDENTIAL_SET_US_STORY_TIME", raising=False)
    if configured is not None:
        monkeypatch.setenv("YT_UPLOAD_CREDENTIAL_SET_US_STORY_TIME", configured)
    calls = []
    with pytest.raises(YouTubeUploadError, match="positive OAuth set"):
        YouTubeShortsUploader("us_story_time", service_factory=lambda **kw: calls.append(kw))
    assert calls == []


@pytest.mark.parametrize("pin", [None, "main-foundups"])
def test_story_channel_rejects_missing_pin_or_wrong_identity(monkeypatch, pin):
    monkeypatch.delenv("YT_UPLOAD_CHANNEL_ID_US_STORY_TIME", raising=False)
    if pin:
        monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_US_STORY_TIME", pin)
    service = FakeYouTube("wrong-channel")
    with pytest.raises(YouTubeUploadError):
        YouTubeShortsUploader("us_story_time", youtube_service=service)
    assert service._videos.insert_args is None


def test_story_episode_uses_selected_oauth_and_kids_review_upload(tmp_path, monkeypatch):
    monkeypatch.setenv("YT_UPLOAD_CREDENTIAL_SET_US_STORY_TIME", "23")
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_US_STORY_TIME", "UCfo9NxwyjAQvaVn3cEjXT4g")
    service = FakeYouTube("UCfo9NxwyjAQvaVn3cEjXT4g")
    calls = []
    def factory(**kwargs):
        calls.append(kwargs)
        return service
    uploader = YouTubeShortsUploader("us_story_time", service_factory=factory)
    uploader.publish_story_episode(video_file(tmp_path), "Little Shrew", "Preview",
                                   contains_synthetic_media=False)
    assert calls == [{"token_index": 23}]
    assert service._videos.insert_args["body"]["status"] == {
        "privacyStatus": "unlisted", "selfDeclaredMadeForKids": True,
        "containsSyntheticMedia": False,
    }
    assert service._videos.insert_args["notifySubscribers"] is False


def test_story_helper_refuses_other_channel_and_ambiguous_disclosure(tmp_path, monkeypatch):
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS", "UCaaaaaaaaaaaaaaaaaaaaaa")
    uploader = YouTubeShortsUploader("foundups", youtube_service=FakeYouTube())
    with pytest.raises(YouTubeUploadError, match="us_story_time"):
        uploader.publish_story_episode(video_file(tmp_path), "Title", "Preview",
                                       contains_synthetic_media=False)
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_US_STORY_TIME", "UCfo9NxwyjAQvaVn3cEjXT4g")
    uploader = YouTubeShortsUploader("us_story_time", youtube_service=FakeYouTube("UCfo9NxwyjAQvaVn3cEjXT4g"))
    with pytest.raises(YouTubeUploadError, match="boolean"):
        uploader.publish_story_episode(video_file(tmp_path), "Title", "Preview",
                                       contains_synthetic_media="false")


@pytest.mark.parametrize("override", [None, ""])
def test_story_channel_reuses_foundups_oauth_by_default(monkeypatch, override):
    monkeypatch.delenv("YT_UPLOAD_CREDENTIAL_SET_US_STORY_TIME", raising=False)
    if override is not None:
        monkeypatch.setenv("YT_UPLOAD_CREDENTIAL_SET_US_STORY_TIME", override)
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_US_STORY_TIME", "UCfo9NxwyjAQvaVn3cEjXT4g")
    calls = []
    def factory(**kwargs):
        calls.append(kwargs)
        return FakeYouTube("UCfo9NxwyjAQvaVn3cEjXT4g")
    YouTubeShortsUploader("us_story_time", service_factory=factory)
    assert calls == [{"token_index": 10}]


def test_antifafm_enforces_canonical_channel_against_missing_relabelled_or_mismatched_ids(monkeypatch):
    # 1. Missing pin -> fails closed
    monkeypatch.delenv("YT_UPLOAD_CHANNEL_ID_ANTIFAFM", raising=False)
    with pytest.raises(YouTubeUploadError, match="must pin"):
        YouTubeShortsUploader("antifafm", youtube_service=FakeYouTube("UCVSmg5aOhP4tnQ9KFUg97qA"))

    # 2. Wrong pin configured to FoundUps WITH matching FoundUps service -> STILL fails closed!
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_ANTIFAFM", "UCSNTUXjAgpd4sgWYP0xoJgw")
    with pytest.raises(YouTubeUploadError, match="canonical"):
        YouTubeShortsUploader("antifafm", youtube_service=FakeYouTube("UCSNTUXjAgpd4sgWYP0xoJgw"))

    # 3. Canonical pin configured, but observed OAuth set10 service is FoundUps -> fails closed!
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_ANTIFAFM", "UCVSmg5aOhP4tnQ9KFUg97qA")
    with pytest.raises(YouTubeUploadError, match="canonical|mismatch"):
        YouTubeShortsUploader("antifafm", youtube_service=FakeYouTube("UCSNTUXjAgpd4sgWYP0xoJgw"))

    # 4. Genuine canonical pin + canonical Antifa FM service -> succeeds
    uploader = YouTubeShortsUploader("antifafm", youtube_service=FakeYouTube("UCVSmg5aOhP4tnQ9KFUg97qA"))
    assert uploader.get_channel_info()["id"] == "UCVSmg5aOhP4tnQ9KFUg97qA"


def test_antifafm_scheduled_publish_at_requires_shorts_policy_surface_and_release_gate(tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone

    monkeypatch.setenv("YT_UPLOAD_CREDENTIAL_SET_ANTIFAFM", "9")
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_ANTIFAFM", "UCVSmg5aOhP4tnQ9KFUg97qA")
    service = FakeYouTube("UCVSmg5aOhP4tnQ9KFUg97qA")
    calls = []
    uploader = YouTubeShortsUploader(
        "antifafm",
        service_factory=lambda **kw: (calls.append(kw), service)[1],
    )
    assert calls == [{"token_index": 9}]
    future_slot = (datetime.now(timezone.utc) + timedelta(days=1)).replace(microsecond=0).isoformat()

    # Raw publish_video(policy_surface=None) must NOT bypass durable shorts SHA256 claim
    monkeypatch.setenv("YT_ALLOW_SCHEDULED_PUBLISH_AT", "true")
    with pytest.raises(YouTubeUploadPolicyBlocked, match="policy_surface='shorts'"):
        uploader.publish_video(
            video_file(tmp_path),
            "AntifaFM Staged Daily Cut",
            "Bypass attempt",
            privacy="private",
            publish_at=future_slot,
            policy_surface=None,
        )
    assert service._videos.insert_args is None

    # Release gate closed by default -> refuses before insert even with policy_surface='shorts'
    monkeypatch.delenv("YT_ALLOW_SCHEDULED_PUBLISH_AT", raising=False)
    with pytest.raises(YouTubeUploadPolicyBlocked, match="YT_ALLOW_SCHEDULED_PUBLISH_AT"):
        uploader.schedule_short(
            video_file(tmp_path),
            "AntifaFM Staged Daily Cut",
            "Release gate closed",
            publish_at=future_slot,
        )
    assert service._videos.insert_args is None


@pytest.mark.parametrize(
    ("privacy", "publish_at"),
    [
        ("public", "2099-01-01T12:00:00Z"),
        ("unlisted", "2099-01-01T12:00:00Z"),
        ("private", "2099-01-01T12:00:00"),
        ("private", "2020-01-01T12:00:00Z"),
        ("private", ""),
    ],
)
def test_publish_at_rejects_non_private_naive_or_past_timestamps(tmp_path, monkeypatch, privacy, publish_at):
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_ANTIFAFM", "UCVSmg5aOhP4tnQ9KFUg97qA")
    monkeypatch.setenv("YT_ALLOW_SCHEDULED_PUBLISH_AT", "true")
    service = FakeYouTube("UCVSmg5aOhP4tnQ9KFUg97qA")
    uploader = YouTubeShortsUploader("antifafm", youtube_service=service)
    with pytest.raises(YouTubeUploadError):
        uploader.publish_video(
            video_file(tmp_path),
            "AntifaFM Staged Daily Cut",
            "Rejected schedule",
            privacy=privacy,
            publish_at=publish_at,
            policy_surface="shorts",
        )
    assert service._videos.insert_args is None


def campaign_uploader(monkeypatch):
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS", "UCaaaaaaaaaaaaaaaaaaaaaa")
    service = FakeYouTube()
    return YouTubeShortsUploader("foundups", youtube_service=service), service


def campaign_future_slot():
    from datetime import datetime, timedelta, timezone

    return (datetime.now(timezone.utc) + timedelta(days=1)).replace(microsecond=0).isoformat()


@pytest.fixture
def campaign_support(monkeypatch, tmp_path):
    # Reuse the SOCIAL owner's inert host/source/store fixture without app imports.
    path = Path(__file__).parents[4] / "modules/platform_integration/social_media_orchestrator/tests/test_video_campaign.py"
    spec = importlib.util.spec_from_file_location("campaign_contract_support", path)
    support = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(support)
    context = support.build_campaign_context(monkeypatch, tmp_path)
    return support, context


@pytest.fixture
def campaign_admission(campaign_support):
    support, context = campaign_support
    item = context.manifest["destinations"][0]
    item["publish_at"] = campaign_future_slot()
    package = support.prepare(context)
    claim = context.store.campaign_claim(*support.binding(context))
    guard = context.owner.CampaignUploadGuard(package, item, claim, context.store, context.source)
    return context, item, guard


def test_video_campaign_schedule_keeps_existing_public_release_gate(tmp_path, monkeypatch, campaign_admission):
    context, item, guard = campaign_admission
    uploader, service = campaign_uploader(monkeypatch)
    monkeypatch.delenv("YT_ALLOW_SCHEDULED_PUBLISH_AT", raising=False)

    with pytest.raises(YouTubeUploadPolicyBlocked, match="YT_ALLOW_SCHEDULED_PUBLISH_AT"):
        uploader.publish_video(
            str(context.source), item["title"], item["description"],
            privacy="private", publish_at=item["publish_at"],
            policy_surface="video_campaign", campaign_guard=guard,
        )

    assert service._videos.insert_args is None


@pytest.mark.parametrize("scheduled", [False, True])
@pytest.mark.parametrize("guard", [None, "approved", False, lambda media: None])
def test_video_campaign_requires_exact_admitted_guard(tmp_path, monkeypatch, scheduled, guard, campaign_admission):
    uploader, service = campaign_uploader(monkeypatch)
    monkeypatch.setenv("YT_ALLOW_SCHEDULED_PUBLISH_AT", "true")

    with pytest.raises(YouTubeUploadPolicyBlocked):
        uploader.publish_video(
            video_file(tmp_path), "Long-form presentation", "Website introduction",
            privacy="private", publish_at=campaign_future_slot() if scheduled else None,
            policy_surface="video_campaign", campaign_guard=guard,
        )

    assert service._videos.insert_args is None


def test_video_campaign_guard_rejection_prevents_provider_insert(tmp_path, monkeypatch, campaign_admission):
    context, item, guard = campaign_admission
    uploader, service = campaign_uploader(monkeypatch)
    monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "false")

    with pytest.raises(ValueError, match="host_gate_closed"):
        uploader.publish_video(
            str(context.source), item["title"], item["description"], tags=item["tags"],
            contains_synthetic_media=item["contains_synthetic_media"],
            privacy="private", publish_at=item["publish_at"],
            policy_surface="video_campaign", campaign_guard=guard,
        )

    assert service._videos.insert_args is None


def test_video_campaign_guard_binds_actual_descriptor_before_longform_insert(tmp_path, monkeypatch, campaign_admission):
    context, item, guard = campaign_admission
    uploader, service = campaign_uploader(monkeypatch)
    guarded_media = []
    original_insert = service._videos.insert

    def observed_insert(**kwargs):
        assert service._videos.insert_args is None
        media = kwargs["media_body"]
        stream = media.stream()
        assert not stream.closed
        stream.seek(0)
        assert stream.read() == b"approved video bytes"
        stream.seek(0)
        current = context.store.campaign_lookup(
            "youtube", item["account_id"], context.manifest["asset_sha256"], context.owner.digest(item))
        assert current["status"] == "in_flight"
        guarded_media.append(media)
        return original_insert(**kwargs)

    monkeypatch.setattr(service._videos, "insert", observed_insert)

    result = uploader.publish_video(
        str(context.source), item["title"], item["description"],
        tags=item["tags"], privacy="private", publish_at=item["publish_at"],
        contains_synthetic_media=True, policy_surface="video_campaign", campaign_guard=guard,
    )

    assert service._videos.insert_args["media_body"] is guarded_media[0]
    body = service._videos.insert_args["body"]
    assert body["snippet"]["tags"] == ["Foundups", "AI agents"]
    assert body["snippet"]["description"] == item["description"]
    assert body["status"] == {
        "privacyStatus": "private", "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": True, "publishAt": result.requested_publish_at,
    }
    assert result.requested_publish_at == item["publish_at"].replace("+00:00", "Z")
    assert result.watch_url == "https://www.youtube.com/watch?v=aaaaaaaaaaa"
    assert result.schedule_readback_verified is False
    assert service._videos.insert_args["notifySubscribers"] is False
    guarded_media[0].stream().close()


@pytest.mark.parametrize("revoke_at", ["before_first_chunk", "between_chunks"])
def test_video_campaign_rechecks_admission_before_every_upload_chunk(monkeypatch, campaign_admission, revoke_at):
    context, item, guard = campaign_admission
    uploader, service = campaign_uploader(monkeypatch)
    chunks, media = [], []
    original_insert = service._videos.insert
    class Request:
        def next_chunk(self):
            chunks.append("attempt")
            monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "false")
            return None, None
    def constructed(**kwargs):
        original_insert(**kwargs)
        media.append(kwargs["media_body"])
        if revoke_at == "before_first_chunk":
            monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "false")
        return Request()
    monkeypatch.setattr(service._videos, "insert", constructed)
    with pytest.raises(YouTubeUploadError) as caught:
        uploader.publish_video(
            str(context.source), item["title"], item["description"], tags=item["tags"],
            contains_synthetic_media=item["contains_synthetic_media"], privacy="private",
            publish_at=item["publish_at"], policy_surface="video_campaign", campaign_guard=guard,
        )
    assert type(caught.value).__name__ == "YouTubeUploadOutcomeUnknown"
    assert len(chunks) == (0 if revoke_at == "before_first_chunk" else 1)
    current = context.store.campaign_lookup(
        "youtube", item["account_id"], context.manifest["asset_sha256"], context.owner.digest(item))
    assert current["decision"] == "outcome_unknown" and current["provider_id"] is None
    media[0].stream().close()


@pytest.mark.parametrize("status,expected", [
    ({"containsSyntheticMedia": True}, True), ({"containsSyntheticMedia": False}, False),
    ({}, None), ({"containsSyntheticMedia": 0}, None), ({"containsSyntheticMedia": "true"}, None),
])
def test_disclosure_echo_is_only_the_actual_server_boolean(monkeypatch, tmp_path, status, expected):
    uploader, service = campaign_uploader(monkeypatch)
    monkeypatch.setattr(UploadCall, "next_chunk", lambda _: (None, {"id": "aaaaaaaaaaa", "status": status}))
    result = uploader.publish_video(video_file(tmp_path), "A video", "Description",
                                    contains_synthetic_media=not expected)
    assert result.contains_synthetic_media_echo is expected
    service._videos.insert_args["media_body"].stream().close()


class PrivateVideoAPI(Videos):
    """An existing upload. videos.list never reports containsSyntheticMedia."""

    def __init__(self, video):
        super().__init__()
        self.video = video
        self.status_view = {"id": video["id"], "status": deepcopy(video["status"]), "etag": "status-2"}
        self.reads, self.writes = 0, []
        self.reply = {"id": video["id"], "status": {"containsSyntheticMedia": True}}
        self.constructed = lambda request: None
        self.on_list = lambda: None

    def list(self, **kwargs):
        assert kwargs["part"] in {"snippet,status", "status"} and kwargs["id"] == "aaaaaaaaaaa"
        self.reads += 1
        self.on_list()
        return ExecuteCall({"items": [deepcopy(self.status_view if kwargs["part"] == "status" else self.video)]})

    def update(self, *, part, body):
        def execute(*, num_retries):
            assert num_retries == 0 and part == "status"
            self.writes.append((json.loads(request.body), request.headers))
            if isinstance(self.reply, Exception):
                raise self.reply
            return self.reply
        request = SimpleNamespace(headers={}, body=json.dumps(body), execute=execute)
        self.constructed(request)
        return request


@pytest.fixture
def disclosure(campaign_support, monkeypatch):
    support, context = campaign_support
    item = context.manifest["destinations"][0]
    package = support.prepare(context)
    key = support.binding(context)
    # Real pre-migration schema and a known ID with no independent readback.
    with closing(sqlite3.connect(context.store.path)) as conn:
        conn.execute("""CREATE TABLE video_campaign_publications (
            platform TEXT NOT NULL, account_id TEXT NOT NULL, asset_sha256 TEXT NOT NULL,
            payload_hash TEXT NOT NULL, claim_token TEXT NOT NULL, status TEXT NOT NULL,
            provider_id TEXT, receipt_json TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL,
            PRIMARY KEY (platform, account_id, asset_sha256))""")
        conn.execute("""INSERT INTO video_campaign_publications VALUES
            (?,?,?,?,'test-claim','outcome_unknown',?,NULL,1,2)""", (*key, support._VIDEO))
        conn.commit()
    approval = context.approve(package, allowed_action="confirm_disclosure")
    approval["destinations"][0]["provider_id"] = support._VIDEO
    context.approve(package, **approval)
    uploader, service = campaign_uploader(monkeypatch)
    video = support.FakeUploader(item).response
    video["etag"] = "revision-1"
    video["status"].update(license="creativeCommon", madeForKids=False, embeddable=False, publicStatsViewable=True)
    api = service._videos = PrivateVideoAPI(video)

    def run(action="confirm_disclosure"):
        result = context.owner.run_campaign(package, context.source, context.store, action=action,
                                            uploader_factory=lambda _: uploader)
        assert api.insert_args is None
        return result["outcomes"][0]

    return SimpleNamespace(context=context, package=package, item=item, approval=approval, service=service,
                           uploader=uploader, api=api, video=video, run=run,
                           lookup=lambda: context.store.campaign_lookup(*key))


def test_only_admitted_private_disclosure_preserves_status_and_reconciles(disclosure):
    d = disclosure
    assert d.run("execute")["reason"] == "disclosure_ack_required"
    assert d.run("reconcile")["reason"] == "disclosure_ack_required"
    assert d.api.writes == [] and d.lookup()["disclosure_attempt"] is None
    outcome = d.run()
    assert outcome["status"] == "private_upload_verified"
    assert outcome["receipt"]["disclosure_source"] == "videos.update"
    expected = {"id": "aaaaaaaaaaa", "status": {
        "privacyStatus": "private", "license": "creativeCommon", "embeddable": False,
        "publicStatsViewable": True, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
    }}
    assert d.api.writes == [(expected, {"If-Match": '"status-2"'})]
    stored = d.lookup()
    assert stored["disclosure_echo"] is True and stored["claim_token"] == "test-claim"
    d.context.source.unlink()
    d.context.approval_path.unlink()
    assert d.run()["status"] == d.run("reconcile")["status"] == "private_upload_verified"
    assert d.lookup()["disclosure_ack_at"] == stored["disclosure_ack_at"]
    d.video["status"]["containsSyntheticMedia"] = False
    assert d.run("reconcile")["status"] == "readback_required"
    assert d.lookup()["status"] == "verified" and len(d.api.writes) == 1
    with closing(sqlite3.connect(d.context.store.path)) as conn:
        assert conn.execute("SELECT count(*) FROM video_campaign_publications").fetchone()[0] == 1


@pytest.mark.parametrize("section,field,value", [
    ("status", "privacyStatus", "public"), ("status", "privacyStatus", "unlisted"),
    ("status", "publishAt", "2099-01-01T00:00:00Z"), ("status", "publishAt", ""),
    ("status", "madeForKids", True), ("status", "selfDeclaredMadeForKids", True),
    ("status", "containsSyntheticMedia", False), ("status", "uploadStatus", "uploaded"),
    ("status", "newField", True), ("status", "embeddable", 0), ("status", "license", "other"),
    ("status", "publicStatsViewable", None), ("snippet", "channelId", "unexpected"),
    ("snippet", "title", "changed"), ("snippet", "description", "changed"), ("snippet", "tags", []),
    ("", "id", "bbbbbbbbbbb"), ("", "etag", None), ("", "etag", 'W/"weak"'), ("", "etag", "*"),
])
def test_disclosure_refuses_ambiguous_or_changed_target(disclosure, section, field, value):
    target = disclosure.video[section] if section else disclosure.video
    if value is None:
        target.pop(field)
    else:
        target[field] = value
    assert disclosure.run()["status"] == "held_or_unknown"
    assert disclosure.api.writes == [] and disclosure.lookup()["disclosure_attempt"] is None


@pytest.mark.parametrize("change", ["grant", "provider_id", "store", "source", "manifest", "prior_upload_grant"])
def test_disclosure_requires_separate_exact_action_and_host_binding(disclosure, change):
    d = disclosure
    if change == "grant":
        d.approval["allowed_action"] = "execute"
    elif change == "prior_upload_grant":
        d.approval.pop("allowed_action")
    elif change == "provider_id":
        d.approval["destinations"][0]["provider_id"] = "bbbbbbbbbbb"
    elif change == "store":
        d.approval["publication_store"] = "other.sqlite3"
    elif change == "source":
        d.context.source.write_bytes(b"changed media")
    else:
        d.approval["manifest_revision"] = "changed"
    d.context.approve(d.package, **d.approval)
    assert d.run()["status"] == "held_or_unknown"
    assert not d.api.reads and not d.api.writes and d.lookup()["disclosure_attempt"] is None


@pytest.mark.parametrize("change", ["channel", "body", "stop", "approval", "wait", "source", "claim", "late_body"])
def test_disclosure_revalidates_after_construction_and_claim_wait(disclosure, monkeypatch, change):
    d = disclosure
    if change in {"wait", "source", "claim", "late_body"}:
        original = d.context.store.campaign_begin_disclosure
        captured = []
        d.api.constructed = captured.append
        def delayed(claim, status_digest):
            attempt = original(claim, status_digest)
            if change == "wait":
                monkeypatch.setenv("SOCIAL_VIDEO_CAMPAIGN_LIVE_ENABLED", "false")
            elif change == "source":
                d.context.source.write_bytes(b"changed")
            elif change == "late_body":
                body = json.loads(captured[0].body)
                body["status"]["embeddable"] = True
                captured[0].body = json.dumps(body)
            else:
                with closing(sqlite3.connect(d.context.store.path)) as conn:
                    conn.execute("UPDATE video_campaign_publications SET claim_token='changed'")
                    conn.commit()
            return attempt
        monkeypatch.setattr(d.context.store, "campaign_begin_disclosure", delayed)
    else:
        def mutate(request):
            if change == "channel":
                d.service._channels.channel_id = "wrong-channel"
            elif change == "body":
                data = json.loads(request.body)
                data["status"]["privacyStatus"] = "public"
                request.body = json.dumps(data)
            elif change == "approval":
                d.context.approval_path.unlink()
            else:
                def stop():
                    raise ValueError("stopped")
                monkeypatch.setattr(d.context.owner, "_provider_gate", stop)
        d.api.constructed = mutate
    assert d.run()["status"] == "held_or_unknown"
    assert d.api.writes == []
    assert bool(d.lookup()["disclosure_attempt"]) is (change in {"wait", "source", "claim", "channel", "late_body"})


@pytest.mark.parametrize("response", [
    RuntimeError("transport unknown"), RuntimeError("precondition failed"),
    {"id": "bbbbbbbbbbb", "status": {"containsSyntheticMedia": True}},
    {"id": "aaaaaaaaaaa", "status": {}}, {"id": "aaaaaaaaaaa", "status": {"containsSyntheticMedia": 1}},
    {"id": "aaaaaaaaaaa", "status": {"containsSyntheticMedia": False}},
])
def test_disclosure_failed_or_wrong_response_never_retries(disclosure, response):
    d = disclosure
    d.api.reply = response
    assert d.run()["status"] in {"held_or_unknown", "readback_required"}
    assert d.lookup()["disclosure_attempt"] and d.lookup()["status"] != "verified"
    for action in ("confirm_disclosure", "execute", "reconcile"):
        outcome = d.run(action)
        assert outcome["status"] == "readback_required"
        assert outcome["reason"] in {"disclosure_outcome_unknown", "disclosure_ack_mismatch"}
    assert len(d.api.writes) == 1


def test_disclosure_ack_durable_before_independent_readback(disclosure):
    d = disclosure
    def interrupt():
        if d.api.writes:
            raise RuntimeError("readback interrupted")
    d.api.on_list = interrupt
    assert d.run()["status"] == "held_or_unknown"
    assert d.lookup()["disclosure_echo"] is True and d.lookup()["status"] != "verified"
    d.api.on_list = lambda: None
    assert d.run("reconcile")["status"] == "private_upload_verified"
    assert len(d.api.writes) == 1


def test_disclosure_same_private_id_has_one_atomic_winner(disclosure, monkeypatch):
    d = disclosure
    barrier = threading.Barrier(4)
    original = d.context.store.campaign_begin_disclosure
    def race(claim, status_digest):
        barrier.wait(timeout=5)
        return original(claim, status_digest)
    monkeypatch.setattr(d.context.store, "campaign_begin_disclosure", race)
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(lambda _: d.run()["status"], range(4)))
    assert outcomes.count("private_upload_verified") == 1
    assert outcomes.count("held_or_unknown") == 3 and len(d.api.writes) == 1
    assert d.lookup()["status"] == "verified"


def test_arbitrary_disclosure_guard_rejected(disclosure):
    with pytest.raises(YouTubeUploadPolicyBlocked):
        disclosure.uploader.confirm_campaign_disclosure(campaign_guard=lambda: True)
    assert disclosure.api.writes == [] and not disclosure.api.reads


@pytest.mark.parametrize("field,value", [
    ("id", "bbbbbbbbbbb"), ("etag", None), ("etag", 'W/"changed"'),
    ("license", "youtube"), ("privacyStatus", "public"), ("uploadStatus", "uploaded"),
    ("embeddable", 0), ("publishAt", "2099-01-01T00:00:00Z"),
])
def test_disclosure_requires_unchanged_status_projection(disclosure, field, value):
    view = disclosure.api.status_view
    if value is None:
        view.pop(field)
    else:
        (view if field in view else view["status"])[field] = value
    assert disclosure.run()["status"] == "held_or_unknown"
    assert disclosure.api.reads == 2 and not disclosure.api.writes
    assert disclosure.lookup()["disclosure_attempt"] is None


@pytest.mark.parametrize("code", ["200", "412"])
def test_disclosure_google_client_serialization_and_no_retry(disclosure, code):
    # Use the installed client schema and a local mock transport. No discovery or auth network.
    from googleapiclient.discovery import build_from_document
    from googleapiclient.discovery_cache import get_static_doc
    from googleapiclient.http import HttpMockSequence
    d = disclosure
    channel = {"items": [{"id": d.item["account_id"]}]}
    video = {"items": [d.video]}
    http = HttpMockSequence([
        ({"status": "200"}, json.dumps(video)),
        ({"status": "200"}, json.dumps({"items": [d.api.status_view]})),
        ({"status": "200"}, json.dumps(channel)),
        ({"status": code}, json.dumps(d.api.reply if code == "200" else {})),
        ({"status": "200"}, json.dumps(video)),
    ])
    d.uploader.youtube = build_from_document(get_static_doc("youtube", "v3"), http=http)
    result = d.run()
    assert result["status"] == ("private_upload_verified" if code == "200" else "held_or_unknown")
    writes = [(uri, body, headers) for uri, method, body, headers in http.request_sequence if method != "GET"]
    assert len(writes) == 1 and http.request_sequence[3][1] == "PUT"
    assert "snippet" in http.request_sequence[0][0] and "part=status" in http.request_sequence[1][0]
    uri, body, headers = writes[0]
    assert "part=status" in uri and "snippet" not in uri and set(json.loads(body)) == {"id", "status"}
    assert headers["If-Match"] == '"status-2"' and d.video["etag"] == "revision-1"
    assert json.loads(body)["status"]["containsSyntheticMedia"] is True
    if code == "412":
        assert result["reason"] == "disclosure_outcome_unknown"
        assert d.lookup()["disclosure_attempt"] and d.lookup()["disclosure_echo"] is None


@pytest.mark.parametrize("field,value", [
    ("embeddable", True), ("publicStatsViewable", False), ("license", "youtube"), ("unrecognized", True),
])
def test_disclosure_readback_and_reconcile_require_preserved_status(disclosure, field, value):
    d = disclosure
    def changed_status():
        if d.api.writes:
            d.video["status"][field] = value
    d.api.on_list = changed_status
    assert d.run()["status"] == "readback_required"
    assert d.lookup()["disclosure_echo"] is True and d.lookup()["status"] != "verified"
    assert d.run("reconcile")["status"] == d.run()["status"] == "readback_required"
    assert len(d.api.writes) == 1
