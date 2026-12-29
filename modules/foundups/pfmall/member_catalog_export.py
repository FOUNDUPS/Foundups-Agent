#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Member Mall catalog exporter — generates public/member/mall-catalog.json
from canonical p.fMALL manifest/tile truth + presentation overrides.

Usage:
    python -m modules.foundups.pfmall.member_catalog_export

This replaces hand-maintained catalog duplication with a single
generated artifact. The Firebase Mall remains static-hostable;
it just consumes a generated file instead of a hand-edited one.
"""

import argparse
import copy
import hashlib
import json
import logging
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from modules.foundups.pfmall.api import get_default_shell, list_foundups, reset_default_shell
from modules.foundups.pfmall.fractal_tile_graph import (
    PRIVATE_METADATA_ONLY_PATHS,
    _FORBIDDEN_LEAK_RE,
    _PUBLIC_FORBIDDEN_SUBSTRINGS,
    build_repo_fractal_tile_graph,
    project_public_tile_graph,
    validate_tile_graph,
)
from modules.foundups.pfmall.member_presentation import get_presentation
from modules.foundups.public_catalog_projector.src.projector import (
    MEMBER_LISTINGS,
    has_public_visibility,
)

logger = logging.getLogger("pfmall_export")

_REPO_ROOT = Path(__file__).resolve().parents[3]
_MODULE_PROJECTIONS_DIR = Path(__file__).resolve().parent / "projections"
DEFAULT_OUTPUT_PATH = _REPO_ROOT / "public" / "member" / "mall-catalog.json"
DEFAULT_REGISTRY_PATH = _REPO_ROOT / "modules" / "foundups" / "foundup_registry.json"
DEFAULT_FRACTAL_GRAPH_OUTPUT_PATH = _MODULE_PROJECTIONS_DIR / "fractal_tile_graph.public.json"
DEFAULT_FRACTAL_SOURCE_FILES_OUTPUT_PATH = _MODULE_PROJECTIONS_DIR / "fractal_source_files.public.json"
SOURCE_FILE_INDEX_SCHEMA_VERSION = "fractal_source_file_index.v1"


def _assert_outside_public_root(
    output_path: Path,
    label: str,
    repo_root: Optional[Path] = None,
) -> Path:
    """Resolve *output_path* and refuse any destination inside static ``public/``."""
    resolved_out = Path(output_path).resolve()
    roots = [(_REPO_ROOT / "public").resolve()]
    if repo_root is not None:
        candidate = Path(repo_root).resolve() / "public"
        if candidate not in roots:
            roots.append(candidate)
    for public_root in roots:
        if resolved_out == public_root or public_root in resolved_out.parents:
            raise ValueError(f"Refusing to write {label} inside public web root: {resolved_out}")
    return resolved_out

# Explicit owner_node_id -> tile_id bridge for census nodes as defense-in-depth
# alongside tile metadata.registry_verification.registry_id.
_OWNER_NODE_TILE_FALLBACKS: Dict[str, str] = {
    "ext_repo:foundups.github.io": "tile:mockup:foundups_github_io",
    "harness:ai_gateway_lego_benchmark_2c936f78c": "tile:harness:lego_scaffolding_protocol",
    "harness:ai_gateway_model_benchmarks": "tile:harness:model_combination_benchmark",
}

# Fields from the tile that the member Mall consumes.
_TILE_FIELDS = [
    "foundup_id",
    "name",
    "tagline",
    "description",
    "category",
    "tier",
    "lifecycle_stage",
    "launch_readiness",
    "token_symbol",
    "routing_prefix",
]


def _load_registry_by_id(
    registry_path: Path = DEFAULT_REGISTRY_PATH,
) -> Dict[str, Dict[str, Any]]:
    """Load canonical FoundUp registry entities keyed by ``foundup_id``."""
    data = json.loads(Path(registry_path).read_text(encoding="utf-8"))
    by_id = {}
    for entity in data.get("entities", []):
        fid = entity.get("foundup_id") if isinstance(entity, Mapping) else None
        if not isinstance(fid, str) or not re.fullmatch(r"[a-z0-9_]+", fid) or fid in by_id:
            raise ValueError("Invalid or duplicate canonical member catalog ID")
        by_id[fid] = entity
    return by_id


def is_legacy_mall_eligible(
    foundup_id: str,
    registry_by_id: Mapping[str, Mapping[str, Any]],
) -> bool:
    """Return True iff *foundup_id* is registered and eligible for legacy mall-catalog.json."""
    entry = registry_by_id.get(foundup_id)
    return (
        isinstance(entry, Mapping)
        and entry.get("foundup_id") == foundup_id
        and has_public_visibility(entry)
        and entry["mall_entry_status"] in MEMBER_LISTINGS
    )


def build_mall_catalog(
    shell=None,
    registry_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Build the member Mall catalog from canonical pfmall truth + registry eligibility.

    Preserves internal manifest discovery via ``list_foundups(shell=shell)`` while
    filtering ``public/member/mall-catalog.json`` to registered entities whose
    decision fields are valid and explicitly allow both discovery and member listing.
    """
    registry_by_id = _load_registry_by_id(registry_path or DEFAULT_REGISTRY_PATH)
    tiles = list_foundups(shell=shell)
    catalog = []
    for tile in tiles:
        foundup_id = tile["foundup_id"]
        if not is_legacy_mall_eligible(foundup_id, registry_by_id):
            continue
        entry: Dict[str, Any] = {}
        for field in _TILE_FIELDS:
            entry[field] = tile.get(field, "")
        # Merge presentation overrides
        presentation = get_presentation(foundup_id)
        entry.update(presentation)
        catalog.append(entry)
    return catalog


