"""Offline deterministic synthetic tests for OpenIP Monitoring DAE.

Strictly uses synthetic fixtures (zero private Drive IDs or private ledger data).
Compatible with both `python -m unittest` and `pytest`.
"""

from __future__ import annotations

import unittest
from datetime import date

from modules.foundups.openip.monitoring_dae import (
    ClaimElementMapping,
    EvidenceClass,
    FoundUpSchemaMatcher,
    FoundUpSchemaProfile,
    JpPctRouteStatus,
    MonitoringDAEPipeline,
    PatentFeedNormalizer,
    PatentFiling,
    PatentStatus,
    PriorArtReference,
    PrivateLeakageError,
    assess_jp_pct_route,
    assert_public_projection_clean,
    build_bilingual_dossier,
    build_forward_defensive_publication,
    classify_evidence,
    compute_jp_pct_window,
    compute_wsp15_score,
    screen_prior_art_candidate,
    verify_defensive_publication_release,
)
from modules.foundups.openip.monitoring_dae.schemas import WSP15Score


def _synthetic_profiles() -> list[FoundUpSchemaProfile]:
    return [
        FoundUpSchemaProfile(
            foundup_id="synthetic_haptics_open_hw",
            name="Synthetic Open Haptic Actuator",
            domain_keywords=("haptic actuator", "synchronized telemetry", "modular sleeve"),
            cpc_prefixes=("A61H", "G06F3/01"),
            technical_primitives=("closed-loop pwm", "ble sync"),
            jurisdiction_focus=("JP", "US", "WO"),
        ),
        FoundUpSchemaProfile(
            foundup_id="synthetic_mesh_codec",
            name="Synthetic Dyadic Codec",
            domain_keywords=("quantized token", "dyadic codec"),
            cpc_prefixes=("H04L",),
            technical_primitives=("zero-knowledge attestation",),
        ),
    ]


def _synthetic_raw_feed() -> list[dict]:
    return [
        {
            "publication_number": "US20990011223A1",
            "jurisdiction": "US",
            "status": "published_application",
            "title": "Modular Sleeve with Synchronized Telemetry and Haptic Actuator",
            "abstract": "A wearable haptic actuator using closed-loop PWM and BLE sync.",
            "assignee": "Synthetic Holding Corp",
            "filing_date": "2025-09-12",
            "priority_date": "2024-09-12",
            "publication_date": "2026-08-20",
            "cpc_codes": ["A61H19/00", "G06F3/016"],
            "claims": [
                "1. A modular sleeve comprising a haptic actuator controlled via closed-loop PWM.",
                "2. The device of claim 1 synchronized via BLE sync telemetry.",
            ],
            "pct_application_number": "PCT/US2025/050001",
            "pct_route_confirmed": True,
            "is_domestic_only": False,
            "family_id": "FAM-SYN-001",
            "source_url": "https://patents.example.org/US20990011223A1",
        },
        # Duplicate of first record (same jurisdiction, pub number, family)
        {
            "publication_number": "US20990011223A1",
            "jurisdiction": "us",
            "status": "published_application",
            "title": "Duplicate entry should be dropped",
            "abstract": "",
            "assignee": "Synthetic Holding Corp",
            "filing_date": "2025-09-12",
            "priority_date": "2024-09-12",
            "publication_date": "2026-08-20",
            "cpc_codes": ["A61H19/00"],
            "claims": [],
            "family_id": "FAM-SYN-001",
            "source_url": "https://patents.example.org/US20990011223A1",
        },
        # Unrelated filing (confirmed domestic-only)
        {
            "publication_number": "US20990099999A1",
            "jurisdiction": "US",
            "status": "granted_patent",
            "title": "Automated Espresso Bean Roaster",
            "abstract": "Thermal drum for roasting coffee beans.",
            "assignee": "Coffee Tech LLC",
            "filing_date": "2025-01-10",
            "priority_date": "2024-01-10",
            "publication_date": "2026-07-01",
            "cpc_codes": ["A23N12/08"],
            "claims": ["1. A heated rotating drum for coffee beans."],
            "is_domestic_only": True,
            "family_id": "FAM-SYN-999",
            "source_url": "https://patents.example.org/US20990099999A1",
        },
    ]


