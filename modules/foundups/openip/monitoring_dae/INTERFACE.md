# INTERFACE.md — `modules/foundups/openip/monitoring_dae/`

## Public Entrypoints
- `PatentFeedNormalizer.normalize_batch(raw_records, seen_keys=None) -> list[PatentFiling]`
- `FoundUpSchemaMatcher.evaluate(filing, as_of_date) -> TriageDecision`
- `compute_jp_pct_window(priority_date, as_of_date) -> tuple[date, int]`
- `compute_wsp15_score(overlap_score, days_until_jp_deadline, matched_foundup_count, claim_count) -> WSP15Score`
- `classify_evidence(ref, target_priority_date) -> EvidenceClass`
- `assert_public_projection_clean(text) -> None` (raises `PrivateLeakageError`)
- `build_forward_defensive_publication(...) -> DefensivePublicationRecord`
- `build_bilingual_dossier(...) -> BilingualDossier`
- `MonitoringDAEPipeline.run_bounded_sweep(raw_feed_records, ticket_id, as_of_date) -> dict[str, Any]`

## Invariants
1. `BilingualDossier.human_review_required` is always `True`.
2. `BilingualDossier.autonomous_filing_allowed` is always `False`.
3. `BilingualDossier.satire_separated` is always `True`.
4. `DefensivePublicationRecord.retroactive_prior_art_claim` is always `False`.
5. No Google Drive URLs, internal Mosh Pit names, private ledger tokens, or personal `@gmail.com` addresses may pass `assert_public_projection_clean`.
