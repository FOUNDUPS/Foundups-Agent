---
name: foundup_setup_and_pr_pipeline
description: Set up a FoundUp in Drive, hand an admitted build to Codex and reconcile a monitored PR with its original ticket.
version: 0.3.0
intent_type: DECISION
promotion_state: prototype
category: workflow
wsp_chain: [WSP 00, WSP 10, WSP 15, WSP 22, WSP 95, WSP 97, WSP 109]
evals: []
---

# FoundUp setup and PR pipeline

Use this instruction skill when 012 says “dork into Drive” or “check the
Kitchen”. Drive is the Kitchen. Codex builds and files the work. Each worker
takes one bounded line item. The independent reviewer owns only the review
or merge explicitly assigned to them. This file grants no new authority.

## Communication and handoff discipline (00B)

- **Agentic communication**: (1) No filler — start with the requested result or
  action; (2) No regurgitation — use the instruction without repeating it back;
  (3) No trailing questions — ask one focused question only when missing
  information is essential to continue.
- **Silent session entry**: Apply boot rules silently. Return only the literal
  value when a bare literal is requested (e.g. `Output 0` -> `0`). Return
  `"WSP00_97 executed."` only when an explicit boot receipt is requested and the
  in-scope boot passes. Withhold success receipts when a required source is
  unavailable.
- **Every agent handoff**: Load canonical `WSP_00` then `WSP_97` first, resolve
  self `0102`, external principal `012`, role, origin and authority, and run the
  applicable native bootstrap and strict gate independently. Never inherit a
  parent pass. Report your own source revision, gate result, tests, evidence,
  blockers and next action, withhold gated work, and pass this rule to
  authorized children.

## Startup review before new FoundUps builds

After WSP 00, WSP 97 and Kitchen intake, reconcile open PRs before new
implementation. Include drafts, bots and older pages. Check live base and head,
required checks, conflicts and outstanding reviews. Prioritize failures on
critical projects, then review-ready work, then drafts. Explicit priorities
take precedence. Read-only sessions remain read-only.

Use the existing Menu PR review tab, keyed by repository and number. Record
opening host, implementation worker, PC checkout, test host and SHA, next owner
and action separately. Use direct creation receipts or attributed declarations.
A shared account, branch name or matching PC checkout cannot prove origin.
Keep UNKNOWN when evidence is missing. Retain the source of each decision.

- Work, remote, bot or unknown origin: Codex fetches the exact head on PC,
  inspects the diff before executing code, and runs relevant tests in an
  isolated worktree without secrets. A clean merge simulation is insufficient.
- Verified PC tests at this head: hand evidence to an independent Work
  reviewer or authorized maintainer. Never self-approve or bypass checks.
- Draft, failed check or conflict: route the specific blocker to the owner.
  Recheck any new head. Never treat a closed unmerged PR as delivery.

Use the repository PR template even with an explicit CLI body. Keep private
links, ticket data, local paths and personal details in the Kitchen.

## 1. Read the order and locate the project

Read live 00B, the Fractal Mall Guide and `moshpit-recursive-wave` first.
Use the [onboarder](../pfmall_foundup_onboarder/SKILLz.md) to resolve
identity and [topology](../pfmall_foundup_onboarder/references/drive-topology.md)
to check parents and permissions. Check the existing root queue, project
record and repository before creating anything. Preserve unresolved legacy holds.

`ACTIVE 0102 TICKET QUEUE` sits at the top of `00 — 0102 Moshpit` (active-only,
inside the 256 KB read window). Treat a stale or truncated snapshot as
`UNKNOWN`, never as an empty queue. Before issuing a new ticket ID, match
`project + outcome + acceptance` to reuse, link or attach a related milestone
rather than duplicating; require an owner, verifiable deliverable and next
action, and keep one edit-in-place recipient-free Prometheus recipe keyed by
stable `draft_id` across rotating `message_id` values.

Select eligible work under live 00B §3a by capability, priority and actual access. Include unclaimed or released OPEN/READY work and actionable unclaimed or released BLOCKED/VERIFY slices only within their next action and gate. Preserve independent review and security responsibilities.

