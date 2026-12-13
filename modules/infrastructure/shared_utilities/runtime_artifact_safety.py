"""Fail-closed helpers for runtime artifacts and untrusted telemetry text."""

from __future__ import annotations

import os
import stat
import sys
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import Callable, Iterator

from .runtime_operation_locking import (
    exclusive_runtime_lock as _exclusive_lock,
    validated_lock_timeout as _validated_lock_timeout,
    windows_runtime_mutex_name as _windows_runtime_mutex_name,
)
from .runtime_path_confinement import (
    _UNSAFE_RUNTIME_NAMESPACE,
    _contains_link_component,
    _is_relative_to,
    _resolve_runtime_path,
    _runtime_open_path,
    _validate_path_components,
    _without_windows_extended_prefix,
    validate_runtime_artifact_path,
    validate_runtime_root_path,
)
from .runtime_text_redaction import (
    RuntimeTextRedaction,
    _contains_secret_shape,
    redact_runtime_text,
    redact_runtime_value,
)


def _prepare_runtime_target(
    path: Path | str,
    *,
    repo_root: Path | str,
    allowed_root: Path | str | None,
    dir_mode: int | None = None,
) -> Path:
    target = validate_runtime_artifact_path(
        path, repo_root=repo_root, allowed_root=allowed_root,
    )
    if dir_mode is None:
        target.parent.mkdir(parents=True, exist_ok=True)
    else:
        target.parent.mkdir(mode=dir_mode, parents=True, exist_ok=True)
    return validate_runtime_artifact_path(
        target, repo_root=repo_root, allowed_root=allowed_root,
    )


def _write_descriptor_bytes(
    descriptor: int, payload: bytes, error_message: str
) -> None:
    remaining = memoryview(payload)
    while remaining:
        written = os.write(descriptor, remaining)
        if written <= 0:
            raise OSError(error_message)
        remaining = remaining[written:]


def _write_locked_runtime_file(
    path: Path | str,
    *,
    repo_root: Path | str,
    allowed_root: Path | str | None,
    write_action: Callable[[int, os.stat_result], None],
) -> Path:
    target = _prepare_runtime_target(
        path, repo_root=repo_root, allowed_root=allowed_root,
    )
    with _exclusive_lock(target):
        target = validate_runtime_artifact_path(
            path, repo_root=repo_root, allowed_root=allowed_root,
        )
        descriptor, created = _open_runtime_file(target)
        final_path: Path | None = None
        opened_stat: os.stat_result | None = None
        cleanup_created = False
        try:
            opened_stat = os.fstat(descriptor)
            _require_private_regular_file(opened_stat)
            final_path = _descriptor_final_path(descriptor)
            _verify_descriptor_path(
                final_path,
                expected=target,
                repo_root=repo_root,
                allowed_root=allowed_root,
            )
            write_action(descriptor, opened_stat)
            os.fsync(descriptor)
        except Exception:
            cleanup_created = created and final_path is not None
            raise
        finally:
            os.close(descriptor)
            if cleanup_created and final_path is not None and opened_stat is not None:
                _remove_created_file(final_path, opened_stat)
    return target


def secure_append_runtime_text(
    path: Path | str,
    text: str,
    *,
    repo_root: Path | str,
    allowed_root: Path | str | None = None,
    validate_existing: Callable[[str], None] | None = None,
    max_existing_bytes: int = 8 * 1024 * 1024,
) -> Path:
    """Append text under a cross-process lock with link and descriptor checks."""

    encoded = text.encode("utf-8")

    def _append(descriptor: int, opened_stat: os.stat_result) -> None:
        if opened_stat.st_size > max_existing_bytes:
            raise ValueError("runtime_artifact_retention_limit_exceeded")
        os.lseek(descriptor, 0, os.SEEK_SET)
        existing = _read_descriptor_text(descriptor, opened_stat.st_size)
        if validate_existing is not None:
            validate_existing(existing)
        os.lseek(descriptor, 0, os.SEEK_END)
        _write_descriptor_bytes(
            descriptor, encoded, "runtime_artifact_append_incomplete",
        )

    return _write_locked_runtime_file(
        path,
        repo_root=repo_root,
        allowed_root=allowed_root,
        write_action=_append,
    )


def secure_replace_runtime_text(
    path: Path | str,
    text: str,
    *,
    repo_root: Path | str,
    allowed_root: Path | str | None = None,
) -> Path:
    """Replace a runtime artifact through a verified file descriptor."""

    encoded = text.encode("utf-8")

    def _replace(descriptor: int, _opened_stat: os.stat_result) -> None:
        os.ftruncate(descriptor, 0)
        os.lseek(descriptor, 0, os.SEEK_SET)
        _write_descriptor_bytes(
            descriptor, encoded, "runtime_artifact_replace_incomplete",
        )

    return _write_locked_runtime_file(
        path,
        repo_root=repo_root,
        allowed_root=allowed_root,
        write_action=_replace,
    )


