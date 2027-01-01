"""Admission checks for a private, finite, channel-specific credential store."""
from __future__ import annotations

import ctypes
import math
import os
from pathlib import Path
import stat
import time


class ChannelStoreBlocked(PermissionError):
    """Contains only a fixed diagnostic code, never credential material."""


def _require(ok: bool, reason: str) -> None:
    if not ok:
        raise ChannelStoreBlocked(reason)


def _plain_path(value: str | Path) -> Path:
    raw = os.fspath(value)
    path = Path(raw)
    _require(bool(raw) and raw == raw.strip() and path.is_absolute(), "store_path")
    _require(not raw.startswith(("\\\\", "//")), "store_network_path")
    _require(not any(p in {".."} or p.endswith((" ", ".")) for p in path.parts[1:]), "store_alias")
    if os.name == "nt":
        _require(not any(":" in p for p in path.parts[1:]), "store_stream")
        drive_type = ctypes.WinDLL("kernel32", use_last_error=True).GetDriveTypeW
        drive_type.argtypes = [ctypes.c_wchar_p]
        drive_type.restype = ctypes.c_uint
        _require(drive_type(path.anchor) == 3, "store_local_drive")
    for candidate in reversed((path, *path.parents)):
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            _require(candidate == path, "store_parent_missing")
            continue
        _require(not stat.S_ISLNK(info.st_mode) and not (
            getattr(info, "st_file_attributes", 0) & 0x400), "store_reparse")
        if candidate == path:
            _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "store_file")
        else:
            _require(stat.S_ISDIR(info.st_mode), "store_directory")
    return path


def _windows_private_acl(path: Path) -> None:
    """Accept only ordinary allow ACEs for this owner, SYSTEM and admins."""
    from ctypes import wintypes as wt

    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    ptr = ctypes.c_void_p
    adv.ConvertSidToStringSidW.argtypes = [ptr, ctypes.POINTER(wt.LPWSTR)]
    adv.ConvertSidToStringSidW.restype = wt.BOOL
    kernel.LocalFree.argtypes = [ptr]
    kernel.LocalFree.restype = ptr

    def sid_text(sid):
        result = wt.LPWSTR()
        _require(bool(adv.ConvertSidToStringSidW(sid, ctypes.byref(result))), "store_sid")
        try:
            return result.value
        finally:
            kernel.LocalFree(ctypes.cast(result, ptr))

    kernel.GetCurrentProcess.restype = wt.HANDLE
    adv.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
    adv.OpenProcessToken.restype = wt.BOOL
    adv.GetTokenInformation.argtypes = [wt.HANDLE, ctypes.c_int, ptr, wt.DWORD, ctypes.POINTER(wt.DWORD)]
    adv.GetTokenInformation.restype = wt.BOOL
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    kernel.CloseHandle.restype = wt.BOOL
    token = wt.HANDLE()
    _require(bool(adv.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token))), "store_owner")
    try:
        needed = wt.DWORD()
        adv.GetTokenInformation(token, 1, None, 0, ctypes.byref(needed))
        _require(0 < needed.value <= 65536, "store_owner")
        data = ctypes.create_string_buffer(needed.value)
        _require(bool(adv.GetTokenInformation(token, 1, data, needed, ctypes.byref(needed))), "store_owner")
        current = sid_text(ctypes.cast(data, ctypes.POINTER(ptr)).contents.value)
    finally:
        kernel.CloseHandle(token)

    owner, dacl, descriptor = ptr(), ptr(), ptr()
    adv.GetNamedSecurityInfoW.argtypes = [wt.LPWSTR, wt.DWORD, wt.DWORD,
        ctypes.POINTER(ptr), ctypes.POINTER(ptr), ctypes.POINTER(ptr), ctypes.POINTER(ptr), ctypes.POINTER(ptr)]
    adv.GetNamedSecurityInfoW.restype = wt.DWORD
    result = adv.GetNamedSecurityInfoW(str(path), 1, 5, ctypes.byref(owner), None,
                                     ctypes.byref(dacl), None, ctypes.byref(descriptor))
    try:
        _require(result == 0, "store_acl_read")
        _require(bool(owner.value) and bool(dacl.value), "store_acl_missing")
        trusted = {current, "S-1-5-18", "S-1-5-32-544"}
        _require(sid_text(owner) in trusted, "store_foreign_owner")
        allowed = trusted | {"S-1-3-0", "S-1-3-4"}

        class AclSize(ctypes.Structure):
            _fields_ = [("count", wt.DWORD), ("used", wt.DWORD), ("free", wt.DWORD)]

        class AceHeader(ctypes.Structure):
            _fields_ = [("kind", wt.BYTE), ("flags", wt.BYTE), ("size", wt.WORD)]

        adv.GetAclInformation.argtypes = [ptr, ptr, wt.DWORD, ctypes.c_int]
        adv.GetAclInformation.restype = wt.BOOL
        adv.GetAce.argtypes = [ptr, wt.DWORD, ctypes.POINTER(ptr)]
        adv.GetAce.restype = wt.BOOL
        size = AclSize()
        _require(bool(adv.GetAclInformation(dacl, ctypes.byref(size), ctypes.sizeof(size), 2)), "store_acl_read")
        _require(0 < size.count <= 256, "store_acl_size")
        for index in range(size.count):
            ace = ptr()
            _require(bool(adv.GetAce(dacl, index, ctypes.byref(ace))), "store_acl_read")
            header = ctypes.cast(ace, ctypes.POINTER(AceHeader)).contents
            if header.kind == 1:  # A deny ACE cannot widen access.
                continue
            _require(header.kind == 0 and header.size >= 12, "store_acl_unsupported")
            mask = wt.DWORD.from_address(ace.value + 4).value
            _require(not mask or sid_text(ptr(ace.value + 8)) in allowed, "store_acl_public")
    finally:
        if descriptor.value:
            kernel.LocalFree(descriptor)


