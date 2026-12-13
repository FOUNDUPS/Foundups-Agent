#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Canonical FoundUp Score Overlay, Roster Reconciliation, and Safe Export.

Implements the FUP-SCORE-AUDIT-20261211 score contract:
- WSP 15 MPS remains work priority; the Ecosystem four-factor FoundUp scope
  rubric is an explicit draft (not default policy); CABR and F-stage remain
  strictly separate advisory dimensions.
- Versioned, assessable records preserve stable IDs, parent/child edges,
  explicit eligibility, reviewer, as-of date, status, and evidence scope.
- Unknown, unreviewed, and stale records stay strictly distinct from 0.
- Private evidence, held entries (e.g. trade, private_hold), and
  unpublished/registry-only entries never export into public artifacts or
  simulator overlays.
- Score overlays are strictly advisory: zero class promotion, token
  issuance, or access grants are derived from score alone.

WSP Compliance:
  WSP 11  : Typed contract boundary
  WSP 15  : Module prioritization scoring separation
  WSP 71  : Secret/private-evidence boundary (fail-closed public export)
  WSP 72  : Module independence
  WSP 109 : FoundUp onboarding intake eligibility alignment
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union


SCHEMA_VERSION = "1.0.0"
RUBRIC_VERSION = "ecosystem_scope_4factor_draft_v1"
SCOPE_FACTORS: Tuple[str, ...] = (
    "scope_clarity",
    "ecosystem_fit",
    "build_readiness",
    "evidence_strength",
)

VALID_ELIGIBILITIES = frozenset({
    "public_catalog",
    "member_catalog",
    "registry_only",
    "private_hold",
})
PUBLIC_ELIGIBILITIES = frozenset({"public_catalog", "member_catalog"})

VALID_SCORE_STATUSES = frozenset({"assessed", "unreviewed", "stale", "unknown"})
VALID_EVIDENCE_SCOPES = frozenset({"public_safe", "member_only", "private_only"})

DEFAULT_SCORE_CATALOG_PATH = Path("modules/foundups/pfmall/foundup_score_catalog.json")
DEFAULT_PUBLIC_SCORES_PATH = Path("public/member/discovery/foundup-scores.json")

# Known explicit manual aliases across Kitchen Menu, Member Mall, and GitHub Registry.
DEFAULT_EXPLICIT_ALIASES: Dict[str, str] = {
    "antifafm": "antifafm_001",
    "science_swarm": "science_swarm_hub",
    "cc-chicken": "cc_chicken",
    "storytime": "kids_episodes",
}

DEFAULT_PARENT_EDGES: Dict[str, str] = {
    "sumophonics": "eduit",
    "yumori-me": "esingularity_001",
    "oversight": "voteballots",
    "storytime": "eduit",
    "hentai-toys": "openip",
}


def _parse_iso_date(raw: Optional[str]) -> Optional[date]:
    if not raw or not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None


def _display_status_label(status: str, assessed_inputs: Optional[Mapping[str, Any]]) -> str:
    if status == "assessed":
        total = assessed_inputs.get("total") if isinstance(assessed_inputs, Mapping) else None
        if isinstance(total, (int, float)) and not isinstance(total, bool):
            formatted = int(total) if float(total).is_integer() else round(float(total), 2)
            return f"Assessed ({formatted})"
        return "Assessed"
    if status == "unreviewed":
        return "Unreviewed"
    if status == "stale":
        return "Stale"
    return "Unknown"


