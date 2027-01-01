"""Constructor routing only: no OAuth client, media or provider write is used."""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

import pytest

CHANNEL = "UCaaaaaaaaaaaaaaaaaaaaaa"
OTHER = "UCbbbbbbbbbbbbbbbbbbbbbb"


class Service:
    def __init__(self, channel_id=CHANNEL):
        self.channel_id = channel_id
        self.response = None
        self.error = None
        self.reads = []
    def channels(self):
        return self
    def list(self, **kwargs):
        self.reads.append(kwargs)
        return self
    def execute(self):
        if self.error:
            raise self.error
        return self.response if self.response is not None else {
            "items": [{"id": self.channel_id, "snippet": {"title": "Synthetic channel"}}]
        }
    def __getattr__(self, name):
        raise AssertionError("provider write forbidden")


@pytest.fixture
def kit(monkeypatch, tmp_path):
    for name in list(os.environ):
        if name.startswith(("YT_UPLOAD_ISOLATED_TOKEN_FILE_", "YT_UPLOAD_CREDENTIAL_SET_", "YT_UPLOAD_CHANNEL_ID_")):
            monkeypatch.delenv(name)
    calls = SimpleNamespace(auth=[], guards=[], environment=0, legacy=[])
    service = Service()
    state = SimpleNamespace(service=service, error=None)
    normalized = {"YOUTUBE_SCOPES": "synthetic-scope", "YT_AUTOMATION_STOP_FILE": str(tmp_path / "stop")}
    admission = lambda: True
    def auth(*args, **kwargs):
        calls.auth.append((args, kwargs))
        assert kwargs["check_admission"]() is True
        if state.error:
            raise state.error
        return state.service
    def make_guard(path, **kwargs):
        calls.guards.append((path, kwargs))
        return admission
    def environment():
        calls.environment += 1
        return normalized
    modules = {
        "modules.platform_integration.youtube_auth.src.channel_credentials":
            {"get_isolated_authenticated_service": auth},
        "modules.platform_integration.youtube_auth.src.channel_store_guard":
            {"make_store_admission": make_guard, "absolute_auth_environment": environment},
    }
    for name, attributes in modules.items():
        module = ModuleType(name)
        module.__dict__.update(attributes)
        monkeypatch.setitem(sys.modules, name, module)
    spec = importlib.util.spec_from_file_location(
        "_s06_isolated_uploader", Path(__file__).parents[1] / "src/youtube_uploader.py"
    )
    owner = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, owner)
    spec.loader.exec_module(owner)
    def legacy(**kwargs):
        calls.legacy.append(kwargs)
        return service
    legacy_owner = ModuleType("modules.platform_integration.youtube_auth.src.youtube_auth")
    legacy_owner.get_authenticated_service = legacy
    monkeypatch.setitem(sys.modules, legacy_owner.__name__, legacy_owner)
    def forbidden(*args, **kwargs):
        raise AssertionError("real network/browser/process forbidden")
    for dotted in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                   "webbrowser.open", "subprocess.Popen"):
        monkeypatch.setattr(dotted, forbidden)
    return SimpleNamespace(owner=owner, state=state, calls=calls, path=tmp_path / "isolated.json",
                           normalized=normalized, admission=admission, legacy=legacy)


def configure(kit, monkeypatch, channel="move2japan", path=None, expected=CHANNEL):
    policy = kit.owner.CHANNEL_POLICIES[channel]
    if channel == "antifafm" and expected == CHANNEL:
        expected = kit.owner.ANTIFAFM_CANONICAL_CHANNEL_ID
    kit.state.service.channel_id = expected
    monkeypatch.setenv(policy.isolated_token_env, str(kit.path) if path is None else path)
    monkeypatch.setenv(policy.expected_channel_env, expected)
    return expected


@pytest.mark.parametrize("channel", ["move2japan", "undaodu", "antifafm"])
def test_present_configuration_uses_only_isolated_auth_and_guard(kit, monkeypatch, channel):
    expected = configure(kit, monkeypatch, channel)
    uploader = kit.owner.YouTubeShortsUploader(channel)
    assert uploader.channel_info["id"] == expected
    assert kit.calls.legacy == []
    assert kit.calls.environment == 1
    assert kit.calls.guards == [(str(kit.path), {"timeout_seconds": 60})]
    args, kwargs = kit.calls.auth[0]
    assert args == (channel, expected, str(kit.path))
    assert kwargs == {"env": kit.normalized, "check_admission": kit.admission}
    assert kit.state.service.reads == [{"part": "id,snippet", "mine": True}]