def _make_filing(**overrides: object) -> PatentFiling:
    base: dict[str, object] = {
        "publication_number": "WO2099000111A1",
        "jurisdiction": "WO",
        "status": PatentStatus.PCT_PUBLISHED,
        "title": "Synthetic Modular Haptic Actuator",
        "abstract": "Wearable haptic actuator with closed-loop PWM and BLE sync.",
        "assignee": "Synthetic Corp",
        "filing_date": date(2025, 9, 12),
        "priority_date": date(2024, 9, 12),
        "publication_date": date(2026, 3, 19),
        "cpc_codes": ("A61H19/00",),
        "claims": ("1. A haptic actuator with closed-loop PWM.",),
        "pct_application_number": "PCT/US2025/050001",
        "family_id": "FAM-SYN-BASE",
        "source_url": "https://patents.example.org/WO2099000111A1",
        "is_domestic_only": False,
        "pct_route_confirmed": True,
        "priority_date_verified": True,
        "verified_jp_status": "UNVERIFIED",
    }
    base.update(overrides)
    return PatentFiling(**base)  # type: ignore[arg-type]


class TestOpenIPMonitoringDAE(unittest.TestCase):
    def test_feed_normalizer_deduplicates_and_parses_status(self) -> None:
        normalizer = PatentFeedNormalizer()
        filings = normalizer.normalize_batch(_synthetic_raw_feed())
        self.assertEqual(len(filings), 2)
        self.assertEqual(filings[0].status, PatentStatus.PUBLISHED_APPLICATION)
        self.assertEqual(filings[1].status, PatentStatus.GRANTED_PATENT)

    def test_jp_pct_window_calculation_and_month_end_clamping(self) -> None:
        deadline, days_left = compute_jp_pct_window(
            priority_date=date(2024, 9, 12),
            as_of_date=date(2026, 12, 13),
        )
        self.assertEqual(deadline, date(2027, 3, 12))
        self.assertEqual(days_left, 89)

        # Month-end clamping: 2024-08-31 + 30 months = 2027-02-28 (non-leap year)
        clamped, _ = compute_jp_pct_window(
            priority_date=date(2024, 8, 31),
            as_of_date=date(2026, 12, 13),
        )
        self.assertEqual(clamped, date(2027, 2, 28))

    def test_jp_pct_route_and_date_classification_and_urgency_guards(self) -> None:
        as_of = date(2026, 12, 13)
        matcher = FoundUpSchemaMatcher(_synthetic_profiles())

        # 1. Confirmed domestic-only -> NOT_APPLICABLE, no deadline, low urgency
        domestic = _make_filing(
            publication_number="US2099000222A1",
            jurisdiction="US",
            status=PatentStatus.PUBLISHED_APPLICATION,
            pct_application_number=None,
            pct_route_confirmed=False,
            is_domestic_only=True,
        )
        dom_assess = assess_jp_pct_route(domestic, as_of)
        self.assertEqual(dom_assess.route_status, JpPctRouteStatus.NOT_APPLICABLE)
        self.assertIsNone(dom_assess.estimated_deadline)
        self.assertFalse(dom_assess.is_authoritative_deadline)
        dom_decision = matcher.evaluate(domestic, as_of)
        self.assertEqual(dom_decision.wsp15.deferability, 1)
        self.assertIsNone(dom_decision.jp_pct_deadline)

        # 2. Missing/unconfirmed route or status -> NEEDS_VERIFICATION
        unconfirmed_route = _make_filing(
            status=PatentStatus.PUBLISHED_APPLICATION,
            pct_application_number=None,
            pct_route_confirmed=None,
            is_domestic_only=None,
        )
        self.assertEqual(
            assess_jp_pct_route(unconfirmed_route, as_of).route_status,
            JpPctRouteStatus.NEEDS_VERIFICATION,
        )
        unconfirmed_status = _make_filing(status=PatentStatus.UNCONFIRMED)
        self.assertEqual(
            assess_jp_pct_route(unconfirmed_status, as_of).route_status,
            JpPctRouteStatus.NEEDS_VERIFICATION,
        )
        conflicting_domestic_pct = _make_filing(
            is_domestic_only=True,
            pct_application_number="PCT/US2025/050001",
        )
        self.assertEqual(
            assess_jp_pct_route(conflicting_domestic_pct, as_of).route_status,
            JpPctRouteStatus.NEEDS_VERIFICATION,
        )
        unverified_decision = matcher.evaluate(unconfirmed_route, as_of)
        self.assertEqual(unverified_decision.wsp15.deferability, 2)
        self.assertIsNone(unverified_decision.jp_pct_deadline)

        # 3. Eligible known-route with upcoming window -> UPCOMING_ESTIMATE (non-authoritative)
        upcoming = _make_filing(priority_date=date(2024, 9, 12), verified_jp_status="UNVERIFIED")
        up_assess = assess_jp_pct_route(upcoming, as_of)
        self.assertEqual(up_assess.route_status, JpPctRouteStatus.UPCOMING_ESTIMATE)
        self.assertEqual(up_assess.estimated_deadline, date(2027, 3, 12))
        self.assertEqual(up_assess.days_until_estimated_deadline, 89)
        self.assertTrue(up_assess.is_estimate)
        self.assertFalse(up_assess.is_authoritative_deadline)
        self.assertEqual(up_assess.verified_national_phase_status, "UNVERIFIED")
        self.assertIn("not a statutory deadline action", up_assess.non_authoritative_notice.lower())

        # 4. Eligible known-route with elapsed window -> ELAPSED_ESTIMATE and NEVER increases due-soon urgency
        elapsed = _make_filing(
            priority_date=date(2023, 1, 10),
            verified_jp_status="VERIFIED_NATIONAL_PHASE_PENDING_AUDIT",
        )
        el_assess = assess_jp_pct_route(elapsed, as_of)
        self.assertEqual(el_assess.route_status, JpPctRouteStatus.ELAPSED_ESTIMATE)
        self.assertLess(el_assess.days_until_estimated_deadline or 0, 0)
        self.assertEqual(el_assess.verified_national_phase_status, "VERIFIED_NATIONAL_PHASE_PENDING_AUDIT")
        self.assertFalse(el_assess.is_authoritative_deadline)

        el_decision = matcher.evaluate(elapsed, as_of)
        self.assertEqual(el_decision.wsp15.deferability, 1)

        # Direct score call with negative days_until_jp_deadline must NEVER inflate deferability
        direct_elapsed = compute_wsp15_score(0.9, -45, 2, 10)
        self.assertEqual(direct_elapsed.deferability, 1)

    def test_schema_matcher_and_wsp15_triage(self) -> None:
        normalizer = PatentFeedNormalizer()
        filings = normalizer.normalize_batch(_synthetic_raw_feed())
        matcher = FoundUpSchemaMatcher(_synthetic_profiles())

        hit = matcher.evaluate(filings[0], as_of_date=date(2026, 12, 13))
        self.assertTrue(hit.requires_prior_art_sweep)
        self.assertEqual(hit.matched_foundups, ("synthetic_haptics_open_hw",))
        self.assertGreaterEqual(hit.overlap_score, 0.75)
        self.assertEqual(hit.wsp15.priority_band, "P0")  # C:2 + I:5 + D:5 + Im:5 = 17
        self.assertIsNotNone(hit.jp_pct_assessment)
        self.assertEqual(hit.jp_pct_assessment.route_status, JpPctRouteStatus.UPCOMING_ESTIMATE)  # type: ignore[union-attr]

        miss = matcher.evaluate(filings[1], as_of_date=date(2026, 12, 13))
        self.assertFalse(miss.requires_prior_art_sweep)
        self.assertEqual(miss.matched_foundups, ())
        self.assertEqual(miss.overlap_score, 0.0)
        self.assertEqual(miss.jp_pct_assessment.route_status, JpPctRouteStatus.NOT_APPLICABLE)  # type: ignore[union-attr]

    def test_wsp15_validation_bounds(self) -> None:
        score = compute_wsp15_score(0.6, 120, 2, 6)
        self.assertEqual(score.total, 15)
        self.assertEqual(score.priority_band, "P1")
        with self.assertRaises(ValueError):
            WSP15Score(complexity=0, importance=3, deferability=3, impact=3)

    def test_strict_pre_priority_and_counsel_review_routing(self) -> None:
        priority = date(2024, 9, 12)

        pre_ref = PriorArtReference(
            ref_id="JP2018999001A",
            jurisdiction="JP",
            title="Prior Haptic Control System",
            publication_date=date(2018, 10, 11),
            source_url="https://jplatpat.example.org/JP2018999001A",
            excerpt="Discloses closed-loop PWM haptic actuator.",
            language="ja",
            is_public=True,
        )
        earlier_filed_later_pub_ref = PriorArtReference(
            ref_id="JP2025000123A",
            jurisdiction="JP",
            title="Earlier-Filed Later-Published Application",
            filing_date=date(2024, 5, 1),
            publication_date=date(2025, 11, 20),
            source_url="https://jplatpat.example.org/JP2025000123A",
            excerpt="Filed before priority date, published after priority date.",
            language="ja",
            is_public=True,
        )
        same_day_ref = PriorArtReference(
            ref_id="SYN-SAME-DAY",
            jurisdiction="US",
            title="Same Day Blog Post",
            publication_date=date(2024, 9, 12),
            source_url="https://blog.example.org/post",
            excerpt="Published on the priority date itself.",
            is_public=True,
        )
        post_ref = PriorArtReference(
            ref_id="SYN-POST-2025",
            jurisdiction="JP",
            title="Post-Priority Technical Note",
            filing_date=date(2025, 1, 15),
            publication_date=date(2025, 3, 31),
            source_url="https://archive.example.org/note",
            excerpt="Filed and published after earliest priority date.",
            is_public=True,
        )
        private_drive_ref = PriorArtReference(
            ref_id="LEAK-001",
            jurisdiction="JP",
            title="Internal Note",
            publication_date=date(2020, 1, 1),
            source_url="https://docs.google.com/document/d/1AbCdEfGhIjKlMnOp/edit",
            excerpt="Contains Drive link.",
            is_public=True,
        )

        self.assertEqual(classify_evidence(pre_ref, priority), EvidenceClass.RETROACTIVE_PRIOR_ART)
        self.assertEqual(classify_evidence(earlier_filed_later_pub_ref, priority), EvidenceClass.COUNSEL_REVIEW)
        self.assertEqual(classify_evidence(same_day_ref, priority), EvidenceClass.REJECTED_POST_PRIORITY)
        self.assertEqual(classify_evidence(post_ref, priority), EvidenceClass.REJECTED_POST_PRIORITY)
        self.assertEqual(classify_evidence(private_drive_ref, priority), EvidenceClass.REJECTED_PRIVATE_LEAK)

        screen = screen_prior_art_candidate(earlier_filed_later_pub_ref, priority)
        self.assertEqual(screen.evidence_class, EvidenceClass.COUNSEL_REVIEW)
        self.assertTrue(screen.requires_counsel_review)
        self.assertFalse(screen.is_exhaustive_search)
        self.assertFalse(screen.is_legal_determination)
        self.assertIn("never a novelty, validity, or exclusion decision", screen.screen_disclaimer.lower())

    def test_public_projection_scrubber_fails_closed(self) -> None:
        assert_public_projection_clean("Clean public patent citation JP2018999001A.")
        with self.assertRaises(PrivateLeakageError):
            assert_public_projection_clean("See https://drive.google.com/drive/folders/12345abc")
        with self.assertRaises(PrivateLeakageError):
            assert_public_projection_clean("Copied from 00_OPENIP_MOSH_PIT internal log")
        with self.assertRaises(PrivateLeakageError):
            assert_public_projection_clean("Contact owner@gmail.com for PRIVATE_LEDGER")

    def test_draft_is_not_publication_and_release_promotion_gates(self) -> None:
        draft = build_forward_defensive_publication(
            disclosure_id="DP-20261213-001",
            title_en="Open Modular PWM Haptic Reference Architecture",
            title_ja="オープンモジュラーPWM触覚リファレンスアーキテクチャ",
            disclosure_date=date(2026, 12, 13),
            technical_summary_en="Modular closed-loop PWM actuator architecture.",
            technical_summary_ja="モジュラー閉ループPWM触覚アクチュエータ仕様。",
            target_cpc_codes=["A61H19/00"],
            upstream_foundup_id="synthetic_haptics_open_hw",
        )
        self.assertEqual(draft.publication_status, "DRAFT")
        self.assertEqual(draft.digest_purpose, "CONTENT_INTEGRITY_ONLY")
        self.assertFalse(draft.bars_future_claims)
        self.assertFalse(draft.retroactive_prior_art_claim)

        # Negative cases: missing any of the 3 proofs keeps DRAFT
        missing_counsel = verify_defensive_publication_release(
            draft,
            is_publicly_accessible=True,
            public_artifact_url="https://archive.example.org/dp-001",
            matched_artifact_sha256=draft.content_sha256,
            independent_availability_date=date(2026, 12, 14),
            counsel_publication_approved=False,
        )
        self.assertEqual(missing_counsel.publication_status, "DRAFT")
        self.assertFalse(missing_counsel.bars_future_claims)

        mismatched_sha = verify_defensive_publication_release(
            draft,
            is_publicly_accessible=True,
            public_artifact_url="https://archive.example.org/dp-001",
            matched_artifact_sha256="0" * 64,
            independent_availability_date=date(2026, 12, 14),
            counsel_publication_approved=True,
        )
        self.assertEqual(mismatched_sha.publication_status, "DRAFT")
        self.assertFalse(mismatched_sha.bars_future_claims)

        missing_independent_date = verify_defensive_publication_release(
            draft,
            is_publicly_accessible=True,
            public_artifact_url="https://archive.example.org/dp-001",
            matched_artifact_sha256=draft.content_sha256,
            independent_availability_date=None,
            counsel_publication_approved=True,
        )
        self.assertEqual(missing_independent_date.publication_status, "DRAFT")
        self.assertFalse(missing_independent_date.bars_future_claims)

        not_accessible = verify_defensive_publication_release(
            draft,
            is_publicly_accessible=False,
            public_artifact_url="https://archive.example.org/dp-001",
            matched_artifact_sha256=draft.content_sha256,
            independent_availability_date=date(2026, 12, 14),
            counsel_publication_approved=True,
        )
        self.assertEqual(not_accessible.publication_status, "DRAFT")
        self.assertFalse(not_accessible.bars_future_claims)

        with self.assertRaises(PrivateLeakageError):
            verify_defensive_publication_release(
                draft,
                is_publicly_accessible=True,
                public_artifact_url="https://docs.google.com/document/d/1AbCdEfGhIjKlMnOp/edit",
                matched_artifact_sha256=draft.content_sha256,
                independent_availability_date=date(2026, 12, 14),
                counsel_publication_approved=True,
            )

        # Positive case: all 3 proofs satisfied -> PUBLISHED
        published = verify_defensive_publication_release(
            draft,
            is_publicly_accessible=True,
            public_artifact_url="https://archive.example.org/dp-001",
            matched_artifact_sha256=draft.content_sha256,
            independent_availability_date=date(2026, 12, 14),
            counsel_publication_approved=True,
        )
        self.assertEqual(published.publication_status, "PUBLISHED")
        self.assertTrue(published.bars_future_claims)
        self.assertFalse(published.retroactive_prior_art_claim)

    def test_bilingual_dossier_and_forward_defensive_publication(self) -> None:
        filing = PatentFeedNormalizer().normalize_batch(_synthetic_raw_feed())[0]
        pre_ref = PriorArtReference(
            ref_id="JP2018999001A",
            jurisdiction="JP",
            title="Prior Haptic Control System",
            publication_date=date(2018, 10, 11),
            source_url="https://jplatpat.example.org/JP2018999001A",
            excerpt="Discloses closed-loop PWM haptic actuator.",
            language="ja",
        )
        earlier_filed_ref = PriorArtReference(
            ref_id="JP2025000123A",
            jurisdiction="JP",
            title="Earlier-Filed Later-Published Application",
            filing_date=date(2024, 5, 1),
            publication_date=date(2025, 11, 20),
            source_url="https://jplatpat.example.org/JP2025000123A",
            excerpt="Filed before priority date, published later.",
            language="ja",
        )
        post_ref = PriorArtReference(
            ref_id="SYN-POST-2025",
            jurisdiction="JP",
            title="Post-Priority Disclosure",
            publication_date=date(2025, 4, 1),
            source_url="https://archive.example.org/post",
            excerpt="Cannot be retroactive prior art.",
        )
        forward_pub = build_forward_defensive_publication(
            disclosure_id="DP-20261213-001",
            title_en="Open Modular PWM Haptic Reference Architecture",
            title_ja="オープンモジュラーPWM触覚リファレンスアーキテクチャ",
            disclosure_date=date(2026, 12, 13),
            technical_summary_en="Open hardware reference specification.",
            technical_summary_ja="オープンハードウェア参照仕様。",
            target_cpc_codes=["A61H19/00"],
            upstream_foundup_id="synthetic_haptics_open_hw",
        )
        mapping = ClaimElementMapping(
            claim_number=1,
            claim_element="haptic actuator controlled via closed-loop PWM",
            prior_art_ref_id="JP2018999001A",
            mapping_rationale_en="Explicitly disclosed in JP2018999001A abstract.",
            mapping_rationale_ja="JP2018999001Aの要約に明示的に開示されている。",
        )

        dossier = build_bilingual_dossier(
            dossier_id="DOSSIER-SYN-001",
            ticket_id="OPENIP-MONITOR-DAE-20261213",
            filing=filing,
            candidate_refs=[pre_ref, earlier_filed_ref, post_ref],
            claim_mappings=[mapping],
            forward_disclosures=[forward_pub],
            as_of_date=date(2026, 12, 13),
        )

        self.assertTrue(dossier.human_review_required)
        self.assertFalse(dossier.autonomous_filing_allowed)
        self.assertTrue(dossier.satire_separated)
        self.assertFalse(forward_pub.retroactive_prior_art_claim)
        self.assertEqual(forward_pub.publication_status, "DRAFT")
        self.assertEqual(len(dossier.retroactive_prior_art), 1)
        self.assertEqual([r.ref_id for r in dossier.counsel_review_refs], ["JP2025000123A"])
        self.assertEqual(dossier.rejected_post_priority_refs, ("SYN-POST-2025",))
        self.assertIn("Section A — Screened Pre-Priority-Date Public Prior Art", dossier.markdown_en)
        self.assertIn("COUNSEL_REVIEW", dossier.markdown_en)
        self.assertIn("DRAFT — Not Published", dossier.markdown_en)
        self.assertIn("does not bar future claims", dossier.markdown_en)
        self.assertIn("セクションA — 優先日前の確認済み公開先行技術", dossier.markdown_ja)
        self.assertIn("COUNSEL_REVIEW", dossier.markdown_ja)
        self.assertIn("DRAFT — 未公開", dossier.markdown_ja)
        self.assertIn("将来出願阻止効なし", dossier.markdown_ja)
        self.assertEqual(len(dossier.content_sha256), 64)

    def test_end_to_end_bounded_pipeline_sweep(self) -> None:
        def provider(_filing: PatentFiling) -> list[PriorArtReference]:
            return [
                PriorArtReference(
                    ref_id="JP2018999001A",
                    jurisdiction="JP",
                    title="Prior Haptic Control System",
                    publication_date=date(2018, 10, 11),
                    source_url="https://jplatpat.example.org/JP2018999001A",
                    excerpt="Closed-loop PWM haptic actuator.",
                )
            ]

        pipeline = MonitoringDAEPipeline(_synthetic_profiles(), prior_art_provider=provider)
        result = pipeline.run_bounded_sweep(
            raw_feed_records=_synthetic_raw_feed(),
            ticket_id="OPENIP-MONITOR-DAE-20261213",
            as_of_date=date(2026, 12, 13),
        )

        self.assertEqual(result["ingested_count"], 2)
        self.assertEqual(len(result["triaged_decisions"]), 2)
        self.assertEqual(len(result["queued_dossiers"]), 1)
        self.assertFalse(result["autonomous_filing_executed"])
        self.assertTrue(result["human_review_required"])

        # Re-running same batch must deduplicate to 0 newly ingested records
        repeat = pipeline.run_bounded_sweep(
            raw_feed_records=_synthetic_raw_feed(),
            ticket_id="OPENIP-MONITOR-DAE-20261213",
            as_of_date=date(2026, 12, 13),
        )
        self.assertEqual(repeat["ingested_count"], 0)
        self.assertEqual(len(repeat["queued_dossiers"]), 0)


if __name__ == "__main__":
    unittest.main()
