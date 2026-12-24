"""Layer 2 tests: Ask Studio topic-hashtag + M2M SEO weave and UI-TARS editor validation."""

import json
from types import SimpleNamespace

from modules.ai_intelligence.video_indexer.src.ask_answer import indexed_description
from modules.infrastructure.foundups_vision.src import ui_tars_bridge
from modules.platform_integration.youtube_shorts_scheduler.src import index_weave, video_policy


def test_weave_ask_hashtags_places_topic_winning_and_channel_tags_before_signed_block(tmp_path):
    payload = json.dumps(
        {
            "source_video_id": "KQ7Tq6SeAs4",
            "content_category": "Political Music",
            "topics": ["Political commentary", "Original song", "Livestream clip"],
            "segments": [{"time": "0:00", "summary": "Commentary and song."}],
        },
        separators=(",", ":"),
    )
    idx_dir = tmp_path / "video_index"
    (idx_dir / "antifafm").mkdir(parents=True)
    (idx_dir / "antifafm" / "_rsi_view_cohort.json").write_text(
        json.dumps({"winning_hashtags": ["#LiveMusic"]}),
        encoding="utf-8",
    )

    # Blank original description -> weaves topic + winning + #Shorts before [Ask Studio video index ...]
    base = indexed_description("", payload, "KQ7Tq6SeAs4")
    woven = index_weave._weave_ask_hashtags(
        base,
        payload,
        "antifafm",
        original_description="",
        base_dir=idx_dir,
    )
    assert "#Politicalcommentary #Originalsong #Livestreamclip #LiveMusic #Shorts\n\n[Ask Studio video index " in woven
    assert woven.splitlines()[-1] == "[/Ask Studio video index]"

    # Idempotent on second pass
    assert (
        index_weave._weave_ask_hashtags(
            woven,
            payload,
            "antifafm",
            original_description="",
            base_dir=idx_dir,
        )
        == woven
    )

    # Human-authored notes without rsi_enhance stay untouched
    authored_base = indexed_description("Authored notes about tonight's stream.", payload, "KQ7Tq6SeAs4")
    preserved = index_weave._weave_ask_hashtags(
        authored_base,
        payload,
        "antifafm",
        original_description="Authored notes about tonight's stream.",
        rsi_enhance=False,
        base_dir=idx_dir,
    )
    assert preserved == authored_base

    # With rsi_enhance=True, winning & topic tags are woven cleanly before [Ask Studio video index ...]
    rsi_woven = index_weave._weave_ask_hashtags(
        authored_base,
        payload,
        "antifafm",
        original_description="Authored notes about tonight's stream.",
        rsi_enhance=True,
        base_dir=idx_dir,
    )
    assert "#LiveMusic" in rsi_woven
    assert rsi_woven.startswith("Authored notes about tonight's stream.\n\n#")


def test_stub_index_json_never_defaults_kids_or_custom_channels_to_ffcpln(monkeypatch):
    from modules.infrastructure.shared_utilities import youtube_channel_registry as reg

    monkeypatch.setattr(
        reg,
        "get_channel_by_key",
        lambda key: {
            "key": "us_story_time",
            "name": "Us Story Time",
            "shorts": {"made_for_kids": True, "description_template": "us_story_time", "description_hashtag": "#StoryTime"},
        }
        if key == "us_story_time"
        else {
            "key": "hornethunter",
            "name": "HornetHunter.com",
            "shorts": {"made_for_kids": False, "description_template": "hornethunter", "description_hashtag": "#HornetHunter"},
        },
    )
    kids_stub = index_weave.create_stub_index_json(
        channel_key="us_story_time",
        video_id="kids1234567",
        title="Bedtime Rabbit Adventure",
    )
    assert "FFCPLN" not in kids_stub["classification"]["discovered_categories"]
    assert "FFCPLN" not in kids_stub["metadata"]["topics"]
    assert "FFCPLN" not in kids_stub["metadata"]["summary"]
    assert "Kids" in kids_stub["classification"]["discovered_categories"]

    doc_stub = index_weave.create_stub_index_json(
        channel_key="hornethunter",
        video_id="horn1234567",
        title="Giant Asian Hornet Nest Relocation",
    )
    assert "FFCPLN" not in doc_stub["classification"]["discovered_categories"]
    assert "HornetHunter" in doc_stub["classification"]["discovered_categories"]


def test_ui_tars_observe_editor_fields_returns_populated_and_empty_verdicts(monkeypatch):
    channel = "UC" + "z" * 22
    vid = "KQ7Tq6SeAs4"
    url = f"https://studio.youtube.com/video/{vid}/edit"

    def fake_script(script, *_):
        if "title" in script and "description" in script and "prompt_open" in script:
            return {
                "channel_id": channel,
                "url": url,
                "title": "Populated title",
                "description": "Populated description",
                "prompt_open": False,
                "save_disabled": True,
            }
        return {"x": 100, "y": 120, "width": 480, "height": 260}

    def fake_cdp(cmd, params):
        if cmd == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"scale": 1, "zoom": 1}}
        if cmd == "Page.captureScreenshot":
            return {
                "data": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
            }
        raise AssertionError(cmd)

    driver = SimpleNamespace(
        current_window_handle="tab-1",
        current_url=url,
        execute_script=fake_script,
        execute_cdp_cmd=fake_cdp,
    )

    monkeypatch.setattr(
        "modules.infrastructure.shared_utilities.lm_studio_native_transport.request_lm_studio_json",
        lambda *_a, **_kw: {
            "model": ui_tars_bridge.UI_TARS_MODEL,
            "choices": [{"message": {"content": "POPULATED"}}],
        },
    )
    assert video_policy.observe_editor_fields(driver, channel, vid, "tab-1") == "fields_populated"

    monkeypatch.setattr(
        "modules.infrastructure.shared_utilities.lm_studio_native_transport.request_lm_studio_json",
        lambda *_a, **_kw: {
            "model": ui_tars_bridge.UI_TARS_MODEL,
            "choices": [{"message": {"content": "EMPTY_DESCRIPTION"}}],
        },
    )
    assert video_policy.observe_editor_fields(driver, channel, vid, "tab-1") == "description_empty"
