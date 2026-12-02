# ClassAction FoundUp Interface (`modules/foundups/classaction`)

## Public Python Contracts (`modules.foundups.classaction.src`)

### 1. Graph Contract (`graph_contract.py`)
- `build_classaction_graph() -> dict`: Builds canonical `classaction_graph.v1` reconciling `sector.classaction.foundups` (`tile:foundup:classaction`), `CUBE-CA-001`, `CUBE-CA-002`, `TILE-DOC-00..05`, `TILE-PLUS-PROPOSE`, and 4 skill summary tiles.
- `project_public_graph(graph) -> dict`: Strips `restricted_body`, `counsel_notes`, `private_source_url`, `submitter_identity`, and `raw_quarantine_payload`, marking non-public tiles as `public_preview_only=True`.
- `validate_classaction_graph(graph) -> list[str]`: Validates unique IDs, acyclic primary containment, valid `A_rel` targets, `wsp80_orchestration_authority == False`, and zero leak of restricted fields in `public_mall` scope.

### 2. Gate Adapter (`gate_adapter.py`)
- `ClassActionGateAdapter(mode, environment, clerk_policy=None, counsel_entitlements=None, revocation_store=None)`:
  - Reuses `ClerkIntakePolicy` and `_verify_session` from `modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake`.
  - Rejects `POC_TRANSPARENT` in `production`.
  - Denies `RESTRICTED_COUNSEL` in `POC_TRANSPARENT` (no restricted asset bypass).
  - Enforces RS256 Bearer + allowed `Origin`, revocation check, and per-case scope (`CUBE-CA-001` vs `CUBE-CA-002`) in `ZERO_TRUST_ENFORCED`, failing closed when `clerk_policy` is missing.
- `validate_allowlisted_return_route(candidate) -> str | None`: Permits only same-origin relative paths under `/member/`, `/f/classaction`, or `/classaction/` without credentials or token/PII query parameters.

### 3. Intake Adapters (`intake_adapters.py`)
- Distinct versioned adapters: `ClaimantIntakeAdapter`, `AttorneyEntryAdapter`, `ProposalIntakeAdapter`, `FeedbackIntakeAdapter`.
- `submit_stage1_synthetic(...)`: Accepts only registered synthetic fixture IDs; rejects arbitrary user-entered text and attachments with `Stage1SyntheticError`; supports deterministic idempotency keys and simulated retryable provider failure.
- Google Forms endpoints and field entry IDs are unverified (`forms_endpoint_verified=False`) and disabled in Stage 1.

### 4. Proposal Quarantine (`proposal_quarantine.py`)
- `ProposalQuarantineStore`: Bounded `CA-v1` intake (`16 KiB` cap, per-submitter rate limit, SHA-256 content deduplication, private quarantine isolation).
- `promote(proposal_id)` requires 2 distinct `EVIDENCED_PASS` assessments + designated counsel approval matching the current `content_sha256`.
- `revise_proposal(...)` recomputes `content_sha256` and clears prior assessments and approvals.

### 5. Attorney Vetting (`attorney_vetting.py`)
- `evaluate_vetting_packet(packet) -> VettingDecision`: Requires active Bar record, non-free firm domain, verified identity (`domain_heuristic_only`/`unverified` rejected), conflict screening without unresolved findings or outage (`SCREENING_OUTAGE`/`UNAVAILABLE`/`NO_MATCH_FOUND` never auto-approve), designated counsel admission, and explicit `revalidate_after_utc`.

### 6. Crypto, Watermark & OPSEC (`crypto_watermark_opsec.py`)
- `sha256_digest`, `sign_ed25519`, `verify_ed25519`: Separated integrity hashing and key-possession checks (neither grants access or proves licensure; zero embedded private keys).
- `create_watermark_record`: Non-destructive deterrence metadata (`prevents_copying=False`, `proves_leaker_identity=False`, `survives_screenshots=False`, rejects claimant identifiers).
- `screen_sensitive_patterns`: Supplemental OPSEC screening (`classification_certified=False`, `halt_flow=True` on match, `storage_model="logical_segregation"`).

### 7. Public Editions Registry (`public_editions.py`)
- `PUBLIC_EDITIONS_BY_ID`, `list_public_editions(case_id=None)`, `get_public_edition(doc_id, case_id=None, edition_revision=None, section_anchor=None)`, `check_edition_supersession(doc_id, requested_revision)`: Serves all 6 open `PUBLIC_APPROVED`/`PUBLIC_OPEN` editions (`TILE-DOC-00..05`) with deterministic `sha256:...` revisions, explicit `CUBE-CA-001` vs `CUBE-CA-002` case isolation (no silent fallback), and supersession detection.

### 8. Scoped Unlisted Reaction Service (`reaction_service.py`)
- `ClassActionReactionService(db_path)` (SQLite WAL): manages TTL capture intents with allowlisted `return_to` (`play.foundups.com`, `classaction.foundups.com`, `foundups.com`, `foundupscom--*.web.app`, localhost), idempotent `attach_reaction` (`<=60_000 ms`, `segment_count == 1`, forced `unlisted`, `public_playlist == False`, `embeddable == True`, `link_reshare_consent == True`), moderation (`approve`/`reject`), author withdrawal, provider-drift delisting, and audience-before-pagination discovery.

### 9. Workflows, FAM Compute & Attorney Service (`workflows_service.py`)
- `ClassActionWorkflowsService(db_path, fam_market=None)` (SQLite WAL + `InMemoryAgentMarket`): quarantined member documentation contributions, `ensure_access` + atomic reserve/debit/release FAM compute assignment, Red Dog structural analysis, durable `CA-v1` quarantine + `content_sha256`-bound child FoundUp promotion, attorney interest vs revocable case-scoped counsel vetting, and deduplicated non-binding coalition endorsement ballots.

### 10. p.fMALL FastAPI ClassAction Endpoints (`modules/foundups/pfmall/http_api.py`)
- `GET /pfmall/classaction/editions`, `GET /pfmall/classaction/editions/{doc_id}`
- `GET /pfmall/classaction/reactions` (`Private, no-store`; non-guest requires RS256 session; `counsel` requires vetted access for requested `case_id`)
- `POST /pfmall/classaction/reactions/intent`, `POST /pfmall/classaction/reactions/attach`, `POST /pfmall/classaction/reactions/{reaction_id}/withdraw`
- Operator-gated `POST` routes (`_require_classaction_operator` via `app.state.classaction_operator_handles` or `TileGraphAuthPolicy.is_architect`): `/reactions/{reaction_id}/moderate`, `/reactions/{reaction_id}/provider-sync`, `/proposals/{proposal_id}/promote`, `/attorney/vetting`
- `POST /pfmall/classaction/documentation`, `POST /pfmall/classaction/compute/assign`, `POST /pfmall/classaction/reddog/analyze`, `POST /pfmall/classaction/proposals`, `POST /pfmall/classaction/attorney/interest`, `GET /pfmall/classaction/attorney/counsel-workspace`, `POST /pfmall/classaction/endorsements`