def export_mall_catalog(
    output_path: Path = DEFAULT_OUTPUT_PATH,
    shell=None,
    registry_path: Optional[Path] = None,
) -> Path:
    """Generate and write mall-catalog.json.

    Args:
        output_path: Where to write the JSON file.
        shell: Optional PfmallShell instance (uses default if None).
        registry_path: Optional FoundUp registry JSON path for eligibility checks.

    Returns:
        Path to the written file.
    """
    catalog = build_mall_catalog(shell=shell, registry_path=registry_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)
        f.write("\n")
    logger.info(
        "[PFMALL-EXPORT] Wrote %d entries to %s",
        len(catalog),
        output_path,
    )
    return output_path


def export_fractal_tile_graph(
    output_path: Path = DEFAULT_FRACTAL_GRAPH_OUTPUT_PATH,
    store: Optional[Any] = None,
    repo_root: Path = _REPO_ROOT,
    compact: bool = True,
) -> Path:
    """Export the leak-free ``public_mall`` Fractal Tile Graph projection.

    Safety guard: refuses destinations inside ``public/`` static hosting root.

    Args:
        output_path: Destination JSON path (defaults to ``modules/foundups/pfmall/projections/fractal_tile_graph.public.json``).
        store: Optional ``TileGraphStore`` providing live accepted edits.
        repo_root: Repository root used when building directly from tracked files.
        compact: Emit single-line compact JSON instead of 2-space indented JSON.

    Returns:
        Path to the written public projection JSON file.
    """
    resolved_out = _assert_outside_public_root(
        output_path, "public_mall fractal graph", repo_root=repo_root
    )
    if store is not None:
        public_graph = store.get_public_graph()
    else:
        architect_graph = build_repo_fractal_tile_graph(repo_root)
        public_graph = project_public_tile_graph(architect_graph)

    errors = validate_tile_graph(public_graph)
    if errors:
        raise ValueError(f"Public fractal tile graph failed validation: {errors[:5]}")

    resolved_out.parent.mkdir(parents=True, exist_ok=True)
    with open(resolved_out, "w", encoding="utf-8") as f:
        if compact:
            json.dump(public_graph, f, separators=(",", ":"), ensure_ascii=False)
        else:
            json.dump(public_graph, f, indent=2, ensure_ascii=False)
        f.write("\n")
    logger.info(
        "[PFMALL-EXPORT] Wrote %d public tiles (etag=%s) to %s",
        public_graph.get("counts", {}).get("total_tiles", 0),
        public_graph.get("public_graph_etag", ""),
        resolved_out,
    )
    if resolved_out == DEFAULT_FRACTAL_GRAPH_OUTPUT_PATH.resolve() and DEFAULT_FRACTAL_SOURCE_FILES_OUTPUT_PATH.is_file():
        src_idx = json.loads(DEFAULT_FRACTAL_SOURCE_FILES_OUTPUT_PATH.read_text(encoding="utf-8"))
        if src_idx.get("git_revision") != public_graph.get("git_revision"):
            src_idx["git_revision"] = public_graph.get("git_revision")
            src_revs = src_idx.setdefault("source_revisions", {})
            graph_src_revs = public_graph.get("source_revisions") or {}
            if isinstance(graph_src_revs, Mapping):
                for key in ("mall_feature_code_revision", "scanner_projector_revision"):
                    if key in graph_src_revs:
                        src_revs[key] = graph_src_revs[key]
            idx_errors = validate_source_file_index(src_idx, public_graph)
            if not idx_errors:
                with open(DEFAULT_FRACTAL_SOURCE_FILES_OUTPUT_PATH, "w", encoding="utf-8") as sf:
                    json.dump(src_idx, sf, separators=(",", ":"), ensure_ascii=False)
                    sf.write("\n")
    return resolved_out


def export_architect_tile_graph(
    output_path: Path,
    store: Optional[Any] = None,
    repo_root: Path = _REPO_ROOT,
) -> Path:
    """Export the full ``012_architect`` Fractal Tile Graph projection to *output_path*.

    Safety guard: refuses destinations inside ``public/`` static hosting root.
    """
    resolved_out = _assert_outside_public_root(
        output_path, "012_architect graph", repo_root=repo_root
    )

    if store is not None:
        architect_graph = store.get_architect_graph()
    else:
        architect_graph = build_repo_fractal_tile_graph(repo_root)

    errors = validate_tile_graph(architect_graph)
    if errors:
        raise ValueError(f"Architect fractal tile graph failed validation: {errors[:5]}")

    resolved_out.parent.mkdir(parents=True, exist_ok=True)
    with open(resolved_out, "w", encoding="utf-8") as f:
        json.dump(architect_graph, f, indent=2, ensure_ascii=False)
        f.write("\n")
    logger.info(
        "[PFMALL-EXPORT] Wrote %d architect tiles (etag=%s) to %s",
        architect_graph.get("counts", {}).get("total_tiles", 0),
        architect_graph.get("graph_etag", ""),
        resolved_out,
    )
    return resolved_out


