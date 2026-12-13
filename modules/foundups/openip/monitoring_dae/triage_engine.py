"""Feed normalization, FoundUp schema matching, WSP 15 scoring, and JP PCT route/window assessment."""

from __future__ import annotations

import calendar
from datetime import date
from typing import Any, Iterable, Mapping, Sequence

from .schemas import (
    FoundUpSchemaProfile,
    JpPctAssessment,
    JpPctRouteStatus,
    PatentFiling,
    PatentStatus,
    TriageDecision,
    WSP15Score,
)


def compute_jp_pct_window(priority_date: date, as_of_date: date) -> tuple[date, int]:
    """Compute the standard 30-month Japan PCT national-phase entry calendar estimate.

    Uses exact calendar-month arithmetic (priority_date + 30 months, clamping
    day-of-month to the target month's last valid day, e.g., Aug 31 + 30 months
    -> Feb 28/29). Returns (estimated_deadline_date, days_remaining_from_as_of_date).
    This calendar calculation is non-authoritative and not a rights determination.
    """
    total_months = (priority_date.year * 12 + (priority_date.month - 1)) + 30
    target_year, zero_based_month = divmod(total_months, 12)
    target_month = zero_based_month + 1
    last_day = calendar.monthrange(target_year, target_month)[1]
    deadline = date(target_year, target_month, min(priority_date.day, last_day))
    days_remaining = (deadline - as_of_date).days
    return deadline, days_remaining


def assess_jp_pct_route(filing: PatentFiling, as_of_date: date) -> JpPctAssessment:
    """Classify JP PCT route and compute a non-authoritative window estimate when eligible.

    Rules enforced:
    1. Missing/unconfirmed route, unconfirmed filing status, unverified priority date,
       or conflicting domestic-vs-PCT indicators -> ``NEEDS_VERIFICATION``.
    2. Confirmed domestic-only non-PCT filing -> ``NOT_APPLICABLE``.
    3. Eligible known PCT route -> ``UPCOMING_ESTIMATE`` if days_left >= 0 else
       ``ELAPSED_ESTIMATE``.
    4. Never equates an estimate with an independently verified national-phase status
       or statutory deadline action / rights determination.
    """
    verified_status = filing.verified_jp_status.strip() or "UNVERIFIED"
    has_pct_number = bool((filing.pct_application_number or "").strip())

    if filing.status == PatentStatus.UNCONFIRMED or not filing.priority_date_verified:
        return JpPctAssessment(
            route_status=JpPctRouteStatus.NEEDS_VERIFICATION,
            estimated_deadline=None,
            days_until_estimated_deadline=None,
            verified_national_phase_status=verified_status,
        )

    if filing.is_domestic_only is True:
        # Conflicting PCT metadata on an ostensibly domestic-only filing fails closed.
        if (
            has_pct_number
            or filing.status == PatentStatus.PCT_PUBLISHED
            or filing.pct_route_confirmed is True
        ):
            return JpPctAssessment(
                route_status=JpPctRouteStatus.NEEDS_VERIFICATION,
                estimated_deadline=None,
                days_until_estimated_deadline=None,
                verified_national_phase_status=verified_status,
            )
        return JpPctAssessment(
            route_status=JpPctRouteStatus.NOT_APPLICABLE,
            estimated_deadline=None,
            days_until_estimated_deadline=None,
            verified_national_phase_status=verified_status,
        )

    route_known_eligible = (
        has_pct_number
        and filing.is_domestic_only is not True
        and (
            filing.pct_route_confirmed is True
            or (
                filing.status == PatentStatus.PCT_PUBLISHED
                and filing.pct_route_confirmed is not False
            )
        )
    )
    if not route_known_eligible:
        return JpPctAssessment(
            route_status=JpPctRouteStatus.NEEDS_VERIFICATION,
            estimated_deadline=None,
            days_until_estimated_deadline=None,
            verified_national_phase_status=verified_status,
        )

    deadline, days_left = compute_jp_pct_window(filing.priority_date, as_of_date)
    route_status = (
        JpPctRouteStatus.UPCOMING_ESTIMATE
        if days_left >= 0
        else JpPctRouteStatus.ELAPSED_ESTIMATE
    )
    return JpPctAssessment(
        route_status=route_status,
        estimated_deadline=deadline,
        days_until_estimated_deadline=days_left,
        verified_national_phase_status=verified_status,
    )


