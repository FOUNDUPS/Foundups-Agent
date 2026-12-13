# Roadmap — `modules/foundups/openip/monitoring_dae/`

## Stage 1 — Offline Synthetic Prototype (Current)
- Deterministic patent feed normalization and `(jurisdiction, publication_number, family_id)` deduplication (`PatentFeedNormalizer`).
- JP PCT route classification (`NOT_APPLICABLE`, `NEEDS_VERIFICATION`, `UPCOMING_ESTIMATE`, `ELAPSED_ESTIMATE`), non-authoritative 30-month Japan PCT window estimates, and WSP 15 MPS scoring (`FoundUpSchemaMatcher`).
- Non-exhaustive pre-priority-date screening (`publication_date < target_priority_date`), earlier-filed / later-published `COUNSEL_REVIEW` routing, and fail-closed private-projection scrubbing (`prior_art_guard`).
- Bilingual EN/JP examiner dossier generation and caller-dated `DRAFT` defensive publication receipts with 3-proof release promotion checks (`dossier_builder`).
- Offline synthetic test coverage (`tests/test_openip_monitoring_dae.py`) registered in `WSP_knowledge/WSP_Test_Registry.json`.

## Stage 2 — Bounded ClassAction Integration (Pending Review)
- Wire typed cross-FoundUp links to ClassAction's approved public evidence reader, proposal quarantine, moderation, and counsel review queues without duplicating legal-backend or registry services.
- Reconcile `defensive_publication` skill proposal (`SKILLz.md`) with `modules/ai_intelligence/ai_overseer/skillz/defensive_publication/` under WSP 95.

## Stage 3 — Authorized Public Feed Adapters & Human Counsel Gates (Unimplemented)
- Qualify authorized public feed providers (USPTO, WIPO PCT, J-PlatPat) for terms, rate limits, retention, budget, and bounded cadence before enabling live sweeps.
- Preserve `autonomous_filing_allowed = False` and `human_review_required = True` across all downstream publication/observation workflows.