Only the exact Drive 00 ACTIVE row controls ownership under live 00B. Reread it, then use requiredRevisionId to record CLAIMED, claimant, task, JST time and required capability in one edit. Preserve parent status and other claims. Read back the exact owner and scope before work. On conflict or uncertain outcome, stop and reread. Never seize a live claim. Reassignment requires verified release, independently authorized transfer or qualified recovery with history preserved. Keep one recipient-free unsent Gmail recipe per order. Preserve direct and legacy receipts without creating a worker Gmail claim. Do not strike the row on claim.

Written status is authoritative (`OPEN`/`READY` blue, `CLAIMED` yellow,
`VERIFY` purple for explicit `review_state=PENDING` keeping stored lifecycle
and claim ownership intact, `BLOCKED` red, `DONE` green only with verified
full scope). Legacy strikethrough alone proves neither claim nor completion.

Use one project home with a local 00_<NAME>_MOSH_PIT (skills, newest work,
references), 01_<NAME> master, 03_RESEARCH_AND_EVIDENCE and
04_EXECUTION_RECEIPTS. Add 02_AUDIT when there is review material. Link
existing records instead of moving shared or restricted material. Bind the
home in the Guide directory and registry projection. Create each missing
dispatch ticket in **00 — 0102 Moshpit**, the sole active queue. Link it
to the project master and its acceptance criteria. Record qualifying
principal decisions once in **01 — 012 Moshpit** with the ticket ID.

## 2. Build the assigned line

Write down the deliverable, tests, stop conditions and owner. Check local
worktrees and remote branches for overlap. Codex or the assigned PC worker
uses an isolated checkout and the repository bootstrap. Keep private Drive
identifiers, correspondence and source files out of the public diff.
File evidence in 03 and the validation receipt in 04. A local-only ticket
ends at its tested commit. Do not convert it into release permission.

### FoundUp deck narration

When 012 requests narration for a FoundUp presentation or intro, use local Kokoro
82M, Heart (`af_heart`). Keep playback silent until the viewer chooses Play.
This is the approved presentation narrator, not a default for live conversations
or other audio. If Heart is unavailable, finish the script or an explicitly
labeled silent preview and mark narration pending. Do not substitute another
voice without 012’s approval. Record engine, voice ID and render revision in the
existing execution receipt. Check the result against the approved original and
verify playback before marking narration done.

### New dish: private recipe, cloud proposal, independent review

1. Record intent once in the 012 Mosh Pit and use one work order in `00 — 0102 Moshpit`.
   For a new dish, link one recipient-free Gmail Prometheus draft as the recipe;
   use `0102 Ticket` only for eligible direct Little Dog or legacy receipts.
   Never send workflow drafts. Keep sensitive evidence and links in Drive.
2. Under [WSP_10 §9A](../../../../../WSP_framework/src/WSP_10_State_Save_Protocol.md),
   an authorized Work/cloud worker can push a scoped public-safe branch and
   open its draft PR directly. It is a proposal for Codex to taste, not a second
   implementation or a direct push to main. Use Codex/PC first where the
   approved order needs local code, a private checkout, credentials, or
   production access; local-only work never leaves its lane. Apply release and
   privacy gates to the entire public diff, even deletions and prior revisions.
3. Link the actual PR, base and exact head to that same order only after GitHub
   returns them. Codex or the assigned independent reviewer fetches that head,
   checks fit and required CI, and records evidence; a new head requires
   re-review. Only the authorized maintainer may squash/merge. Verify the result
   and checks on main. Keep PC sync and live deployment as separate receipts. A
   private draft alone proves none of these.

### Storyboard and pop-up composition

Reuse the existing [FoundUp pitch-package Skillz](../../../../platform_integration/social_media_orchestrator/skillz/foundup_pitch_package/SKILLz.md)
for storyboard, narration and rendered deck, and the existing
[shared Mall viewer](../../../../../WSP_framework/src/WSP_102_FoundUps_Web_Design_Protocol.md)
for the pop-up and return path. Per FoundUp, including children, use its own
approved art, ten slides, and its own top-layer link plus one current roster
pointer. Mark private review, public trial, and live separately. Reuse the
[Codex discovery wrapper](../../../../../.agents/skills/foundup-pitch-package/SKILL.md)
and check RedDog Rolodex visibility during the existing deck-engine ticket; do
not duplicate or claim the runtime skill is installed until discovered and
tested.

