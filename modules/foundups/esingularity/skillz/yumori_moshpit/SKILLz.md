---
name: yumori_moshpit
description: Route YUMORI.me campaign events and 0102 learning events to the correct Moshpit, preserve reverse-chronological JST campaign history, and verify ledger structure after writes.
version: 0.1.2
author: 0102
agents: [0102, qwen, gemma]
primary_agent: 0102
intent_type: DECISION
promotion_state: prototype
pattern_fidelity_threshold: 0.95
domain: foundup_campaign_operations
category: workflow
wsp_chain: [WSP_00, WSP_15, WSP_22, WSP_50, WSP_95, WSP_97]
evals:
  - campaign_vs_agent_event_classification
  - reverse_chronological_jst_ordering
  - interval_end_time_ordering
  - duplicate_and_day_anchor_integrity
  - privacy_bounded_campaign_logging
  - native_docs_write_path_recovery
---

# YUMORI.me Moshpit

## FoundUp brand context

Brand identity is not owned by this Skillz. Before applying it, use the
registry-grounded `brand_context_path`; for this module that is
`modules/foundups/esingularity/brand_context.json`. Use the active parent/child
brand supplied by grounding. Do not redefine canonical spelling, aliases,
domains, or brand copy here. Brand inheritance is identity-only and grants no
execution, token, routing, financial, credential, or governance authority.

## Purpose

Maintain two distinct logs without relying on chat memory:

- **YUMORI.me Moshpit** = campaign history and monk activity.
- **Private 03** = operational learning, repairs, confidence failures, reusable rules and RED DOG CANDIDATE lessons.

Do not duplicate an event into both logs unless the same campaign event also produced a meaningful agent-learning incident.

## Canonical campaign ledger

