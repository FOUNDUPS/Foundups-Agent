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
    MonitoringDAEPipeline,
    PatentFeedNormalizer,
    PatentFiling,
    PatentStatus,
    PriorArtReference,
    PrivateLeakageError,
    assert_public_projection_clean,
    build_bilingual_dossier,
    build_forward_defensive_publication,
    classify_evidence,
    compute_jp_pct_window,
    compute_wsp15_score,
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
        # Unrelated filing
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
            "family_id": "FAM-SYN-999",
            "source_url": "https://patents.example.org/US20990099999A1",
        },
    ]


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

    def test_schema_matcher_and_wsp15_triage(self) -> None:
        normalizer = PatentFeedNormalizer()
        filings = normalizer.normalize_batch(_synthetic_raw_feed())
        matcher = FoundUpSchemaMatcher(_synthetic_profiles())

        hit = matcher.evaluate(filings[0], as_of_date=date(2026, 12, 13))
        self.assertTrue(hit.requires_prior_art_sweep)
        self.assertEqual(hit.matched_foundups, ("synthetic_haptics_open_hw",))
        self.assertGreaterEqual(hit.overlap_score, 0.75)
        self.assertEqual(hit.wsp15.priority_band, "P0")  # C:2 + I:5 + D:5 + Im:5 = 17

        miss = matcher.evaluate(filings[1], as_of_date=date(2026, 12, 13))
        self.assertFalse(miss.requires_prior_art_sweep)
        self.assertEqual(miss.matched_foundups, ())
        self.assertEqual(miss.overlap_score, 0.0)

    def test_wsp15_validation_bounds(self) -> None:
        score = compute_wsp15_score(0.6, 120, 2, 6)
        self.assertEqual(score.total, 15)
        self.assertEqual(score.priority_band, "P1")
        with self.assertRaises(ValueError):
            WSP15Score(complexity=0, importance=3, deferability=3, impact=3)

    def test_strict_pre_priority_and_privacy_gate(self) -> None:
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
            publication_date=date(2025, 3, 31),
            source_url="https://archive.example.org/note",
            excerpt="Published after earliest priority date.",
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
        self.assertEqual(classify_evidence(same_day_ref, priority), EvidenceClass.REJECTED_POST_PRIORITY)
        self.assertEqual(classify_evidence(post_ref, priority), EvidenceClass.REJECTED_POST_PRIORITY)
        self.assertEqual(classify_evidence(private_drive_ref, priority), EvidenceClass.REJECTED_PRIVATE_LEAK)

    def test_public_projection_scrubber_fails_closed(self) -> None:
        assert_public_projection_clean("Clean public patent citation JP2018999001A.")
        with self.assertRaises(PrivateLeakageError):
            assert_public_projection_clean("See https://drive.google.com/drive/folders/12345abc")
        with self.assertRaises(PrivateLeakageError):
            assert_public_projection_clean("Copied from 00_OPENIP_MOSH_PIT internal log")
        with self.assertRaises(PrivateLeakageError):
            assert_public_projection_clean("Contact owner@gmail.com for PRIVATE_LEDGER")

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
            technical_summary_en="Timestamped open hardware specification blocking future follow-on claims.",
            technical_summary_ja="将来の後続出願を牽制するタイムスタンプ付きオープンハードウェア仕様。",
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
            candidate_refs=[pre_ref, post_ref],
            claim_mappings=[mapping],
            forward_disclosures=[forward_pub],
            as_of_date=date(2026, 12, 13),
        )

        self.assertTrue(dossier.human_review_required)
        self.assertFalse(dossier.autonomous_filing_allowed)
        self.assertTrue(dossier.satire_separated)
        self.assertFalse(forward_pub.retroactive_prior_art_claim)
        self.assertEqual(len(dossier.retroactive_prior_art), 1)
        self.assertEqual(dossier.rejected_post_priority_refs, ("SYN-POST-2025",))
        self.assertIn("Section A — Verified Pre-Priority-Date Prior Art", dossier.markdown_en)
        self.assertIn("セクションA — 優先日前の確認済み先行技術", dossier.markdown_ja)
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
