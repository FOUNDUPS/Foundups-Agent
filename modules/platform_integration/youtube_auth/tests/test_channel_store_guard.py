"""Store admission contracts. All files and ACL changes belong to pytest temps."""
from __future__ import annotations

import ctypes
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest


def load_owner(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "_s06_store_guard", Path(__file__).parents[1] / "src/channel_store_guard.py"
    )
    owner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(owner)
    return owner


@pytest.fixture
def guard(monkeypatch, tmp_path):
    owner = load_owner(monkeypatch)
    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "global-stop"))
    # These tests isolate routing/metadata/STOP from the separately tested ACL.
    monkeypatch.setattr(owner, "_private", lambda path: None)
    return owner


@pytest.mark.parametrize("timeout", [0, -1, True, False, 301, float("inf"), float("nan"), "60", None])
def test_deadline_must_be_finite_and_bounded(guard, tmp_path, timeout):
    with pytest.raises(guard.ChannelStoreBlocked, match="store_deadline"):
        guard.make_store_admission(tmp_path / "binding.json", timeout_seconds=timeout)


def test_absent_target_guard_is_repeatable_without_creating_files(guard, tmp_path):
    target = tmp_path / "binding.json"
    check = guard.make_store_admission(target)
    assert check() is True and check() is True
    assert not target.exists()


@pytest.mark.parametrize("path", ["relative.json", "", "//server/share/binding.json"])
def test_relative_blank_and_network_paths_are_held(guard, path):
    with pytest.raises(guard.ChannelStoreBlocked):
        guard.make_store_admission(path)()


def test_parent_traversal_and_missing_parent_are_held(guard, tmp_path):
    for target in (tmp_path / ".." / "binding.json", tmp_path / "missing" / "binding.json"):
        with pytest.raises(guard.ChannelStoreBlocked):
            guard.make_store_admission(target)()


@pytest.mark.skipif(os.name != "nt", reason="Windows ADS and trailing alias syntax")
@pytest.mark.parametrize("name", ["binding.json:stream", "binding.json.", "binding.json "])
def test_windows_stream_and_alias_names_are_held(guard, tmp_path, name):
    with pytest.raises(guard.ChannelStoreBlocked):
        guard.make_store_admission(tmp_path / name)()


def test_hardlink_added_after_first_check_is_held(guard, tmp_path):
    target = tmp_path / "binding.json"
    check = guard.make_store_admission(target)
    assert check() is True
    target.write_text("synthetic", encoding="utf-8")
    os.link(target, tmp_path / "alias.json")
    with pytest.raises(guard.ChannelStoreBlocked, match="store_file"):
        check()


def test_reparse_metadata_on_parent_is_held(guard, monkeypatch, tmp_path):
    monkeypatch.setattr(guard, "_global_stop", lambda: False)
    original = Path.lstat
    def lstat(path):
        result = original(path)
        if path == tmp_path:
            return SimpleNamespace(st_mode=result.st_mode, st_nlink=result.st_nlink,
                                   st_file_attributes=0x400)
        return result
    with monkeypatch.context() as local:
        local.setattr(Path, "lstat", lstat)
        with pytest.raises(guard.ChannelStoreBlocked, match="store_reparse"):
            guard.make_store_admission(tmp_path / "binding.json")()


def test_deadline_is_rechecked_without_sleep(guard, monkeypatch, tmp_path):
    now = [100.0]
    monkeypatch.setattr(guard.time, "monotonic", lambda: now[0])
    check = guard.make_store_admission(tmp_path / "binding.json", timeout_seconds=1)
    now[0] = 100.9
    assert check() is True
    now[0] = 101.0
    with pytest.raises(guard.ChannelStoreBlocked, match="store_deadline"):
        check()


@pytest.mark.parametrize("configured", [None, "relative-stop"])
def test_global_stop_requires_explicit_absolute_host_setting(guard, monkeypatch, tmp_path, configured):
    if configured is None:
        monkeypatch.delenv("YT_AUTOMATION_STOP_FILE")
    else:
        monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", configured)
    with pytest.raises(guard.ChannelStoreBlocked, match="store_absolute_stop_required"):
        guard.make_store_admission(tmp_path / "binding.json")()


def test_manual_global_and_task_stops_are_preserved(guard, monkeypatch, tmp_path):
    stop = tmp_path / "global-stop"
    stop.write_text("STOP", encoding="utf-8")
    with pytest.raises(guard.ChannelStoreBlocked, match="store_stop"):
        guard.make_store_admission(tmp_path / "binding.json")()
    assert stop.read_text() == "STOP"
    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "absent-global-stop"))
    task_stop = tmp_path / "task-stop"
    task_stop.write_text("private task hold", encoding="utf-8")
    with pytest.raises(guard.ChannelStoreBlocked, match="store_stop"):
        guard.make_store_admission(tmp_path / "binding.json", stop_path=task_stop)()
    assert task_stop.read_text() == "private task hold"


