"""Inert isolated-account contracts; native persistence cases run only on Windows.

Load the leaf owners without the eager legacy auth package (dotenv/quota IO).
Semantic tests replace only native input/publication collaborators. Native tests
separately exercise the real create-only publication against pytest temp files.
"""
from __future__ import annotations

from contextlib import contextmanager, closing, ExitStack
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import importlib.util
import json
import logging
import os
from pathlib import Path
import sys
import threading
from types import ModuleType, SimpleNamespace

import pytest

CHANNEL = "UCaaaaaaaaaaaaaaaaaaaaaa"
OTHER = "UCbbbbbbbbbbbbbbbbbbbbbb"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN_URI = "https://oauth2.googleapis.com/token"


def set_test_acl(path, public_sid=None):
    spec = importlib.util.spec_from_file_location(
        "_s06_test_acl_helper", Path(__file__).with_name("test_channel_store_guard.py")
    )
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    helper._set_owned_test_acl(path.parent, path, public_sid)


@pytest.fixture(autouse=True)
def native_store_permissions(request, tmp_path):
    # The hardened publisher checks inherited file ACLs as well as its parent.
    if os.name == "nt" and request.node.name.startswith("test_native_"):
        set_test_acl(tmp_path)


class FakeCredentials:
    def __init__(self):
        self.valid = True
        self.token = "INERT_ACCESS"
        self.refresh_token = "INERT_REFRESH"
        self.client_id = "synthetic-client.invalid"
        self.client_secret = "synthetic-client-value"
        self.token_uri = TOKEN_URI
        self.scopes = list(SCOPES)
        self.granted_scopes = list(SCOPES)
        self.refresh_calls = 0
        self.refresh_error = None

    def refresh(self, request):
        self.refresh_calls += 1
        if self.refresh_error:
            raise self.refresh_error
        self.valid = True
        self.token = "INERT_MEMORY_ONLY"

    def to_json(self):
        return json.dumps({name: getattr(self, name) for name in (
            "token", "refresh_token", "client_id", "client_secret", "token_uri", "scopes"
        )})


class FakeService:
    def __init__(self, response=None):
        self.response = response if response is not None else {"items": [{"id": CHANNEL}]}
        self.list_calls = []
        self.execute_calls = []
        self.before_execute = None
        self.closed = False

    def channels(self):
        return self

    def list(self, **kwargs):
        self.list_calls.append(kwargs)
        return self

    def execute(self, **kwargs):
        self.execute_calls.append(kwargs)
        if self.before_execute:
            self.before_execute()
        return deepcopy(self.response)

    def close(self):
        self.closed = True

    def __getattr__(self, name):
        raise AssertionError("unexpected provider operation")


def load_owners(monkeypatch):
    """No legacy package initialization, discovery request or credential load."""
    src = Path(__file__).parents[1] / "src"
    name = "_s06_isolated_auth"
    package = ModuleType(name)
    package.__path__ = [str(src)]
    monkeypatch.setitem(sys.modules, name, package)
    result = []
    for leaf in ("channel_credentials", "channel_reconnect"):
        spec = importlib.util.spec_from_file_location(f"{name}.{leaf}", src / f"{leaf}.py")
        owner = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, spec.name, owner)
        spec.loader.exec_module(owner)
        result.append(owner)
    return result