@contextmanager
def runtime_operation_lock(
    identity: Path | str, *, timeout_seconds: float | None = None
) -> Iterator[None]:
    """Serialize a bounded runtime operation without creating repo lock files."""

    raw = str(identity or "").strip()
    if not raw or len(raw) > 8192 or "\x00" in raw:
        raise ValueError("runtime_operation_lock_identity_invalid")
    timeout = _validated_lock_timeout(timeout_seconds)
    with _exclusive_lock(Path(raw), timeout_seconds=timeout):
        yield


@contextmanager
def _lock_open_descriptor(descriptor: int) -> Iterator[None]:
    os.lseek(descriptor, 0, os.SEEK_SET)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(descriptor, msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            os.lseek(descriptor, 0, os.SEEK_SET)
            msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
        return
    import fcntl

    fcntl.flock(descriptor, fcntl.LOCK_EX)
    try:
        yield
    finally:
        fcntl.flock(descriptor, fcntl.LOCK_UN)


@contextmanager
def confined_runtime_operation_lock(
    path: Path | str,
    *,
    repo_root: Path | str,
    allowed_root: Path | str,
) -> Iterator[None]:
    """Lock one canonical runtime file after confinement and descriptor checks."""

    target = _prepare_runtime_target(
        path, repo_root=repo_root, allowed_root=allowed_root, dir_mode=0o700,
    )
    initialization_lock = _exclusive_lock(target) if os.name == "nt" else nullcontext()
    with initialization_lock:
        descriptor, _ = _open_runtime_file(target)
        try:
            opened_stat = os.fstat(descriptor)
            _require_private_regular_file(opened_stat)
            final_path = _descriptor_final_path(descriptor)
            _verify_descriptor_path(
                final_path,
                expected=target,
                repo_root=repo_root,
                allowed_root=allowed_root,
            )
            if opened_stat.st_size == 0:
                os.write(descriptor, b"\0")
                os.fsync(descriptor)
            with _lock_open_descriptor(descriptor):
                yield
        finally:
            os.close(descriptor)


def secure_read_confined_bytes(
    path: Path | str,
    *,
    allowed_root: Path | str,
    offset: int = 0,
    max_bytes: int = 64 * 1024,
) -> tuple[bytes, int]:
    """Read a source file only after its descriptor proves root confinement."""

    from .runtime_artifact_confined_byte_reader import (
        secure_read_confined_bytes_impl,
    )

    return secure_read_confined_bytes_impl(
        path, allowed_root=allowed_root, offset=offset, max_bytes=max_bytes
    )


def _resolve_confined_read_paths(
    path: Path | str, allowed_root: Path | str, max_bytes: int
) -> tuple[Path, Path, int]:
    raw = str(path or "").strip()
    limit = int(max_bytes)
    if (
        not raw
        or "\x00" in raw
        or _UNSAFE_RUNTIME_NAMESPACE.match(raw.replace("\\", "/"))
        or limit < 0
    ):
        raise ValueError("confined_read_path_invalid")
    root_candidate = Path(os.path.abspath(Path(allowed_root).expanduser()))
    expected_candidate = Path(raw).expanduser()
    if not expected_candidate.is_absolute():
        expected_candidate = root_candidate / expected_candidate
    expected_candidate = Path(os.path.abspath(expected_candidate))
    if not _is_relative_to(expected_candidate, root_candidate):
        raise ValueError("confined_read_path_outside_root")
    if _contains_link_component(root_candidate) or _contains_link_component(
        expected_candidate
    ):
        raise ValueError("confined_read_path_link_rejected")
    root = _without_windows_extended_prefix(root_candidate.resolve(strict=True))
    expected = _without_windows_extended_prefix(
        expected_candidate.resolve(strict=True)
    )
    if not _is_relative_to(expected, root):
        raise ValueError("confined_read_path_outside_root")
    return root, expected, limit


def _descriptor_stability_key(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_size,
        int(getattr(metadata, "st_nlink", 1)),
        int(getattr(metadata, "st_mtime_ns", 0)),
        int(getattr(metadata, "st_ctime_ns", 0)),
    )


def secure_read_confined_text(
    path: Path | str,
    *,
    allowed_root: Path | str,
    max_bytes: int = 8 * 1024 * 1024,
) -> str:
    """Read bounded UTF-8 text from one verified, stable file descriptor."""

    root, expected, limit = _resolve_confined_read_paths(
        path, allowed_root, max_bytes,
    )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(expected, flags)
    try:
        before = os.fstat(descriptor)
        _require_private_regular_file(before)
        if before.st_size > limit:
            raise ValueError("confined_read_size_limit")
        final_path = _descriptor_final_path(descriptor)
        final_resolved = _without_windows_extended_prefix(final_path.resolve(strict=True))
        if not _is_relative_to(final_resolved, root):
            raise ValueError("confined_read_descriptor_outside_root")
        if os.path.normcase(str(final_resolved)) != os.path.normcase(str(expected)):
            raise ValueError("confined_read_descriptor_path_mismatch")
        os.lseek(descriptor, 0, os.SEEK_SET)
        payload = _read_descriptor_text(descriptor, before.st_size)
        after = os.fstat(descriptor)
        if (
            len(payload.encode("utf-8")) != before.st_size
            or _descriptor_stability_key(after) != _descriptor_stability_key(before)
        ):
            raise ValueError("confined_read_target_changed")
        return payload
    finally:
        os.close(descriptor)


def _require_private_regular_file(metadata: os.stat_result) -> None:
    if not stat.S_ISREG(metadata.st_mode):
        raise ValueError("runtime_artifact_target_not_regular")
    if int(getattr(metadata, "st_nlink", 1)) != 1:
        raise ValueError("runtime_artifact_target_link_count")


def _open_runtime_file(path: Path) -> tuple[int, bool]:
    common = os.O_RDWR | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    open_path = _runtime_open_path(path)
    try:
        return os.open(open_path, common), False
    except FileNotFoundError:
        try:
            return os.open(
                open_path,
                common | os.O_CREAT | os.O_EXCL,
                0o600,
            ), True
        except FileExistsError:
            return os.open(open_path, common), False


def _descriptor_final_path(descriptor: int) -> Path:
    if os.name == "nt":
        import ctypes
        import msvcrt
        from ctypes import wintypes

        handle = msvcrt.get_osfhandle(descriptor)
        buffer = ctypes.create_unicode_buffer(32768)
        get_final_path = ctypes.windll.kernel32.GetFinalPathNameByHandleW
        get_final_path.argtypes = [
            wintypes.HANDLE,
            wintypes.LPWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
        ]
        get_final_path.restype = wintypes.DWORD
        length = get_final_path(
            handle,
            buffer,
            len(buffer),
            0,
        )
        if length <= 0 or length >= len(buffer):
            raise OSError("runtime_artifact_final_path_unavailable")
        return _without_windows_extended_prefix(Path(buffer.value))
    return _linux_descriptor_final_path(descriptor)


def _linux_descriptor_final_path(descriptor: int) -> Path:
    if not sys.platform.startswith("linux"):
        raise OSError("runtime_artifact_final_path_unsupported_platform")
    proc_path = Path(f"/proc/self/fd/{descriptor}")
    if proc_path.exists():
        return proc_path.resolve(strict=True)
    raise OSError("runtime_artifact_final_path_unavailable")


def _verify_descriptor_path(
    final_path: Path,
    *,
    expected: Path,
    repo_root: Path | str,
    allowed_root: Path | str | None,
) -> None:
    verified = validate_runtime_artifact_path(
        final_path,
        repo_root=repo_root,
        allowed_root=allowed_root,
    )
    if os.path.normcase(str(verified)) != os.path.normcase(str(expected)):
        raise ValueError("runtime_artifact_descriptor_path_mismatch")


def _read_descriptor_text(descriptor: int, size: int) -> str:
    remaining = max(int(size), 0)
    chunks: list[bytes] = []
    while remaining:
        chunk = os.read(descriptor, min(remaining, 64 * 1024))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks).decode("utf-8")


def _remove_created_file(path: Path, expected: os.stat_result) -> None:
    try:
        open_path = _runtime_open_path(path)
        current = os.stat(open_path, follow_symlinks=False)
        if (current.st_dev, current.st_ino) == (expected.st_dev, expected.st_ino):
            os.unlink(open_path)
    except OSError:
        pass


__all__ = [
    "RuntimeTextRedaction",
    "confined_runtime_operation_lock",
    "redact_runtime_text",
    "redact_runtime_value",
    "runtime_operation_lock",
    "secure_append_runtime_text",
    "secure_read_confined_bytes",
    "secure_read_confined_text",
    "secure_replace_runtime_text",
    "validate_runtime_artifact_path",
    "validate_runtime_root_path",
]