def build_fractal_source_file_index(
    graph: Dict[str, Any],
    path_accounting_doc: Dict[str, Any],
    *,
    scope: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a scope-isolated, revision-pinned census file index for Fractal Mall tiles.

    Maps each tracked repository path in ``path_accounting_doc`` to its owning
    tile in ``graph`` via ``registry_verification.registry_id`` (preserving
    component-level tile granularity while exposing file-level inspection inside
    each tile's source drawer).

    Gated envelope rule:
      - ``public_mall`` is strictly for the gated member Mall envelope (never
        public unauthenticated HPC video surfaces) and omits all ``RED``,
        ``principal_only``, metadata-only private manuscripts, and forbidden
        restricted paths (e.g. ``pfmall_state_provider.py``).
      - ``012_architect`` includes principal-only tiles and marks private
        manuscripts under ``metadata_only_files`` with no clickable source URL.
    """
    graph_scope = graph.get("scope")
    resolved_scope = scope or graph_scope
    if resolved_scope not in ("public_mall", "012_architect"):
        raise ValueError(f"Unsupported fractal source file index scope: {resolved_scope!r}")
    if graph_scope != resolved_scope:
        raise ValueError(
            f"Scope mismatch: graph.scope={graph_scope!r} does not match requested scope={resolved_scope!r}"
        )

    tiles_map: Dict[str, Dict[str, Any]] = graph.get("tiles", {})
    reg_id_to_tile_id: Dict[str, str] = {}
    tile_id_to_reg_id: Dict[str, str] = {}

    for tid, tile in tiles_map.items():
        if resolved_scope == "public_mall":
            if tile.get("visibility_scope") != "public":
                continue
            if (tile.get("lifecycle") or {}).get("state") == "RED":
                continue
        rv = (tile.get("metadata") or {}).get("registry_verification") or {}
        reg_id = rv.get("registry_id")
        if isinstance(reg_id, str) and reg_id:
            reg_id_to_tile_id[reg_id] = tid
            tile_id_to_reg_id[tid] = reg_id

    for owner_node_id, target_tid in _OWNER_NODE_TILE_FALLBACKS.items():
        tile = tiles_map.get(target_tid)
        if not tile:
            continue
        if resolved_scope == "public_mall":
            if tile.get("visibility_scope") != "public" or (tile.get("lifecycle") or {}).get("state") == "RED":
                continue
        reg_id_to_tile_id.setdefault(owner_node_id, target_tid)
        tile_id_to_reg_id.setdefault(target_tid, owner_node_id)

    files_by_tile: Dict[str, List[str]] = {}
    meta_only_by_tile: Dict[str, List[str]] = {}
    gitlinks_by_tile: Dict[str, List[Dict[str, str]]] = {}

    for row in path_accounting_doc.get("rows", []):
        if row.get("disposition") != "MAPPED":
            continue
        owner_node_id = row.get("owner_node_id")
        if not owner_node_id:
            continue
        tid = reg_id_to_tile_id.get(owner_node_id)
        if not tid:
            continue
        rel_path = str(row.get("path", "")).replace("\\", "/").lstrip("/")
        if not rel_path:
            continue

        if rel_path in PRIVATE_METADATA_ONLY_PATHS:
            if resolved_scope == "012_architect":
                meta_only_by_tile.setdefault(tid, []).append(rel_path)
            continue

        if resolved_scope == "public_mall":
            low = rel_path.lower()
            if any(forbidden.lower() in low for forbidden in _PUBLIC_FORBIDDEN_SUBSTRINGS):
                continue

        if row.get("git_object_type") == "commit" or row.get("git_mode") == "160000":
            gitlinks_by_tile.setdefault(tid, []).append(
                {
                    "path": rel_path,
                    "commit_sha": str(row.get("git_object_sha1") or ""),
                }
            )
            continue

        files_by_tile.setdefault(tid, []).append(rel_path)

    all_owning_tids = sorted(
        set(files_by_tile.keys()) | set(meta_only_by_tile.keys()) | set(gitlinks_by_tile.keys())
    )
    tiles_out: Dict[str, Dict[str, Any]] = {}
    total_mapped_files = 0
    total_metadata_only = 0
    total_gitlinks = 0

    for tid in all_owning_tids:
        reg_id = tile_id_to_reg_id.get(tid, "")
        sorted_files = sorted(set(files_by_tile.get(tid, [])))
        sorted_meta_only = sorted(set(meta_only_by_tile.get(tid, [])))
        sorted_gitlinks = sorted(gitlinks_by_tile.get(tid, []), key=lambda item: item["path"])

        path_prefix = ""
        if (
            reg_id
            and ":" not in reg_id
            and sorted_files
            and all(p.startswith(reg_id.rstrip("/") + "/") for p in sorted_files)
        ):
            path_prefix = reg_id.rstrip("/") + "/"
            compact_files = [p[len(path_prefix) :] for p in sorted_files]
        else:
            compact_files = sorted_files

        entry: Dict[str, Any] = {
            "registry_id": reg_id,
            "path_prefix": path_prefix,
            "file_count": len(compact_files),
            "files": compact_files,
        }
        if sorted_meta_only:
            entry["metadata_only_files"] = sorted_meta_only
        if sorted_gitlinks:
            entry["gitlinks"] = sorted_gitlinks

        tiles_out[tid] = entry
        total_mapped_files += len(compact_files)
        total_metadata_only += len(sorted_meta_only)
        total_gitlinks += len(sorted_gitlinks)

    census_rev = str(path_accounting_doc.get("source_revision") or "")
    git_rev = str(graph.get("git_revision") or "").strip()
    graph_src_revs = graph.get("source_revisions")
    src_revs: Dict[str, Any] = copy.deepcopy(dict(graph_src_revs)) if isinstance(graph_src_revs, Mapping) else {}
    if census_rev:
        src_revs["census_source_revision"] = census_rev
    if git_rev:
        src_revs.setdefault("mall_feature_code_revision", git_rev)
        src_revs.setdefault("scanner_projector_revision", git_rev)

    out_doc: Dict[str, Any] = {
        "schema_version": SOURCE_FILE_INDEX_SCHEMA_VERSION,
        "scope": resolved_scope,
        "access_envelope": "gated_member_mall" if resolved_scope == "public_mall" else "012_architect_local",
        "public_hpc_surface_allowed": False,
        "repository_slug": str(path_accounting_doc.get("repository_slug") or "FOUNDUPS/Foundups-Agent"),
        "source_revision": census_rev,
    }
    if git_rev:
        out_doc["git_revision"] = git_rev
    if src_revs:
        out_doc["source_revisions"] = src_revs
    out_doc["counts"] = {
        "owning_tiles": len(tiles_out),
        "mapped_files": total_mapped_files,
        "metadata_only_files": total_metadata_only,
        "gitlinks": total_gitlinks,
    }
    out_doc["tiles"] = tiles_out
    return out_doc


def validate_source_file_index(
    index_doc: Dict[str, Any],
    graph: Dict[str, Any],
) -> List[str]:
    """Validate a fractal source file index for scope isolation and WSP 71 hygiene."""
    errors: List[str] = []
    if index_doc.get("schema_version") != SOURCE_FILE_INDEX_SCHEMA_VERSION:
        errors.append(f"Invalid schema_version: {index_doc.get('schema_version')!r}")
    scope = index_doc.get("scope")
    if scope not in ("public_mall", "012_architect"):
        errors.append(f"Invalid scope: {scope!r}")
    if scope != graph.get("scope"):
        errors.append(f"Scope mismatch with graph: index={scope!r} graph={graph.get('scope')!r}")
    if index_doc.get("public_hpc_surface_allowed") is not False:
        errors.append("Gated envelope violation: public_hpc_surface_allowed must be false")
    rev = str(index_doc.get("source_revision") or "")
    if len(rev) != 40 or any(ch not in "0123456789abcdef" for ch in rev.lower()):
        errors.append(f"source_revision must be a 40-char commit SHA, got {rev!r}")
    if "git_revision" in index_doc:
        git_rev = index_doc.get("git_revision")
        if not isinstance(git_rev, str) or not git_rev.strip():
            errors.append(f"git_revision must be a non-empty string, got {git_rev!r}")
    if "source_revisions" in index_doc:
        src_revs = index_doc.get("source_revisions")
        if not isinstance(src_revs, Mapping):
            errors.append("source_revisions must be a mapping when present")
        elif src_revs.get("census_source_revision") != rev:
            errors.append(
                f"source_revisions.census_source_revision={src_revs.get('census_source_revision')!r} "
                f"must match source_revision={rev!r}"
            )

    graph_tiles = graph.get("tiles", {})
    index_tiles = index_doc.get("tiles", {})
    if not isinstance(index_tiles, dict):
        errors.append("tiles must be a dict")
        return errors

    for tid, entry in index_tiles.items():
        tile = graph_tiles.get(tid)
        if tile is None:
            errors.append(f"Owning tile missing from graph: {tid}")
            continue
        if scope == "public_mall":
            if tile.get("visibility_scope") != "public":
                errors.append(f"Public leak: principal_only tile in public file index: {tid}")
            if (tile.get("lifecycle") or {}).get("state") == "RED":
                errors.append(f"Public leak: RED tile in public file index: {tid}")
            if entry.get("metadata_only_files"):
                errors.append(f"Public leak: metadata_only_files present on {tid}")

    serialized = json.dumps(index_doc, ensure_ascii=False)
    leak = _FORBIDDEN_LEAK_RE.search(serialized)
    if leak:
        errors.append(f"WSP 71 forbidden path/secret pattern detected: {leak.group(0)!r}")
    if scope == "public_mall":
        low = serialized.lower()
        for forbidden in _PUBLIC_FORBIDDEN_SUBSTRINGS:
            if forbidden.lower() in low:
                errors.append(f"Public projection leak: forbidden substring {forbidden!r} found in file index")
    return errors


def export_public_source_file_index(
    graph: Dict[str, Any],
    path_accounting_doc: Dict[str, Any],
    output_path: Path = DEFAULT_FRACTAL_SOURCE_FILES_OUTPUT_PATH,
) -> Path:
    """Validate and write the gated-member ``public_mall`` source file index strictly outside ``public/``."""
    resolved_out = _assert_outside_public_root(output_path, "public_mall source file index")
    index_doc = build_fractal_source_file_index(graph, path_accounting_doc, scope="public_mall")
    errors = validate_source_file_index(index_doc, graph)
    if errors:
        raise ValueError(f"Public source file index failed validation: {errors[:5]}")
    resolved_out.parent.mkdir(parents=True, exist_ok=True)
    with open(resolved_out, "w", encoding="utf-8") as f:
        json.dump(index_doc, f, separators=(",", ":"), ensure_ascii=False)
        f.write("\n")
    logger.info(
        "[PFMALL-EXPORT] Wrote %d public source files across %d tiles to %s",
        index_doc["counts"]["mapped_files"],
        index_doc["counts"]["owning_tiles"],
        resolved_out,
    )
    return resolved_out


def export_architect_source_file_index(
    graph: Dict[str, Any],
    path_accounting_doc: Dict[str, Any],
    output_path: Path,
) -> Path:
    """Validate and write the ``012_architect`` source file index strictly outside ``public/``."""
    resolved_out = _assert_outside_public_root(output_path, "012_architect source file index")
    index_doc = build_fractal_source_file_index(graph, path_accounting_doc, scope="012_architect")
    errors = validate_source_file_index(index_doc, graph)
    if errors:
        raise ValueError(f"Architect source file index failed validation: {errors[:5]}")
    resolved_out.parent.mkdir(parents=True, exist_ok=True)
    with open(resolved_out, "w", encoding="utf-8") as f:
        json.dump(index_doc, f, separators=(",", ":"), ensure_ascii=False)
        f.write("\n")
    logger.info(
        "[PFMALL-EXPORT] Wrote %d architect source files across %d tiles to %s",
        index_doc["counts"]["mapped_files"],
        index_doc["counts"]["owning_tiles"],
        resolved_out,
    )
    return resolved_out


PUBLIC_DOCS_SCHEMA_VERSION = "pfmall_public_docs_projection.v1"
_PUBLIC_DOCS_APPROVAL_STATUS = "MANIFEST_APPROVED_PUBLIC_GITHUB"
_SHELL_DOCS_APPROVAL_STATUS = "SHELL_ALLOWLIST_APPROVED_PUBLIC_GITHUB"
# The Mall is the shell, not a registered FoundUp. This narrow release allowlist
# is separate from registry visibility and each FoundUp's manifest approval.
# Public GitHub commit:path/blob identities were verified on 2026-12-05.
_ROOT_SHELL_PUBLIC_DOCUMENTATION = {
    "approval_status": _SHELL_DOCS_APPROVAL_STATUS,
    "repository": "FOUNDUPS/Foundups-Agent",
    "pinned_revision": "71225fdb372a7239765631156a4b8aaa5d1c3a87",
    "source_branch": "main",
    "overview": {
        "outcome": "Read the public FoundUps overview, architecture, roadmap and research inventory in the shared Mall Canvas.",
        "solution": "A narrow shell allowlist of exact public GitHub revisions, rendered read-only by the existing shared stage.",
        "pain": "Public repository presence alone must not publish arbitrary registry or team material.",
    },
    "sources": [
        {"doc_id": "mall-readme", "kind": "document", "title": "FoundUps Overview", "source_path": "README.md",
         "pinned_revision": "431505fc1e48df0b328f62737ff3f8bd165d4ae2", "git_blob_sha": "0199a9312ad549f3a315696340ccfc8f6e3f0f12"},
        {"doc_id": "mall-vision", "kind": "document", "title": "FoundUps Vision and Master Architecture", "source_path": "modules/foundups/docs/FOUNDUPS_MASTER_ARCHITECTURE.md",
         "pinned_revision": "431505fc1e48df0b328f62737ff3f8bd165d4ae2", "git_blob_sha": "f91b20a47fe8184e824d85f4e0b161b0aa87d83a"},
        {"doc_id": "mall-roadmap", "kind": "roadmap", "title": "FoundUps System Roadmap", "source_path": "ROADMAP.md",
         "pinned_revision": "f71dc2477e7d55f65600b87ebde1489f78adf98a", "git_blob_sha": "5b66257ba7e05cac89304f8ffcd8aea93d10c704"},
        {"doc_id": "mall-papers-index", "kind": "document", "collection": "papers", "title": "Public Research Papers Inventory", "source_path": "WSP_knowledge/docs/Papers/README.md",
         "pinned_revision": "5bb794d5ad2d81982783d2c1d168ba67e144fd53", "git_blob_sha": "022078298ce3be465ef181e1c86c6e7e02ff7688"},
        {"doc_id": "mall-fractal-paper", "kind": "document", "collection": "papers", "title": "Fractal Tile Elements Architecture", "subtitle": "Public architecture paper; dated implementation claims retain their stated evidence limits", "source_path": "WSP_knowledge/docs/Papers/PFMALL_Fractal_Tile_Elements_Architecture.md",
         "pinned_revision": "fb7a8dedaab9fe7d65af1fa8bd03f335cb40e9a9", "git_blob_sha": "81ad5ebc3f1b7ef066d1a4b4ed46fe57c830de5c"},
    ],
    "missing_sources": [
        {"source_kind": "mall_module_roadmap", "status": "EXCLUDED", "reason": "The module roadmap contains a private source locator and is excluded in full. The public system roadmap is available."},
        {"source_kind": "additional_papers", "status": "NOT_APPROVED", "reason": "This release includes the public research inventory and one architecture paper. It does not approve every linked paper, external repository or nested source for in-app projection."},
    ],
}
_PUBLIC_DOCS_FORBIDDEN_RE = re.compile(
    r"docs\.google\.com/document/d/|Sentinel_[0-9a-f]{16,}|open-research\.json",
    re.IGNORECASE,
)


def _slugify_section_id(heading: str, idx: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")
    return f"sec-{idx}-{slug[:48]}" if slug else f"sec-{idx}"


def _parse_markdown_sections(raw_markdown: str, fallback_heading: str) -> List[Dict[str, str]]:
    """Parse public GitHub markdown into deterministic read-only section anchors."""
    text = raw_markdown.replace("\r\n", "\n").strip()
    # Strip optional YAML frontmatter from SKILL.md without executing anything.
    if text.startswith("---\n"):
        end_fm = text.find("\n---\n", 4)
        if end_fm != -1:
            text = text[end_fm + 5 :].strip()
    lines = text.split("\n")
    sections: List[Dict[str, str]] = []
    current_heading = fallback_heading
    buf: List[str] = []

    def _flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            idx = len(sections) + 1
            sections.append(
                {
                    "section_id": _slugify_section_id(current_heading, idx),
                    "heading": current_heading,
                    "body": body,
                }
            )

    for line in lines:
        m = re.match(r"^#{1,3}\s+(.+?)\s*$", line)
        if m:
            _flush()
            current_heading = m.group(1).strip()
            buf = []
        else:
            buf.append(line)
    _flush()
    if not sections:
        sections.append(
            {
                "section_id": "sec-1-overview",
                "heading": fallback_heading,
                "body": text or "(Empty public source document.)",
            }
        )
    return sections


def _safe_repo_relative_path(repo_root: Path, rel_path: str) -> Path:
    if not isinstance(rel_path, str) or not rel_path.strip() or rel_path.startswith(("/", "\\")):
        raise ValueError(f"Invalid manifest public doc path: {rel_path!r}")
    norm = rel_path.replace("\\", "/")
    if ".." in norm.split("/"):
        raise ValueError(f"Path traversal forbidden in public doc path: {rel_path!r}")
    resolved_root = repo_root.resolve()
    raw_candidate = resolved_root / norm
    if raw_candidate.is_symlink():
        raise ValueError(f"Symlink forbidden in public doc path: {rel_path!r}")
    candidate = raw_candidate.resolve()
    if resolved_root not in candidate.parents or not candidate.is_file():
        raise FileNotFoundError(f"Manifest public doc source not found: {rel_path}")
    return candidate


def _is_exact_git_worktree(repo_root: Path) -> bool:
    try:
        top = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-parse", "--show-toplevel"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return bool(top) and Path(top).resolve() == repo_root.resolve()
    except Exception:
        return False


def _read_pinned_git_blob(
    repo_root: Path,
    doc_rev: str,
    norm_rel: str,
    *,
    expected_blob_sha: str = "",
) -> Tuple[bytes, str]:
    """Read immutable Git blob bytes strictly bound to exact *doc_rev*:*norm_rel*.

    Fail-closed:
      - Requires *repo_root* to be an exact Git worktree.
      - Requires a 40-hex commit SHA *doc_rev* present in local Git history (no shallow
        HEAD:path fallback, because HEAD byte equality cannot prove *doc_rev* held *norm_rel*).
      - Requires a regular-file Git blob mode (100644/100755; rejects symlinks/trees).
      - When *expected_blob_sha* is declared, verifies exact 40-hex blob OID equality.
    """
    if not re.fullmatch(r"[0-9a-f]{40}", doc_rev):
        raise ValueError(f"Public doc source requires a 40-hex pinned_revision: {norm_rel!r}")
    if expected_blob_sha and not re.fullmatch(r"[0-9a-f]{40}", expected_blob_sha):
        raise ValueError(f"Invalid git_blob_sha for public doc source: {norm_rel!r}")
    if not _is_exact_git_worktree(repo_root):
        raise ValueError(f"Git repository required to verify pinned Git object for {norm_rel!r}")

    commit_present = (
        subprocess.run(
            ["git", "-C", str(repo_root), "cat-file", "-e", f"{doc_rev}^{{commit}}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
    )
    if not commit_present:
        shallow = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--is-shallow-repository"],
            text=True,
            capture_output=True,
            check=False,
        )
        if shallow.returncode == 0 and shallow.stdout.strip() == "true":
            raise ValueError(
                f"Pinned Git commit {doc_rev} for {norm_rel!r} is unavailable in shallow checkout; "
                "fetch full history (git fetch --unshallow) to verify exact commit:path binding"
            )
        raise ValueError(
            f"Pinned Git commit {doc_rev} for {norm_rel!r} is unavailable in repository; "
            "restore or fetch commit history to verify exact commit:path binding"
        )

    tree_entry = subprocess.run(
        ["git", "-C", str(repo_root), "ls-tree", doc_rev, "--", norm_rel],
        text=True,
        capture_output=True,
        check=False,
    )
    if tree_entry.returncode != 0 or not tree_entry.stdout.strip():
        raise FileNotFoundError(f"Pinned Git object not found: {doc_rev}:{norm_rel}")
    first_line = tree_entry.stdout.splitlines()[0]
    meta_part, _, tree_path = first_line.partition("\t")
    parts = meta_part.split()
    if len(parts) != 3 or parts[0] not in ("100644", "100755") or parts[1] != "blob" or tree_path != norm_rel:
        raise ValueError(f"Pinned Git object is not a regular file blob: {doc_rev}:{norm_rel}")
    blob_oid = parts[2]
    if not re.fullmatch(r"[0-9a-f]{40}", blob_oid):
        raise ValueError(f"Unexpected Git blob OID for {doc_rev}:{norm_rel}")
    if expected_blob_sha and blob_oid != expected_blob_sha:
        raise ValueError(f"Pinned git_blob_sha mismatch for {norm_rel!r}")

    blob_proc = subprocess.run(
        ["git", "-C", str(repo_root), "cat-file", "blob", blob_oid],
        capture_output=True,
        check=False,
    )
    if blob_proc.returncode != 0:
        raise ValueError(f"Unable to read pinned Git blob for {norm_rel!r}")
    return blob_proc.stdout, blob_oid


def _resolve_pinned_git_revision(repo_root: Path, fallback_ref: str) -> str:
    try:
        sha = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if re.fullmatch(r"[0-9a-f]{40}", sha):
            return sha
    except Exception:
        pass
    return fallback_ref


def build_public_docs_projection(
    foundup_id: str,
    repo_root: Path = _REPO_ROOT,
    registry_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build manifest-approved public GitHub documentation & read-only skills projection.

    Fail-closed: requires BOTH approved registry visibility (not hidden/not_listed)
    AND explicit manifest ``public_documentation.approval_status == MANIFEST_APPROVED_PUBLIC_GITHUB``,
    with every exported source bound to its exact pinned Git blob object and matching the
    working tree (uncommitted or stale-pin edits fail closed). Reading a skill never executes it.
    """
    if not isinstance(foundup_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", foundup_id):
        raise ValueError("Invalid foundup_id")
    if foundup_id == "mall":
        manifest = {"name": "Play FoundUps", "routing_prefix": "/", "entry_url": "/member/"}
        pub_cfg = _ROOT_SHELL_PUBLIC_DOCUMENTATION
    else:
        registry_by_id = _load_registry_by_id(registry_path or (repo_root / "modules" / "foundups" / "foundup_registry.json"))
        if not is_legacy_mall_eligible(foundup_id, registry_by_id):
            raise PermissionError(f"FoundUp {foundup_id!r} is not approved for public Mall discovery")
        reg_entry = registry_by_id.get(foundup_id) or {}
        target_dir_name = foundup_id
        reg_manifest_rel = str(reg_entry.get("manifest_path") or "").replace("\\", "/")
        mp_match = re.fullmatch(r"modules/foundups/([a-z0-9][a-z0-9_-]{0,63})/foundup_manifest\.json", reg_manifest_rel)
        if mp_match:
            target_dir_name = mp_match.group(1)
        foundups_root = (repo_root / "modules" / "foundups").resolve()
        manifest_path: Optional[Path] = None
        if foundups_root.is_dir():
            for child in foundups_root.iterdir():
                if child.is_dir() and not child.is_symlink() and child.name == target_dir_name:
                    candidate = child / "foundup_manifest.json"
                    if not candidate.is_symlink() and candidate.is_file() and foundups_root in candidate.resolve().parents:
                        manifest_path = candidate
                    break
        if manifest_path is None:
            raise FileNotFoundError(f"Manifest missing for {foundup_id!r}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("foundup_id") and manifest.get("foundup_id") != foundup_id:
            raise ValueError(f"Manifest foundup_id mismatch for {foundup_id!r}")
        pub_cfg = manifest.get("public_documentation")
        if not isinstance(pub_cfg, Mapping) or pub_cfg.get("approval_status") != _PUBLIC_DOCS_APPROVAL_STATUS:
            raise PermissionError(f"Manifest public_documentation approval missing for {foundup_id!r}")

    repository = str(pub_cfg.get("repository") or "FOUNDUPS/Foundups-Agent")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Invalid repository identifier")
    main_baseline = str(pub_cfg.get("main_baseline_revision") or "")
    source_branch = str(pub_cfg.get("source_branch") or "main")
    manifest_rev = str(pub_cfg.get("pinned_revision") or "").strip()
    if re.fullmatch(r"[0-9a-f]{40}", manifest_rev):
        pinned_rev = manifest_rev
    elif re.fullmatch(r"[0-9a-f]{40}", main_baseline):
        pinned_rev = main_baseline
    else:
        pinned_rev = _resolve_pinned_git_revision(repo_root, source_branch)

    raw_sources = pub_cfg.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise ValueError("Manifest public_documentation.sources must be a non-empty list")

    documents: List[Dict[str, Any]] = []
    for entry in raw_sources:
        if not isinstance(entry, Mapping):
            continue
        doc_id = str(entry.get("doc_id") or "").strip()
        kind = str(entry.get("kind") or "document").strip()
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", doc_id):
            raise ValueError(f"Invalid doc_id: {doc_id!r}")
        if kind not in ("document", "roadmap", "skill", "intake", "implementation"):
            raise ValueError(f"Invalid public doc kind: {kind!r}")
        rel_path = str(entry.get("source_path") or "").strip()
        disk_path = _safe_repo_relative_path(repo_root, rel_path)
        norm_rel = rel_path.replace("\\", "/")
        entry_rev = str(entry.get("pinned_revision") or "").strip()
        doc_rev = entry_rev if entry_rev else pinned_rev
        expected_blob_sha = str(entry.get("git_blob_sha") or "").strip()
        git_bytes, _blob_oid = _read_pinned_git_blob(
            repo_root,
            doc_rev,
            norm_rel,
            expected_blob_sha=expected_blob_sha,
        )
        disk_bytes = disk_path.read_bytes()
        if disk_bytes.replace(b"\r\n", b"\n") != git_bytes.replace(b"\r\n", b"\n"):
            raise ValueError(f"Working-tree source diverges from pinned Git object {doc_rev}:{norm_rel}")
        raw_text = git_bytes.decode("utf-8")
        if _PUBLIC_DOCS_FORBIDDEN_RE.search(raw_text):
            raise ValueError(f"Forbidden private locator detected in public source: {rel_path}")
        content_sha256 = hashlib.sha256(git_bytes).hexdigest()
        sections = _parse_markdown_sections(raw_text, str(entry.get("title") or doc_id))
        documents.append(
            {
                "doc_id": doc_id,
                "foundup_id": foundup_id,
                "kind": kind,
                "collection": "papers" if entry.get("collection") == "papers" else "documents",
                "title": str(entry.get("title") or doc_id),
                "subtitle": str(entry.get("subtitle") or ""),
                "source_path": norm_rel,
                "canonical_github_url": f"https://github.com/{repository}/blob/{doc_rev}/{norm_rel}",
                "pinned_revision": doc_rev,
                "content_sha256": content_sha256,
                "read_only": True,
                "executable_from_reader": False,
                "execution_notice": (
                    "Read-only skill view — reading a skill never executes it."
                    if kind == "skill"
                    else "Manifest-approved public GitHub documentation (read-only)."
                ),
                "sections": sections,
            }
        )

    overview_raw = pub_cfg.get("overview") if isinstance(pub_cfg.get("overview"), Mapping) else {}
    overview = {
        "outcome": str(overview_raw.get("outcome") or ""),
        "solution": str(overview_raw.get("solution") or ""),
        "pain": str(overview_raw.get("pain") or ""),
    }

    missing_sources = []
    for miss in pub_cfg.get("missing_sources") or []:
        if isinstance(miss, Mapping):
            missing_sources.append(
                {
                    "source_kind": str(miss.get("source_kind") or "unknown"),
                    "status": str(miss.get("status") or "MISSING"),
                    "reason": str(miss.get("reason") or ""),
                }
            )

    locked_raw = pub_cfg.get("locked_team_surface") if isinstance(pub_cfg.get("locked_team_surface"), Mapping) else None
    locked_team_surface = None
    if locked_raw:
        locked_team_surface = {
            "tile_id": str(locked_raw.get("tile_id") or f"{foundup_id}_team_surface"),
            "display_label": str(locked_raw.get("display_label") or "Team Workspace"),
            "access_class": "team_role_required",
            "action": "open_team_surface",
            "policy_note": str(
                locked_raw.get("policy_note")
                or "Requires a separately granted FoundUp or site team role. Membership, payment, or BYO compute grants no team access."
            ),
        }

    payload: Dict[str, Any] = {
        "schema_version": PUBLIC_DOCS_SCHEMA_VERSION,
        "foundup_id": foundup_id,
        "display_name": str(manifest.get("name") or foundup_id),
        "routing_prefix": str(manifest.get("routing_prefix") or f"/f/{foundup_id}"),
        "entry_url": str(manifest.get("entry_url") or f"/{foundup_id}/"),
        "approval_status": pub_cfg["approval_status"],
        "scope_kind": "mall_shell" if foundup_id == "mall" else "foundup",
        "repository": repository,
        "main_baseline_revision": main_baseline,
        "source_branch": source_branch,
        "pinned_revision": pinned_rev,
        "overview": overview,
        "documents": documents,
        "missing_sources": missing_sources,
        "locked_team_surface": locked_team_surface,
    }
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    if _PUBLIC_DOCS_FORBIDDEN_RE.search(serialized):
        raise ValueError("Forbidden private reference detected in public docs projection output")
    return payload


def export_public_docs_projection(
    foundup_id: str,
    output_path: Optional[Path] = None,
    repo_root: Path = _REPO_ROOT,
) -> Path:
    """Export manifest-approved public docs projection to public/member/discovery/docs/<id>.public.json."""
    payload = build_public_docs_projection(foundup_id, repo_root=repo_root)
    target = output_path or (repo_root / "public" / "member" / "discovery" / "docs" / f"{foundup_id}.public.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    logger.info("[PFMALL-EXPORT] Wrote %d public docs/skills for %s to %s", len(payload["documents"]), foundup_id, target)
    return target


def main(argv: Optional[List[str]] = None) -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Export p.fMALL member catalogs.")
    parser.add_argument("--fractal-graph", action="store_true", help="Export modules/foundups/pfmall/projections/fractal_tile_graph.public.json")
    parser.add_argument("--architect-output", type=Path, default=None, help="Optional destination outside public/ for 012_architect graph")
    parser.add_argument("--public-docs", type=str, default=None, help="Export manifest-approved public GitHub docs/skills for a foundup_id")
    parser.add_argument("--all", action="store_true", help="Export both mall-catalog.json and modules/foundups/pfmall/projections/fractal_tile_graph.public.json")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.public_docs:
        docs_path = export_public_docs_projection(args.public_docs)
        print(f"Generated {docs_path} ({docs_path.stat().st_size} bytes)")
        if not args.all and not args.fractal_graph and args.architect_output is None:
            return
    if (not args.fractal_graph and args.architect_output is None) or args.all:
        path = export_mall_catalog()
        print(f"Generated {path} ({path.stat().st_size} bytes)")
    if args.fractal_graph or args.all:
        graph_path = export_fractal_tile_graph()
        print(f"Generated {graph_path} ({graph_path.stat().st_size} bytes)")
    if args.architect_output is not None:
        arch_path = export_architect_tile_graph(output_path=args.architect_output)
        print(f"Generated {arch_path} ({arch_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