def make_kit(monkeypatch, tmp_path):
    cc, reconnect = load_owners(monkeypatch)
    native_inputs, native_read = cc._inputs, cc._file_read
    creds, service = FakeCredentials(), FakeService()
    original = json.loads(creds.to_json())
    client = {"client_id": creds.client_id, "client_secret": creds.client_secret,
              "token_uri": TOKEN_URI, "auth_uri": "https://accounts.google.com/o/oauth2/auth"}
    config, shared, target = (tmp_path / n for n in ("client.json", "shared.json", "isolated.json"))
    config.write_text(json.dumps({"installed": client}), encoding="utf-8")
    shared.write_text(json.dumps(original), encoding="utf-8")
    env = {"YOUTUBE_SCOPES": " ".join(SCOPES),
           "GOOGLE_CLIENT_SECRETS_FILE_1": str(config), "OAUTH_TOKEN_FILE_1": str(shared),
           "GOOGLE_CLIENT_SECRETS_FILE_10": str(config), "OAUTH_TOKEN_FILE_10": str(shared)}
    record = dict(original, _channel_key="move2japan", _channel_id=CHANNEL)
    target.write_text(json.dumps(record), encoding="utf-8")
    calls = SimpleNamespace(build=[], load=[], published=[])

    def build(*args, **kwargs):
        calls.build.append((args, kwargs))
        return service

    def from_info(info, **kwargs):
        calls.load.append((deepcopy(info), kwargs))
        return creds

    @contextmanager
    def semantic_inputs(key, expected, path, environment, admit, *, creating):
        admit()
        with ExitStack() as stack:
            yield stack, Path(path), None, client, list(SCOPES)

    def publish(path, parent, payload, admit):
        admit()
        calls.published.append(deepcopy(payload))
        with path.open("x", encoding="utf-8") as stream:
            json.dump(payload, stream)

    monkeypatch.setattr(cc, "build", build)
    monkeypatch.setattr(cc, "AuthorizedHttp", lambda value, **kw: SimpleNamespace(credentials=value, **kw))
    monkeypatch.setattr(cc, "Credentials", SimpleNamespace(from_authorized_user_info=from_info))
    monkeypatch.setattr(cc, "Request", lambda: object())
    monkeypatch.setattr(cc, "_inputs", semantic_inputs)
    monkeypatch.setattr(cc, "_file_read", lambda stack, path, parent, expected=None: path.read_bytes())
    monkeypatch.setattr(reconnect, "_inputs", semantic_inputs)
    monkeypatch.setattr(reconnect, "_publish", publish)

    def refused(*args, **kwargs):
        raise AssertionError("real network/browser/process forbidden")

    for dotted in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                   "webbrowser.open", "subprocess.Popen"):
        monkeypatch.setattr(dotted, refused)
    return SimpleNamespace(cc=cc, reconnect=reconnect, creds=creds, service=service,
                           config=config, shared=shared, target=target, env=env,
                           client=client, calls=calls, record=record,
                           native_inputs=native_inputs, native_read=native_read)


@pytest.fixture
def kit(monkeypatch, tmp_path):
    return make_kit(monkeypatch, tmp_path)


def load(kit, admission=lambda: True):
    return kit.cc.get_isolated_authenticated_service(
        "move2japan", CHANNEL, kit.target, env=kit.env, check_admission=admission
    )


def test_load_uses_bound_service_and_never_rewrites_credentials(kit):
    before = {p: p.read_bytes() for p in (kit.shared, kit.config, kit.target)}
    assert load(kit) is kit.service
    args, options = kit.calls.build[0]
    assert args == ("youtube", "v3")
    assert options["http"].credentials is kit.creds
    assert options["http"].max_refresh_attempts == 0
    assert options["static_discovery"] is True and options["cache_discovery"] is False
    assert kit.service.list_calls == [{"part": "id", "mine": True}]
    assert kit.service.execute_calls == [{"num_retries": 0}]
    assert all(p.read_bytes() == content for p, content in before.items())


@pytest.mark.parametrize("field,value", [("_channel_id", OTHER), ("_channel_key", "antifafm"),
                                          ("_channel_id", None), ("_channel_key", "")])
def test_marker_rejected_before_sdk_or_refresh(kit, field, value):
    record = dict(kit.record, **{field: value})
    kit.target.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="marker_mismatch"):
        load(kit)
    assert kit.calls.load == [] and kit.calls.build == [] and kit.creds.refresh_calls == 0


@pytest.mark.parametrize("field,value", [("client_id", "other.invalid"),
    ("client_secret", "different"), ("token_uri", "https://example.invalid/token"),
    ("scopes", []), ("scopes", SCOPES * 2), ("scopes", SCOPES + ["extra"]),
    ("universe_domain", "example.invalid")])
def test_record_binding_mismatch_never_reaches_sdk(kit, field, value):
    kit.target.write_text(json.dumps(dict(kit.record, **{field: value})), encoding="utf-8")
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        load(kit)
    assert kit.calls.load == [] and kit.calls.build == []


