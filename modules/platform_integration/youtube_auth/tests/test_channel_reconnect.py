"""Adversarial consent contracts with inert flow/service and real temp sentinels."""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

_spec = importlib.util.spec_from_file_location(
    "_s06_auth_test_helpers", Path(__file__).with_name("test_channel_credentials.py")
)
helpers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(helpers)
CHANNEL, OTHER, SCOPES = helpers.CHANNEL, helpers.OTHER, helpers.SCOPES


@pytest.fixture(autouse=True)
def native_store_permissions(request, tmp_path):
    if os.name == "nt" and request.node.name.startswith("test_native_"):
        helpers.set_test_acl(tmp_path)


@pytest.fixture
def kit(monkeypatch, tmp_path):
    kit = helpers.make_kit(monkeypatch, tmp_path)
    kit.target.unlink()  # Only this test's synthetic pre-existing isolated file.
    kit.flow_calls = []
    kit.client_calls = []
    kit.before_consent = None
    kit.flow_error = None
    kit.native_prompt = kit.reconnect._prompt_lease

    @contextmanager
    def prompt(*args):
        yield

    def run_local_server(**kwargs):
        kit.flow_calls.append(deepcopy(kwargs))
        if kit.before_consent:
            kit.before_consent()
        if kit.flow_error:
            raise kit.flow_error
        return kit.creds

    def from_config(client, **kwargs):
        kit.client_calls.append((deepcopy(client), deepcopy(kwargs)))
        return SimpleNamespace(run_local_server=run_local_server)

    monkeypatch.setattr(kit.reconnect, "_prompt_lease", prompt)
    monkeypatch.setattr(kit.reconnect, "InstalledAppFlow", SimpleNamespace(from_client_config=from_config))
    monkeypatch.setattr(kit.reconnect, "resolve_browser_for_set",
                        lambda index: ("chrome" if index == 1 else "edge", str(tmp_path / "browser.exe")))
    return kit


def authorize(kit, admission=lambda: True, **kwargs):
    return kit.reconnect.authorize_isolated_channel(
        "move2japan", CHANNEL, kit.target, env=kit.env, check_admission=admission, **kwargs
    )


def test_exact_receiving_identity_precedes_complete_binding(kit):
    shared = kit.shared.read_bytes(), kit.config.read_bytes()
    result = authorize(kit)
    assert result == {"channel_key": "move2japan", "channel_id": CHANNEL,
                      "credential_set": 1, "status": "bound"}
    data = json.loads(kit.target.read_bytes())
    assert data["_channel_id"] == CHANNEL and data["_channel_key"] == "move2japan"
    assert data["token"] == kit.creds.token and data["refresh_token"] == kit.creds.refresh_token
    assert kit.service.list_calls == [{"part": "id", "mine": True}]
    assert kit.service.execute_calls == [{"num_retries": 0}]
    assert kit.service.closed
    assert (kit.shared.read_bytes(), kit.config.read_bytes()) == shared
    config, options = kit.client_calls[0]
    assert config == {"installed": kit.client}
    assert options == {"scopes": SCOPES, "autogenerate_code_verifier": True}
    callback = kit.flow_calls[0]
    assert callback["host"] == "localhost" and callback["bind_addr"] == "127.0.0.1"
    assert callback["port"] == 8080 and 0 < callback["timeout_seconds"] <= 180
    assert callback["include_granted_scopes"] == "false" and callback["prompt"] == "consent"


@pytest.mark.parametrize("response", [{"items": []}, {"items": [{"id": OTHER}]},
    {"items": [{"id": CHANNEL}, {"id": OTHER}]}, {"items": [{"id": CHANNEL}, {"id": CHANNEL}]},
    {"items": [{"id": CHANNEL}], "nextPageToken": "more"}, {"items": [{"snippet": {"title": "Correct title"}}]},
    {"items": [{"id": CHANNEL}], "pageInfo": {"totalResults": 0}}, None])
def test_ambiguous_or_wrong_owner_never_persists(kit, response):
    kit.service.response = response
    shared = kit.shared.read_bytes(), kit.config.read_bytes()
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        authorize(kit)
    assert not kit.target.exists() and kit.calls.published == []
    assert (kit.shared.read_bytes(), kit.config.read_bytes()) == shared


@pytest.mark.parametrize("error", [RuntimeError("invalid_grant PRIVATE_SENTINEL"),
                                    TimeoutError("private callback"), RuntimeError("operator cancelled")])
def test_consent_failure_has_no_retry_or_write(kit, error, caplog):
    kit.flow_error = error
    before = kit.shared.read_bytes(), kit.config.read_bytes()
    with pytest.raises(kit.cc.ChannelReconnectBlocked) as blocked:
        authorize(kit)
    assert blocked.value.reason in {"reconnect_failed", "reconnect_timeout"}
    assert "PRIVATE_SENTINEL" not in str(blocked.value) + caplog.text
    assert len(kit.flow_calls) == 1 and kit.calls.build == []
    assert not kit.target.exists() and kit.calls.published == []
    assert (kit.shared.read_bytes(), kit.config.read_bytes()) == before


