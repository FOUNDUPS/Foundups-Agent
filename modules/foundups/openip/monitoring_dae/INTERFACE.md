# INTERFACE.md — `modules/foundups/openip/monitoring_dae/`

## Public Entrypoints
- `PatentFeedNormalizer.normalize_batch(raw_records, seen_keys=None) -> list[PatentFiling]`
- `FoundUpSchemaMatcher.evaluate(filing, as_of_date) -> TriageDecision`
- `assess_jp_pct_route(filing, as_of_date) -> JpPctAssessment`
- `compute_jp_pct_window(priority_date, as_of_date) -> tuple[date, int]`
- `compute_wsp15_score(overlap_score, days_until_jp_deadline, matched_foundup_count, claim_count, jp_route_status=None) -> WSP15Score`
- `classify_evidence(ref, target_priority_date) -> EvidenceClass`
- `screen_prior_art_candidate(ref, target_priority_date) -> PriorArtScreenResult`
- `assert_public_projection_clean(text) -> None` (raises `PrivateLeakageError`)
- `build_forward_defensive_publication(...) -> DefensivePublicationRecord`
- `verify_defensive_publication_release(...) -> DefensivePublicationRecord`
- `build_bilingual_dossier(...) -> BilingualDossier`
- `MonitoringDAEPipeline.run_bounded_sweep(raw_feed_records, ticket_id, as_of_date) -> dict[str, Any]`

## Invariants
1. `BilingualDossier.human_review_required` is always `True`.
2. `BilingualDossier.autonomous_filing_allowed` is always `False`.
3. `BilingualDossier.satire_separated` is always `True`.
4. `DefensivePublicationRecord.retroactive_prior_art_claim` is always `False`.
5. `build_forward_defensive_publication(...)` always produces `publication_status="DRAFT"`, `digest_purpose="CONTENT_INTEGRITY_ONLY"`, and `bars_future_claims=False`; promotion to `"PUBLISHED"` requires a version-matched publicly accessible artifact, an independently evidenced availability date, and explicit human/counsel approval.
6. `assess_jp_pct_route(...)` explicitly distinguishes `NOT_APPLICABLE`, `NEEDS_VERIFICATION`, `UPCOMING_ESTIMATE`, and `ELAPSED_ESTIMATE`, keeps `is_authoritative_deadline=False` separate from `verified_national_phase_status`, and never allows an elapsed window to inflate due-soon urgency.
7. `classify_evidence(...)` is a non-exhaustive pre-priority screen (never a novelty, validity, or exclusion decision) and routes earlier-filed / later-published candidates (`filing_date < target_priority_date`, `publication_date >= target_priority_date`) to `EvidenceClass.COUNSEL_REVIEW`.
8. No Google Drive URLs, internal Mosh Pit names, private ledger tokens, or personal `@gmail.com` addresses may pass `assert_public_projection_clean`.