@pytest.mark.parametrize("raw", [b"[]", b"{", b"\xff", b'{"token":"INERT","token":"OTHER"}'])
def test_invalid_or_duplicate_binding_document_never_reaches_sdk(kit, raw):
    kit.target.write_bytes(raw)
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        load(kit)
    assert kit.calls.load == [] and kit.calls.build == []


def test_refresh_is_memory_only(kit):
    before = kit.target.read_bytes(), kit.shared.read_bytes()
    kit.creds.valid = False
    assert load(kit) is kit.service
    assert kit.creds.refresh_calls == 1 and kit.creds.token == "INERT_MEMORY_ONLY"
    assert (kit.target.read_bytes(), kit.shared.read_bytes()) == before


def test_invalid_grant_has_no_fallback_or_sensitive_error(kit, caplog):
    before = kit.target.read_bytes(), kit.shared.read_bytes()
    kit.creds.valid = False
    kit.creds.refresh_error = RuntimeError("invalid_grant PRIVATE_SENTINEL")
    with pytest.raises(kit.cc.ChannelReconnectBlocked) as error:
        load(kit)
    assert error.value.reason == "isolated_load_failed"
    assert "PRIVATE_SENTINEL" not in str(error.value) + caplog.text
    assert kit.calls.build == [] and kit.creds.refresh_calls == 1
    assert (kit.target.read_bytes(), kit.shared.read_bytes()) == before


@pytest.mark.parametrize("response", [{"items": []}, {"items": [{"id": OTHER}]},
    {"items": [{"id": CHANNEL}, {"id": CHANNEL}]}, {"items": [{"id": CHANNEL}], "nextPageToken": "more"},
    {"items": [{"id": CHANNEL}], "prevPageToken": "earlier"},
    {"items": [{"id": CHANNEL}], "pageInfo": {"totalResults": 2}},
    {"items": [{"id": CHANNEL}], "pageInfo": {"totalResults": True}}, {"items": [{}]},
    {"items": [{"id": None}]}, None, []])
def test_fresh_identity_is_unambiguous(kit, response):
    kit.service.response = response
    before = kit.target.read_bytes(), kit.shared.read_bytes()
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        load(kit)
    assert (kit.target.read_bytes(), kit.shared.read_bytes()) == before


@pytest.mark.parametrize("callback", [None, lambda: False, lambda: 1,
                                      lambda: (_ for _ in ()).throw(RuntimeError("private"))])
def test_admission_is_mandatory_before_credential_loading(kit, callback):
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="admission_denied"):
        load(kit, callback)
    assert kit.calls.load == [] and kit.calls.build == []


def test_admission_revoked_during_identity_prevents_return(kit):
    admitted = [True]
    kit.service.before_execute = lambda: admitted.__setitem__(0, False)
    with pytest.raises(kit.cc.ChannelReconnectBlocked, match="admission_denied"):
        load(kit, lambda: admitted[0])


def test_sdk_diagnostics_and_errors_are_not_exposed(kit, caplog):
    def failed_identity():
        logging.getLogger("googleapiclient.http").warning("PRIVATE_SENTINEL")
        raise RuntimeError("PRIVATE_SENTINEL")
    kit.service.before_execute = failed_identity
    with pytest.raises(kit.cc.ChannelReconnectBlocked) as error:
        load(kit)
    assert "PRIVATE_SENTINEL" not in str(error.value) + caplog.text


@pytest.mark.skipif(os.name != "nt", reason="actual Windows hardlink rejection")
def test_native_hardlinked_binding_never_reaches_sdk(kit, monkeypatch):
    monkeypatch.setattr(kit.cc, "_inputs", kit.native_inputs)
    monkeypatch.setattr(kit.cc, "_file_read", kit.native_read)
    os.link(kit.target, kit.target.with_name("second-name.json"))
    before = kit.target.read_bytes(), kit.shared.read_bytes()
    with pytest.raises(kit.cc.ChannelReconnectBlocked):
        load(kit)
    assert kit.calls.load == [] and kit.calls.build == []
    assert (kit.target.read_bytes(), kit.shared.read_bytes()) == before