def compute_wsp15_score(
    overlap_score: float,
    days_until_jp_deadline: int | None,
    matched_foundup_count: int,
    claim_count: int,
    jp_route_status: JpPctRouteStatus | None = None,
) -> WSP15Score:
    """Compute deterministic WSP 15 MPS score (C + I + D + Im) for a filing.

    Elapsed, inapplicable, or unverified JP PCT windows NEVER increase due-soon urgency.
    """
    # Complexity (1-5): scales with claim breadth and cross-FoundUp surface
    if claim_count >= 15 or matched_foundup_count >= 3:
        complexity = 4
    elif claim_count >= 5 or matched_foundup_count >= 2:
        complexity = 3
    else:
        complexity = 2

    # Importance (1-5): scales with schema overlap strength
    if overlap_score >= 0.75:
        importance = 5
    elif overlap_score >= 0.50:
        importance = 4
    elif overlap_score >= 0.25:
        importance = 3
    else:
        importance = 1

    # Deferability (1-5): due-soon urgency applies ONLY to UPCOMING_ESTIMATE (>= 0 days).
    # Elapsed windows (< 0 days), NOT_APPLICABLE, and NEEDS_VERIFICATION never inflate urgency.
    if jp_route_status in (
        JpPctRouteStatus.NOT_APPLICABLE,
        JpPctRouteStatus.ELAPSED_ESTIMATE,
    ):
        deferability = 1
    elif jp_route_status == JpPctRouteStatus.NEEDS_VERIFICATION:
        deferability = 2
    elif days_until_jp_deadline is None or days_until_jp_deadline < 0:
        deferability = 1
    elif days_until_jp_deadline <= 90:
        deferability = 5
    elif days_until_jp_deadline <= 180:
        deferability = 4
    elif days_until_jp_deadline <= 365:
        deferability = 3
    else:
        deferability = 2

    # Impact (1-5): scales with overlap + multi-FoundUp exposure
    if overlap_score >= 0.70 and matched_foundup_count >= 1:
        impact = 5
    elif overlap_score >= 0.45:
        impact = 4
    elif overlap_score >= 0.25:
        impact = 3
    else:
        impact = 1

    return WSP15Score(
        complexity=complexity,
        importance=importance,
        deferability=deferability,
        impact=impact,
    )


class PatentFeedNormalizer:
    """Normalizes authorized public patent feed payloads and deduplicates records."""

    @staticmethod
    def _parse_date(raw_value: str | date) -> date:
        if isinstance(raw_value, date):
            return raw_value
        return date.fromisoformat(str(raw_value).strip())

    @staticmethod
    def _parse_status(raw_status: str) -> PatentStatus:
        normalized = raw_status.strip().lower()
        mapping = {
            "published_application": PatentStatus.PUBLISHED_APPLICATION,
            "application_publication": PatentStatus.PUBLISHED_APPLICATION,
            "pending_application": PatentStatus.PENDING_APPLICATION,
            "granted_patent": PatentStatus.GRANTED_PATENT,
            "grant": PatentStatus.GRANTED_PATENT,
            "pct_published": PatentStatus.PCT_PUBLISHED,
            "unconfirmed": PatentStatus.UNCONFIRMED,
            "unknown": PatentStatus.UNCONFIRMED,
        }
        if normalized not in mapping:
            raise ValueError(f"Unsupported patent status: {raw_status!r}")
        return mapping[normalized]

    def normalize_batch(
        self,
        raw_records: Iterable[Mapping[str, Any]],
        seen_keys: set[str] | None = None,
    ) -> list[PatentFiling]:
        """Convert raw feed dicts into deduplicated PatentFiling instances."""
        dedup_set = set(seen_keys) if seen_keys is not None else set()
        results: list[PatentFiling] = []

        for rec in raw_records:
            raw_domestic = rec.get("is_domestic_only")
            is_domestic_only = bool(raw_domestic) if raw_domestic is not None else None
            raw_pct_confirmed = rec.get("pct_route_confirmed")
            pct_route_confirmed = (
                bool(raw_pct_confirmed) if raw_pct_confirmed is not None else None
            )
            filing = PatentFiling(
                publication_number=str(rec["publication_number"]).strip(),
                jurisdiction=str(rec["jurisdiction"]).strip().upper(),
                status=self._parse_status(str(rec.get("status", "unconfirmed"))),
                title=str(rec["title"]).strip(),
                abstract=str(rec.get("abstract", "")).strip(),
                assignee=str(rec.get("assignee", "UNKNOWN")).strip(),
                filing_date=self._parse_date(rec["filing_date"]),
                priority_date=self._parse_date(rec["priority_date"]),
                publication_date=self._parse_date(rec["publication_date"]),
                cpc_codes=tuple(str(c).strip().upper() for c in rec.get("cpc_codes", ())),
                claims=tuple(str(c).strip() for c in rec.get("claims", ())),
                pct_application_number=(
                    str(rec["pct_application_number"]).strip()
                    if rec.get("pct_application_number")
                    else None
                ),
                family_id=(
                    str(rec["family_id"]).strip() if rec.get("family_id") else None
                ),
                source_url=str(rec.get("source_url", "")).strip(),
                is_domestic_only=is_domestic_only,
                pct_route_confirmed=pct_route_confirmed,
                priority_date_verified=bool(rec.get("priority_date_verified", True)),
                verified_jp_status=str(rec.get("verified_jp_status", "UNVERIFIED")).strip()
                or "UNVERIFIED",
            )
            key = filing.canonical_dedup_key
            if key in dedup_set:
                continue
            dedup_set.add(key)
            results.append(filing)

        return results