def _validate_assessed_inputs(
    assessed_inputs: Mapping[str, Any],
) -> Dict[str, float]:
    if not isinstance(assessed_inputs, Mapping):
        raise ValueError("assessed_inputs must be a mapping when provided")
    cleaned: Dict[str, float] = {}
    factor_sum = 0.0
    for factor in SCOPE_FACTORS:
        if factor not in assessed_inputs:
            raise ValueError(f"assessed_inputs missing required factor: {factor}")
        value = assessed_inputs[factor]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"assessed_inputs[{factor}] must be numeric")
        num = float(value)
        if num < 0.0 or num > 5.0:
            raise ValueError(f"assessed_inputs[{factor}] must be between 0 and 5")
        cleaned[factor] = int(num) if num.is_integer() else round(num, 4)
        factor_sum += num

    if "total" not in assessed_inputs:
        raise ValueError("assessed_inputs missing required 'total'")
    total = assessed_inputs["total"]
    if isinstance(total, bool) or not isinstance(total, (int, float)):
        raise ValueError("assessed_inputs['total'] must be numeric")
    total_num = float(total)
    if abs(total_num - factor_sum) > 1e-6:
        raise ValueError(
            f"assessed_inputs total ({total_num}) does not match 4-factor sum ({factor_sum})"
        )
    cleaned["total"] = int(total_num) if total_num.is_integer() else round(total_num, 4)
    return cleaned