def _private(path: Path) -> None:
    if os.name == "nt":
        _windows_private_acl(path)
    else:
        info = path.stat(follow_symlinks=False)
        _require(info.st_uid == os.getuid() and not (info.st_mode & 0o077), "store_permissions")


def require_private_store_path(path: str | Path) -> bool:
    """Check the actual file and parent permissions without reading its contents."""
    actual = _plain_path(path)
    _private(actual.parent)
    if actual.exists():
        _private(actual)
    return True


def _global_stop() -> bool:
    configured = os.environ.get("YT_AUTOMATION_STOP_FILE", "")
    _require(bool(configured) and Path(configured).is_absolute(), "store_absolute_stop_required")
    from modules.communication.livechat.src.automation_gates import stop_active
    return stop_active("global")


def absolute_auth_environment(env=None, *, host_root=None):
    """Preserve the host's files while making its existing relative paths explicit."""
    source = dict(os.environ if env is None else env)
    root = Path.cwd() if host_root is None else Path(host_root)
    _require(root.is_absolute(), "store_host_root")
    for name, value in source.items():
        if value and name.upper().startswith(("GOOGLE_CLIENT_SECRETS_FILE_", "OAUTH_TOKEN_FILE_")):
            path = Path(value)
            _require(".." not in path.parts, "store_source_path")
            source[name] = str(path if path.is_absolute() else root / path)
    stop = Path(source.get("YT_AUTOMATION_STOP_FILE") or "memory/STOP_YT_AUTOMATION")
    _require(".." not in stop.parts, "store_source_path")
    source["YT_AUTOMATION_STOP_FILE"] = str(stop if stop.is_absolute() else root / stop)
    return source


def make_store_admission(token_path, *, timeout_seconds=60, stop_path=None):
    """Return a finite, repeatable guard; it never creates a directory or file."""
    _require(type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
             and 0 < timeout_seconds <= 300, "store_deadline")
    deadline = time.monotonic() + timeout_seconds
    _require(isinstance(token_path, (str, os.PathLike)), "store_path")
    target = Path(token_path)
    stop = Path(stop_path) if stop_path is not None else None

    def check():
        _require(time.monotonic() < deadline, "store_deadline")
        _require(not _global_stop(), "store_stop")
        _require(stop is None or not os.path.lexists(stop), "store_stop")
        return require_private_store_path(target)

    return check