class FoundUpSchemaMatcher:
    """Evaluates whether a PatentFiling impacts active FoundUp schemas."""

    def __init__(
        self,
        profiles: Sequence[FoundUpSchemaProfile],
        sweep_threshold: float = 0.25,
    ) -> None:
        self._profiles = tuple(profiles)
        self._sweep_threshold = sweep_threshold

    def evaluate(self, filing: PatentFiling, as_of_date: date) -> TriageDecision:
        """Score schema overlap, JP PCT route/estimate, and WSP 15 priority."""
        searchable_text = " ".join(
            [filing.title, filing.abstract, *filing.claims]
        ).lower()
        filing_cpcs = tuple(c.upper() for c in filing.cpc_codes)

        matched_foundups: list[str] = []
        all_matched_keywords: set[str] = set()
        all_matched_cpcs: set[str] = set()
        best_profile_score = 0.0

        for profile in self._profiles:
            kw_hits = [
                kw
                for kw in profile.domain_keywords
                if kw.lower() in searchable_text
            ]
            prim_hits = [
                prim
                for prim in profile.technical_primitives
                if prim.lower() in searchable_text
            ]
            cpc_hits = [
                code
                for code in filing_cpcs
                if any(code.startswith(prefix.upper()) for prefix in profile.cpc_prefixes)
            ]

            kw_ratio = (
                len(kw_hits) / len(profile.domain_keywords)
                if profile.domain_keywords
                else 0.0
            )
            prim_ratio = (
                len(prim_hits) / len(profile.technical_primitives)
                if profile.technical_primitives
                else 0.0
            )
            cpc_bonus = 0.25 if cpc_hits else 0.0

            profile_score = min(1.0, (0.50 * kw_ratio) + (0.35 * prim_ratio) + cpc_bonus)
            if profile_score >= self._sweep_threshold:
                matched_foundups.append(profile.foundup_id)
                all_matched_keywords.update(kw_hits)
                all_matched_keywords.update(prim_hits)
                all_matched_cpcs.update(cpc_hits)
                best_profile_score = max(best_profile_score, profile_score)

        assessment = assess_jp_pct_route(filing, as_of_date)
        wsp15 = compute_wsp15_score(
            overlap_score=best_profile_score,
            days_until_jp_deadline=assessment.days_until_estimated_deadline,
            matched_foundup_count=len(matched_foundups),
            claim_count=len(filing.claims),
            jp_route_status=assessment.route_status,
        )

        return TriageDecision(
            deduplication_key=filing.canonical_dedup_key,
            publication_number=filing.publication_number,
            matched_foundups=tuple(sorted(matched_foundups)),
            overlap_score=round(best_profile_score, 4),
            matched_keywords=tuple(sorted(all_matched_keywords)),
            matched_cpc=tuple(sorted(all_matched_cpcs)),
            wsp15=wsp15,
            jp_pct_deadline=assessment.estimated_deadline,
            days_until_jp_deadline=assessment.days_until_estimated_deadline,
            requires_prior_art_sweep=bool(matched_foundups),
            jp_pct_assessment=assessment,
        )
