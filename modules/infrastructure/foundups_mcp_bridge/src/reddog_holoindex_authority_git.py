"""Bounded Git evidence operations for the HoloIndex authority transaction."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Sequence

from .reddog_holoindex_authority_types import GitRunner


_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_MAIN_REF = "refs/heads/main"


def default_git_runner(
    argv: Sequence[str], cwd: Path,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(argv), cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=60, check=False, shell=False,
    )


def run_git(
    runner: GitRunner, root: Path, *args: str,
) -> subprocess.CompletedProcess[str] | None:
    try:
        return runner(("git", *args), root)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def observe_origin_main(runner: GitRunner, root: Path) -> tuple[str, str]:
    """Read the authoritative remote ref without mutating the shared Git store."""

    observed = run_git(
        runner, root, "ls-remote", "--exit-code", "origin", _MAIN_REF,
    )
    if observed is None or observed.returncode != 0:
        return "", "origin_main_observation_failed"
    lines = str(observed.stdout or "").splitlines()
    fields = lines[0].split() if len(lines) == 1 else []
    sha = fields[0].lower() if len(fields) == 2 and fields[1] == _MAIN_REF else ""
    if _SHA_RE.fullmatch(sha) is None:
        return "", "origin_main_observation_invalid"
    return sha, ""


def fetch_origin_main(runner: GitRunner, root: Path) -> tuple[str, str]:
    """Fetch main only after a remote observation proves that it changed."""

    fetched = run_git(runner, root, "fetch", "--quiet", "origin", "main")
    if fetched is None or fetched.returncode != 0:
        return "", "origin_main_fetch_failed"
    resolved = run_git(runner, root, "rev-parse", "FETCH_HEAD")
    sha = str(resolved.stdout or "").strip().lower() if resolved else ""
    if (
        resolved is None
        or resolved.returncode != 0
        or _SHA_RE.fullmatch(sha) is None
    ):
        return "", "origin_main_sha_unproven"
    return sha, ""


def is_ancestor(
    runner: GitRunner, root: Path, ancestor_sha: str, descendant_sha: str,
) -> bool:
    if ancestor_sha == descendant_sha:
        return True
    result = run_git(
        runner, root, "merge-base", "--is-ancestor", ancestor_sha, descendant_sha,
    )
    return result is not None and result.returncode == 0


def common_git_dir(runner: GitRunner, root: Path) -> Path | None:
    result = run_git(
        runner, root, "rev-parse", "--path-format=absolute", "--git-common-dir",
    )
    value = str(result.stdout or "").strip() if result else ""
    if result is None or result.returncode != 0 or not value:
        return None
    path = Path(value)
    return (path if path.is_absolute() else root / path).resolve(strict=False)


__all__ = [
    "common_git_dir",
    "default_git_runner",
    "fetch_origin_main",
    "is_ancestor",
    "observe_origin_main",
    "run_git",
]
