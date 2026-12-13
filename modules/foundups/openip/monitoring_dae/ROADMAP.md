# Roadmap — `modules/foundups/openip/monitoring_dae/`

## Stage 1 — Offline Synthetic Prototype (Current)
- Deterministic patent feed normalization and `(jurisdiction, publication_number, family_id)` deduplication (`PatentFeedNormalizer`).
- FoundUp technical schema matching, 30-month Japan PCT deadline math, and WSP 15 MPS scoring (`FoundUpSchemaMatcher`).
- Strict pre-priority-date prior-art classification (`publication_date < target_priority_date`) and fail-closed private-projection scrubbing (`prior_art_gate`).
- Bilingual EN/JP examiner dossier generation and non-retroactive forward defensive publication receipts (`dossier_builder`).
- Offline synthetic test coverage (`tests/test_openip_monitoring_dae.py`) registered in `WSP_knowledge/WSP_Test_Registry.json`.

## Stage 2 — Bounded ClassAction Integration (Pending Review)
- Wire typed cross-FoundUp links to ClassAction's approved public evidence reader, proposal quarantine, moderation, and counsel review queues without duplicating legal-backend or registry services.
- Reconcile `defensive_publication` skill proposal (`SKILLz.md`) with `modules/ai_intelligence/ai_overseer/skillz/defensive_publication/` under WSP 95 once PR #2548 lands.

## Stage 3 — Authorized Public Feed Adapters & Human Counsel Gates (Unimplemented)
- Qualify authorized public feed providers (USPTO, WIPO PCT, J-PlatPat) for terms, rate limits, retention, budget, and bounded cadence before enabling live sweeps.
- Preserve `autonomous_filing_allowed = False` and `human_review_required = True` across all downstream publication/observation workflows.
