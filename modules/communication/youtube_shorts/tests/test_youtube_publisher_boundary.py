from __future__ import annotations

from pathlib import Path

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
def campaign_admission(monkeypatch, tmp_path):
    # Reuse the SOCIAL owner's inert host/source/store fixture without app imports.
    path = Path(__file__).parents[4] / "modules/platform_integration/social_media_orchestrator/tests/test_video_campaign.py"
    spec = importlib.util.spec_from_file_location("campaign_contract_support", path)
    support = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(support)
    context = support.build_campaign_context(monkeypatch, tmp_path)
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
