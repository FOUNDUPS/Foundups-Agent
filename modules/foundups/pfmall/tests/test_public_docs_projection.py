"""Pinned public-document export boundaries; synthetic Git worktrees only."""
import copy
import json
import subprocess
from pathlib import Path

import pytest

from modules.foundups.pfmall import member_catalog_export as export


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


@pytest.fixture
def public_source(tmp_path):
    root = tmp_path / "public-fixture"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.name", "Synthetic projection test")
    git(root, "config", "user.email", "projection-test@example.invalid")
    source = root / "README.md"
    source.write_text("# Synthetic public overview\n\nRead only.\n", encoding="utf-8")
    git(root, "add", "README.md")
    git(root, "commit", "-qm", "Synthetic public source")
    revision = git(root, "rev-parse", "HEAD")
    blob = git(root, "rev-parse", "HEAD:README.md")
    config = {
        "approval_status": export._SHELL_DOCS_APPROVAL_STATUS,
        "repository": "FOUNDUPS/Foundups-Agent", "pinned_revision": revision,
        "sources": [{"doc_id": "fixture-overview", "title": "Synthetic overview", "kind": "document",
                     "source_path": "README.md", "pinned_revision": revision, "git_blob_sha": blob}],
    }
    return root, source, config


def test_shell_projection_requires_no_fabricated_foundup_registry(public_source, monkeypatch):
    root, _, config = public_source
    monkeypatch.setattr(export, "_ROOT_SHELL_PUBLIC_DOCUMENTATION", config)
    result = export.build_public_docs_projection("mall", repo_root=root)
    assert result["scope_kind"] == "mall_shell"
    assert result["approval_status"] == export._SHELL_DOCS_APPROVAL_STATUS
    assert not (root / "modules/foundups/foundup_registry.json").exists()
    doc = result["documents"][0]
    assert doc["canonical_github_url"].endswith(f"/{config['pinned_revision']}/README.md")
    assert doc["read_only"] is True and doc["executable_from_reader"] is False


@pytest.mark.parametrize("mutation", ["dirty", "missing_revision", "wrong_blob", "traversal"])
def test_shell_source_identity_fails_closed(public_source, monkeypatch, mutation):
    root, source, config = public_source
    config = copy.deepcopy(config)
    if mutation == "dirty":
        source.write_text("# Uncommitted draft\n", encoding="utf-8")
    elif mutation == "missing_revision":
        config["sources"][0]["pinned_revision"] = "f" * 40
    elif mutation == "wrong_blob":
        config["sources"][0]["git_blob_sha"] = "a" * 40
    else:
        config["sources"][0]["source_path"] = "../README.md"
    monkeypatch.setattr(export, "_ROOT_SHELL_PUBLIC_DOCUMENTATION", config)
    with pytest.raises((ValueError, FileNotFoundError)):
        export.build_public_docs_projection("mall", repo_root=root)


def test_private_locator_fails_before_any_projection_is_emitted(public_source, monkeypatch):
    root, source, config = public_source
    source.write_text("# Synthetic private locator\nhttps://docs.google.com/document/d/synthetic-not-real/edit\n", encoding="utf-8")
    git(root, "add", "README.md")
    git(root, "commit", "-qm", "Synthetic forbidden locator")
    config["sources"][0].update(pinned_revision=git(root, "rev-parse", "HEAD"), git_blob_sha=git(root, "rev-parse", "HEAD:README.md"))
    monkeypatch.setattr(export, "_ROOT_SHELL_PUBLIC_DOCUMENTATION", config)
    with pytest.raises(ValueError, match="Forbidden private locator"):
        export.build_public_docs_projection("mall", repo_root=root)
    assert not (root / "public").exists()


def test_shell_allowlist_does_not_approve_hidden_foundup(public_source, monkeypatch):
    root, _, config = public_source
    monkeypatch.setattr(export, "_ROOT_SHELL_PUBLIC_DOCUMENTATION", config)
    registry = root / "registry.json"
    registry.write_text(json.dumps({"entities": [{"foundup_id": "hidden_fixture", "mall_entry_status": "listed", "public_surface_status": "hidden"}]}), encoding="utf-8")
    with pytest.raises(PermissionError, match="not approved"):
        export.build_public_docs_projection("hidden_fixture", repo_root=root, registry_path=registry)


def test_actual_shell_allowlist_reproduces_served_projection():
    root = Path(__file__).resolve().parents[4]
    result = export.build_public_docs_projection("mall", repo_root=root)
    emitted = json.loads((root / "public/member/discovery/docs/mall.public.json").read_text(encoding="utf-8"))
    assert result == emitted
    assert [d["doc_id"] for d in result["documents"]] == ["mall-readme", "mall-vision", "mall-roadmap", "mall-papers-index", "mall-fractal-paper"]
    assert all(d["source_path"] != "modules/foundups/pfmall/ROADMAP.md" for d in result["documents"])
    assert not export._PUBLIC_DOCS_FORBIDDEN_RE.search(json.dumps(result))
    assert {d["doc_id"] for d in result["documents"] if d["collection"] == "papers"} == {"mall-papers-index", "mall-fractal-paper"}