@dataclass(frozen=True)
class FoundUpScoreRecord:
    """Single canonical assessable FoundUp score record."""

    foundup_id: str
    parent_id: Optional[str] = None
    eligibility: str = "registry_only"
    wsp15_mps: Optional[int] = None
    rubric_version: str = RUBRIC_VERSION
    scope_rubric: Optional[Dict[str, Any]] = None
    assessed_inputs: Optional[Dict[str, float]] = None
    cabr_score: Optional[float] = None
    f_stage: Optional[str] = None
    reviewer: Optional[str] = None
    as_of: Optional[str] = None
    ttl_days: int = 30
    status: str = "unreviewed"
    evidence_scope: str = "public_safe"
    aliases: Tuple[str, ...] = ()
    summary_note: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.foundup_id, str) or not self.foundup_id.strip():
            raise ValueError("foundup_id must be a non-empty string")
        if self.parent_id is not None and (
            not isinstance(self.parent_id, str) or not self.parent_id.strip()
        ):
            raise ValueError("parent_id must be a non-empty string or None")
        if self.eligibility not in VALID_ELIGIBILITIES:
            raise ValueError(f"Invalid eligibility: {self.eligibility!r}")
        if self.status not in VALID_SCORE_STATUSES:
            raise ValueError(f"Invalid score status: {self.status!r}")
        if self.evidence_scope not in VALID_EVIDENCE_SCOPES:
            raise ValueError(f"Invalid evidence_scope: {self.evidence_scope!r}")
        if self.wsp15_mps is not None:
            if isinstance(self.wsp15_mps, bool) or not isinstance(self.wsp15_mps, int):
                raise ValueError("wsp15_mps must be an integer or None")
            if self.wsp15_mps < 0:
                raise ValueError("wsp15_mps must be non-negative")
        if self.cabr_score is not None:
            if isinstance(self.cabr_score, bool) or not isinstance(
                self.cabr_score, (int, float)
            ):
                raise ValueError("cabr_score must be numeric or None")
            if float(self.cabr_score) < 0.0 or float(self.cabr_score) > 1.0:
                raise ValueError("cabr_score must be between 0.0 and 1.0")
        if isinstance(self.ttl_days, bool) or not isinstance(self.ttl_days, int) or self.ttl_days < 0:
            raise ValueError("ttl_days must be a non-negative integer")

        if self.status in ("unreviewed", "unknown"):
            if self.assessed_inputs is not None:
                raise ValueError(
                    f"assessed_inputs must be None when status is {self.status!r}"
                )
        elif self.status == "assessed":
            if self.assessed_inputs is None:
                raise ValueError("assessed_inputs is required when status == 'assessed'")
            validated = _validate_assessed_inputs(self.assessed_inputs)
            object.__setattr__(self, "assessed_inputs", validated)
            if not self.reviewer or not isinstance(self.reviewer, str) or not self.reviewer.strip():
                raise ValueError("reviewer is required when status == 'assessed'")
            if _parse_iso_date(self.as_of) is None:
                raise ValueError("valid ISO as_of date is required when status == 'assessed'")
        elif self.status == "stale" and self.assessed_inputs is not None:
            validated = _validate_assessed_inputs(self.assessed_inputs)
            object.__setattr__(self, "assessed_inputs", validated)

        if self.scope_rubric is not None and not isinstance(self.scope_rubric, dict):
            raise ValueError("scope_rubric must be a mapping or None")

    def effective_status(self, reference_date: Optional[str] = None) -> str:
        """Evaluate status, promoting expired 'assessed' records to 'stale'."""
        if self.status != "assessed":
            return self.status
        if reference_date is None:
            return self.status
        ref_dt = _parse_iso_date(reference_date)
        as_of_dt = _parse_iso_date(self.as_of)
        if ref_dt is None or as_of_dt is None:
            return "stale"
        if (ref_dt - as_of_dt).days > self.ttl_days:
            return "stale"
        return "assessed"

    def is_public_safe(self) -> bool:
        """Fail-closed eligibility + evidence-scope gate for public/simulator export."""
        return (
            self.eligibility in PUBLIC_ELIGIBILITIES
            and self.evidence_scope == "public_safe"
        )

    def to_dict(self, reference_date: Optional[str] = None) -> Dict[str, Any]:
        eff_status = self.effective_status(reference_date)
        rubric_meta = dict(self.scope_rubric) if self.scope_rubric is not None else {
            "rubric_id": "ecosystem_scope_4factor",
            "version": self.rubric_version,
            "is_draft": True,
            "is_default_policy": False,
        }
        return {
            "foundup_id": self.foundup_id,
            "parent_id": self.parent_id,
            "eligibility": self.eligibility,
            "wsp15_mps": self.wsp15_mps,
            "rubric_version": self.rubric_version,
            "scope_rubric": rubric_meta,
            "assessed_inputs": dict(self.assessed_inputs) if self.assessed_inputs is not None else None,
            "cabr_score": float(self.cabr_score) if self.cabr_score is not None else None,
            "f_stage": self.f_stage,
            "reviewer": self.reviewer,
            "as_of": self.as_of,
            "ttl_days": self.ttl_days,
            "status": eff_status,
            "display_status": _display_status_label(eff_status, self.assessed_inputs),
            "evidence_scope": self.evidence_scope,
            "aliases": list(self.aliases),
            "summary_note": self.summary_note,
            "advisory_only": True,
            "grants_promotion": False,
            "grants_token_or_access": False,
        }

    def to_public_dict(self, reference_date: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Export reviewed public-safe view only; returns None fail-closed otherwise."""
        if not self.is_public_safe():
            return None
        payload = self.to_dict(reference_date=reference_date)
        # Ensure private-note separation never leaks non-public fields.
        payload["evidence_scope"] = "public_safe"
        return payload

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "FoundUpScoreRecord":
        if not isinstance(raw, Mapping):
            raise ValueError("Score record must be a JSON object")
        aliases_raw = raw.get("aliases") or ()
        if not isinstance(aliases_raw, (list, tuple)):
            raise ValueError("aliases must be a list")
        aliases = tuple(str(a) for a in aliases_raw if isinstance(a, str) and a.strip())
        return cls(
            foundup_id=raw.get("foundup_id", ""),
            parent_id=raw.get("parent_id"),
            eligibility=raw.get("eligibility", "registry_only"),
            wsp15_mps=raw.get("wsp15_mps"),
            rubric_version=raw.get("rubric_version") or RUBRIC_VERSION,
            scope_rubric=dict(raw["scope_rubric"]) if isinstance(raw.get("scope_rubric"), Mapping) else None,
            assessed_inputs=dict(raw["assessed_inputs"]) if isinstance(raw.get("assessed_inputs"), Mapping) else raw.get("assessed_inputs"),
            cabr_score=raw.get("cabr_score"),
            f_stage=raw.get("f_stage"),
            reviewer=raw.get("reviewer"),
            as_of=raw.get("as_of"),
            ttl_days=raw.get("ttl_days", 30) if raw.get("ttl_days") is not None else 30,
            status=raw.get("status", "unreviewed"),
            evidence_scope=raw.get("evidence_scope", "public_safe"),
            aliases=aliases,
            summary_note=str(raw.get("summary_note") or ""),
        )


def unknown_score_view(foundup_id: str) -> Dict[str, Any]:
    """Explicit unknown score overlay — strictly distinct from numeric 0."""
    return {
        "foundup_id": foundup_id,
        "parent_id": None,
        "eligibility": "unknown",
        "wsp15_mps": None,
        "rubric_version": RUBRIC_VERSION,
        "scope_rubric": {
            "rubric_id": "ecosystem_scope_4factor",
            "version": RUBRIC_VERSION,
            "is_draft": True,
            "is_default_policy": False,
        },
        "assessed_inputs": None,
        "cabr_score": None,
        "f_stage": None,
        "reviewer": None,
        "as_of": None,
        "ttl_days": 30,
        "status": "unknown",
        "display_status": "Unknown",
        "evidence_scope": "public_safe",
        "aliases": [],
        "summary_note": "",
        "advisory_only": True,
        "grants_promotion": False,
        "grants_token_or_access": False,
    }


@dataclass
class FoundUpScoreCatalog:
    """Versioned collection of canonical FoundUp score records."""

    schema_version: str = SCHEMA_VERSION
    rubric_version: str = RUBRIC_VERSION
    as_of: str = ""
    records: Tuple[FoundUpScoreRecord, ...] = ()
    _by_id: Dict[str, FoundUpScoreRecord] = field(default_factory=dict, init=False, repr=False)
    _alias_to_id: Dict[str, str] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        by_id: Dict[str, FoundUpScoreRecord] = {}
        alias_to_id: Dict[str, str] = {}
        for rec in self.records:
            if rec.foundup_id in by_id:
                raise ValueError(f"Duplicate foundup_id in score catalog: {rec.foundup_id}")
            by_id[rec.foundup_id] = rec
        for rec in self.records:
            for alias in rec.aliases:
                if alias in by_id and alias != rec.foundup_id:
                    raise ValueError(
                        f"Alias {alias!r} on {rec.foundup_id!r} collides with canonical foundup_id"
                    )
                if alias in alias_to_id and alias_to_id[alias] != rec.foundup_id:
                    raise ValueError(
                        f"Duplicate alias {alias!r} maps to both {alias_to_id[alias]!r} and {rec.foundup_id!r}"
                    )
                alias_to_id[alias] = rec.foundup_id
        self._by_id = by_id
        self._alias_to_id = alias_to_id

    def resolve_id(self, foundup_id: str) -> str:
        if foundup_id in self._by_id:
            return foundup_id
        return self._alias_to_id.get(foundup_id, foundup_id)

    def get(self, foundup_id: str) -> Optional[FoundUpScoreRecord]:
        if not foundup_id:
            return None
        canonical = self.resolve_id(foundup_id)
        return self._by_id.get(canonical)

    def get_public_safe(
        self,
        foundup_id: str,
        reference_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Return safe overlay view or explicit unknown record (never private/held)."""
        rec = self.get(foundup_id)
        if rec is None:
            return unknown_score_view(foundup_id)
        exported = rec.to_public_dict(reference_date=reference_date)
        if exported is None:
            return unknown_score_view(foundup_id)
        return exported

    def export_public_safe_view(
        self,
        reference_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Export public-safe catalog view (for GitHub/simulator/member UI)."""
        safe_records: List[Dict[str, Any]] = []
        scores_by_id: Dict[str, Dict[str, Any]] = {}
        excluded_ids: List[str] = []
        for rec in self.records:
            exported = rec.to_public_dict(reference_date=reference_date)
            if exported is None:
                excluded_ids.append(rec.foundup_id)
                continue
            safe_records.append(exported)
            scores_by_id[rec.foundup_id] = exported

        return {
            "schema_version": self.schema_version,
            "rubric_version": self.rubric_version,
            "as_of": reference_date or self.as_of,
            "policy_note": (
                "WSP 15 MPS remains work priority; Ecosystem 4-factor scope rubric "
                "is a draft (not default policy); CABR and F-stage remain separate. "
                "Advisory only — grants no class promotion, token, or access."
            ),
            "record_count": len(safe_records),
            "excluded_non_public_count": len(excluded_ids),
            "scores": scores_by_id,
            "records": safe_records,
        }

    def to_dict(self, reference_date: Optional[str] = None) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "rubric_version": self.rubric_version,
            "as_of": self.as_of,
            "records": [rec.to_dict(reference_date=reference_date) for rec in self.records],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FoundUpScoreCatalog":
        if not isinstance(data, Mapping):
            raise ValueError("Score catalog JSON must be an object")
        raw_records: Iterable[Mapping[str, Any]]
        if isinstance(data.get("records"), list):
            raw_records = data["records"]
        elif isinstance(data.get("scores"), Mapping):
            raw_records = list(data["scores"].values())
        else:
            raise ValueError("Score catalog missing 'records' list or 'scores' mapping")

        records = tuple(FoundUpScoreRecord.from_dict(item) for item in raw_records)
        return cls(
            schema_version=str(data.get("schema_version") or SCHEMA_VERSION),
            rubric_version=str(data.get("rubric_version") or RUBRIC_VERSION),
            as_of=str(data.get("as_of") or ""),
            records=records,
        )

    @classmethod
    def from_json(cls, path: Union[str, Path]) -> "FoundUpScoreCatalog":
        file_path = Path(path)
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        return cls.from_dict(payload)


def load_safe_score_map(
    source: Union[FoundUpScoreCatalog, str, Path],
    reference_date: Optional[str] = None,
) -> Dict[str, Dict[str, Any]]:
    """Load public-safe score map keyed by foundup_id + public aliases."""
    if isinstance(source, FoundUpScoreCatalog):
        catalog = source
    else:
        catalog = FoundUpScoreCatalog.from_json(source)
    exported = catalog.export_public_safe_view(reference_date=reference_date)
    score_map: Dict[str, Dict[str, Any]] = {}
    for fid, entry in exported["scores"].items():
        score_map[fid] = entry
        for alias in entry.get("aliases", ()):
            if alias not in score_map:
                score_map[alias] = entry
    return score_map


# ---------------------------------------------------------------------------
# Kitchen / Registry / Mall / Public Catalog / Simulator Roster Reconciliation
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RosterReconciliationRow:
    canonical_id: str
    kitchen_keys: Tuple[str, ...]
    match_kind: str  # exact | alias | child_only | kitchen_only | registry_only | non_foundup_channel
    parent_id: Optional[str]
    eligibility: str
    in_registry: bool
    in_mall_catalog: bool
    in_public_catalog: bool
    in_simulator: bool
    exclusion_reason: str
    score_status: str


@dataclass(frozen=True)
class RosterReconciliationReport:
    rows: Tuple[RosterReconciliationRow, ...]
    counts: Dict[str, int]
    eligibility_counts: Dict[str, int]
    exclusions: Tuple[RosterReconciliationRow, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "counts": dict(self.counts),
            "eligibility_counts": dict(self.eligibility_counts),
            "exclusions": [
                {
                    "canonical_id": r.canonical_id,
                    "eligibility": r.eligibility,
                    "reason": r.exclusion_reason,
                    "parent_id": r.parent_id,
                }
                for r in self.exclusions
            ],
            "rows": [
                {
                    "canonical_id": r.canonical_id,
                    "kitchen_keys": list(r.kitchen_keys),
                    "match_kind": r.match_kind,
                    "parent_id": r.parent_id,
                    "eligibility": r.eligibility,
                    "in_registry": r.in_registry,
                    "in_mall_catalog": r.in_mall_catalog,
                    "in_public_catalog": r.in_public_catalog,
                    "in_simulator": r.in_simulator,
                    "exclusion_reason": r.exclusion_reason,
                    "score_status": r.score_status,
                }
                for r in self.rows
            ],
        }


def reconcile_foundup_roster(
    *,
    kitchen_rows: Sequence[Mapping[str, Any]],
    registry_entities: Sequence[Mapping[str, Any]],
    mall_catalog_items: Sequence[Mapping[str, Any]],
    public_catalog_entities: Sequence[Mapping[str, Any]],
    simulator_ids: Sequence[str] = (),
    alias_map: Optional[Mapping[str, str]] = None,
    parent_edges: Optional[Mapping[str, str]] = None,
    score_catalog: Optional[FoundUpScoreCatalog] = None,
    reference_date: Optional[str] = None,
) -> RosterReconciliationReport:
    """Reconcile Kitchen roster, Registry, Member Mall, Public Catalog, and Simulator.

    Explains legitimate count differences using stable IDs, explicit aliases,
    parent/child edges, and eligibility categories without forcing numerical
    parity or exposing private/held items in public views.
    """
    aliases = dict(DEFAULT_EXPLICIT_ALIASES)
    if alias_map:
        aliases.update(alias_map)

    parents = dict(DEFAULT_PARENT_EDGES)
    if parent_edges:
        parents.update(parent_edges)

    reg_by_id: Dict[str, Mapping[str, Any]] = {}
    for entity in registry_entities:
        fid = entity.get("foundup_id")
        if not isinstance(fid, str) or not fid.strip():
            raise ValueError("Registry entity missing valid foundup_id")
        if fid in reg_by_id:
            raise ValueError(f"Duplicate foundup_id in registry_entities: {fid}")
        reg_by_id[fid] = entity

    mall_canonical_ids = set()
    non_foundup_channels: Dict[str, Mapping[str, Any]] = {}
    for item in mall_catalog_items:
        cid = item.get("canonical_foundup_id")
        fid = item.get("foundup_id")
        if isinstance(cid, str) and cid.strip():
            mall_canonical_ids.add(aliases.get(cid, cid))
        elif isinstance(fid, str) and fid.strip():
            non_foundup_channels[fid] = item

    public_ids = {
        e["foundup_id"]
        for e in public_catalog_entities
        if isinstance(e.get("foundup_id"), str) and e["foundup_id"].strip()
    }
    sim_set = {aliases.get(s, s) for s in simulator_ids if isinstance(s, str) and s.strip()}

    kitchen_by_canonical: Dict[str, List[str]] = {}
    kitchen_meta: Dict[str, Mapping[str, Any]] = {}
    seen_kitchen_keys = set()
    for row in kitchen_rows:
        raw_key = str(row.get("key") or row.get("foundup_id") or "").strip()
        if not raw_key:
            raise ValueError("Kitchen row missing 'key' / 'foundup_id'")
        if raw_key in seen_kitchen_keys:
            raise ValueError(f"Duplicate key in kitchen_rows: {raw_key}")
        seen_kitchen_keys.add(raw_key)
        canonical = aliases.get(raw_key, raw_key)
        kitchen_by_canonical.setdefault(canonical, []).append(raw_key)
        kitchen_meta.setdefault(canonical, row)

    all_ids = sorted(
        set(reg_by_id)
        | set(kitchen_by_canonical)
        | mall_canonical_ids
        | public_ids
        | sim_set
        | set(non_foundup_channels)
    )

    rows: List[RosterReconciliationRow] = []
    eligibility_counts: Dict[str, int] = {k: 0 for k in sorted(VALID_ELIGIBILITIES)}

    for cid in all_ids:
        k_keys = tuple(kitchen_by_canonical.get(cid, ()))
        in_reg = cid in reg_by_id
        in_mall = cid in mall_canonical_ids
        in_pub = cid in public_ids
        in_sim = cid in sim_set
        score_rec = score_catalog.get(cid) if score_catalog else None

        parent_id = (
            score_rec.parent_id
            if score_rec and score_rec.parent_id
            else (
                str(kitchen_meta[cid].get("parent_id")).strip()
                if cid in kitchen_meta and kitchen_meta[cid].get("parent_id")
                else parents.get(cid)
            )
        )

        # Determine eligibility & exclusion explanation cleanly
        if cid in non_foundup_channels and not in_reg and not k_keys:
            eligibility = "member_catalog"
            match_kind = "non_foundup_channel"
            exclusion_reason = "Member channel/project entry with canonical_foundup_id=null; not a separate FoundUp."
        elif score_rec is not None:
            eligibility = score_rec.eligibility
            if k_keys and in_reg:
                match_kind = "exact" if cid in k_keys else "alias"
            elif k_keys and parent_id:
                match_kind = "child_only"
            elif k_keys:
                match_kind = "kitchen_only"
            else:
                match_kind = "registry_only"
            exclusion_reason = (
                "Held/private entry excluded fail-closed from public score export."
                if eligibility == "private_hold"
                else (
                    "Internal/incubating registry entry excluded from public catalog."
                    if eligibility == "registry_only"
                    else ""
                )
            )
        else:
            reg_entry = reg_by_id.get(cid, {})
            k_row = kitchen_meta.get(cid, {})
            decision = str(k_row.get("decision") or "").upper()
            pub_status = str(reg_entry.get("public_surface_status") or "")
            if decision == "HOLD" or k_row.get("private_hold") or cid == "trade":
                eligibility = "private_hold"
                exclusion_reason = "Held or restricted lane excluded fail-closed from public export."
            elif in_pub:
                eligibility = "public_catalog"
                exclusion_reason = ""
            elif in_mall or pub_status in ("discoverable", "listed", "promoted"):
                eligibility = "member_catalog"
                exclusion_reason = "Member/discoverable entry excluded from public portfolio-eligible projection."
            else:
                eligibility = "registry_only"
                exclusion_reason = "Registry or Kitchen idea/child not yet admitted to member/public catalog."

            if k_keys and in_reg:
                match_kind = "exact" if cid in k_keys else "alias"
            elif k_keys and parent_id:
                match_kind = "child_only"
            elif k_keys:
                match_kind = "kitchen_only"
            else:
                match_kind = "registry_only"

        eligibility_counts[eligibility] = eligibility_counts.get(eligibility, 0) + 1
        score_status = (
            score_rec.effective_status(reference_date) if score_rec else "unknown"
        )
        rows.append(
            RosterReconciliationRow(
                canonical_id=cid,
                kitchen_keys=k_keys,
                match_kind=match_kind,
                parent_id=parent_id,
                eligibility=eligibility,
                in_registry=in_reg,
                in_mall_catalog=in_mall,
                in_public_catalog=in_pub,
                in_simulator=in_sim,
                exclusion_reason=exclusion_reason,
                score_status=score_status,
            )
        )

    exclusions = tuple(r for r in rows if r.eligibility in ("private_hold", "registry_only") or r.exclusion_reason)
    counts = {
        "total_reconciled": len(rows),
        "kitchen_rows": len(kitchen_rows),
        "registry_entities": len(reg_by_id),
        "mall_canonical_foundups": len(mall_canonical_ids),
        "mall_non_foundup_channels": len(non_foundup_channels),
        "public_catalog_entities": len(public_ids),
        "simulator_ids": len(sim_set),
    }
    return RosterReconciliationReport(
        rows=tuple(rows),
        counts=counts,
        eligibility_counts=eligibility_counts,
        exclusions=exclusions,
    )


def export_public_scores_file(
    catalog_path: Union[str, Path] = DEFAULT_SCORE_CATALOG_PATH,
    output_path: Union[str, Path] = DEFAULT_PUBLIC_SCORES_PATH,
    reference_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate the safe public JSON view from the canonical score catalog."""
    catalog = FoundUpScoreCatalog.from_json(catalog_path)
    payload = catalog.export_public_safe_view(reference_date=reference_date)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    return payload


def _cli() -> int:
    parser = argparse.ArgumentParser(description="FoundUp score catalog validator and public exporter")
    parser.add_argument("--catalog", default=str(DEFAULT_SCORE_CATALOG_PATH))
    parser.add_argument("--output", default=str(DEFAULT_PUBLIC_SCORES_PATH))
    parser.add_argument("--write-public", action="store_true")
    parser.add_argument("--reference-date", default=None)
    args = parser.parse_args()

    catalog = FoundUpScoreCatalog.from_json(args.catalog)
    if args.write_public:
        payload = export_public_scores_file(
            args.catalog, args.output, reference_date=args.reference_date
        )
        print(f"wrote public scores: {payload['record_count']} exported, {payload['excluded_non_public_count']} excluded")
    else:
        payload = catalog.export_public_safe_view(reference_date=args.reference_date)
        print(f"validated catalog: {len(catalog.records)} total, {payload['record_count']} public-safe")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
