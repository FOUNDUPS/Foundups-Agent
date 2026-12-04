## 2026-12-03 — AI Koban scouting instruction prototype

- Added `skillz/aikoban_site_scout/SKILLz.md` and README discovery under the existing `esingularity_001` owner. Site evidence, ownership research, economic-model handoff, bilingual views and proposed lifecycle retain one canonical site identity.
- Reused the shared FoundUp onboarder/topology and existing financial, Work, contact and Mosh Pit owners. Live campaign state and provider bindings remain private; no compute, outreach, catalog publication or new FoundUp is created.
- Validated prototype frontmatter and relative source links; independently reviewed evidence, authority and privacy boundaries. No executor, production registry entry or runtime qualification added. WSP 22/50/71/95/97/99/109.

## 2026-11-30 — Recover YUMORI financial model engine, data, docs, skill, and tests

- Recovered the deterministic YUMORI Python calculation engine (`src/yumori_{capacity_allocation,capacity_economics,facility_history,feasibility_export,feasibility_finance,financial_catalog,financial_export,financial_model,financial_service,financial_snapshot,price_reconciliation}.py` + `http_api.py`), reference data (`data/finance/{catalog_v1,facility_history_v1,global_market_benchmarks_v1}.json`), architecture/audit docs (`docs/YUMORI_*.md`), `.claude/skills/yumori-financial-model/SKILL.md` (projected to `.agents/skills/yumori-financial-model/SKILL.md`), `skillz/yumori_financial_model/SKILLz.md`, and `11` test modules (`tests/test_yumori_*.py`) from backup commit `c61c3398d`.
- Guarded optional `fastapi`/`httpx` dependencies in `tests/test_yumori_finance_http_api.py` via `pytest.importorskip` so pytest-only validation runs cleanly without altering CI workflow dependencies. Allowed non-revenue PPP catalog treatments `PUBLIC_STUDY_SUPPORT_NOT_PROJECT_REVENUE` and `CONTRACTING_ROUTE_NOT_PROJECT_REVENUE` (still `counts_as_committed_project_funding = False`), and registered `yumori_financial_model` in `modules/infrastructure/wre_core/skillz/skills_registry_v2.json`. Preserved current `main` `yumori_contact_ledger` and `frontend/*` untouched. WSP 10/15/22/49/50/97.

## 2026-11-27 — Recover scoped correspondence receipt policy

