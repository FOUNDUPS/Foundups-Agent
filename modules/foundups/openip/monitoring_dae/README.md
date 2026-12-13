# OpenIP Monitoring DAE & `defensive_publication` Prototype

- **Ticket**: `OPENIP-MONITOR-DAE-20261213` (child of `OPENIP-20261209`)
- **Status**: `TESTED_LOCAL` / `PROPOSED` (offline acceptance hardening applied)
- **Target Repo Path**: `modules/foundups/openip/monitoring_dae/`
- **WSP Alignment**: `WSP_00`, `WSP_15` (`P1 / MPS 15`), `WSP_49`, `WSP_58`, `WSP_95`, `WSP_97`, `WSP_104`, `WSP_109`

## Architecture Overview
1. **Feed Normalization & Deduplication (`triage_engine.PatentFeedNormalizer`)**: Normalizes authorized public patent feeds (USPTO / WIPO PCT / J-PlatPat), explicitly distinguishes `published_application`, `pending_application`, `granted_patent`, `pct_published`, and `unconfirmed`, and deduplicates by canonical `(jurisdiction, publication_number, family_id)`.
2. **JP PCT Route Classification & WSP 15 Triage (`triage_engine.assess_jp_pct_route`, `FoundUpSchemaMatcher`)**: Classifies JP PCT routes (`NOT_APPLICABLE`, `NEEDS_VERIFICATION`, `UPCOMING_ESTIMATE`, `ELAPSED_ESTIMATE`), keeps non-authoritative 30-month calendar estimates cleanly separated from independently verified national-phase status, ensures elapsed windows never inflate due-soon urgency, and assigns a deterministic `WSP 15` `MPS` score (`C + I + D + Im`).
3. **Non-Exhaustive Pre-Priority Screen & Fail-Closed Privacy Guard (`prior_art_guard.classify_evidence`, `screen_prior_art_candidate`)**:
   - Rejects any non-public or private-marker reference (`REJECTED_PRIVATE_LEAK`, plus `PrivateLeakageError` on public projection scrub).
   - Strictly enforces `publication_date < target_priority_date` for ordinary retroactive prior art, routes earlier-filed / later-published candidates (`filing_date < target_priority_date`, `publication_date >= target_priority_date`) to `COUNSEL_REVIEW`, and never makes a novelty, validity, or legal exclusion decision.
4. **Bilingual Examiner Dossier & Forward Defensive Publication Drafts (`dossier_builder`)**: Produces structured EN + JP Markdown dossiers and caller-dated `DRAFT` defensive publications with SHA-256 content-integrity digests (never claiming a draft bars future claims; promotion to `PUBLISHED` requires a version-matched publicly accessible artifact, independently evidenced availability date, and human/counsel review), enforcing `human_review_required = True`, `autonomous_filing_allowed = False`, and `satire_separated = True`.

## ClassAction Reuse Boundary
OpenIP links to ClassAction via a typed cross-FoundUp relationship and reuses ClassAction's public evidence reader, proposal quarantine, moderation, and counsel gates. This module contains zero duplicate legal-backend or registry code.

## Running Local Verification
Zero external dependencies (Python 3.11+ standard library only; compatible with both `unittest` and `pytest`):

```bash
python -B -m pytest modules/foundups/openip/monitoring_dae/tests/test_openip_monitoring_dae.py -v
python -B -m unittest modules/foundups/openip/monitoring_dae/tests/test_openip_monitoring_dae.py -v
```
