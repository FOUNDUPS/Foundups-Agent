"""Bilingual EN/JP dossier builder and bounded Monitoring DAE pipeline."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Any, Callable, Iterable, Mapping, Sequence

from .prior_art_guard import assert_public_projection_clean, classify_evidence
from .schemas import (
    BilingualDossier,
    ClaimElementMapping,
    DefensivePublicationRecord,
    EvidenceClass,
    FoundUpSchemaProfile,
    JpPctRouteStatus,
    PatentFiling,
    PriorArtReference,
    TriageDecision,
)
from .triage_engine import FoundUpSchemaMatcher, PatentFeedNormalizer, assess_jp_pct_route


def _canonical_sha256(payload: Mapping[str, Any]) -> str:
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def build_forward_defensive_publication(
    disclosure_id: str,
    title_en: str,
    title_ja: str,
    disclosure_date: date,
    technical_summary_en: str,
    technical_summary_ja: str,
    target_cpc_codes: Sequence[str],
    upstream_foundup_id: str,
) -> DefensivePublicationRecord:
    """Create a caller-dated forward defensive publication DRAFT (not published).

    The SHA-256 digest is strictly for content-integrity verification; a draft
    never claims to bar future patent claims.
    """
    assert_public_projection_clean(
        " ".join([title_en, title_ja, technical_summary_en, technical_summary_ja])
    )
    normalized_cpcs = tuple(c.strip().upper() for c in target_cpc_codes)
    digest_payload = {
        "disclosure_id": disclosure_id,
        "title_en": title_en,
        "title_ja": title_ja,
        "disclosure_date": disclosure_date.isoformat(),
        "technical_summary_en": technical_summary_en,
        "technical_summary_ja": technical_summary_ja,
        "target_cpc_codes": list(normalized_cpcs),
        "upstream_foundup_id": upstream_foundup_id,
        "retroactive_prior_art_claim": False,
    }
    return DefensivePublicationRecord(
        disclosure_id=disclosure_id,
        title_en=title_en,
        title_ja=title_ja,
        disclosure_date=disclosure_date,
        technical_summary_en=technical_summary_en,
        technical_summary_ja=technical_summary_ja,
        target_cpc_codes=normalized_cpcs,
        upstream_foundup_id=upstream_foundup_id,
        content_sha256=_canonical_sha256(digest_payload),
        retroactive_prior_art_claim=False,
        human_review_required=True,
        autonomous_publication_allowed=False,
        publication_status="DRAFT",
        digest_purpose="CONTENT_INTEGRITY_ONLY",
        bars_future_claims=False,
        is_publicly_accessible=False,
        public_artifact_url=None,
        matched_artifact_sha256=None,
        independent_availability_date=None,
        counsel_publication_approved=False,
    )


def verify_defensive_publication_release(
    record: DefensivePublicationRecord,
    *,
    is_publicly_accessible: bool,
    public_artifact_url: str | None,
    matched_artifact_sha256: str | None,
    independent_availability_date: date | None,
    counsel_publication_approved: bool,
) -> DefensivePublicationRecord:
    """Promote a draft to PUBLISHED only when all 3 independent proofs hold.

    Requires:
    1. Version-matched publicly accessible artifact (``is_publicly_accessible=True``,
       clean public URL, and ``matched_artifact_sha256 == record.content_sha256``).
    2. Independently evidenced availability date (not merely caller-supplied date).
    3. Explicit human/counsel review approval.
    """
    clean_url = (public_artifact_url or "").strip() or None
    if clean_url is not None:
        assert_public_projection_clean(clean_url)

    all_verified = (
        bool(is_publicly_accessible)
        and clean_url is not None
        and matched_artifact_sha256 == record.content_sha256
        and independent_availability_date is not None
        and bool(counsel_publication_approved)
    )
    status = "PUBLISHED" if all_verified else "DRAFT"
    return DefensivePublicationRecord(
        disclosure_id=record.disclosure_id,
        title_en=record.title_en,
        title_ja=record.title_ja,
        disclosure_date=record.disclosure_date,
        technical_summary_en=record.technical_summary_en,
        technical_summary_ja=record.technical_summary_ja,
        target_cpc_codes=record.target_cpc_codes,
        upstream_foundup_id=record.upstream_foundup_id,
        content_sha256=record.content_sha256,
        retroactive_prior_art_claim=False,
        human_review_required=True,
        autonomous_publication_allowed=False,
        publication_status=status,
        digest_purpose=record.digest_purpose,
        bars_future_claims=all_verified,
        is_publicly_accessible=bool(is_publicly_accessible),
        public_artifact_url=clean_url,
        matched_artifact_sha256=matched_artifact_sha256,
        independent_availability_date=independent_availability_date,
        counsel_publication_approved=bool(counsel_publication_approved),
    )


def _format_jp_pct_line_en(assessment_status: JpPctRouteStatus, deadline: date | None, verified: str) -> str:
    deadline_str = deadline.isoformat() if deadline is not None else "N/A"
    return (
        f"- **JP PCT Route Classification (Non-Authoritative Estimate)**: "
        f"`{assessment_status.value}` (Estimate Date: `{deadline_str}`; "
        f"Verified JP Status: `{verified}` — estimate is not a deadline action or rights determination)"
    )


def _format_jp_pct_line_ja(assessment_status: JpPctRouteStatus, deadline: date | None, verified: str) -> str:
    deadline_str = deadline.isoformat() if deadline is not None else "該当なし/未確認"
    return (
        f"- **日本PCTルート分類（非公式・参考見積）**: "
        f"`{assessment_status.value}`（参考見積日: `{deadline_str}`、"
        f"独立確認済みステータス: `{verified}` — 期限行為・権利判断ではない）"
    )


def build_bilingual_dossier(
    dossier_id: str,
    ticket_id: str,
    filing: PatentFiling,
    candidate_refs: Sequence[PriorArtReference],
    claim_mappings: Sequence[ClaimElementMapping] = (),
    forward_disclosures: Sequence[DefensivePublicationRecord] = (),
    as_of_date: date | None = None,
) -> BilingualDossier:
    """Build an examiner-searchable EN/JP dossier with non-exhaustive prior-art & privacy screens."""
    effective_as_of = as_of_date or filing.publication_date
    jp_assessment = assess_jp_pct_route(filing, effective_as_of)

    retroactive: list[PriorArtReference] = []
    counsel_review: list[PriorArtReference] = []
    rejected_post: list[str] = []
    rejected_private: list[str] = []

    for ref in candidate_refs:
        ev_class = classify_evidence(ref, filing.priority_date)
        if ev_class == EvidenceClass.RETROACTIVE_PRIOR_ART:
            retroactive.append(ref)
        elif ev_class == EvidenceClass.COUNSEL_REVIEW:
            counsel_review.append(ref)
        elif ev_class == EvidenceClass.REJECTED_POST_PRIORITY:
            rejected_post.append(ref.ref_id)
        else:
            rejected_private.append(ref.ref_id)

    valid_ref_ids = {r.ref_id for r in retroactive}
    verified_mappings = tuple(
        m for m in claim_mappings if m.prior_art_ref_id in valid_ref_ids
    )

    en_lines = [
        f"# OpenIP Examiner Prior-Art Dossier: {filing.publication_number}",
        "",
        "- **Status**: `PENDING_HUMAN_AND_COUNSEL_REVIEW` (Autonomous filing disabled)",
        f"- **Ticket**: `{ticket_id}` | **Dossier ID**: `{dossier_id}`",
        f"- **Target Status**: `{filing.status.value}` | **Jurisdiction**: `{filing.jurisdiction}`",
        f"- **Earliest Priority Date**: `{filing.priority_date.isoformat()}`",
        _format_jp_pct_line_en(
            jp_assessment.route_status,
            jp_assessment.estimated_deadline,
            jp_assessment.verified_national_phase_status,
        ),
        "- **Satire / Commentary Separation**: `ENFORCED` (Factual claim chart only)",
        "",
        "## Section A — Screened Pre-Priority-Date Public Prior Art",
        (
            f"*(Non-exhaustive screen strictly enforcing `publication_date < {filing.priority_date.isoformat()}`; "
            "never a novelty, validity, or exclusion decision.)*"
        ),
        "",
    ]
    if retroactive:
        for ref in retroactive:
            en_lines.append(
                f"- **{ref.ref_id}** ({ref.jurisdiction}, published `{ref.publication_date.isoformat()}`): "
                f"{ref.title} — {ref.excerpt} ({ref.source_url})"
            )
    else:
        en_lines.append("- None verified in this sweep.")

    en_lines.extend(
        [
            "",
            "## Section A2 — Earlier-Filed / Later-Published Candidates (`COUNSEL_REVIEW`)",
            "*(Candidates with `filing_date < priority_date` and `publication_date >= priority_date` routed to counsel; non-exhaustive screen only, never a novelty, validity, or exclusion decision.)*",
            "",
        ]
    )
    if counsel_review:
        for ref in counsel_review:
            fdate = ref.filing_date.isoformat() if ref.filing_date is not None else "UNKNOWN"
            en_lines.append(
                f"- **{ref.ref_id}** (`COUNSEL_REVIEW`, {ref.jurisdiction}, filed `{fdate}`, "
                f"published `{ref.publication_date.isoformat()}`): {ref.title} — {ref.excerpt} ({ref.source_url})"
            )
    else:
        en_lines.append("- None routed.")

    en_lines.extend(["", "## Section B — Claim-Element Mapping", ""])
    if verified_mappings:
        for m in verified_mappings:
            en_lines.append(
                f"- **Claim {m.claim_number}** (`{m.prior_art_ref_id}`): {m.claim_element} -> {m.mapping_rationale_en}"
            )
    else:
        en_lines.append("- Pending element-by-element human/counsel mapping.")

    en_lines.extend(
        [
            "",
            "## Section C — Forward Defensive Publication Records (Non-Retroactive)",
            (
                "*(Caller-dated records remain `DRAFT` with SHA-256 content-integrity digests only and do NOT bar future claims; "
                "a `PUBLISHED` status requires a version-matched publicly accessible artifact, independently evidenced availability date, and human/counsel review.)*"
            ),
            "",
        ]
    )
    if forward_disclosures:
        for d in forward_disclosures:
            if d.publication_status == "PUBLISHED" and d.bars_future_claims:
                avail = d.independent_availability_date.isoformat() if d.independent_availability_date else "UNKNOWN"
                en_lines.append(
                    f"- **[PUBLISHED]** **{d.disclosure_id}** (available `{avail}`, artifact `{d.public_artifact_url}`, "
                    f"SHA-256 `{d.content_sha256[:16]}...`): {d.title_en} — {d.technical_summary_en}"
                )
            else:
                en_lines.append(
                    f"- **[DRAFT — Not Published]** **{d.disclosure_id}** (caller-supplied date `{d.disclosure_date.isoformat()}`, "
                    f"content-integrity SHA-256 `{d.content_sha256[:16]}...` only; does not bar future claims): "
                    f"{d.title_en} — {d.technical_summary_en}"
                )
    else:
        en_lines.append("- None attached.")

    ja_lines = [
        f"# OpenIP 審査官向け先行技術調査書: {filing.publication_number}",
        "",
        "- **ステータス**: `PENDING_HUMAN_AND_COUNSEL_REVIEW`（自動提出は無効）",
        f"- **チケット**: `{ticket_id}` | **調査書ID**: `{dossier_id}`",
        f"- **対象ステータス**: `{filing.status.value}` | **法域**: `{filing.jurisdiction}`",
        f"- **最先優先日**: `{filing.priority_date.isoformat()}`",
        _format_jp_pct_line_ja(
            jp_assessment.route_status,
            jp_assessment.estimated_deadline,
            jp_assessment.verified_national_phase_status,
        ),
        "- **風刺・論評の分離**: `ENFORCED`（事実に基づくクレーム対比のみ）",
        "",
        "## セクションA — 優先日前の確認済み公開先行技術（非網羅的スクリーニング）",
        f"（厳格条件: `公開日 < {filing.priority_date.isoformat()}`。網羅的調査ではなく、新規性・有効性・排除の法的判断ではない。）",
        "",
    ]
    if retroactive:
        for ref in retroactive:
            ja_lines.append(
                f"- **{ref.ref_id}**（{ref.jurisdiction}、公開日 `{ref.publication_date.isoformat()}`）: "
                f"{ref.title} — {ref.excerpt} ({ref.source_url})"
            )
    else:
        ja_lines.append("- 本スイープでは未確認。")

    ja_lines.extend(
        [
            "",
            "## セクションA2 — 先願・後公開候補（`COUNSEL_REVIEW`）",
            "（`出願日 < 優先日` かつ `公開日 >= 優先日` の候補を弁理士レビューへ送致。非網羅的スクリーニングであり、新規性・有効性・排除の法的判断ではない。）",
            "",
        ]
    )
    if counsel_review:
        for ref in counsel_review:
            fdate = ref.filing_date.isoformat() if ref.filing_date is not None else "不明"
            ja_lines.append(
                f"- **{ref.ref_id}**（`COUNSEL_REVIEW`、{ref.jurisdiction}、出願日 `{fdate}`、"
                f"公開日 `{ref.publication_date.isoformat()}`）: {ref.title} — {ref.excerpt} ({ref.source_url})"
            )
    else:
        ja_lines.append("- 該当候補なし。")

    ja_lines.extend(["", "## セクションB — クレーム構成要件対比", ""])
    if verified_mappings:
        for m in verified_mappings:
            ja_lines.append(
                f"- **請求項 {m.claim_number}**（`{m.prior_art_ref_id}`）: {m.claim_element} -> {m.mapping_rationale_ja}"
            )
    else:
        ja_lines.append("- 弁理士・人間による構成要件対比待ち。")

    ja_lines.extend(
        [
            "",
            "## セクションC — 将来向け防衛的公開記録（遡及効なし）",
            (
                "（呼び出し元指定日および内容整合性検証用SHA-256ダイジェストのみの記録は `DRAFT`（未公開）であり、将来出願を阻止する効力を持たない。"
                "`PUBLISHED` 表示には、版一致の公開アクセス可能成果物・独立証跡による公開可能日・人間/弁理士レビューの3条件が必要。）"
            ),
            "",
        ]
    )
    if forward_disclosures:
        for d in forward_disclosures:
            if d.publication_status == "PUBLISHED" and d.bars_future_claims:
                avail = d.independent_availability_date.isoformat() if d.independent_availability_date else "不明"
                ja_lines.append(
                    f"- **[PUBLISHED]** **{d.disclosure_id}**（独立確認公開日 `{avail}`、成果物 `{d.public_artifact_url}`、"
                    f"SHA-256 `{d.content_sha256[:16]}...`）: {d.title_ja} — {d.technical_summary_ja}"
                )
            else:
                ja_lines.append(
                    f"- **[DRAFT — 未公開]** **{d.disclosure_id}**（呼び出し元指定日 `{d.disclosure_date.isoformat()}`、"
                    f"内容整合性検証用SHA-256 `{d.content_sha256[:16]}...` のみ・将来出願阻止効なし）: "
                    f"{d.title_ja} — {d.technical_summary_ja}"
                )
    else:
        ja_lines.append("- 添付なし。")

    markdown_en = "\n".join(en_lines)
    markdown_ja = "\n".join(ja_lines)

    # Final fail-closed projection scrub
    assert_public_projection_clean(markdown_en)
    assert_public_projection_clean(markdown_ja)

    digest_payload = {
        "dossier_id": dossier_id,
        "ticket_id": ticket_id,
        "target_publication_number": filing.publication_number,
        "target_priority_date": filing.priority_date.isoformat(),
        "retroactive_ids": [r.ref_id for r in retroactive],
        "counsel_review_ids": [r.ref_id for r in counsel_review],
        "forward_ids": [d.disclosure_id for d in forward_disclosures],
        "markdown_en": markdown_en,
        "markdown_ja": markdown_ja,
    }

    return BilingualDossier(
        dossier_id=dossier_id,
        ticket_id=ticket_id,
        target_publication_number=filing.publication_number,
        target_status=filing.status,
        target_priority_date=filing.priority_date,
        jp_pct_deadline=jp_assessment.estimated_deadline,
        retroactive_prior_art=tuple(retroactive),
        rejected_post_priority_refs=tuple(rejected_post),
        rejected_private_refs=tuple(rejected_private),
        forward_disclosures=tuple(forward_disclosures),
        claim_mappings=verified_mappings,
        markdown_en=markdown_en,
        markdown_ja=markdown_ja,
        content_sha256=_canonical_sha256(digest_payload),
        human_review_required=True,
        autonomous_filing_allowed=False,
        satire_separated=True,
        jp_pct_assessment=jp_assessment,
        counsel_review_refs=tuple(counsel_review),
    )


class MonitoringDAEPipeline:
    """Bounded OpenIP Monitoring DAE sweep orchestrator."""

    def __init__(
        self,
        profiles: Sequence[FoundUpSchemaProfile],
        prior_art_provider: Callable[[PatentFiling], Sequence[PriorArtReference]],
        sweep_threshold: float = 0.25,
    ) -> None:
        self._normalizer = PatentFeedNormalizer()
        self._matcher = FoundUpSchemaMatcher(profiles, sweep_threshold=sweep_threshold)
        self._prior_art_provider = prior_art_provider
        self._seen_keys: set[str] = set()

    def run_bounded_sweep(
        self,
        raw_feed_records: Iterable[Mapping[str, Any]],
        ticket_id: str,
        as_of_date: date,
    ) -> dict[str, Any]:
        """Execute one bounded sweep and return triage decisions + review-queued dossiers."""
        filings = self._normalizer.normalize_batch(raw_feed_records, seen_keys=self._seen_keys)
        for f in filings:
            self._seen_keys.add(f.canonical_dedup_key)

        decisions: list[TriageDecision] = []
        dossiers: list[BilingualDossier] = []

        for idx, filing in enumerate(filings, start=1):
            decision = self._matcher.evaluate(filing, as_of_date=as_of_date)
            decisions.append(decision)
            if decision.requires_prior_art_sweep:
                candidates = self._prior_art_provider(filing)
                dossier = build_bilingual_dossier(
                    dossier_id=f"DOSSIER-{ticket_id}-{idx:03d}",
                    ticket_id=ticket_id,
                    filing=filing,
                    candidate_refs=candidates,
                    as_of_date=as_of_date,
                )
                dossiers.append(dossier)

        return {
            "ticket_id": ticket_id,
            "as_of_date": as_of_date.isoformat(),
            "ingested_count": len(filings),
            "triaged_decisions": decisions,
            "queued_dossiers": dossiers,
            "autonomous_filing_executed": False,
            "human_review_required": True,
        }
