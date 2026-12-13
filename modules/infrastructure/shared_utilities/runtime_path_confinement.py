"""Confinement and Windows/POSIX path validation for runtime artifacts."""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path


_WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}
_UNSAFE_RUNTIME_NAMESPACE = re.compile(r"^(?://|/\?\?/|GLOBALROOT/)", re.IGNORECASE)


def validate_runtime_artifact_path(
    path: Path | str,
    *,
    repo_root: Path | str,
    allowed_root: Path | str | None = None,
) -> Path:
    """Resolve a writable artifact path outside source and within its runtime root."""

    raw = str(path or "").strip()
    if not raw or "\x00" in raw or _UNSAFE_RUNTIME_NAMESPACE.match(raw.replace("\\", "/")):
        raise ValueError("runtime_artifact_path_invalid")
    _validate_path_components(raw)

    repo = Path(repo_root).resolve()
    allowed = Path(allowed_root).resolve() if allowed_root else None
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        if allowed is None:
            raise ValueError("runtime_artifact_path_not_absolute")
        candidate = allowed / candidate
    if _contains_link_component(candidate):
        raise ValueError("runtime_artifact_path_link_rejected")
    resolved = candidate.resolve()

    if resolved.parent == resolved:
        raise ValueError("runtime_artifact_path_filesystem_root")
    if _is_relative_to(resolved, repo):
        raise ValueError("runtime_artifact_path_inside_repo")
    if allowed is not None:
        if _is_relative_to(allowed, repo):
            raise ValueError("runtime_artifact_root_inside_repo")
        if _is_relative_to(repo, allowed):
            raise ValueError("runtime_artifact_root_contains_repo")
        if not _is_relative_to(resolved, allowed):
            raise ValueError("runtime_artifact_path_outside_runtime_root")
    return _without_windows_extended_prefix(resolved)


def validate_runtime_root_path(path: Path | str, *, repo_root: Path | str) -> Path:
    """Validate that a runtime root is neither source nor an ancestor of source."""

    return validate_runtime_artifact_path(
        path,
        repo_root=repo_root,
        allowed_root=path,
    )


def _is_relative_to(path: Path, parent: Path) -> bool:
    candidate = Path(
        os.path.normcase(str(_without_windows_extended_prefix(path)))
    )
    root = Path(
        os.path.normcase(str(_without_windows_extended_prefix(parent)))
    )
    return candidate.is_relative_to(root) if os.name == "nt" else (
        candidate.anchor == root.anchor
        and candidate.parts[:len(root.parts)] == root.parts
    )


def _without_windows_extended_prefix(path: Path) -> Path:
    raw = str(path)
    normalized = raw.replace("\\", "/")
    if normalized.startswith("//?/UNC/"):
        return Path("//" + normalized[8:])
    if normalized.startswith("//?/"):
        return Path(normalized[4:])
    return path


def _validate_path_components(raw: str) -> None:
    candidate = Path(raw)
    anchor = candidate.anchor
    for component in candidate.parts:
        if component == anchor:
            continue
        if component.endswith((" ", ".")):
            raise ValueError("runtime_artifact_path_ambiguous_component")
        basename = component.split(".", 1)[0].upper()
        if basename in _WINDOWS_RESERVED_NAMES:
            raise ValueError("runtime_artifact_path_reserved_name")
        if ":" in component:
            raise ValueError("runtime_artifact_path_alternate_stream")


def _contains_link_component(path: Path) -> bool:
    current = Path(path.anchor) if path.is_absolute() else Path()
    for component in path.parts:
        if component == path.anchor:
            continue
        current = current / component
        if not current.exists():
            continue
        metadata = os.lstat(current)
        reparse = bool(
            getattr(metadata, "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        )
        if (
            stat.S_ISLNK(metadata.st_mode)
            or reparse
            or bool(getattr(current, "is_junction", lambda: False)())
        ):
            return True
    return False


def _runtime_open_path(path: Path) -> Path | str:
    if os.name != "nt":
        return path
    raw = os.path.abspath(path)
    if raw.startswith("\\\\?\\"):
        return raw
    if raw.startswith("\\\\"):
        return "\\\\?\\UNC\\" + raw[2:]
    return "\\\\?\\" + raw


def _resolve_runtime_path(path: Path, *, strict: bool) -> Path:
    candidate = Path(_runtime_open_path(path))
    return _without_windows_extended_prefix(candidate.resolve(strict=strict))


__all__ = [
    "validate_runtime_artifact_path",
    "validate_runtime_root_path",
]