@pytest.mark.skipif(os.name != "nt", reason="actual Windows no-replace IO contract")
def test_native_publication_is_complete_and_create_only(monkeypatch, tmp_path):
    cc, _ = load_owners(monkeypatch)
    target = tmp_path / "binding.json"
    payload = {"token": "INERT", "_channel_id": CHANNEL, "_channel_key": "move2japan"}
    with closing(cc.win.open_windows_directory_lease(tmp_path, require_delete_authority=False)) as parent:
        cc._publish(target, parent, payload, lambda: None)
        assert json.loads(target.read_bytes()) == payload
        original = target.read_bytes()
        with pytest.raises(Exception):
            cc._publish(target, parent, dict(payload, token="OTHER"), lambda: None)
        assert target.read_bytes() == original


@pytest.mark.skipif(os.name != "nt", reason="actual Windows pinned descriptor contract")
def test_native_pending_mutation_cannot_publish_changed_bytes(monkeypatch, tmp_path):
    cc, _ = load_owners(monkeypatch)
    target = tmp_path / "binding.json"
    payload = {"token": "INERT", "_channel_id": CHANNEL, "_channel_key": "move2japan"}
    attempted = []
    def admit():
        for pending in tmp_path.glob(".channel-*.pending"):
            if pending.stat().st_size and not attempted:
                attempted.append(True)
                try:
                    raw = pending.read_bytes()
                    pending.write_bytes(raw.replace(b"INERT", b"WRONG"))
                except PermissionError:
                    pass  # A retained native handle correctly denies this write.
    with closing(cc.win.open_windows_directory_lease(tmp_path, require_delete_authority=False)) as parent:
        try:
            cc._publish(target, parent, payload, admit)
        except Exception:
            pass
    assert attempted
    assert not target.exists() or json.loads(target.read_bytes()) == payload


@pytest.mark.parametrize("fault", ["write", "fsync"])
@pytest.mark.skipif(os.name != "nt", reason="actual Windows destination lifecycle")
def test_native_write_failure_leaves_no_canonical_half_state(monkeypatch, tmp_path, fault):
    cc, _ = load_owners(monkeypatch)
    target = tmp_path / "binding.json"
    def failed(*args):
        raise OSError("synthetic IO failure")
    monkeypatch.setattr(cc.os, fault, failed)
    with closing(cc.win.open_windows_directory_lease(tmp_path, require_delete_authority=False)) as parent:
        with pytest.raises(OSError):
            cc._publish(target, parent, {"token": "INERT", "_channel_id": CHANNEL}, lambda: None)
    assert not target.exists()


@pytest.mark.skipif(os.name != "nt", reason="actual Windows no-replace race")
def test_native_concurrent_publication_has_one_complete_winner(monkeypatch, tmp_path):
    cc, _ = load_owners(monkeypatch)
    target = tmp_path / "binding.json"
    barrier = threading.Barrier(2, timeout=5)
    random_name = cc.secrets.token_hex
    def simultaneous_name(size):
        value = random_name(size)
        barrier.wait()
        return value
    monkeypatch.setattr(cc.secrets, "token_hex", simultaneous_name)
    payloads = [{"token": "INERT_A", "_channel_id": CHANNEL},
                {"token": "INERT_B", "_channel_id": CHANNEL}]
    def attempt(payload):
        with closing(cc.win.open_windows_directory_lease(tmp_path, require_delete_authority=False)) as parent:
            try:
                cc._publish(target, parent, payload, lambda: None)
                return True
            except (cc.ChannelReconnectBlocked, OSError, ValueError):
                return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, payloads))
    assert results.count(True) == 1
    assert json.loads(target.read_bytes()) in payloads


@pytest.mark.skipif(os.name != "nt", reason="actual Windows committed-state preservation")
def test_native_postcommit_admission_loss_retains_complete_binding(monkeypatch, tmp_path):
    cc, _ = load_owners(monkeypatch)
    target = tmp_path / "binding.json"
    payload = {"token": "INERT", "_channel_id": CHANNEL}
    def revoked_after_rename():
        if target.exists():
            raise cc.ChannelReconnectBlocked("admission_denied")
    with closing(cc.win.open_windows_directory_lease(tmp_path, require_delete_authority=False)) as parent:
        with pytest.raises(cc.ChannelReconnectBlocked, match="commit_unverified"):
            cc._publish(target, parent, payload, revoked_after_rename)
    assert json.loads(target.read_bytes()) == payload