def test_valid_comment_only_incident_does_not_become_a_global_stop(guard, tmp_path):
    stop = tmp_path / "global-stop"
    incident = {"version": 1, "kind": "comment_reply_quality", "scope": "comments",
                "incident_id": "a" * 32, "reason": "review_rejected", "recorded_at_unix": 1.0}
    stop.write_text(json.dumps(incident), encoding="utf-8")
    before = stop.read_bytes()
    assert guard.make_store_admission(tmp_path / "binding.json")() is True
    assert stop.read_bytes() == before


def test_private_acl_failure_never_admits(guard, monkeypatch, tmp_path):
    def public(path):
        raise guard.ChannelStoreBlocked("store_acl_public")
    monkeypatch.setattr(guard, "_private", public)
    with pytest.raises(guard.ChannelStoreBlocked, match="store_acl_public"):
        guard.make_store_admission(tmp_path / "binding.json")()


def test_absolute_environment_preserves_input_and_process_settings(guard, monkeypatch, tmp_path):
    monkeypatch.setenv("OAUTH_TOKEN_FILE_1", "process-sentinel")
    source = {"GOOGLE_CLIENT_SECRETS_FILE_1": "credentials/client.json",
              "OAUTH_TOKEN_FILE_1": "credentials/token.json", "YOUTUBE_SCOPES": "scope-a scope-b",
              "YT_AUTOMATION_STOP_FILE": "memory/stop", "UNRELATED": "unchanged"}
    before = dict(source)
    actual = guard.absolute_auth_environment(source, host_root=tmp_path)
    assert source == before and actual is not source
    assert actual["GOOGLE_CLIENT_SECRETS_FILE_1"] == str(tmp_path / "credentials/client.json")
    assert actual["OAUTH_TOKEN_FILE_1"] == str(tmp_path / "credentials/token.json")
    assert actual["YT_AUTOMATION_STOP_FILE"] == str(tmp_path / "memory/stop")
    assert actual["YOUTUBE_SCOPES"] == before["YOUTUBE_SCOPES"]
    assert os.environ["OAUTH_TOKEN_FILE_1"] == "process-sentinel"


@pytest.mark.parametrize("key", ["GOOGLE_CLIENT_SECRETS_FILE_1", "OAUTH_TOKEN_FILE_10", "YT_AUTOMATION_STOP_FILE"])
def test_environment_normalization_rejects_traversal(guard, tmp_path, key):
    with pytest.raises(guard.ChannelStoreBlocked, match="store_source_path"):
        guard.absolute_auth_environment({key: "../outside"}, host_root=tmp_path)


def test_environment_normalization_rejects_relative_host_root(guard):
    with pytest.raises(guard.ChannelStoreBlocked, match="store_host_root"):
        guard.absolute_auth_environment({}, host_root="relative")


def _set_owned_test_acl(test_root, directory, public_sid=None):
    """Change only an immediate pytest-owned file/directory, never a host path."""
    assert directory.parent == test_root and (directory.is_dir() or directory.is_file())
    from ctypes import wintypes as wt
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [wt.LPCWSTR, wt.DWORD,
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wt.DWORD)]
    adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wt.BOOL
    adv.SetFileSecurityW.argtypes = [wt.LPCWSTR, wt.DWORD, ctypes.c_void_p]
    adv.SetFileSecurityW.restype = wt.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    sddl = "D:P(A;OICI;FA;;;OW)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
    if public_sid:
        sddl += f"(A;OICI;FA;;;{public_sid})"
    descriptor = ctypes.c_void_p()
    if not adv.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, ctypes.byref(descriptor), None):
        pytest.skip("host cannot construct test-only DACL")
    try:
        if not adv.SetFileSecurityW(str(directory), 0x80000004, descriptor):
            pytest.skip("host cannot set its own pytest-directory DACL")
    finally:
        kernel.LocalFree(descriptor)


@pytest.mark.skipif(os.name != "nt", reason="actual Windows private DACL")
def test_native_owner_only_directory_admits_and_public_ace_is_held(monkeypatch, tmp_path):
    owner = load_owner(monkeypatch)
    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "stop"))
    directory = tmp_path / "private-store"
    directory.mkdir()
    _set_owned_test_acl(tmp_path, directory)
    check = owner.make_store_admission(directory / "binding.json")
    assert check() is True
    _set_owned_test_acl(tmp_path, directory, "WD")
    with pytest.raises(owner.ChannelStoreBlocked, match="store_acl_public"):
        check()


@pytest.mark.skipif(os.name == "nt", reason="actual POSIX permission contract")
def test_native_posix_mode_changes_are_held(monkeypatch, tmp_path):
    owner = load_owner(monkeypatch)
    monkeypatch.setenv("YT_AUTOMATION_STOP_FILE", str(tmp_path / "stop"))
    directory = tmp_path / "private-store"
    directory.mkdir(mode=0o700)
    check = owner.make_store_admission(directory / "binding.json")
    assert check() is True
    directory.chmod(0o755)
    with pytest.raises(owner.ChannelStoreBlocked, match="store_permissions"):
        check()
