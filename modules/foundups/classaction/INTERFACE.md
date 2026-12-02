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

### 8. Scoped unlisted reaction service

The ordinary `modules.foundups.pfmall.http_api:app` ASGI process opens the SQLite WAL ledger at startup when its operator supplies `PFMALL_CLASSACTION_CONFIG_FILE`. It closes the database on shutdown. The configuration file accepts an absolute private `data_directory`, lists of server-issued Clerk handles in `admitted_member_actors` and `operator_actors`, and an optional absolute `youtube_api_key_file`. Operators must also be admitted members. The existing `PFMALL_CLERK_POLICY_FILE` supplies the RS256 verification key, issuer and approved Mall origins. Keep both configuration files, the provider key and the persistent database outside the static hosting tree. Route `/pfmall/classaction/*` from the Mall origin to this process.

An admitted member calls `POST /pfmall/classaction/reactions/intent` for a document edition. The default lifetime is 15 minutes. The Mall keeps its Clerk credential and server-issued intent token. A successful `POST /pfmall/classaction/reactions/attach` requires that same actor and intent, a unique idempotency key, one unlisted segment of at most 60 seconds, and affirmative link-reshare consent. An explicit `PUBLIC_APPROVED` audience also requires `guest_viewing_consent: true`. A `MEMBER_ONLY` attachment uses `false`. An identical retry returns the original receipt. Attachments start in `pending_review`.

An admitted operator calls `POST /pfmall/classaction/reactions/{id}/moderate` with `decision: "approve"` and the result of their publishing-channel playlist review in `in_public_playlist`. The server reads the recorded video ID from YouTube and checks its privacy, processing, duration and embeddability. Approval requires a successful read and no public playlist placement. Operator `POST /pfmall/classaction/reactions/{id}/provider-sync` refreshes the observation and removes ineligible clips from discovery. Discovery requires a provider observation within 24 hours. The host's review process owns refresh and renewal. Missing verifier configuration closes new capture and approval with HTTP 503.

Video queries require a case, a document, or the explicit ClassAction root scope `foundup_id=classaction`. The root spans the established case/document pairs. The server applies review, audience, consent and provider eligibility before pagination. Media records omit actor handles, idempotency keys and capture intents. The guest query requires explicit viewer consent. A withdrawal remains effective across future provider checks. Legacy rows need current provider evidence and explicit author guest consent to appear to guests.

### 9. Workflows, FAM Compute & Attorney Service (`workflows_service.py`)

The configured ClassAction host also opens a private `workflows.sqlite3` database. A documentation contribution requires a citation URL, source revision, current edition revision, case, explicit private-review consent and an idempotency key. A matching retry retrieves its original receipt. Case proposals are private, bound to a content hash, and can be revised by their submitter.

The host can supply `app.state.classaction_workflow_owners` with a trusted proposal review reader, a governed child registry, and a vetting packet reader. Promotion checks two evidenced independent assessments and designated counsel approval against the current revision. It confirms an existing Genesis registration with immutable `parent_foundup_id`, `proposal_id` and `content_sha256`. Genesis owns child creation. An operator requesting attorney vetting triggers evaluation of the case-specific evidence packet. The roster requires a dated bar, identity and conflict review, designated counsel admission, unexpired revalidation and explicit candidate consent. A packet outage records `review_required`. Revocation removes the candidate from the ballot and tally.

The private host configuration can include `endorsement_electorates` mapping a case ID to its admitted member voter handles. Members in that electorate can read the case ballot, endorse a listed candidate by opaque candidate ID, replace their vote, and withdraw it. Changes are recorded in SQLite. Compute settlement, RedDog analysis and opening a protected workspace require their respective owners. Their routes return HTTP 503 while those integrations are unavailable.

The public, uncached `GET /pfmall/classaction/capabilities` returns `member_actions_available` for the exact request origin when the ClassAction identity, admission and workflow services are bound. Firebase preview channels additionally require a Clerk development issuer under `clerk.accounts.dev` for member actions.

### 10. p.fMALL FastAPI ClassAction Endpoints (`modules/foundups/pfmall/http_api.py`)
- `GET /pfmall/classaction/editions`, `GET /pfmall/classaction/editions/{doc_id}`
- `GET /pfmall/classaction/reactions` (`Private, no-store`; non-guest requires RS256 session; `counsel` requires vetted access for requested `case_id`)
- `POST /pfmall/classaction/reactions/intent`, `POST /pfmall/classaction/reactions/attach`, `POST /pfmall/classaction/reactions/{reaction_id}/withdraw`
- Operator-gated `POST` routes (`_require_classaction_operator` via `app.state.classaction_operator_handles` or `TileGraphAuthPolicy.is_architect`): `/reactions/{reaction_id}/moderate`, `/reactions/{reaction_id}/provider-sync`, `/proposals/{proposal_id}/promote`, `/attorney/vetting`
- `POST /pfmall/classaction/documentation`, `POST /pfmall/classaction/compute/assign`, `POST /pfmall/classaction/reddog/analyze`, `POST /pfmall/classaction/proposals`, `POST /pfmall/classaction/proposals/{proposal_id}/revise`, `POST /pfmall/classaction/attorney/interest`, `GET /pfmall/classaction/attorney/counsel-workspace`, `GET|POST /pfmall/classaction/endorsements`