@pytest.mark.parametrize("configured", ["", " ", "\t", " path", "path "])
def test_present_blank_or_whitespace_selector_never_falls_back(kit, monkeypatch, configured):
    configure(kit, monkeypatch, path=configured)
    with pytest.raises(kit.owner.YouTubeUploadError):
        kit.owner.YouTubeShortsUploader("move2japan")
    assert kit.calls.auth == [] and kit.calls.legacy == []


@pytest.mark.parametrize("injected", ["youtube_service", "service_factory"])
@pytest.mark.parametrize("channel", ["move2japan", "undaodu", "antifafm"])
def test_isolated_binding_rejects_injected_service_or_factory(kit, monkeypatch, channel, injected):
    configure(kit, monkeypatch, channel)
    value = kit.state.service if injected == "youtube_service" else kit.legacy
    with pytest.raises(kit.owner.YouTubeUploadError):
        kit.owner.YouTubeShortsUploader(channel, **{injected: value})
    assert kit.calls.auth == [] and kit.calls.legacy == []


@pytest.mark.parametrize("legacy_selector", ["", "10", "invalid"])
def test_antifafm_cannot_mix_isolated_and_legacy_selectors(kit, monkeypatch, legacy_selector):
    configure(kit, monkeypatch, "antifafm")
    monkeypatch.setenv("YT_UPLOAD_CREDENTIAL_SET_ANTIFAFM", legacy_selector)
    with pytest.raises(kit.owner.YouTubeUploadError):
        kit.owner.YouTubeShortsUploader("antifafm")
    assert kit.calls.auth == [] and kit.calls.legacy == []


def test_isolated_binding_requires_explicit_expected_channel(kit, monkeypatch):
    configure(kit, monkeypatch)
    monkeypatch.delenv("YT_UPLOAD_CHANNEL_ID_MOVE2JAPAN")
    with pytest.raises(kit.owner.YouTubeUploadError):
        kit.owner.YouTubeShortsUploader("move2japan")
    assert kit.calls.auth == [] and kit.calls.legacy == []


@pytest.mark.parametrize("error", [FileNotFoundError("PRIVATE_SENTINEL"), RuntimeError("invalid_grant PRIVATE_SENTINEL")])
def test_missing_or_bad_binding_is_sanitized_without_legacy_retry(kit, monkeypatch, error):
    configure(kit, monkeypatch)
    kit.state.error = error
    with pytest.raises(kit.owner.YouTubeUploadError) as blocked:
        kit.owner.YouTubeShortsUploader("move2japan")
    assert "PRIVATE_SENTINEL" not in str(blocked.value)
    assert len(kit.calls.auth) == 1 and kit.calls.legacy == []


@pytest.mark.parametrize("response", [{"items": []}, {"items": [{"id": OTHER}]},
    {"items": [{"id": CHANNEL}, {"id": CHANNEL}]},
    {"items": [{"id": CHANNEL}], "nextPageToken": "more"}])
def test_fresh_receiving_identity_must_remain_unambiguous(kit, monkeypatch, response):
    configure(kit, monkeypatch)
    kit.state.service.response = response
    with pytest.raises(kit.owner.YouTubeUploadError):
        kit.owner.YouTubeShortsUploader("move2japan")
    assert len(kit.calls.auth) == 1 and kit.calls.legacy == []


def test_isolated_receiving_identity_error_is_sanitized(kit, monkeypatch):
    configure(kit, monkeypatch)
    kit.state.service.error = RuntimeError("PRIVATE_SENTINEL")
    with pytest.raises(kit.owner.YouTubeUploadError) as blocked:
        kit.owner.YouTubeShortsUploader("move2japan")
    assert "PRIVATE_SENTINEL" not in str(blocked.value)
    assert kit.calls.legacy == []


@pytest.mark.parametrize("channel,index", [("move2japan", 1), ("undaodu", 1), ("foundups", 10)])
def test_unset_isolated_selector_preserves_legacy_pinning(kit, monkeypatch, channel, index):
    policy = kit.owner.CHANNEL_POLICIES[channel]
    monkeypatch.setenv(policy.expected_channel_env, CHANNEL)
    assert kit.owner.YouTubeShortsUploader(channel).channel_info["id"] == CHANNEL
    assert kit.calls.legacy == [{"token_index": index}] and kit.calls.auth == []


def test_unrelated_isolated_configuration_never_changes_foundups(kit, monkeypatch):
    configure(kit, monkeypatch)
    monkeypatch.setenv("YT_UPLOAD_CHANNEL_ID_FOUNDUPS", CHANNEL)
    kit.owner.YouTubeShortsUploader("foundups")
    assert kit.calls.legacy == [{"token_index": 10}] and kit.calls.auth == []