@pytest.mark.parametrize("after_rename", [False, True])
@pytest.mark.skipif(os.name != "nt", reason="actual Windows interrupted commit boundary")
def test_native_owner_loss_never_truncates_a_possible_commit(monkeypatch, tmp_path, after_rename):
    cc, _ = load_owners(monkeypatch)
    target = tmp_path / "binding.json"
    payload = {"token": "INERT", "_channel_id": CHANNEL}
    rename = cc.win._rename_no_replace
    class SimulatedOwnerLoss(BaseException):
        pass
    def interrupted(handle, destination):
        if after_rename:
            rename(handle, destination)
        raise SimulatedOwnerLoss()
    monkeypatch.setattr(cc.win, "_rename_no_replace", interrupted)
    with closing(cc.win.open_windows_directory_lease(tmp_path, require_delete_authority=False)) as parent:
        with pytest.raises(SimulatedOwnerLoss):
            cc._publish(target, parent, payload, lambda: None)
    if after_rename:
        assert json.loads(target.read_bytes()) == payload
    else:
        assert not target.exists()


@pytest.mark.skipif(os.name != "nt", reason="actual Windows inherited-file permission race")
def test_native_broad_new_file_acl_is_held_before_any_credential_write(monkeypatch, tmp_path):
    cc, _ = load_owners(monkeypatch)
    target, shared = tmp_path / "binding.json", tmp_path / "shared.json"
    shared.write_bytes(b'{"token":"INERT_SHARED"}')
    original = shared.read_bytes()
    create, write = cc.win.create_windows_destination_file, cc.os.write
    created, credential_writes = [], []
    def broad_file(path, parent):
        fd = create(path, parent)
        try:
            set_test_acl(path, "WD")
        except BaseException:
            os.close(fd)
            raise
        created.append((path, fd))
        return fd
    def counted_write(fd, value):
        if created and fd == created[0][1]:
            credential_writes.append(len(value))
        return write(fd, value)
    monkeypatch.setattr(cc.win, "create_windows_destination_file", broad_file)
    monkeypatch.setattr(cc.os, "write", counted_write)
    with closing(cc.win.open_windows_directory_lease(tmp_path, require_delete_authority=False)) as parent:
        with pytest.raises(PermissionError):
            cc._publish(target, parent, {"token": "INERT_NEW", "_channel_id": CHANNEL}, lambda: None)
    assert created and credential_writes == []
    assert created[0][0].stat().st_size == 0
    assert not target.exists() and shared.read_bytes() == original


@pytest.mark.skipif(os.name != "nt", reason="actual Windows pre-rename permission race")
def test_native_permission_change_at_final_admit_prevents_rename(monkeypatch, tmp_path):
    cc, _ = load_owners(monkeypatch)
    target, shared = tmp_path / "binding.json", tmp_path / "shared.json"
    shared.write_bytes(b'{"token":"INERT_SHARED"}')
    original = shared.read_bytes()
    changed, renames = [], []
    rename = cc.win._rename_no_replace
    def admit():
        for pending in tmp_path.glob(".channel-*.pending"):
            if pending.stat().st_size and not changed:
                set_test_acl(pending, "WD")
                changed.append(pending)
    def record_rename(*args):
        renames.append(True)
        return rename(*args)
    monkeypatch.setattr(cc.win, "_rename_no_replace", record_rename)
    with closing(cc.win.open_windows_directory_lease(tmp_path, require_delete_authority=False)) as parent:
        with pytest.raises(PermissionError):
            cc._publish(target, parent, {"token": "INERT_NEW", "_channel_id": CHANNEL}, admit)
    assert changed and renames == []
    assert changed[0].stat().st_size == 0
    assert not target.exists() and shared.read_bytes() == original


@pytest.mark.skipif(os.name == "nt", reason="unsupported native host refusal")
def test_non_windows_host_refuses_before_any_credential_read(monkeypatch, tmp_path):
    cc, _ = load_owners(monkeypatch)
    def forbidden(*args, **kwargs):
        raise AssertionError("credential access on unsupported host")
    monkeypatch.setattr(cc, "_file_read", forbidden)
    with pytest.raises(cc.ChannelReconnectBlocked, match="invalid_target"):
        cc.get_isolated_authenticated_service("move2japan", CHANNEL, tmp_path / "isolated.json",
                                               env={}, check_admission=lambda: True)
