---
name: case-proposal-validator
description: Govern CA-v1 bounded proposal intake, private quarantine, SHA-256 deduplication, dual independent evidence assessment, and revision-bound counsel promotion.
---

# case-proposal-validator

Governs `TILE-PLUS-PROPOSE` proposal validation and private quarantine isolation.

## Contract Rules
1. Enforce `CA-v1` size bounds (`16 KiB` default), per-submitter rate limits, and canonical `content_sha256` deduplication.
2. Keep submitted proposals in private quarantine (`QUARANTINED`), completely excluded from claimant-facing Mall catalogs, public search, and public exports.
3. Promotion to `PUBLIC_APPROVED` requires BOTH:
   - Two distinct, non-submitter assessors (`assessor_id` distinct and `!= submitter_id`) with non-empty `evidence_refs` and `verdict == "EVIDENCED_PASS"`.
   - Designated counsel approval (`approved == True`) bound to the exact current `content_sha256`.
4. Any content edit recomputes `content_sha256`, increments `revision`, resets status to `QUARANTINED`, and invalidates all prior assessments and counsel approvals.
5. Automated summarization or rewriting must never invent facts, denials, or legal clearance.
6. Reference implementation: `modules/foundups/classaction/src/proposal_quarantine.py`.