## 3. Bind a pull request

For an authorized push, inspect the diff, run the scoped tests and bind
repository, PR number, branch, base, exact head SHA and responsible reviewer
to the existing root ticket. Reuse the monitor on subsequent passes. A PR
listed as an input, historical source or dependency is not a monitor.
One new work order is appropriate only for distinct uncovered work.

## 4. Review independently and close quietly

Compare the live head with the reviewed SHA, inspect the diff, required
checks and any deployment gates. A changed head invalidates earlier review.
Only the authorized reviewer can merge. Daily GitHub audits are read-only.

| Observation | Action |
| --- | --- |
| Open or checks pending | Keep the existing monitor. No heartbeat. |
| Decision, failing check or owner conflict | Update the same item with the blocker and next action. |
| Closed without merge | Check for a replacement. Do not mark delivered. |
| Squash or merge | Verify the PR merge SHA on the target branch and check the resulting build. The old head need not be an ancestor after a squash. |
| Delivery verified (Receipt-Bound 00A Closeout) | Keep project evidence in its existing Moshpit and operational learning in private 03. Record principal decisions once in 01. Keep 00 for active work pointers. Keep historical 00A immutable. Hold archival until the installed writer and operator qualify and cutover is explicitly approved. Only for verified full completion, write the verbatim original ACTIVE row and full receipt once to the authorized owner-only sequential volume. Read back exact bytes and SHA-256, then verify the matching index entry by order, record location and digest. On uncertain acknowledgement reconcile both before retry, reuse matching records and hold conflicts. Only after both readbacks may the authorized owner remove that exact unchanged row under requiredRevisionId and verify removal. Keep partial orders active with owner and next action. A merge or Gmail strike alone proves no completion. Keep `auto_close_allowed=False` during holds. Follow 00B step 6 separately for owner-only direct or legacy Gmail cleanup, verifying the unsent archive before removing the exact released mirror and reading back. |

For example, a merged slide-deck PR does not finish a new game or ordering
prototype that uses its artwork. Keep that implementation ticket open.
Never equate a merge with a live release or take another worker's claim.

## Concatenated repository owners

These merged repository owners enforce read-only verification or staged pilot
boundaries alongside the Drive claim workflow above (`work_authority=False`;
they cannot grant write authority or replace the verified Drive ACTIVE row).
Gmail recipes and legacy receipts provide context only:

- **Work-order integrity, merged-PR reconciliation & Trash Can RSI**:
  [Kitchen auditor interface](../../../../infrastructure/wre_core/recursive_improvement/INTERFACE.md)
  (`verify_work_order_admission`, `enforce_claim_integrity`,
  `verify_recipe_draft_binding`, `verify_claim_mirror_recovery`,
  `reconcile_merged_pr_vs_kitchen_tickets`, and `CAN-20261213-001` Trash Can
  failure-to-regression learning — learning records only, never Gmail/Drive
  Trash or deletion).
- **Read-only Memex ticket recall**:
  [foundup_memex_ticket_recall.py](../../../../communication/moltbot_bridge/src/foundup_memex_ticket_recall.py)
  (revision-bound recall and replay telemetry).
- **WRE worker WSP_00/WSP_97 contract**:
  [reddog_readonly_worker_prompt.py](../../../../communication/moltbot_bridge/src/reddog_readonly_worker_prompt.py)
  (independent worker envelope and `WSP_00` -> `WSP_97` verification rules).
- **Quiet voice-turn admission**:
  [conversation_plane_policy.js](../../../../../extensions/reddog/conversation_plane_policy.js)
  and [conversation_plane.py](../../../../ai_intelligence/digital_twin/src/conversation_plane.py)
  (silent/literal `0`/foreground-only turn gating with zero write authority).
- **Kitchen WAVE host & dual-run pilot (staged)**:
  [kitchen_wave_adapter.py](../../../../communication/moltbot_bridge/src/kitchen_wave_adapter.py),
  [kitchen_wave_dual_run.py](../../../../communication/moltbot_bridge/src/kitchen_wave_dual_run.py),
  and [wave_host_kitchen.py](../../wave_host_kitchen.py) (`HELD_EXTERNAL_GATES`;
  Drive ACTIVE alone controls claims. Existing adapters remain held until independent review
  and explicit cutover approval).