@pytest.mark.parametrize("field,value", [("client_id", "other.invalid"),
    ("client_secret", "different"), ("token_uri", "https://example.invalid/token"),
    ("scopes", SCOPES + ["extra"]), ("granted_scopes", None),
    ("granted_scopes", SCOPES * 2), ("granted_scopes", SCOPES + ["extra"])])
def test_new_grant_must_match_exact_source_client_and_scopes(kit, field, value):
    setattr(kit.creds, field, value)
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        authorize(kit)
    assert not kit.target.exists() and kit.calls.published == []


def test_target_appearing_after_identity_is_never_overwritten(kit):
    sentinel = b'{"owner":"other-concurrent-attempt"}'
    kit.service.before_execute = lambda: kit.target.write_bytes(sentinel)
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        authorize(kit)
    assert kit.target.read_bytes() == sentinel


@pytest.mark.parametrize("where", ["before_flow", "after_callback", "after_identity"])
def test_stop_or_admission_loss_cannot_publish(kit, where):
    admitted = [where != "before_flow"]
    if where == "after_callback":
        kit.before_consent = lambda: admitted.__setitem__(0, False)
    elif where == "after_identity":
        kit.service.before_execute = lambda: admitted.__setitem__(0, False)
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="admission_denied"):
        authorize(kit, lambda: admitted[0])
    assert not kit.target.exists() and kit.calls.published == []
    if where == "before_flow":
        assert kit.client_calls == [] and kit.flow_calls == []


@pytest.mark.parametrize("timeout", [0, -1, True, 181, 1.5, "60"])
def test_invalid_deadline_is_rejected_before_consent(kit, timeout):
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="invalid_timeout"):
        authorize(kit, timeout_seconds=timeout)
    assert not kit.target.exists() and kit.flow_calls == []


def test_timeout_after_callback_prevents_identity_or_persistence(kit, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(kit.reconnect.time, "monotonic", lambda: clock[0])
    kit.before_consent = lambda: clock.__setitem__(0, 281.0)
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="deadline_elapsed"):
        authorize(kit)
    assert not kit.target.exists() and kit.calls.build == []


@pytest.mark.parametrize("budget,now", [(180, 76.013), (23, 9.072), (1, 1.003)])
def test_callback_rounding_never_exceeds_the_approved_budget(kit, monkeypatch, budget, now):
    # Subtracting these floating-point timestamps can round just above an integer.
    monkeypatch.setattr(kit.reconnect.time, "monotonic", lambda: now)
    assert authorize(kit, timeout_seconds=budget)["status"] == "bound"
    assert len(kit.flow_calls) == 1
    assert 0 < kit.flow_calls[0]["timeout_seconds"] <= budget


def test_deadline_expiring_before_browser_does_not_start_callback(kit, monkeypatch):
    now = [76.013]
    factory = kit.reconnect.InstalledAppFlow.from_client_config
    monkeypatch.setattr(kit.reconnect.time, "monotonic", lambda: now[0])
    def elapsed(*args, **kwargs):
        flow = factory(*args, **kwargs)
        now[0] += 1.000001
        return flow
    monkeypatch.setattr(kit.reconnect.InstalledAppFlow, "from_client_config", elapsed)
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="deadline_elapsed"):
        authorize(kit, timeout_seconds=1)
    assert kit.flow_calls == [] and kit.calls.build == [] and not kit.target.exists()


def test_serialized_credentials_cannot_change_verified_identity_binding(kit, monkeypatch):
    info = json.loads(kit.creds.to_json())
    info["token"] = "DIFFERENT_SERIALIZED"
    monkeypatch.setattr(kit.creds, "to_json", lambda: json.dumps(info))
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="serialized_binding_mismatch"):
        authorize(kit)
    assert not kit.target.exists() and kit.calls.published == []


def native_inputs(kit, monkeypatch):
    """Keep real Windows file pins and publisher; only OAuth/HTTP stay fake."""
    monkeypatch.setattr(kit.cc, "_inputs", kit.native_inputs)
    monkeypatch.setattr(kit.cc, "_file_read", kit.native_read)
    monkeypatch.setattr(kit.reconnect, "_inputs", kit.native_inputs)
    monkeypatch.setattr(kit.reconnect, "_publish", kit.cc._publish)
    monkeypatch.setattr(kit.reconnect, "_prompt_lease", kit.native_prompt)