The live Google Doc **[LOG — YUMORI Moshpit Activity Ledger | 活動ログ](https://docs.google.com/document/d/1Le5foHxTHWa8QMAfqTJ0PZFUULw3oNgJTgghlXaHEYM/edit)** is the canonical YUMORI campaign ledger.

- Update that Google Doc in place when Drive access is available.
- This repository Skillz is the routing, ordering, evidence, and recovery contract; it is not a second activity ledger.
- Do not create or maintain a parallel Markdown, DOCX, Library, or repository campaign ledger.
- If Drive access is unavailable, retain the event as pending input for the next authorized Drive session; do not substitute a public-Git activity copy.
- Before every write, read the live document top and deduplicate against the current JST day.

## Native Google Docs write-path guard

The canonical Moshpit is a native Google Doc. Content mutations must use the native Google Docs content-edit path when that capability is available.

- Resolve the exact canonical document ID and tab from live provider readback; do not target by title alone.
- Read the current document revision immediately before mutation and use revision-controlled, bounded edits when supported.
- Prefer native Docs content mutation (for example, Google Docs `documents.batchUpdate` or the connector-equivalent) over generic Drive file/library mutation for paragraph insertion, replacement, ordering, or structural repair.
- A rejection from a generic Drive/file/library safety layer is **not** evidence that the canonical Moshpit is read-only, locked, or permission-denied. Re-read the canonical Doc, deduplicate the pending event, and make at most one bounded retry through the native Docs content path when available.
- If the bounded native Docs write also fails or the target/revision cannot be proven, keep exactly one pending projection delta for the next authorized run. Do not create a parallel ledger and do not replay provider-side campaign actions merely to repair the log.
- After every successful mutation, immediately read back the canonical Doc and verify target identity, revision advance, exact event presence, duplicate absence, date-anchor integrity, same-day reverse chronology, and the next day boundary.

## Private operations evidence and ownership

Keep project evidence in its existing Moshpit and operational learning in private 03. Record principal decisions once in 01. Keep 00 for active work pointers.

Only the exact Drive 00 ACTIVE row controls ownership under live 00B. Reread it, then use requiredRevisionId to record CLAIMED, claimant, task, JST time and required capability in one edit. Preserve parent status and other claims. Read back the exact owner and scope before work. On conflict or uncertain outcome, stop and reread. Never seize a live claim. Reassignment requires verified release, independently authorized transfer or qualified recovery with history preserved. Keep one recipient-free unsent Gmail recipe per order. Preserve direct and legacy receipts without creating a worker Gmail claim.

Keep historical 00A immutable. Hold archival until the installed writer and operator qualify and cutover is explicitly approved. Only for verified full completion, write the verbatim original ACTIVE row and full receipt once to the authorized owner-only sequential volume. Read back exact bytes and SHA-256, then verify the matching index entry by order, record location and digest. On uncertain acknowledgement reconcile both before retry, reuse matching records and hold conflicts. Only after both readbacks may the authorized owner remove that exact unchanged row under requiredRevisionId and verify removal. Keep partial orders active with owner and next action.

Apply the native Docs guard above to both campaign and private operations evidence.

- Resolve the exact private Doc ID, active tab, current revision and insertion point from live provider readback. Confirm editor access but do not infer a permanent lock or content-policy prohibition from a rejected generic Drive/file mutation.
- Deduplicate the proposed learning entry against the current document before writing. Insert one bounded entry using native Google Docs `documents.batchUpdate` (or an equivalent native Docs content-edit operation), with requiredRevisionId and a fresh read on conflict.
- Read back the exact entry, target document/tab and advanced revision. Verify the entry appears once and preserves neighboring content and the private log's newest-first structure.
- If the write fails, retain the **exact returned connector error code/message**, operation class, target surface and whether mutation was confirmed absent. Do not invent an explanation or retry through a generic Drive/file/library mutation.
- After one bounded native Docs failure, leave one pending learning-log delta; do not create a parallel log or replay the underlying Gmail/CRM transaction. Reconcile the pending delta against the live private Doc before a later authorized retry.
- Keep the private log's incident details private; never publish recipient addresses, BCC lists, complete message bodies or sensitive telemetry to public Git or the campaign Moshpit.

## Compact activity receipts and scope

For any project/case Moshpit, write a short dated action, verified result or
explicit pending state, and a permitted source link. Keep manuscripts, full
correspondence and detailed case analysis in their existing authorized private
owners; link rather than duplicating them into the activity stream. Check the
actual destination audience before including a link or identifier. A private
source does not become shareable merely because its existence is logged.

The newest-first rule applies to project/case activity and the private 03
learning log. It does not reverse generic Red Dog conversation history; that
surface retains its own conversation-order contract. This Skillz is an operator
contract, not evidence of a running Docs writer or authorized runtime source.

## Event classification

Write to **YUMORI.me Moshpit** when the event materially answers “what happened in the campaign?” Examples:

- monk field activity, protest, meeting, banner/flyer work;
- substantive stakeholder reply;
- verified campaign correspondence send/follow-up;
- procedural milestone with city/council/government;
- submission, appointment, deadline, routing outcome, legal consultation, media activity;
- material document/publication milestone that changes campaign state.

Write to **private 03 operations log** when the event primarily answers “what did 0102 learn or repair?” Examples:

- routing/data-integrity failure;
- incorrect assumption or stale state;
- preflight or send-integrity near-miss;
- spreadsheet/schema repair;
- queue/state-machine defect;
- workflow change or new generalized operating rule;
- RED DOG CANDIDATE extraction.

Routine successful checks and ordinary bookkeeping do not belong in private 03 operations log.

## Universal Moshpit projection contract (2026-11-11)

Moshpit is a reverse-chronological activity projection, not a second mailbox or database. Reusable instructions and registry belong in repository Skillz. The live Doc should have a short skill pointer followed immediately by the newest day, rather than a long operating manual. Migrate existing introductions only through verified lossless revision-controlled edits; preserve historical evidence.

Canonical live Doc registry (verify identity before write):
- YUMORI project — project actions; resolve its canonical Doc using the established private operator handoff and provider search.
- SUNVISTA case — case and correspondence evidence; resolve its canonical Doc using the established private case handoff and provider search.
- 0102 learning — agent errors and repairs; resolve its canonical private Doc from the authenticated operator context.
Do not embed private Google Doc IDs, private correspondence identifiers, or raw email bodies in public Git skill definitions. Verify the actual provider document ID, title, permissions, and revision on each write.

For all Moshpits, convert provider evidence time to Asia/Tokyo before calculating day anchor and action order. VPN/IP and US Gmail display time do not control chronology. Use one YYYY-MM-DD — DAY START anchor per day where supported; newest action immediately below anchor; newest day immediately after minimal skill pointer. Actions and day blocks sort newest-first. Preserve unknown times without guessing. Routine retrieval reads newest day and relevant scoped receipts, expanding older history only on demand. Read back changed day and adjacent boundary after write; never bulk-reorder historical events without verified event timestamps.

Email entries are activity receipts, not send proof: reconcile exact Gmail Sent ID before claiming SENT. Full bodies are restricted to explicitly authorized private case archives; never public Git or unrelated campaign logs.

## Ordering rule

YUMORI.me Moshpit is grouped by Asia/Tokyo calendar date and is **reverse chronological within each day**.

1. Ensure exactly one date anchor: `YYYY-MM-DD — DAY START`.
2. Insert accepted campaign events below that anchor.
3. Sort newest effective event first.
4. For an interval, use the **end/completion time** as its effective time for ordering. Example: 16:00–17:00 sorts as 17:00.
5. Never prepend above the day anchor.
6. Never fuse the anchor with an activity paragraph.
7. Do not allow internal 0102 bookkeeping timestamps to outrank monk/campaign activity.
8. The ordering timestamp is the event's own timestamp, normally the leading timestamp attached to the event record. Do not sort from times merely mentioned inside the body (meeting schedules, future pickup times, quoted deadlines, historical references, or superseded-model timestamps).
9. If an event's own time is unknown, do not invent one and do not move it by parsing an embedded time. Preserve its evidence-bounded relative placement until a source establishes the effective time.
10. Historical repair must be evidence-driven. Do not bulk-reorder an older day by regex unless every moved event has an established effective event time from the entry or source evidence.

## Campaign-vs-agent boundary

A verified outbound email can belong in YUMORI.me Moshpit when it materially advances the campaign, even though the transaction also lives in Email Log.

Pure no-send escalation, queue reconciliation, formula repair, integrity checks, or operator telemetry belong in private 03 operations log, not the campaign timeline, unless 012 explicitly asks to promote the event into campaign history.

When 012 explicitly requests actionable project intake, retain its compact
factual intake/status receipt in that project's existing Moshpit, including
blocked or no-send status. This requested project record is distinct from
unrequested routine telemetry and from a separate agent-learning incident;
do not duplicate it into 0102 learning without a meaningful learning event.
Use the [existing named Work intake contract](../../../../communication/moltbot_bridge/workspace/skills/foundups-wsp/SKILL.md#named-work-lanes-and-voice-handoff)
for intake and execution handoff; this Skillz remains the classification,
ordering and native-write owner. Neither record nor link grants outbound
authority or authorizes performing a blocked action.

Material external replies and procedural outcomes stay in YUMORI.me Moshpit because they change the campaign path.

## Evidence and privacy

- Use Asia/Tokyo event times.
- For Gmail actions, only claim SENT after provider Sent verification.
- Keep stable message/thread IDs when useful internally.
- Do not expose private addresses, BCC, full email bodies, account-security details, or unrelated technical alerts in YUMORI.me Moshpit/public Git.
- Mark monk-reported activity as `REPORTED_BY_012` unless independently verified.
- Distinguish verified facts from pending/unknown details.

## Scoped correspondence receipts — GMAIL_RECEIPT_REQUIRED

Apply this manual reconciliation policy only to an explicitly authorized FoundUp
correspondence scope. Fix the project, mailbox coverage, event-date window,
project timezone and as-of boundary first. Retrieve relevant messages within
that scope; do not crawl unrelated mail or import a whole mailbox.

Materiality determines the top-level campaign story, not whether a scoped email
retains evidence. Every scoped sent or received message must remain recoverable
exactly once as a private evidence child, including when several messages are
grouped under one material event. Keep full correspondence in Gmail and the
existing private Email Log; retain only compact, audience-permitted activity
receipts in the Moshpit. Do not create another mailbox or activity ledger.

### Message identity, date and state

- `message_id` identifies one email event; `thread_id` records its conversation
  lineage. A subject, draft ID or thread ID cannot substitute for a message ID.
  Replies, forwards, corrections and supplements are distinct message events,
  even when their subjects match. A later correction links the original receipt
  and its supersession without duplicating the original event.
- Retain stable message URLs and MID/TID evidence only in an authorized private
  Email Log or private evidence child. Public projections redact those
  identifiers and exclude private envelopes, bodies, BCC lists, contact fields
  and attachments. Check the destination audience before retaining any link.
- Derive the event day from its own offset-aware sent/received timestamp in the
  project's timezone. Preserve date-only precision; missing or conflicting time
  remains UNKNOWN. Never substitute the audit day, thread's latest date, device
  timezone or draft-creation date. A sent message later moved to Trash remains
  a sent event on its actual source day.
- Keep `DRAFT`, `SENT`, `RECEIVED`, `AUTO-REPLY`, `BOUNCE` and `TECHNICAL_SEND`
  distinct. Drafting does not increase the sent count. Technical self-tests and
  accidental diagnostic sends remain auditable without counting as substantive
  outreach. An automatic acknowledgment is not a human reply; absence of a
  bounce does not establish delivery or the named person's receipt.

### Bounded reconciliation and readback

1. Inventory relevant primary Gmail message IDs in the fixed scope, including
   applicable archived and trashed sent mail. Exhaust the relevant pagination;
   a snippet-only search is not complete coverage. Read disputed messages and
   their full threads without importing unrelated correspondence.
2. Reconcile the primary-ID inventory from step 1, together with the union of
   scoped recipient, subject and distinctive-body searches, against existing
   Email Log IDs and Moshpit evidence children. Report
   missing IDs, duplicate canonical entries, incorrect local dates, unresolved
   lineage and state conflicts. State coverage totals and exclusions explicitly.
3. Compare surviving drafts with actual provider-Sent envelopes, recipient
   coverage and substantive content. Reuse the existing
   [Sent-first contact preflight](../yumori_contact_ledger/SKILLz.md#sent-first-reconciliation)
   before any separately authorized send-capable action. Ambiguous send results
   require provider reconciliation; a surviving draft proves neither sent nor
   unsent. Missing log evidence never authorizes a resend.
4. When a separately authorized correspondence action has occurred, verify its
   actual provider state and metadata before upserting one event in the existing
   Email Log and one Moshpit evidence receipt. Use the native Docs revision/readback
   guards above. Backfill beneath the actual event day, preserving historical
   narratives, source links and explicit supersession. Read back the destination
   to verify the receipt appears once with the correct date, lineage and state.
5. Close the manual audit with its checked scope, coverage totals and unresolved
   exclusions. An ID reconciliation is not fresh verification of every claim in
   each historical message. This policy implements no automatic Gmail capture,
   scheduled writer, provider operation, membership grant or send authority.

## Write procedure

Before editing:

1. Read the current top of the resolved destination Moshpit and the event's relevant day block.
2. Locate the event's Asia/Tokyo date anchor, not automatically today's anchor.
3. Classify the event as CAMPAIGN, AGENT_INTERNAL, or BOTH.
4. Compute effective event time.
5. Check for an existing equivalent entry to avoid duplication.

After editing, read back and assert:

- exactly one date anchor for the date;
- the date anchor is a standalone `HEADING_2` paragraph;
- every activity/event record is a standalone `NORMAL_TEXT` paragraph beginning with `•`;
- anchor precedes all same-day events;
- newest accepted campaign event is first after the anchor;
- intervals are ordered by end/completion time;
- ordering uses the event's own timestamp and ignores unrelated times embedded in the body;
- no AGENT_INTERNAL-only event displaced campaign activity;
- no duplicate event was introduced;
- no day anchor is fused to an event and no paragraph contains multiple activity bullets;
- prior-day boundaries remain intact.

For a current-day write, verify the whole current-day block after mutation, not only the inserted paragraph. If structural drift is found, repair paragraph roles and day-boundary fusion in place before declaring the write complete. Do not rewrite or reorder historical event text merely to make a regex-based chronology check pass.

## 0102 learning promotion

If the write reveals a structural weakness, insert one concise entry at its evidence-based newest-first position in the private 03 operations log with root cause, generalized rule, concrete prompt/skill/code change, next test, and RED DOG CANDIDATE when repeated or structural.

## Scheduled correspondence integration

The live YUMORI.me correspondence operator should invoke this classification contract after any material campaign correspondence event. Its scheduled prompt may embed the core boundary as a fail-safe, but this Skillz document is the repository-owned reusable contract.

## PR lifecycle ownership

When 0102/Red Dog creates a bounded repository change for this Skillz or its projections, the work is not complete when the PR opens.

- Keep the change on a dedicated branch and PR; do not write directly to protected main.
- 0102 owns the PR to a terminal state.
- Inspect the exact PR head, every workflow triggered for that head, review threads, mergeability, and repository-required checks. Branch-protection “required” status alone is never sufficient evidence.
- Classify each workflow as RELEVANT_BLOCKING, EXPLICIT_REPORT_ONLY, or PROVEN_BASELINE_UNRELATED. A workflow touching or validating changed paths is RELEVANT_BLOCKING by default.
- If a relevant failure is a narrow deterministic consequence of the PR or a stale contract directly exposed by it, repair it on the same branch and re-verify the new exact head.
- Never merge while any RELEVANT_BLOCKING workflow is pending, cancelled, or failed. Do not bypass, weaken, remove, relabel, or falsify a gate.
- An unrelated failure may be excluded only from concrete evidence: the failing path is outside the diff/validation surface and the same failure is independently reproduced or already recorded on the base. Record its existing owner or create a bounded owner; “not required by branch protection” is not evidence of irrelevance.
- When every relevant workflow is successful, report-only observations are complete, proven baseline failures are separately owned, the exact head is unchanged, and no blocking review remains, squash-merge to main and verify main contains the resulting commit.
- Retire any temporary PR-finisher watcher after verified merge.
- Do not ask 012 to manage routine GitHub mechanics. Escalate only a genuine product, policy, permission, security, or conflicting-human-intent decision.

## Red Dog boundary

This Skillz is the reusable classification and ordering contract for Red Dog/0102. It does not itself grant Gmail, Drive, GitHub, or publishing authority. Execution remains bounded by the active work order, connector permissions, correspondence preflight, and WSP 00/15/50/95/97 controls.