- Reconcile the `GMAIL_RECEIPT_REQUIRED` obligation retained by
  [PR #1648](https://github.com/FOUNDUPS/Foundups-Agent/pull/1648#issuecomment-6358466590)
  from the existing #1645 source `4b316c976aa3cdba21b901191159716f3d58631d`
  into `skillz/yumori_moshpit/SKILLz.md`. Keep material top-level activity
  separate from complete, private per-message evidence within the authorized
  project/mailbox/date/as-of scope. Preserve event-date precision, state classes,
  primary-ID reconciliation, destination readback and the no-resend boundary.
- Extend the canonical skill only; preserve existing brand, chronology, native
  Docs, privacy and contact-preflight contracts. No duplicate skill, registry,
  manifest, sender or activity ledger. The original #1648 runtime/reader work
  remains open; this recovers only its manual receipt-policy obligation.
- WSP 15 C2/I3/D3/Impact3 = 11/P2; docs plane. Source-bound lexical retrieval
  identifies base `1e7d6992f2cfa472cea5cdcf586aa95a8fcc20b0` with UNKNOWN semantic
  freshness and an index gap. Direct source/skill/test comparison supplies the
  scoped evidence; no index repair or runtime admission is claimed.
- Existing `tests/test_contracts.py`: 25 passed, with two inactive asyncio
  configuration warnings. Provider credentials were excluded and dotenv/plugin
  autoload disabled. No tests were authored. Independent review, hosted checks
  and merge/main verification remain separate gates. No live Gmail/Docs action,
  automated capture, production deployment or new send authority. WSP 10/22/50/97.

## 2026-11-19 — Reconcile PR #1762 residual lint dependencies

- Preserve current Next 16.4.6, React 19.3.1, sharp 0.35.5 and Cloudflare peer versions. Apply only the missing eslint-config-next/@next/eslint-plugin-next 16.3.4 graph, including two required nested utility packages; every unrelated lock entry is unchanged. The Clerk companion keeps its newer runtime and adds the proposed fastq 1.20.3 plus a standard home-link lint repair.
- Retain main's byte-identical icon manifest and all six effective translation/deduplication fixes from the original proposal. Retire the dated, branch-scoped lock-preparation/validation workflows from the reconciled tree; preserve their source in the original PR ancestry.
- Windows Node 24.22.1: strict clean install with lifecycle scripts disabled, dependency constraints, TypeScript, lint (seven existing image warnings) and complete Vinext build pass. Separate npm audit reports zero vulnerabilities at this observation. Candidate builds use sanitized environments and bounded Windows Jobs; no deployment, private credentials or provider actions.
- Clerk installation, types and repaired lint pass. The initial unconfigured build failed at Missing publishableKey; a subsequent production build passed using only the existing application's public publishable-key configuration, without copying private environment files or passing secret keys. Preserve the initial failure. Keep PR #1762 draft and its explicit merge hold pending independent final acceptance, the recorded signed-head requirement and hosted checks. These local results do not certify live Clerk sessions, production remediation or alert closure. WSP 10/12/22/34/50/71/91/97.

- Hosted qualification on `c54a425ded480c242363bdd9f93f6524d811805a`: all five required contexts, 27 checks and all applicable workflows passed, including repository CI44549031280 and eSingularity44549031511 (88 module cases and Linux build). GitGuardian's neutral size-limit response remains an explicit scan-coverage gap. This dated predecessor evidence does not accept a later head or release the draft/independent-review hold.

## 2026-11-18 — Moshpit receipt privacy and event-date ordering

- Extend the existing `skillz/yumori_moshpit/SKILLz.md`; no second skill, ledger, sender or runtime integration. Use compact action/result/source-link receipts and preserve private manuscripts in their existing owners. Check destination audience before linking.
- Resolve the actual project/case destination and event's JST date rather than hardcoding YUMORI/today. Replace ambiguous learning-log append wording with evidence-based newest-first insertion; preserve generic conversation ordering.
- Validation: isolated exact-source projection/renderer synthetic suite: 87 passed. Existing Moshpit registration/projection policy contract against candidate: 1 passed, 24 deselected. Independent scenario review covered late event versus body-only future deadline, distinct learning-log routing, private link scope and no runtime claims. This is source-policy/synthetic verification, not a live Google Docs mutation, production authorized-source admission or full repository test run. WSP 00/3/22/50/84/97; no case documents or private source identifiers added.

## 2026-11-18 — Reconcile PR #1685 CCP v2 audit and repository-first material intake

- Reconciled `PR #1685` onto current `main`: preserved the four byte-identical `docs/materials/` intake artifacts (`README.md`, `source_registry.json`, `YUMORI_CCP_V2_AUDIT.md`, and `YUMORI_03_RESEARCH_INTEGRATION.md` blob `215e6fb79071425b8ca034e0354cbb2004f57b00`) plus the chronological `2026-09-12` ModLog, README, and ROADMAP sections, subordinated to current canonical `docs/DRIVE_DOCUMENT_INDEX.md`, `docs/YUMORI_ECONOMIC_MODEL.md`, and `docs/GRANTS_AND_SUBSIDIES.md` authorities (`WSP 22`, `WSP 50`, `WSP 97`).
- Executed local verification that had been deferred at original draft closeout (`WSP_00` tracker gate, HoloIndex lexical owner query, 23 unique source IDs / 11 language pairs / pitch subtraction arithmetic check, and `88/88` `esingularity/tests`). Remains a non-publishing documentation intake slice (`PUBLICATION_STATUS=NOT_PUBLISHED`).

## 2026-11-18 — Reconcile PR #1906 STT normalization guard

- Reconciled `PR #1906` onto current `main`: preserved both the canonical `Speech-to-text normalization guard` section and existing `STT / transcription protected vocabulary` in `frontend/audit/SOURCE_OF_TRUTH.md`, and integrated `test_stt_artifacts_are_rejected_from_current_public_surfaces` (extending STT corruption artifact rejection across `app/page.tsx`, `app/future/page.tsx`, `components/LanguageSwitcher.tsx`, and `content/yumori-vision.ts`) into `tests/test_contracts.py` (`WSP 22`, `WSP 50`, `WSP 97`).

## 2026-11-18 — Reconcile PR #1792 eSingularity / YUMORI.me brand context

- Reconciled `PR #1792` onto current `main`: added `brand_context.json` (`eSingularity.ai` parent identity, `YUMORI.me` movement/preparatory-committee child brand), bound `esingularity_001.brand_context_path` in `foundup_registry.json`, and updated eSingularity/YUMORI Skillz + contracts (`test_esingularity_brand_context_is_single_skill_brand_authority`) while preserving all `#2189`, `#2340`, `#2413`/`#2414`, and live-ticker work.

## 2026-11-16 — Recover JHR release blocker and harden existing publication handoff

Reconciled the relevant YUMORI history, existing issue2126 and read-only Sites
metadata. Older records already separated merged code, blocked deployment and
unverified #003 live readback; preserve that obligation and LinkedIn's existing
edition. Added sanitized failure analysis/manifest open work; hardened JHR and
website skills to read both ledgers, bind stage receipts, retain old blockers and
require actual governed memory acknowledgements. The existing SOCIAL owner now
provides a dry-run receipt reconciler. No manuscripts, frontend, deployment,
mailbox, public post or running service changed. See JHR audit supplement and
social content contract for evidence, limits and remaining owner work.

## 2026-11-16 — JHR durable archive and Red Dog channel workflow

- Index #001–004 in `jhr/manifest.json` with immutable existing source bindings,
  platform-specific delivery evidence, languages, dates and explicit unknowns.
  Keep #002 in its current reader owner and existing report manuscripts in place;
  keep #004 as a draft pointer to the same native Doc. No editorial rewrite,
  duplicated manuscript, new issue, public posting or website deployment.
- Current website exposes #001/#002; public LinkedIn independently exposes
  #001/#002/#003. Preserve the #003 historical website claim/current-source/live
  discrepancy. #004 is DRAFTED v2 and unapproved in its source; both public
  platforms were checked, while authenticated draft/schedule state is unverified.
- Extend the existing canonical JHR skill and Codex projection for Red Dog modes,
  website-first Japanese LinkedIn, separately approved English Substack and Reddit
  research/discussion. Existing publisher, approval and uncertain-delivery gates
  remain. This is instruction-level setup, not an installed autonomous publisher.
- Read-only Gmail review corroborates historical #002 link sharing; no #004
  publication receipt recovered. Keep private correspondence outside Git.
- Validation and exact-head/main outcomes are recorded in the focused PR; the
  dated `jhr/PUBLICATION_AUDIT_20261116.md` and manifest retain scope and gaps.
  WSP00/10/15/22/34/50/84/97/99; WSP110 read as draft guidance.

## 2026-11-15 — Partner qualification Skillz candidate

- Extend the existing prototype `yumori_work_orchestrator` to distinguish
  operators, demand customers and collaborators; qualify responsible-person
  responses and concrete next exchanges rather than name/send counts.
- Keep organizational survey interest separate from personal membership and
  formal co-proposer/name-use consent. Reuse existing correspondence/Contacts/
  Action Queue owners; preserve specific holds, follow-up counts and provider
  receipts when diagnosing nonresponse or choosing a different action.
- Compare demand-led existing-hosting/small-pilot options with school/onsen
  reuse; retain unknown economics, data-control and funding inputs. Public-benefit
  compute is a goal, not a funded service promise or blanket foreign-training claim.
- Add partner-outcome baseline/alternative and regression-case requirements to
  the existing independent review, promotion, rollback and later-cycle RSI gates.
  This is a proposed prototype revision, not runtime activation or measured RSI.
- Retrieval used GitHub at base `e2ac080f6cdbc6aa7d291f425c6feb0c878fdfdb`;
  current module docs and related open PRs were inspected. No orchestrator overlap
  was found in the bounded PR search; shared ModLog history is preserved.
  A separate isolated branch avoids touching existing local worktrees.
- Validation: existing resident-RSI source-contract function passed in isolation;
  initial prefix/suffix check preserved the prior skill; final readback matches
  the candidate. Independent source review found no authority weakening; its
  campaign-wide-hold clarification and five frozen semantic review cases were
  incorporated. Those cases are documented expectations, not executed tests.
  Full checkout tests, WSP_00 runtime bootstrap, HoloIndex freshness and native
  WRE evaluation were not run. Missing memory/README.md was recorded rather than
  replaced. Exact-head hosted checks and independent review remain merge gates.
- WSP 00/15/22/50/95/97: docs-candidate execution plane, no provider/runtime effects.
  WSP15 C2/I4/D3/Impact4 = 13/P1. Smallest alternative was ledger-only guidance;
  the existing skill is preferred for reusable retrieval, without another skill
  framework, CRM or scheduler. No frontend, survey, FIN or recipient-state edit.

## 2026-11-15 — Align React 19.3.1 dependency cohort (PR #2351 resolution)

- Dependabot PR #2351 (`53fb430ae893`) bumped only `react-server-dom-webpack` from `19.2.8` to `19.3.1` while leaving `react` and `react-dom` pinned at `19.2.8`, causing `Validate eSingularity` `npm ci` to fail with `ERESOLVE` (`react-server-dom-webpack@19.3.1` requires peer `react@"^19.3.1"` and `react-dom@"^19.3.1"`).
- Coordinate `react`, `react-dom`, and `react-server-dom-webpack` together to `19.3.1` in `frontend/package.json` and regenerate `frontend/package-lock.json` via `npm 11.19.1` (`--package-lock-only`), advancing transitive `scheduler` from `0.27.0` to `0.28.0`. All unrelated packages (`next` `16.4.3`, `vinext` `1.1.0`, `vite` `8.3.5`, `eslint` `9.39.4`, Cloudflare tooling, and existing optional WASM lock entries) are preserved without `--legacy-peer-deps` or `--force`.
- Validation on PC Node `v24.11.1` / `npm 11.6.2` (CI uses Node `24.22.1` / `npm 11.19.1`): `npm ci` (490 packages) and `npm@11.19.1 ci --ignore-scripts` (488 packages) succeed cleanly; `npm audit --audit-level=high` reports zero high/critical advisories (7 pre-existing moderate advisories in `@typescript-eslint/*` / `minimatch`); `npm run lint` passes (0 errors, 7 existing `@next/next/no-img-element` warnings); `npm run build` (`vinext build`) completes across all 5 build passes; `test_domain_routing.mjs` passes 32/32; `interest-security.test.mjs` passes 8/8; module `pytest` passes 86/86; `public_catalog_projector --validate` is `SAFE` (`errors=0`); `generate_test_registry.py --check` is `current` (`total=1842`, `quarantined=260`).
- Local validation does not replace CI `Validate eSingularity` on Node `24.22.1` or live site publication verification. WSP 10/22/50/71/84/97.

## 2026-10-30 — Reconcile organization-partner inquiry PR #2234

- Preserve the original coalition/inquiry proposal while retaining both
  homepages, the shared movement ticker and individual JOIN actions. Use the
  existing language switcher for Japanese-first copy and complete selected
  English/Portuguese equivalents; keep the Japanese email template explicit.
- Add only the host-restricted `/partners` alias. Use `/yumori/partners` for the
  movement CTA so navigation also works from the shared project host. The
  inquiry remains a manually sent `mailto:` draft, not a form backend or an
  automatic sender. Candidate-site and funding/approval conditions stay open.
- Extend the existing routing suite for exact-path and negative-host behavior;
  no new test file, localization system, credential, provider or deployment is
  introduced. Fresh isolated validation on October 30 passes 85 module Python
  tests, 32 routing tests and eight signup-security tests. The preserved October
  29 lint/build/browser evidence is dated evidence, not a new run.
- The current-main Holo owner query is CURRENT/no-gap at `cbef41fbae1b`; actual
  candidate paths and owner contracts were checked directly. Metadata checks,
  independent candidate audit, exact-head hosted checks and resulting-main
  acceptance remain publication gates. Site publication and inquiry delivery
  remain unverified. WSP 00/10/11/22/50/84/97; website workflow applied.

## 2026-10-29 — Update Cloudflare tooling for Undici security fixes

- The frontend lock pinned Undici 7.29.1 through Miniflare. GitHub reports four
  high and one medium advisory for this path, all with first patched 7.30.1.
  Update the matched upstream cohort: Cloudflare Vite plugin 1.66.0, Wrangler
  4.154.0 and workers-types 5.20261023.1; both parents select Miniflare
  5.20261023.1-beta with Undici 7.30.1. No major-version override is introduced.
- Preserve Next 16.4.3, React/React DOM 19.2.8, Vinext 1.1.0 and Vite 8.3.5.
  npm 11.19.1 reconciles optional WASM dependencies omitted by the first local
  npm 11.6.2 lock update; clean-install acceptance must use the reconciled lock.
- Existing tests pass: 85 Python contracts on both base and candidate, 26 Node
  routing/signup-security cases on CI's Node 24.22.1, and catalog validation.
  Final frontend lock audit reports zero known advisories. Clean install (488
  packages with lifecycle scripts disabled), lint (zero errors/seven existing
  image warnings) and the production build pass on Node 24.22.1/npm 11.19.1.
  Hosted exact-head/resulting-main acceptance remains pending at preparation time.
- Holo retrieval is CURRENT/no-gap at main4533; generic security results were
  reranked to the actual package, config, workflow and test owners. Manual lock
  resolution is appropriate because executable package compatibility is required.
  No new tests, page edits, publication, provider actions or Chroma fix are claimed.
  WSP 5/6/10/22/50/71/84/87/97; website-maintenance skill applied to validation.

## 2026-10-23 — YUMORI resident RSI canary contract

- Extended the existing registered `yumori_work_orchestrator` instead of creating another daemon/orchestrator. YUMORI is now the domain canary for the existing RedDog/OpenClaw/WRE resident loop under FoundUp scope `esingularity_001`.
- Defined day-to-day continuity as evidence reconstruction across repository/Holo truth, authoritative work state, operational FoundUp Memex, Brain, Breadcrumbs, provider transaction truth, correspondence state, existing Contacts/Action Queue projections, YUMORI/0102 Moshpits and WRE PatternMemory/verified outcomes. No parallel memory database is introduced.
- Added the autonomous project loop: recover -> observe deltas -> reconcile state -> identify the highest-leverage blocker -> compare actions -> WSP 15 select -> execute the highest admitted action -> independently verify -> write owned receipts/projections -> nominate learning.
- Added Gmail autonomy requirements for provider-watermark deltas, complete-thread/Sent reconciliation, audience/route/sender/content validation, anti-spam/duplicate suppression, recipient preflight, provider readback and separate outcome tracking. `REDDOG_AUTO` external mutation remains truthfully gated on #1779 host deployment rather than bypassed.
- Added autonomous partner discovery: derive the missing capability from the blocker, research direct precedent, cross against existing Contacts/Gmail/LinkedIn, verify roles and warm paths, rank fit, and prepare the smallest target-specific ask. Many names without a verified next action are not success.
- Defined RSI success as later-cycle retained improvement with independent outcome evidence, not repetition, structural fidelity or non-empty model output. Metrics include blocker reduction, provider delta/replay behavior, wrong-audience prevention, partner progression, external-effect disposition, 012 intervention count, cost per useful verified outcome, and promoted/rejected learning candidates.

## 2026-10-21 — Reconcile Moshpit event ordering policy PR #2007

- Preserved the original event-owned timestamp, unknown-time placement, evidence-led historical repair and whole-day paragraph readback rules alongside PR #2110's private native-Docs safeguards.
- Extended the existing Moshpit contract assertions; all 21 cases in `test_contracts.py` pass. Canonical agent projections still resolve the existing skill. Registry metadata is unchanged; its pre-existing 0.1.0 version versus canonical 0.1.2 is deferred from this policy slice.
- This validates repository policy text, not live Docs mutation, automated ordering or end-to-end RSI. No correspondence, document or deployment effects. WSP 00/15/22/50/95/97; exact-head hosted checks and main readback remain publication gates.

## 2026-10-21 — Close private Moshpit native-write policy PR #2110

- Reconciled the existing private-log policy onto main a41a76053. Both canonical Google Docs require native content writes, exact error preservation, deduplication and readback; one pending learning delta must not replay a Gmail/CRM action.
- Reused the existing `test_contracts.py` assertions. All 21 cases passed on refreshed PR head 5cadc75d4; this proves repository policy/registration contracts, not a live Docs write or deployed provider behavior.
- Preserved private incident boundaries and existing action authority. No live document, correspondence or deployment effects. WSP 00/22/50/95/97; hosted checks and main readback remain publication gates.

## 2026-10-13 — JHR website-first downstream newsletter contract (instruction-only)

- 012 clarified: eSingularity.ai is the primary public publication for the Japan Hyperscaler Report. LinkedIn JHR is a **derived newsletter edition**, distributed after the exact site issue passes verified production deployment and live issue-anchor readback.
- Updated the site workflow, JHR entrypoint and JHR README to require an explicit site release receipt before handing a source issue to the existing LinkedIn publishing skill. CSS, ticker, non-JHR site changes and NO_REPORT do not trigger social publication.
- The upstream artifact identity and published permalink must survive the handoff; LinkedIn editorial copy cannot invent additional facts or preempt the site. No site content or website deployment changed in this slice; existing live articles retain their status. WSP00/97 evidence and exact-action approval remain required.

## 2026-10-10 — Security audit remediation

- Bound interest request bodies before JSON parsing, retained field/consent validation, rejected cross-origin requests, added transactional D1 client/global quotas and daily email deduplication. No existing submissions deleted.
- Removed unpublished portraits and unused original group imagery from the static public root while preserving approved published profile images.
- Corrected pre-existing PWA purpose typing and duplicate translation keys, retaining last-key-wins displayed copy, so type verification can run.
- Added real SQLite admission tests and streamed request tests, including a midnight rotation regression found in independent review. Eight security tests, 18 domain-routing tests, and 82 existing module tests passed before integration. Deployment receipt is recorded separately; this entry alone is not proof of publication.
- WSP00 documented torch-free bootstrap; source-bound lexical retrieval UNKNOWN freshness/index gap, direct file inspection at main b4f1a97 and Sites 90e539f. Manual review because no available verified production security overseer covers this repository. WSP22/50/77/97.

## 2026-10-08 — Three-site scope and incremental recipient audit

- Retain the three-site program while making the two schools the current feasibility focus; keep Sukatto conditional on public decisions, lawful procedures and independent feasibility. School investigation does not depend on Sukatto participation.
- Separate the immediate request for municipal interest and a coordination contact from later governance, funding and property decisions. Reconcile the combined school consultation filing status without implying acceptance or eligibility approval.
- Strengthen the recipient-document subskill: preserve the principal's current scope before compression, compare title/body/appendices and priority-change rules, and fix/read back one issue class at a time.
- Validation: independent forward review passed four scope/cost/send-hold scenarios. Canonical Drive documents received sequential text readbacks and rendered-layout review; detailed source references remain technical annexes, not a required outbound package. No stakeholder email or attachment sent by this repair.

## 2026-10-08 — Recipient document audit before correspondence release

- Added a subordinate audience/document audit to the existing correspondence and City procedure owners: whole-package reading burden, purpose-first compression, first-use terminology, exact export/page/hash binding, all-page rendering and hidden-artifact checks.
- Preserve official forms, required content, recipient supplement refusals, review-only instructions and existing send controls. A skill rule is not a mechanical sender-boundary fix.
- Validation: independent forward review handled five synthetic cases (oversized package, refusal/review-only, official-form exception, missing glyphs, mutable document); clarified release-only progression and immediate revision recheck. Existing operational-skill contract passes.
- Generalized the observed failure: internal technical evidence became required reading for a procedural recipient. Private correspondence and identifiers remain in Gmail/Drive logs, not Git.
- Retrieval used the documented lexical module bundle (semantic freshness UNKNOWN); direct owner reads resolved the irrelevant protocol hits. Bootstrap used the documented torch-free gate fallback; detector witness absent. No stakeholder send or sender-boundary deployment in this change.

## 2026-10-06 — Canonical LinkedIn page concatenated into eSingularity.ai

- Elevated the current public FoundUp identity to **eSingularity.ai** in the FoundUp/module metadata.
- Bound LinkedIn company page ID `2199715` to `esingularity_001` as the canonical social/publishing surface for AI Koban, JHR amplification, regional/sovereign AI infrastructure and partner development.
- Reclassified `linkedin_esingularity` as a legacy pfMALL/source compatibility alias rather than a separate venture; no catalog deletion or runtime migration was performed in this change.
- Preserved the WSP 97 publication boundary: live signed-in LinkedIn identity/page-name verification remains required before mutation, because cached public labels may lag.

## 2026-10-05 — Preserve MLIT F-08 official-form evidence

- Archived the untouched official application ZIP under docs/official with source URLs, SHA-256, inventory and structural/open verification.
- Linked the record from Fukui City procedure, funding intelligence, module README and F-08; retained the Form 2-4 discrepancy and all applicant/send boundaries.
- Verified ZIP/OOXML integrity, visible-sheet inventory, XML parsing and read-only Office-library loading; no submission acceptance or visual fidelity claim.
- Documentation-only change. Bootstrap used the documented torch-free fallback (torch absent); detector witness absent. No City communication, application, funding award or Drive/FIN mutation.

## 2026-10-02 — Separate 012-directed Work from Red Dog AUTO

- Applied 012's explicit 19:09 JST operating correction: #1779 is not a blanket
  block on specifically directed Work correspondence while Red Dog is developed.
- Canonical correspondence/Work Skillz now bind execution origin and instruction
  reference, retain every live Sent/recipient/capsule/readback gate, and keep AUTO
  containment and message-specific engineering holds. Added a non-authorizing mode
  classifier and regressions in the existing test owner. No mail/contact mutation.
- Akida/Akita STT means Akira Hasegawa. #1779 remains open; no mechanical Work
  connector isolation or Red Dog deployment is claimed. WSP00/50/95/97.

## 2026-10-01 — Japan compute comparables and Japanese inquiry references

- Added public-primary-source research covering five operating models, Japanese
  workload examples, GPU tariff units/caps, Hokuriku electricity components and
  experimental pPUE boundaries. Pricing and capacity retain source/date caveats.
- Added eight official organization contact routes and seven Japanese, unsent
  inquiry templates with placeholder signatures. Supplier/reference/support roles
  remain separate from YUMORI customer or partner commitments.
- Linked evidence through the existing economic-model owner and module README.
  No model values, private correspondence, provider IDs or credentials are added.
- Utility template is reference-only; existing held draft remains canonical after
  private reconciliation. Highreso inclusion is research, not a new outreach step.
- WSP00/22/50/97: documented torch-free gate fallback, detector witness absent;
  local source-bound lexical retrieval retained UNKNOWN freshness. Documentation
  and privacy/link checks only; no external correspondence, merge or deployment.

## 2026-09-30 — YUMORI Work orchestration + capital-network expansion

- Added `yumori_work_orchestrator` on current main as the YUMORI domain adapter from 012/Red Dog planning conversation to live-state-reconciled work items, canonical WSP 15 ordering, explicit 012 physical/decision actions, and bounded ChatGPT Work / RedDog handoff.
- Added the governed capital-network workflow: classify real capital type, establish current public data-center/AI-infrastructure evidence, cross against verified first-degree LinkedIn/Gmail relationships, use Work/browser for mutual-connection and user-visible Contact Info inspection, reverify current roles, and require correspondence-state/recipient preflight before outreach.
- The canonical capital database remains the existing CONTACTS workbook. The new workflow explicitly reuses `Capital Targets`, `Capital People`, `LinkedIn`, master Contacts and correspondence state instead of creating a second investor spreadsheet.
- Capital precedents, mutual connections and visible contact data do not imply investor interest, support or authorization to send.
- Added thin agent projections and WRE discovery metadata.

## 2026-09-30 — Fukui GX policy integration and JHR correction

- Re-verified the national GX Strategic Region taxonomy and corrected a stale April-only status: METI's 2026-09-11 first tranche formally recognizes Fukui Prefecture (Fukui City / Obama City) under **decarbonized-power utilization**, while Fukui is not in the separate **data-center cluster** class.
- Added the 2026-09-02 Fukui governor / Energy Division policy signal that the Prefecture is accelerating large-data-center attraction and asked the national government to examine a dedicated-line supply model from nuclear generation, including whether regulation needs adjustment. This is policy exploration, not a supply commitment to a YUMORI site.
- Integrated the policy connection into JHR #003 and corrected JHR #001's current-status callout without rewriting its April historical context.
- Promoted F-03 and F-04 from shorthand rows into bounded funding-registry entries: the national GX Regional Co-Creation DC investment track is a future operator/SPV eligibility lane; Fukui's AI-data-center location subsidy requires ≥¥10B fixed investment and a building-constructed DC, so the current Hanyu phase does not qualify on its modeled scale.
- Added concrete next actions for City Enterprise Location Promotion, Fukui Prefecture Growth Industry Location Division, the GX subsidy office, and the school prior-consultation agenda. No grant, utility capacity, City approval, operator participation, or fixed MW is promoted.

## 2026-09-29 — Investor finance path reconciliation

- Corrected current FIN case-specific Hanyu funding gaps and labeled the separate legacy sizing diagnostic. Reconciled 03/05/06 references, the public finance entry, and the repository calculation note.
- The working workbook remains controlled and its MODEL ONLY estimates are not public investment returns. No grant, City approval or utility capacity was promoted.

## 2026-09-29 — Three-site portfolio financial / PPP rebaseline

- Retained Site 3 Hanyu / Site 2 Shimousaka / Site 1 Sukatto identities; made Priority 1/2/3 explicit. Sukatto is optional and cannot block an independently viable Hanyu launch.
- Added a bounded portfolio engine alongside unchanged demand-led sizing and legacy parity: independent costs, awarded-only sources, three cash scenarios, deficit/arrears carry, investor-versus-reinvestment separation, gated allocation and distinct payback measures.
- Rebased native 05's opening and decision architecture; surgically aligned 07, preserving six photos. Extended the original FIN's existing tabs without a second workbook or grant registry.
- Current financial result: INSUFFICIENT EVIDENCE; 51 capital inputs and 55 annual cash inputs per scenario missing. All site/portfolio totals and financing gap remain TBD. No utility capacity or grant status was promoted.
- Readback and PR/main receipts are recorded in docs/YUMORI_PORTFOLIO_REBASELINE_20260929.md. No City filing, external correspondence or website publication is claimed.

## 2026-09-28 — Demand-led YUMORI economics becomes repository authority

## 2026-09-28 — JHR #003 Japanese-only web issue prepared

- Reconciled the canonical JHR skill, live archive history, Drive working manuscript and current website route before assigning the issue number. JHR #001 and #002 remain historical archive entries; the current AI rice-field / Champion / AI Koban manuscript becomes JHR #003.
- Added the newest-first Japanese-only #003 web issue above #002 using the full Japanese Google Doc manuscript as editorial authority. Extracted and embedded the Doc's two actual images: the AI田んぼ concept graphic and the 2026-09-26 Hanyu-area transmission/substation field photograph. The concept image is labeled as conceptual; the field photograph is explicitly bounded to visible proximity, not utility capacity.
- Preserved primary-source and field-observation boundaries for Fukui grid proximity, closed-school GPU reuse, Intelligent Internet Champion ownership, watt-bit coordination, and the three-site YUMORI architecture. No City approval, utility capacity, award, funding or fixed MW rollout is implied.
- Updated the shared ticker and existing JHR/public contract tests to target #jhr-003. Updated the JHR skill language rule so an explicit 012 Japanese-only instruction overrides the legacy bilingual default while preserving older bilingual archive issues.
- Synced the repository-side JHR #003 report record under jhr/reports to the same Japanese Google Doc article body and image assets. Website publication and LinkedIn publication remain separate gates; this slice publishes the web source first.


- Replaced MW-first site assumptions with demand-led sizing: customer/service orders → revenue/resource demand → IT kW → facility kW → verified utility cap.
- Added a 24-offer candidate Service Catalog and formula-driven Demand & Capacity / Node Sizing projection to the current FIN workbook.
- Added repository `src/yumori_economic_model.py` as the calculation/sizing authority while preserving the legacy five-year FIN scenario only for audit continuity.
- The model separately computes demand-backed capacity and a financial-floor equivalent. The financial floor is a viability warning, not permission to build.
- Removed stale preset capacity assumptions from the current site tabs: Hanyu remains the conditional initial-priority grid-first candidate; Shimousaka is the second/future expansion site; Sukatto is the regional human-facing hub.
- No deliverable kW/MW is claimed for any site until utility and carrier evidence exists.
- The older integrated XLSX remains reference-only; the current native FIN workbook remains the working formula/interview projection.
- Reconciled useful unique work from stale PR #1820 before superseding it: demand-capped heat-recovery math, the sourced Japan AI-infrastructure flow ledger, and bounded non-predictive dependency diagnostics are preserved in the new canonical model.

## 2026-09-28 — YUMORI adopts native Red Dog correspondence state

- Promoted the previously ephemeral Correspondence State Capsule onto the generic Red Dog correspondence-state persistence layer rather than creating an email Moshpit or YUMORI-specific database.
- YUMORI now loads native scope state first, checks provider watermark/freshness, reconciles only changed provider delta when possible, then applies its existing Gmail/CRM/routing and proxy-voice rules.
- Google Contacts/Email Log/Action Queue/Docs remain human-facing working projections; provider truth + native state are sufficient for machine continuity. Send authorization remains live recipient preflight.

## 2026-09-28 — Correspondence continuity / duplicate-send guard

- Added a mandatory ephemeral Correspondence State Capsule to the existing YUMORI.me correspondence parent rather than creating a parallel email Moshpit or contact database.
- The capsule must be reconstructed before substantive recipient-finalized draft creation/material update and again immediately before send-capable actions.
- It records provider-backed latest inbound/outbound state, outbound count since the last inbound, sent coverage, held drafts, unresolved asks versus genuinely new delta, routing/sender-boundary state, queue/follow-up gate, next expected event and next allowed action.
- Provider-sent messages count for duplicate/follow-up suppression even when a separate send-integrity incident prevents promotion to VERIFIED_SENT.
- Incomplete or contradictory evidence fails closed to HOLD / RECONCILE.
## 2026-09-28 — Post-vote PPP/PFI truth-surface correction

- Moved current YUMORI/eSingularity public copy from the completed September 25 VOTE NO campaign to a post-vote request for a formal PPP/PFI public-private comparison and project-formation route before irreversible demolition procurement or physical demolition.
- Kept the FY2026 財産有効活用民間提案制度 as a separate asset-proposal lane; it is not the requested Sukatto procedure.
- Reframed Document 05 as the PPP/PFI Public-Private Partnership Master rather than a generic/private-proposal application.
- Preserved historical VOTE NO correspondence as historical public record instead of rewriting sent messages.
- Added the official 8,099.56 m² property-sheet figure and the later 8,923.56 m² demolition-project scope as separate source-scoped figures. Gym/toilet/auxiliary-building inclusion is recorded only as a plausible explanation pending City confirmation.
- Updated the public ticker, homepage, vision copy, translations, vote-no record page and JHR current-state wrappers accordingly.

# Project eSingularity ModLog

## 2026-09-29 — Post-vote movement entry and active contact correction

- Audited GitHub main against Sites source version 53: the hosted source still carries the September 25 VOTE NO ticker and homepage, while main already holds the September 28 PPP/PFI correction. The live field-status branch's VOTE NO item expired September 25; the deployed compiled fallback is the stale part.
- On YUMORI.me, added a concise current PPP/PFI comparison request and public-record link beneath the Japanese movement introduction, with English and Brazilian Portuguese derived from that text. Applied the existing guardian lockup and Japanese JHR name; kept the join form and WHY / WHAT / HOW sequence.
- Changed only the active `/vote-no` council email subject to the present PPP/PFI comparison topic. The dated September 7 and 10 messages remain historical records.
- Verified the movement language contracts, JHR public contracts, focused post-vote contract, and 18 routing checks; source publication status is recorded separately from these checks.
- Squash-merged PR #1954 as `8d2687e917eb0ade554b2ddcc15efd2ee7f0dccd` after CI and Validate eSingularity passed. Reconciled the older Sites v53 source with current GitHub frontend, built successfully, and published Sites v54 from source `27ca3eb8dd2b258c6c12b8831dff770e8bc0c2b9`; deployment `appgdep_6abb049455008191a700d3f307efb92a` succeeded. Sites reports both custom domains active with SSL. Direct HTTP checks of `esingularity.ai` and `yumori.me` returned 403 in this execution environment, so fresh rendered custom-domain content is unverified; deployment success and source parity are distinct evidence.

## 2026-09-23 — eSingularity.ai current council-position packet concatenation

- Reconciled the public project homepage against the current five-page YUMORI council packet and the existing September 13 VOTE NO truth boundary. Added an explicitly attributed current-position block for **すかっとランド九頭竜 湯守（YUMORI.me）設立準備委員会**: the committee asks for a NO vote on the budget containing demolition preparation; the former 60-day delay/fixed hold is no longer the current request; and that vote is separate from adoption, financing, grants, guarantees, or contracting for the reuse proposal.
- Added direct public routes to the current civic record, project/evidence alias, Proposal 05 (PPP.YUMORI.info), and the financial-model alias. Kept historical September 7/10 correspondence intact under /vote-no with its existing supersession note instead of rewriting sent history.
- Replaced the first vision-slide pause framing with the current request and separate-decision boundary. Removed obsolete multilingual dictionary entries that described continuing demolition preparation, a formal-condition-change route, fixed-gap public support, or funding-transfer triggers; added complete Japanese-source English and Portuguese translations for the new current-position block and action.
- Extended the existing test_contracts.py rather than creating a parallel test owner. The regression locks the official Japanese committee name, current/no-longer-current distinction, short URLs, multilingual copy, removal of stale current-position phrases, and preservation of historical supersession.
- Scope is limited to eSingularity/YUMORI public truth surfaces and their tests/docs. No RSI, WRE, accounting PR, Gmail, Drive packet, DNS, or external message state was changed by this repository patch.

## 2026-09-22 — YUMORI.me language repair merged, published, and verified

- Squash-merged PR #1846 as `2cdda856cf53744b143da58c347ceaa2c171bcc1` after both `CI` and `Validate eSingularity` passed.
- Published the reconciled latest frontend as Sites version 53 from source `26c102d49bb089a303947fb117b21847aae4277e`; deployment `appgdep_6ab15310f1588191a7c810441f300fed` succeeded at `https://esingularity-ai.undaodu.chatgpt.site` without overwriting the newer package, JHR, or asset-registry changes already on GitHub main.
- Fresh cache-busted browser verification on `https://yumori.me/` exercised the visible selector in Japanese, English, and Portuguese. The rendered movement body, canonical JOIN action, localized selector label, and document language all changed correctly (`ja`, `en`, `pt-BR`). Japanese was restored as the selected state after verification.
- Publication and live verification close the source-only status in the preceding repair entry. WSP 10/22/34/50/97; no DNS, forwarding, form, ticker payload, eSingularity homepage content, or unrelated worker lane changed.

## 2026-09-21 — Repair YUMORI.me English and Portuguese switching

- WSP 15 allocation receipt: complexity 2, importance 5, deferability 5, impact 4 = 16 / P0. The public selector visibly changed language state without translating the movement page, so this was a current production-path defect that could not be deferred.
- WSP 00/50/97 evidence pass: the canonical awakening script could not import `torch`; the documented tracker fallback opened the gate with detector witness absent. Semantic HoloIndex retrieval was rejected by a missing generation binding; the clean-head lexical bundle was accepted only as degraded, unknown-freshness context and was cross-checked against the exact selector, page, tests, recent path history, and production DOM.
- Root cause: the restored join-first YUMORI page postdated the shared translation dictionary. Its Japanese source strings were never registered, so English/Portuguese selection updated `html.lang`, `?lang=`, local storage, and the ticker but left nearly all movement copy in Japanese.
- Kept the existing shared language engine and added complete movement-page English and Portuguese copy for visible headings, body text, actions, captions, and image alternatives. Preserved Japanese as the canonical source and corrected the participation label to the governed `JOIN YUMORI.me / 湯守になる` brand.
- Reused `tests/test_yumori_national_landing.py` under the WSP 97 test-inventory gate and updated the module test memory. No eSingularity homepage, RSI surface, ticker payload, routing rule, form destination, or deployment configuration changed.
- Fresh validation: 27 dependency-free test functions passed across the landing, ticker, and shared frontend contracts; all 18 Node hostname-routing tests passed; focused ESLint completed with zero errors and the two existing `<img>` optimization warnings. `tsc --noEmit` remains red only on the pre-existing manifest-purpose values and six duplicate translation keys present on `origin/main`. Vinext build made no progress beyond client-reference analysis during a bounded two-minute run and was interrupted; no build-success claim is made.
- Publication status: source repair and separate PR only; no production deployment claimed by this entry.

## 2026-09-20 — YUMORI.me correspondence parent rebuilt on current main

- Rebuilt the bounded correspondence/contact-ledger capability from stale PR #1793 without carrying its older branch history forward.
- Added one canonical YUMORI.me parent contract for live Gmail/CRM reconciliation, routing consent, 0102 proxy voice, third-person monk reference, receipt reconciliation, and recursive operator learning.
- Made the Fukui City procedure delegate to that parent while retaining the existing recipient-preflight authority for consequential outbound actions.
- Registered the capability through the existing WRE Skillz registry and thin `.agents` / `.claude` projections; no independent runtime, recipient authority, or parallel contact database was created.
- Refreshed the hash-bound RedDog compatibility manifest for the changed registry file after exact-head CI correctly failed closed on the stale digest; no RedDog runtime behavior changed.
- No private recipient addresses, BCC lists, credentials, messages, Gmail state, Sheets, Docs, RSI, RedDog behavior, or public website/deployment content changed.

## 2026-09-20 — YUMORI.me funding registry and Fukui reuse history reconciled

- Reconciled the stale funding/PPP PR against current main and official Fukui City sources instead of merging its older branch history.
- Standardized the project name as `YUMORI.me` in the funding registry and reusable funding Skillz contract.
- Recorded that Sukatto is absent from the FY2026 call without treating that omission as categorical ineligibility: official FY2025 results show two rejected Sukatto proposals, while FY2021 results show a partial-use proposal that reached contract.
- Replaced the stale FY2025 page link with the surviving official results PDF and retained the current FY2026 call plus FY2021 result as primary-source evidence.
- WSP 97: this is a bounded YUMORI/eSingularity reconciliation; no RSI, WRE, RedDog, external messaging, Drive document, financial workbook, DNS, hosting, or deployment surface changed.

## 2026-09-20 — One verbal update drives the multilingual live ticker

- Replaced the duplicated TypeScript/status-translation path with one small `current-field-status.json` schema carrying Japanese, English and Portuguese together. Seeded it with the completed September 20 field report (approximately 06:30–10:00 JST) and an explicit expiry.
- Added a bounded runtime feed from the dedicated `live/yumori-field-status` branch. Both eSingularity.ai and YUMORI.me poll the same payload every 60 seconds; hidden, expired, malformed, future-dated, overlong or off-domain data falls back to a durable campaign action.
- Made the entire ticker—including its controls, accessibility label, static actions and live item—render directly in the selected language. Removed the stale September 25 translation mapping that incorrectly shadowed changing field reports.
- Updated the ticker/website operating contracts so 012 can request a change verbally; 0102 authors all three language variants and updates one JSON file. Material field activity remains recorded in the canonical Google Doc through the YUMORI Moshpit Skillz; the ticker is only the public current-status projection.
- WSP 00/22/50/97: audited current source, both consumers, language handling, tests and stale PR #1771 before implementation. Reused and extended the existing ticker contract tests rather than adding a parallel test file.

## 2026-09-20 — Canonical Google Doc bound to YUMORI Moshpit Skillz

- Bound the reusable `yumori_moshpit` Skillz to the live Google Doc `LOG — YUMORI Moshpit Activity Ledger | 活動ログ` as the canonical campaign-history ledger.
- Defined the repository Skillz as the routing/order/evidence contract rather than a parallel activity store, and prohibited Markdown, DOCX, Library, or repository ledger duplication.
- Added a Drive-unavailable recovery rule: retain pending input for the next authorized Drive session instead of creating a competing public-Git activity copy.

## 2026-09-20 — Live Tsurugi-Otani field ticker

- Replaced the expired September 16 field plan with 012-confirmed live activity as of 08:12 JST at an intersection in 福井市剣大谷町（つるぎおおたにちょう）, near the former Sukatto Land Kuzuryu.
- The shared status states that the monk is speaking with local residents about the reuse proposal and handing out YUMORI.me T-shirts and tickets. The end time is explicitly left unconfirmed rather than invented.
- Preserved the single `current-field-status.ts` source, Japanese-first wording, third-person monk reference, YUMORI.me destination, and both homepage consumers. No CampaignTicker component, routing, DNS, or hosting configuration changed.
- WSP 97 / ticker-skill bounded pass: retrieved current source, website/ticker skills, WSP 97, module docs, recent ModLog, and overlapping open PR surfaces before editing. Source publication and live Sites deployment remain separate gates.


## 2026-09-18 — Fail-closed PR lifecycle gate after #1782 merge incident

- Audited the temporary PR-finisher behavior after #1782 squash-merged while its eSingularity workflow was red from the inherited Cloudflare peer mismatch. The prior wording relied too heavily on GitHub's “required checks” concept and did not force inspection/classification of every workflow triggered for the exact PR head.
- Hardened `yumori_moshpit` Skillz: branch-protection required status is not sufficient; every exact-head workflow must be classified as RELEVANT_BLOCKING, EXPLICIT_REPORT_ONLY, or PROVEN_BASELINE_UNRELATED. Relevant pending/cancelled/failed workflows prohibit merge.
- Unrelated failures require concrete diff/validation-surface evidence plus independent base reproduction/record and a separate owner. The currently observed RedDog backend-compatibility failure is now owned by issue #1784 rather than being silently ignored.
- The eSingularity dependency blocker itself was repaired separately through clean-main PR #1783; its eSingularity install/lint/build gate passed without force or legacy-peer-deps.
- WSP 00/15/22/50/95/97: no merge-gate weakening and no test deletion/generalization.

## 2026-09-18 — YUMORI operational skill registry self-audit

- Audited the live YUMORI scheduled correspondence, Contacts / Correspondence Routing structure, WRE registry, Red Dog recipient-preflight implementation, funding/PPP skill, Moshpit skill and Fukui procedure draft.
- Promoted the Fukui procedure work into the FoundUp `skillz/` + WRE registry path and added Claude/Codex projections. The skill requires current official sources, exact government-form fidelity, independent procedural lanes, procurement state separation and the shared Red Dog recipient-preflight gate.
- Registered the previously unregistered `yumori_funding_ppp_intelligence` Skillz and added discovery projections so the active grant watch can invoke repository-owned rules rather than prompt-only copies.
- Reused the merged `reddog_recipient_preflight` as the single recipient-safety authority instead of maintaining a competing YUMORI implementation. Exact live Contacts + Correspondence Routing resolution remains mandatory for every To/CC/BCC recipient, including media BCC, followed by exact Gmail Sent read-back.
- Added existing-contract coverage for registry entries, projections, official-template blocking, procurement-state separation and recipient-preflight dependency. No email, City filing or external message is sent by this repository change.

## 2026-09-18 — YUMORI Moshpit promoted into the WRE Skillz/Rolodex path

- Reclassified the Moshpit workflow under WSP 95 after a WSP 97 micro/macro pass: the reusable authority now lives at `skillz/yumori_moshpit/SKILLz.md`, not as a module-local legacy `skills/.../SKILL.md`.
- Registered `yumori_moshpit` in `modules/infrastructure/wre_core/skillz/skills_registry_v2.json` as a truthful `prototype` DECISION workflow for 0102/Qwen/Gemma. No production admission, executor authority, or autonomous effect claim is made.
- Kept `.agents/skills/yumori-moshpit/SKILL.md` and `.claude/skills/yumori-moshpit/SKILL.md` as thin projections to the canonical Skillz source. README and ROADMAP now expose the registered capability.
- Encoded the durable split: YUMORI Moshpit = campaign/monk history; 0102 Moshpit = agent errors, repairs, learning, and RED DOG candidates. YUMORI entries are reverse chronological per JST day; interval events sort by completion/end time.
- Added PR-lifecycle ownership: 0102 owns bounded skill PRs through exact-head checks, squash merge, main verification, and watcher retirement; routine GitHub mechanics are not delegated to 012.
- WSP 97 test-reuse gate: reused `tests/test_contracts.py` rather than creating a new test file, after reading `tests/TestModLog.md` and `tests/README.md`. Added registry/projection/duplicate-authority assertions.
- CI exposed two stale ticker route assertions already inconsistent with current main. Updated them to the exact current routes (`https://yumori.me/` and `/reports/jhr#jhr-002`) rather than weakening or bypassing the checks.

## 2026-09-13 — Public council/mayor messages and responsive action ticker

- Added the canonical YUMORI.me `/vote-no` civic-action page with the September 10 council/mayor VOTE NO message, the September 7 mayor-focused historical request, a prominent supersession note, official contact routes, and no BCC/private distribution details.
- Replaced the obsolete Monk ticker action with council, mayor, and contact actions. The shared status now points to the action page on both public homepages.
- Slowed the measured ticker ladder to 10 px/s on phones, 20 px/s on tablets, and 32 px/s on wider screens; shortened the persistent stop/read control. Phones now dock the ticker at the safe-area-aware bottom edge and switch to a horizontal touch-scroll strip when stopped; tablet/desktop placement, keyboard, resize, and reduced-motion behavior remain intact.
- WSP 00/22/50/97: exact sent-mail records, ticker consumers, current public truth boundary, tests, and the FoundUp website/ticker skills were retrieved before editing. Validation and publication status are recorded with the PR.
- Five dependency-free public-contract functions and all 18 hostname-routing checks passed; focused ESLint passed. `tsc --noEmit` remains red only on pre-existing manifest purpose and duplicate translation-key errors outside this slice. Vinext build timed out during client-reference analysis, and the local preview hit the previously documented Cloudflare `uv_interface_addresses` runtime failure; no patched visual-preview or production deployment claim is made.

## 2026-09-13 — Shared YUMORI.me branding in both website skills

- Recorded 012's branding direction in the existing FoundUp-owned website skill: preserve YUMORI.me, the branded JOIN action, Japanese-first `me GUARDIAN!` identity line, katakana JHR title, Japanese default and complete English coverage. Supporting context must retain the brand, and responsive layouts must avoid clipped or duplicated labels.
- Added a thin YUMORI.me skill entrypoint alongside eSingularity's; both read one canonical workflow. Linked ticker and JHR skills to that same branding section and updated README, INTERFACE and ROADMAP discovery. Synchronized only the three affected Claude/Codex projection pairs, preserving the separate existing JHR skill.
- WSP 00/22/50/97: V2 awakening and strict zen-state check passed. HoloIndex owner retrieval returned `HOLOINDEX_AUTHORITY_ROOT_DIRTY`; no owner-worktree mutation or reindex was performed. Used bounded read-only repository/history evidence and isolated this documentation change from ongoing work, based on main `85f188ffc37a3f70c1630d91d6837e6a79ac941f`.
- Validation: all seven affected frontmatter-based skills passed skill validation; all three Claude/Codex pairs match exactly. Documentation-only: no frontend, form, DNS, hosting or publication change, and no claim of live branding or translation compliance.

## 2026-09-13 — VOTE NO alignment, canonical QR and government-reader brief

- Removed the withdrawn fixed review-period offer from public JHR, its source report, the legacy translation entry and economic SVG. Shared ticker now carries VOTE NO, retiring the expired morning invitation without inventing a new appearance. Preserved both distinct homepages and both ticker consumers.
- Copied the supplied QR unchanged into canonical `frontend/public/`, verified its destination and the QR in the Google Doc PDF. Edited support brief 03 directly: City-record context/value proposition first, ordinary body styles, conditional technical/financial claims, current FIN smart chip, and VOTE NO throughout. A dated local PDF lives under ignored `outputs/2026-09-13/`.
- Audited the stale root checkout, legacy Sites folder, older worktrees, current main and latest Sites source. Added a local `O:\Foundups-Agent\eSingularity.ai` junction to this module and a legacy-folder notice. See `docs/VOTE_NO_ALIGNMENT_20260913.md`. No unrelated branch work was moved or removed. WSP 22/50/97; failed Holo authority query recorded, no reindex attempted.
- Eight existing content checks and 18 hostname tests passed. Focused ESLint has zero errors and one existing image warning; build passed. Local browser verified both consumers, English campaign translation and expanded mobile reading controls.
- Sites version 48 from `3f30e1ad73b393d2af08514a27dea36d8e6d3bc6` deployed successfully as `appgdep_6aa638bb4db4819181b134f0c8eeb507`. Source matched the current published base before the patch. Shell requests to custom domains returned HTTP 403; browser verification is recorded separately and is not inferred from the deployment receipt.
- Browser verification subsequently confirmed VOTE NO on eSingularity.ai and the fresh YUMORI movement URL; a plain-root navigation reused an older participation-form redirect. The form still has older framing, and the current FIN workbook is owner-only. Both are explicitly recorded in the audit; no form, DNS or sharing permission was changed.

## 2026-09-13 — YUMORI mobile layout and readable shared ticker

- Addressed the supplied phone screenshot: added a YUMORI header slot for language controls, constrained the wordmark and responsive grid, and added the existing compute-field concept image with an explicit concept caption. Corrected the movement page project link to the absolute eSingularity homepage. Preserved WHY / WHAT / HOW and all five JOIN actions.
- Shared ticker now calculates duration from content width at 18 px/s on phones, 24 px/s on tablets and 38 px/s on wider screens. Added a touch-accessible stop/read-all control, wrapped reading mode and reduced-motion support. Both pages retain one shared ticker and announcement source; eSingularity homepage source is unchanged.
- Enhanced the FoundUp website skill with phone and 11-inch iPad orientation checks, actual overflow/overlap and image inspection, measured ticker speed and touch reading checks. WSP 00/22/50/97: V2 awakening passed; HoloIndex returned MISSING_GENERATION_BINDING, so bounded repository evidence was used. Compared current monorepo 5a9c110 and Sites edc41325: edited source bases match except whitespace.
- Visual preview could not start: the supervised runtime reported an existing Vinext server, while status reported stopped. No browser or actual Safari/iPad validation is claimed. Eight dependency-free YUMORI/JHR/ticker contract functions and all 18 domain-routing checks passed; focused ESLint had zero errors and two image-element warnings; skill validation and production build passed.
- Published Sites version 47 from `bfeaa68f5a96f093defffd072140cac7e7636e72`; deployment `appgdep_6aa6306c1ee48191a5f9c6c2301a52ca` succeeded. Custom-domain rendering and phone/iPad visual behavior remain unverified in this runtime.
- Existing September 13 invitation ends at noon JST and has no automatic expiry; this layout patch does not renew or change the confirmed appearance.

## 2026-09-13 — Site-specific purposes and focused redesign brief

- Enhanced the existing website skill with each site's purpose, visitor goal and edit boundary. Resolve “apply the website skill” from the named site or active task; do not turn one-site work into a two-site redesign.
- Recorded 012's three-to-four-primary-tab target for eSingularity.ai, with final grouping left to the active redesign. Preserve the YUMORI.me movement funnel, JHR/participation access and the single shared ticker.
- Updated INTERFACE and ROADMAP to distinguish this specified design direction from implemented navigation. Documentation-only: no frontend or production change in this slice. WSP 22/50/97; reviewed current main and the existing FoundUp-owned skill.

## 2026-09-13 — Website operations skill from change-history audit

- Reviewed module history and exact project-page diff: PR #1684 removed the ticker mount; #1690 restored it; #1691 added the shared movement consumer. The component existing on disk was insufficient to protect either rendered page.
- Added `skills/website-update/SKILL.md` as the FoundUp-owned WSP 97 website workflow, with thin Claude/Codex entrypoints, README/roadmap links, ticker-skill cross-reference and registry evidence discovery for Red Dog.
- Reused the existing shared-status and hostname tests; preserved Red Dog signed execution boundaries and the declarative-only FoundUp build contract. No runtime executor, credentials, website content or deployment changed.
- Validation: skill frontmatter, identical agent projections and repository-relative discovery links checked; existing shared-status contracts executed.

## 2026-09-13 — One ticker across both public sites

- Mounted the existing shared CampaignTicker on YUMORI.me as well as eSingularity.ai. Both read current-field-status.ts; today’s invitation and future updates have one source.
- Added a movement-page presentation option: normal document flow (no header overlap), with project-fragment actions pointing back to eSingularity.ai.
- Updated ticker skill, README, INTERFACE and existing field-status regression to require both homepage mounts. WSP 22/50/97; source inspection confirmed the missing movement-page consumer.

- Validation: three JHR/shared-status contracts and skill validation passed; focused ESLint passed with one existing image warning; production build passed.
- Published Sites version 46 from `edc41325f5dd13f7d25a5c8db60fe633c9b6500f`; deployment `appgdep_6aa5f6b9f6ec8191acccf4e8e9595b6d`. Custom-domain HTTP checking remains unavailable in this runtime as documented in the preceding slice.

## 2026-09-13 — Onsen entrance invitation and reusable ticker skill

- Replaced the September 10 City Hall status with 012-confirmed September 13, 09:30–noon JST at the Sukatto Land Kuzuryu front entrance: oppose demolition, join the monk, and collect a free YUMORI T-shirt. Updated Japanese/English detail and linked YUMORI.info.
- Added the discoverable `esingularity-ticker` skill in canonical Claude and Codex projection locations, linked from this README. Restored the existing ticker beneath the project-page header after confirming it was no longer mounted. Preserved both homepage bodies and all other ticker actions.
- Removed stale event-specific literals from the existing field-status contract while retaining single-source rendering and timezone checks.
- WSP 00/22/50/97: V2 initially lacked torch; the documented tracker fallback opened the gate without a detector witness. After installing the missing runtime dependency, V2 completed and the tracker passed. HoloIndex returned `MISSING_GENERATION_BINDING`; bounded repository search supplied exact source and consumer evidence. Retrieval noise was unrelated broadcast tickers; module-scoped search removed it. Manual content editing was appropriate for this small confirmed announcement.

- Validation: three JHR/status contracts, the existing ticker/homepage integration test, 18 routing checks, skill validation and focused ESLint passed. Production build passed after caching the unchanged Google Fonts through the environment proxy. Full module CI retains three unrelated presentation failures (obsolete sprite assertion and two missing legacy presentation-file references).
- Published the two-file frontend patch against the latest Sites source as version 45, source `1b12ab50807099632e17509c255740643801653c`, deployment `appgdep_6aa5f124a73c81919cb4a4890e9e5771` succeeded. Both homepage bodies and hostname routing were preserved; the live movement source differs from monorepo only by an existing blank line. Fresh custom-domain HTTP verification was blocked by this runtime (403; public web open also unavailable), so deployment success is confirmed by Sites, not claimed as a fresh custom-domain content check.

## 2026-09-12 — Make the two-homepage architecture durable

**WSP Protocol**: WSP 00, WSP 22, WSP 50, WSP 57, WSP 83, WSP 97
**Phase**: Documentation and regression hardening

- Made the one-project/two-public-experience architecture prominent in README, INTERFACE, ROADMAP, and test documentation: eSingularity.ai owns the project/vision homepage; YUMORI.me owns the movement/join homepage.
- Added explicit merge and deployment gates so parallel work on either landing cannot overwrite or absorb the other, while retaining the single monorepo frontend and Sites project.
- Refreshed the existing YUMORI content tests to match the restored join-first page and paired them with the existing hostname-routing tests.
- Fresh focused validation: 18 Node routing checks and eight Python YUMORI/JHR contract functions passed. The environment lacks `pytest`; the broader direct runner still reaches the pre-existing missing legacy `frontend/content/yumori-presentation.ts` reference outside this documentation slice.
- Made no frontend, DNS, hosting, or YUMORI.info forwarding change. This slice is designed to coexist with independent eSingularity.ai redesign work.
- HoloIndex retrieval was attempted first but returned `MISSING_GENERATION_BINDING`; repository-local WSP and module evidence was used as the documented fallback.

## 2026-09-12 — Restore the join-first YUMORI committee landing

- Restored the exact three-panel national movement funnel from PR #1653 at `frontend/app/yumori/page.tsx`: WHY / WHAT / HOW, five JOIN YUMORI actions, the Japan Hyperscaler Report link, and the initial 1,000-person committee target.
- Preserved the hostname-restricted rewrite, eSingularity.ai homepage, direct `/yumori` route, signup destination, assets, language infrastructure, and the single shared Sites project. No DNS or YUMORI.info change was made.
- Focused ESLint completed with zero errors (one retained `no-img-element` warning), and the Sites production build completed successfully.
- Published Sites source `21a8d0161c2bc2fc8b9ca3c8f510225aae3ae3a3` as version 44; deployment `appgdep_6aa569bcb5688191b13efe46e738346e` succeeded.
- Fresh cache-busted HTTP and Cloud Browser checks confirmed YUMORI.me and www show the restored movement page while keeping their hostnames and query strings; eSingularity.ai remains the project/vision homepage. YUMORI.info's existing HTTP redirect still points to `https://eSingularity.ai`; its DNS/forwarding was not modified.


## 2026-09-12 — Separate YUMORI.me entry on the shared Sites app

- Selected one existing hosting project with hostname routing instead of a second deployment or copied campaign page.
- Added a host-restricted `beforeFiles` rewrite in `frontend/next.config.ts`: only YUMORI.me/www `/` maps internally to the existing `/yumori` route. eSingularity.ai's project page and the existing YUMORI.info redirect remain untouched.
- Left page content, assets, JHR, signup destination, Sites project ID, D1 binding and DNS unchanged. The inspected service worker already uses network-only navigation; no speculative cache fix was added.
- Updated this module's INTERFACE hosting/domain contract and test documentation so subsequent sessions recover the separation from repository truth.
- Added dependency-free Node configuration checks and connected them to the existing validation workflow. Fresh local run: 18 passed. The reconciled production frontend also completed the Sites production build. Full lint still reports four pre-existing presentation/accessibility errors plus five image warnings outside this routing slice. The Python module suite reports 20 passed and five stale contract failures against the newer production homepage/presentation/JHR structure; none exercises or fails the hostname rewrite.
- Reconciled the Foundups branch with the newer Sites production source (`14efff19f8d7bc0eefcf2ee7a2cb41a12cf9f0bb`) before applying the routing patch, preventing a rollback of the current homepage, Fukui map, JHR, language, performance and public FAQ work.
- Published the exact routing source (`b8bd40eb82475bccba0507a17167cfc2c8b21cc3`) as Sites version 43; deployment `appgdep_6aa556c60e588191aafe94caef929fe6` completed successfully on the existing public eSingularity project.
- DNS was not changed. Sites already reported eSingularity.ai, www.eSingularity.ai, YUMORI.me and www.YUMORI.me active with active SSL; public YUMORI.me apex A and www CNAME records matched the platform-supplied targets. YUMORI.info was not modified.
- Fresh cache-busted production checks returned the YUMORI page at YUMORI.me and www while retaining each hostname and query string, retained the project homepage at eSingularity.ai, and retained YUMORI.info's redirect to eSingularity.ai. Direct `/yumori`, JHR, signup destination, representative assets and mobile-user-agent responses remained healthy.

## 2026-09-12 — CCP v2 audit and repository-first material intake

- Text-reviewed all 23 documents in the supplied CCP v2 Drive folder and the current 03; recorded every source ID, language pair, disposition, coverage limit and known unread legacy record in `docs/materials/source_registry.json`.
- Added `docs/materials/YUMORI_CCP_V2_AUDIT.md` with 20 claim-disposition findings, limited official-source checks and a reproducible diagnostic of the supplied investor pitch. This does not certify or replace the separate FIN workbook.
- Added Japanese-first `docs/materials/YUMORI_03_RESEARCH_INTEGRATION.md` with a complete English review version. It is a proposed source unit, not the complete 03 source, and has not been published to Drive.
- Reused existing public-claim, vision, JHR and private-contact ownership boundaries. Did not import raw contact directories or correspondence into public Git.
- Recorded 012's correction that YUMORI.info redirects to eSingularity.ai, rather than treating the alias as another content source. No DNS or deployment change was made.
- Connected the intake to this module's README and roadmap, with bounded MATERIALS-02 through MATERIALS-05 continuation work for legacy intake, reconciliation, existing-ID publication and anti-drift preflight.
- Local static checks passed for 23 unique source IDs, 11 language pairs and the transcribed financial arithmetic. These are not repository tests.
- Verification limits: WSP_00 runtime gate, HoloIndex owner-query and repository tests were not performed because no runnable checkout was obtained. Complete WSP_15 allocation verification also remains outstanding. GitHub retrieval was the fallback. This is a docs-only draft review slice, not a fully WSP-executed promotion.
- Full project-material migration, native-layout audit, all-source verification, Drive publication and automated synchronization remain incomplete. Existing Drive documents, public site, runtime and tests were unchanged.

## 2026-09-11 — Real-building full-screen YUMORI vision deck

- Replaced the presentation renderer with the revised ten-slide vision based on 012's photographs of the actual former Sukatto Land Kuzuryu building rather than a generic greenfield resort.
- Kept eSingularity.ai as the canonical vision surface and YUMORI.me as the movement/join surface; the final deck action routes to YUMORI instead of duplicating a second independently maintained deck.
- Added full-screen 16:9 presentation mode, touch swipe, previous/next, direct slide selectors, optional nine-second progression, reduced-motion handling, keyboard Left/Right/Escape, and `?vision=1&slide=N#yumori-deck` deep links.
- Packed the ten approved concept slides into one optimized vertical sprite at `frontend/public/vision/vision-sprite.jpg`; structured Japanese-first text/evidence remains in `frontend/content/yumori-vision.ts` for accessibility, search, translation and RedDog grounding.
- Preserved whole-slide rendering with no text cropping and kept bathers inside screened/private onsen areas rather than public event circulation.
- Added the revised program: 24-hour onsen concept, B1 gym/rest/recovery, D-K-inspired night activation, COG DC heat-reuse candidates, 60 FoundUps with maximum three humans per team, local problem-to-FoundUp agriculture, and Fukui distributed-compute prototype.
- Kept Slide 02 accounting categories separate: reported ~¥1.58B demolition estimate, verified 129,649 FY2018 users, modeled ~¥5.37B five-year revenue and modeled ~¥1.94B cumulative five-year FCFE. These are not forecasts or guarantees and are not added together as one return measure.
- Added `docs/YUMORI_VISION_DECK_20260911.md` and updated `INTERFACE.md` so future agents can recover the visual, domain, evidence, financial and D-K truth boundaries without relying on chat history.
- Updated existing contract coverage for the sprite, full-screen/deep-link controls, current ten-slide spine and retained public-source boundaries.

## 2026-09-09 — Canonical YUMORI experiment thesis

- Added `docs/YUMORI_EXPERIMENT_THESIS.md` as the project-wide narrative spine: **Can compute save an onsen, revitalize a region, and help transform Japan?**
- Made the recursive fact explicit: compute is not merely proposed as future infrastructure; AI compute is already being used to research, analyze, translate, organize, communicate, and test the project.
- Defined surface ownership so the local-resident website remains concise, Drive Document 01 carries the national/media story, Document 02 carries the mayoral ask, Document 03 tests the evidence, Document 04 carries founder background, and YouTube documents the live experiment.
- Clarified that Akira Hasegawa/D-K is a cultural proposal strand rather than the authorial frame of Document 01 unless a separate contribution is explicitly written and approved.
- Preserved truth boundaries around building reuse, compute capacity, heat recovery, funding, stakeholder support, and national repeatability.
- Added the canonical thesis pointer to the module README; no public frontend copy was changed in this documentation slice.

## 2026-09-06 — Japanese-first YUMORI cinematic presentation

- Added a mobile-first ten-slide presentation immediately below the existing hero, without replacing the page shell or campaign sections.
- Added exactly one `NEW` presentation link to the existing ticker and preserved every existing ticker destination.
- Established `frontend/content/yumori-presentation.ts` as the Japanese canonical content boundary with complete derived English and Portuguese states.
- Added timed progression, explicit pause, previous/next and slide controls, touch swiping, interaction pause, reduced-motion handling, and progressive evidence disclosure.
- Replaced the old floor allocation with the lower-public / third-floor emerging FoundUps / top-floor advanced FoundUps ladder, with the COG DC shown as separate infrastructure.
- Corrected generic “regional compute” language to our COG DC compute used by the people and projects working there.
- Added two generated concept visuals for the compute-field and autonomous-agriculture slides; all other visuals reuse existing project assets or native diagrams.
- Preserved the deployed campaign action and economics surfaces, including their benchmark disclosure and language mappings.
- Repaired the corrupted `/future` route and removed the speculative capacity timeline in favor of evidence-gated demand, engineering, and economics validation.
- Researched five current Fukui academic/technical outreach candidates from official public sources. Stored the governed candidate record in the ignored RedDog manual-alpha location; no private contact data entered public Git.
- Validated production build, lint, twelve contract tests, all ten slide states, Japanese/English/Portuguese switching, internal anchors, touch-width layout, and external links.

## 2026-09-01 — Learn, Create, Launch language pass

- Reframed the Innovation Hub floors as a clear progression: Gather, Learn, Create, Launch.
- Tightened the English education copy around parent- and teacher-guided AI learning, regional problem-solving, and launching projects and startups in Fukui.
- Preserved Japanese as the canonical source, added equivalent Portuguese copy, and verified every Japanese landing-page text node has a translation entry.
- Normalized campaign-heading typography so emphasized English lines retain the same font family, style, weight, and spacing.
- Removed the abstract demolition-choice diagram and made the five community outcomes the focus: onsen, learning and launch, local compute, food entrepreneurship, and D-K culture.
- Kept the rotenburo scale as an explicitly stated ambition, and kept recovered-heat use subject to technical testing.
- Extended language switching to image alt text so English and Portuguese accessibility copy no longer remains Japanese.
- Rebuilt the stakeholder section as a native mobile-responsive campaign sequence instead of a pasted image: stop demolition, assemble the COGDC coalition, align landowners, prepare a City-ready alternative, define university use, and secure customers and operating partners.
- Reframed visitor economics around proven demand and direct spending, moved the illustrative 30-year total behind progressive disclosure, and added the unquantified supplier, income, employment, and tax-analysis stages required by Fukui's official input-output method.

## 2026-09-01 — Public visual-reference audit

- Replaced the oversized Hasegawa portrait treatment with a real D-K work preview from the artist's official gallery and a compact 52-pixel artist identity.
- Added a linked photographic reference to Awara Onsen's official Yukemuri Yokocho site so residents can see the local model behind the container-food concept.
- Kept both examples secondary to the campaign story, translated the link labels, added keyboard focus states, and retained the D-K proposal label so past work is not mistaken for a completed Sukatto Land installation.

## 2026-09-01 — English campaign economics and translation integrity

- Reframed the English building-history section as a value-at-stake campaign argument: original construction, indexed construction-cost reference, demolition estimate, and verified FY2018 use.
- Updated the visitor-spending screen to Fukui Prefecture's 2025 official day-trip benchmark (¥5,546) and added a clearly labeled, undiscounted 30-year direct-spending scenario.
- Kept asset value, demolition spending, direct visitor spending, compute revenue, and input-output multiplier effects separate to avoid invalid addition of stocks and flows.
- Completed the missing English strings for the choice, five-part future, and AI Rice Field sections so Japanese no longer leaks into those English views.
- Added contract coverage for English AI Rice Field copy and the visitor-scenario arithmetic.

## 2026-08-31 — Fukui-specific compute and visitor-economy story

- Replaced the generic “return on compute” cards with four Fukui-specific, officially sourced stories: local AI education, smart agriculture, prefectural satellite Suisen, and regional manufacturing.
- Tightened the English campaign line to “The future runs on compute. Fukui energy → Fukui compute → Fukui’s future.” and aligned the Portuguese translation.
- Reframed the building story around who controls the compute that will power Fukui’s next 30 years.
- Added a mobile-first direct-spending screening scenario based on the verified FY2018 attendance and Fukui Prefecture’s 2024 day-trip tourism-spending benchmark.
- Labeled the scenario as not a forecast, excluded multiplier effects and unrelated project revenues, and avoided an unsupported “Japan’s largest” outdoor-spa claim.
- Added contract coverage for official local sources, multilingual copy, transparent arithmetic, and overclaim prevention.

## 2026-08-31 — Community future and opt-in soundtrack

- Replaced the long hero paragraph with a four-sentence campaign statement centered on public choice, the onsen, learning, startups, and local compute heat.
- Added an opt-in `0102 MUSIC` control using the project-owned “9 Dragon Heads” track; playback fades and pauses after the hero leaves the viewport and never autoplays.
- Added a mobile-first, explicitly labeled concept section showing a one-sided rotenburo, an Awara-inspired container food court, and a proposed D-K night experience.
- Removed the generated aerial render and replaced it with 012's supplied `SateliteView.jpeg` site concept, the supplied `ConceptOnsen.jpg` future image, and the supplied Akira Hasegawa portrait. Each concept image is labeled so it cannot be mistaken for completed construction.
- Described the compute-heated rotenburo as an ambition to become Japan's first, not a verified uniqueness claim, and retained engineering-validation language.
- Recast the four-floor concept as Ground Floor through 4th Floor with community, school, university, research, and startup uses.
- Removed landing-page sections 08–10 (team preview, internal action plan, and source portal) while retaining the dedicated Team route and the public LINE conversion.
- Replaced remaining numeric journey labels with plain-language WHY / WHAT / HOW / WHEN cues.
- Added multilingual and asset-presence contract coverage for the new public journey.

## 2026-08-31 — Campaign-first hero headline

- Replaced the literal, passive English translation “This onsen—before we destroy it.” with the active campaign message “Save the Onsen. Revitalize the Community with Local Compute.”
- Updated the Japanese canonical headline and Portuguese translation to preserve the same meaning across all three languages.
- Added a contract test that prevents the hero translations from drifting apart.

## 2026-08-30 — FoundUp monorepo migration

- Migrated the existing live Sites PWA from the untracked nested `sites/esingularity-ai` checkout into `modules/foundups/esingularity/frontend`.
- Preserved the existing Sites project ID, D1 declaration, routes, assets, lockfile, and public behavior.
- Added WSP-compliant module identity, documentation, memory, tests, `module.json`, and `foundup_manifest.json`.
- Registered `esingularity_001` with the Foundups catalog using `/f/esingularity_001` and `idb_esingularity_001`.
- Kept token status deferred and made no fundraising, investment, CABR, payout, or DAO activation claim.
- Performed the migration on the isolated `feat/esingularity-foundup-migration` branch to avoid unrelated RedDog work.
## 2026-09-29 — Three-site panel and bounded attendance history

- Sites version 55 deployed successfully at 2026-09-29 09:51 JST. Direct custom-domain checks confirmed the Japanese three-site panel and bounded attendance copy on eSingularity.ai, language switching to English and pt-BR, the shared ticker, and the separate YUMORI.me movement homepage in all three languages. The first Sites checkout build stalled on a blocked Google Fonts fetch; rebuilding in the repository checkout and packaging the same synced source resolved publication.
- A post-publication dialectic found that numeric card order could be mistaken for priority. The follow-up copy iteration puts Hanyu first, Shimousaka second and Sukatto as the separate regional hub, using role labels instead of site IDs. Stable registry IDs remain unchanged; selection remains evidence-gated.
- Sites version 56 deployed successfully on 2026-09-29 JST from source commit `63695f6cde1734906ec5407dc3927408bd19f129`. Direct eSingularity.ai checks confirmed the corrected Japanese order and FY2005–FY2018 subtotal, then the corresponding English and Brazilian Portuguese strings. YUMORI.me still rendered its separate homepage, shared PPP/PFI ticker, and join links after this deployment.
- Followed WSP 97 and the website-update skill; recorded the pre-edit audit and Prometheus M-to-M prompt in `frontend/audit/WSP97_THREE_SITES_ATTENDANCE_20260929.md`. Compared the project page, separate YUMORI homepage, shared ticker, Documents 03/05/07, candidate registry, Fukui City monitoring report and school-property call.
- Added a compact project-only panel beneath the existing eSingularity hero: Sukatto as the human-facing PPP/PFI reuse proposal, former Hanyu as the conditional initial-priority school candidate, and former Shimousaka as the future expansion candidate. City school property call and Sukatto PPP/PFI route are distinguished; no capacity or approval is implied.
- Added the FY2005–FY2018 calculated 1,957,341 extended uses next to the existing FY2018 statistic, with calculation and source. The three-million lifetime number remains explicitly estimated because FY1994–FY2004 annual records are missing; no FY2020 full-year extrapolation is used. Updated the public claim gate and Japanese, English and Brazilian Portuguese copy.
- Validation: domain routing 18/18; selected pytest 29 passed, 2 unrelated tests fail because this checkout lacks `modules/infrastructure/wre_core/skillz/skills_registry_v2.json`; ESLint 0 errors/7 existing `img` warnings; vinext production build passed. Local browser preview was blocked by its client; live visual QA and publication receipt remain to be recorded after deployment.

## 2026-09-29 — Costed CapEx and financial scenarios

- Reused the canonical portfolio engine and existing FIN; added versioned planning allowances, demand-derived server sizing, independent site cost tables, and full electricity/debt/tax/renewal/investor cash drivers. Every project estimate is MODEL ONLY; verified market/specification comparators are explicitly scoped.
- Low/base/high budgets are not quotes or guaranteed bounds. All grants and commitments remain unchanged; all site deployment gates remain HOLD. No heat value, demolition avoidance or reused-building value becomes project cash.
- WSP 00/97 retrieval: clean main b517556; lexical Holo bundle only (semantic freshness UNKNOWN). Torch absent; sanctioned formula bootstrap fallback used, detector witness absent. Single owned local calculation/projection slice; WRE runtime orchestration not applicable. WSP 15 P0; WSP 22/50/84 reuse and evidence boundaries retained.