@pytest.mark.skipif(os.name != "nt", reason="actual Windows end-to-end file binding")
def test_native_bind_then_fresh_load_preserves_shared_bytes(kit, monkeypatch):
    native_inputs(kit, monkeypatch)
    before = kit.shared.read_bytes(), kit.config.read_bytes()
    result = authorize(kit)
    assert result["status"] == "bound"
    bound = kit.target.read_bytes()
    record = json.loads(bound)
    assert record["_channel_id"] == CHANNEL and record["_channel_key"] == "move2japan"
    assert record["token"] == "INERT_ACCESS" and record["scopes"] == SCOPES
    loaded = kit.cc.get_isolated_authenticated_service(
        "move2japan", CHANNEL, kit.target, env=kit.env, check_admission=lambda: True
    )
    assert loaded is kit.service and len(kit.service.list_calls) == 2
    assert kit.target.read_bytes() == bound
    assert (kit.shared.read_bytes(), kit.config.read_bytes()) == before


@pytest.mark.parametrize("mutation", ["source_client", "source_scopes", "configured_scopes", "client_endpoint"])
@pytest.mark.skipif(os.name != "nt", reason="actual native source record validation")
def test_native_source_binding_mismatch_precedes_consent(kit, monkeypatch, mutation):
    native_inputs(kit, monkeypatch)
    if mutation == "configured_scopes":
        kit.env["YOUTUBE_SCOPES"] += " extra"
    elif mutation == "client_endpoint":
        info = json.loads(kit.config.read_bytes())
        info["installed"]["auth_uri"] = "https://example.invalid/auth"
        kit.config.write_text(json.dumps(info), encoding="utf-8")
    else:
        info = json.loads(kit.shared.read_bytes())
        info["client_id" if mutation == "source_client" else "scopes"] = (
            "other.invalid" if mutation == "source_client" else SCOPES + ["extra"]
        )
        kit.shared.write_text(json.dumps(info), encoding="utf-8")
    before = kit.shared.read_bytes(), kit.config.read_bytes()
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        authorize(kit)
    assert kit.flow_calls == [] and kit.calls.build == [] and not kit.target.exists()
    assert (kit.shared.read_bytes(), kit.config.read_bytes()) == before


@pytest.mark.skipif(os.name != "nt", reason="actual Windows parent alias refusal")
def test_native_case_alias_parent_is_rejected(kit, monkeypatch):
    native_inputs(kit, monkeypatch)
    parent = kit.target.parent
    alias = parent.with_name(parent.name.swapcase())
    if str(alias) == str(parent):
        pytest.skip("temporary directory has no cased characters")
    kit.target = alias / kit.target.name
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        authorize(kit)
    assert kit.flow_calls == [] and not kit.target.exists()


@pytest.mark.skipif(os.name != "nt", reason="native reparse owner rejection propagation")
def test_native_reparse_rejection_never_reads_credentials(kit, monkeypatch):
    native_inputs(kit, monkeypatch)
    def unsafe(*args, **kwargs):
        raise ValueError("synthetic_reparse")
    def forbidden(*args, **kwargs):
        raise AssertionError("read after native parent rejection")
    monkeypatch.setattr(kit.cc.win, "open_windows_directory_lease", unsafe)
    monkeypatch.setattr(kit.cc, "_file_read", forbidden)
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        authorize(kit)
    assert kit.flow_calls == [] and not kit.target.exists()


@pytest.mark.skipif(os.name != "nt", reason="actual Windows source handle pin")
def test_native_source_token_cannot_be_swapped_during_consent(kit, monkeypatch):
    native_inputs(kit, monkeypatch)
    original = kit.shared.read_bytes()
    attempts = []
    def try_source_mutation():
        with pytest.raises(PermissionError):
            kit.shared.write_bytes(b"changed")
        attempts.append(True)
    kit.before_consent = try_source_mutation
    assert authorize(kit)["status"] == "bound"
    assert attempts and kit.shared.read_bytes() == original


@pytest.mark.parametrize("name", ["OAUTH_TOKEN_FILE_OTHER", "GOOGLE_CLIENT_SECRETS_FILE_OTHER",
                                   "YT_UPLOAD_ISOLATED_TOKEN_FILE_OTHER"])
@pytest.mark.skipif(os.name != "nt", reason="actual input namespace isolation")
def test_native_target_cannot_alias_another_configured_credential(kit, monkeypatch, name):
    native_inputs(kit, monkeypatch)
    kit.env[name] = str(kit.target)
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="shared_path"):
        authorize(kit)
    assert kit.flow_calls == [] and not kit.target.exists()


@pytest.mark.parametrize("key", ["YOUTUBE_SCOPES", "OAUTH_TOKEN_FILE_10", "YT_UPLOAD_ISOLATED_TOKEN_FILE_OTHER"])
def test_routing_configuration_cannot_change_after_callback(kit, key):
    kit.before_consent = lambda: kit.env.__setitem__(key, "changed")
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="configuration_changed"):
        authorize(kit)
    assert not kit.target.exists() and kit.calls.published == []
