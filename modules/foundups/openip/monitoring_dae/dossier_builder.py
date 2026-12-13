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
    PatentFiling,
    PriorArtReference,
    TriageDecision,
)
from .triage_engine import FoundUpSchemaMatcher, PatentFeedNormalizer, compute_jp_pct_window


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
    """Create a timestamped forward defensive publication draft (non-retroactive)."""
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
    """Build an examiner-searchable EN/JP dossier with strict prior-art & privacy gates."""
    effective_as_of = as_of_date or filing.publication_date
    jp_deadline, _ = compute_jp_pct_window(filing.priority_date, effective_as_of)

    retroactive: list[PriorArtReference] = []
    rejected_post: list[str] = []
    rejected_private: list[str] = []

    for ref in candidate_refs:
        ev_class = classify_evidence(ref, filing.priority_date)
        if ev_class == EvidenceClass.RETROACTIVE_PRIOR_ART:
            retroactive.append(ref)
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
        f"- **Estimated 30-Month JP PCT Entry Window**: `{jp_deadline.isoformat()}`",
        "- **Satire / Commentary Separation**: `ENFORCED` (Factual claim chart only)",
        "",
        "## Section A — Verified Pre-Priority-Date Prior Art",
        f"*(Strictly `publication_date < {filing.priority_date.isoformat()}`)*",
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
            "## Section C — Forward Defensive Publication Disclosures (Non-Retroactive)",
            "*(Timestamped public disclosures blocking future follow-on claims; NOT claimed as retroactive prior art against earlier priority dates.)*",
            "",
        ]
    )
    if forward_disclosures:
        for d in forward_disclosures:
            en_lines.append(
                f"- **{d.disclosure_id}** (`{d.disclosure_date.isoformat()}`, SHA-256 `{d.content_sha256[:16]}...`): "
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
        f"- **日本PCT国内移行期限（30か月目安）**: `{jp_deadline.isoformat()}`",
        "- **風刺・論評の分離**: `ENFORCED`（事実に基づくクレーム対比のみ）",
        "",
        "## セクションA — 優先日前の確認済み先行技術",
        f"（厳格条件: `公開日 < {filing.priority_date.isoformat()}`）",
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
            "## セクションC — 将来向け防衛的公開（遡及効なし）",
            "（今後の後続出願を牽制するタイムスタンプ付き技術公開であり、過去の優先日に対する遡及的先行技術としては主張しない。）",
            "",
        ]
    )
    if forward_disclosures:
        for d in forward_disclosures:
            ja_lines.append(
                f"- **{d.disclosure_id}**（`{d.disclosure_date.isoformat()}`、SHA-256 `{d.content_sha256[:16]}...`）: "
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
        jp_pct_deadline=jp_deadline,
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
