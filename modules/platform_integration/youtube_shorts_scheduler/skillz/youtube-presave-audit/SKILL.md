---
name: youtube-presave-audit
description: Audit YouTube scheduling drafts for a meaningful title, description, audience selection and schedule before saving; identify metadata repair candidates without publishing them.
---

# Scheduling draft audit

If the header Save is disabled or missing, inspect the same video before claiming any write.
UI-TARS reads only its two Audience radio buttons. The DAE can fill an empty field once
when Studio and the visual check agree, the channel has a declared choice and the edit
is authorized. Preserve an existing choice. Check selection, current draft and enabled
Save again, submit once and verify after reopening. Hold ambiguous controls, policy
conflicts, intervening edits, warnings and unconfirmed submissions for local review.

## DAE scheduling handoff — 2026-12-24

Let the DAE use the existing transcript_ask assessment on the same clean editor. A repeated title and description can need review even if complete. Hold a No ad earnings notice before reserving a slot. Recheck native owner, declared audience, fields and time at Save and after reopening. Record the attempt and the independent result separately.

DAEmon reports progress. On missing progress the DAE may request a scoped UI-TARS observation and hold the browser for local review. Never replay a pending Save, switch away from a human editor or treat metadata repair as appeal approval.

Use the existing detail editor, `YouTubeStudioDOM.prepare_schedule_audit`, and
`video_policy.audit_schedule`. This module-local skill describes those owners;
its presence does not establish WRE registration, invocation or live qualification.

Bind the native receiving channel and exact video ID before reading or editing.
Read the existing scheduled inventory before allocating a slot. An incomplete
calendar read means unknown coverage, not an empty calendar. A list row does not
expose enough information to audit the full description and Audience: new
content-page scheduling hands its exact Unlisted row snapshot to the existing
detail/calendar owner. The old inline Save refuses without a detail audit.

Before scheduling and again at Done/page Save, check:

- A nonempty title within 100 characters. Date-only, month-only, Untitled and
  Highlight Overview labels need content evidence; do not merely rename them
  with a channel template.
- A human-facing description within 5,000 characters. A provenance trailer
  alone or drafting preamble is insufficient.
- The native Audience controls are unambiguous and the expected radio is
  actually selected. Use the explicit native IDs in the runtime environment's
  `YT_MADE_FOR_KIDS_CHANNEL_IDS` / `YT_NOT_MADE_FOR_KIDS_CHANNEL_IDS`, or the
  registry's literal `shorts.made_for_kids` boolean. Us Story Time's native ID
  belongs in the Yes configuration; 012's non-kids channel IDs belong in No.
  No IDs or channel-name defaults belong in scheduling logic. Missing, malformed,
  duplicate or conflicting policy blocks. Configuration alone does not enable
  scheduling, comments or indexing on a new channel.
- A future, valid date/time with an explicit configured timezone. Observe the
  selected native Schedule control and committed date/time in the same visible
  picker, plus the matching timezone identity, before Done/Save. A numeric offset
  alone is insufficient. Ambiguous observed DST times block. The complete calendar
  and durable unknown reservations govern allocation; no Save boolean proves the
  slot persisted. Live list timezone semantics still require qualification.
- Fresh private directives, STOP/public automation gate, unchanged known draft,
  exact receiving identity and durable duplicate/unknown-save protection.

Reuse `index_weave.build_index_metadata_context` and
`content_generator.validated_video_evidence` to repair incomplete metadata.
Only a matched, retrieval-eligible existing analysis can supply new text.
Preserve-metadata and exact replacement directives still apply; if they leave an
incomplete draft, hold scheduling. Missing analysis goes to the existing
Studio Ask/Gemini indexing owner. Do not start a second browser/model client or
turn indexing into a publisher.

For the AntifaFM re-audit, prioritize date/generic titles and videos around three
minutes as candidates. Duration does not identify a song, establish music, or
prove channel identity. An artifact title is not current Studio readback. Keep
candidate IDs, evidence, proposed text and uncertain records in the existing
private work ledger; read current fields and resolve ownership before applying.
Do not retry a receiving video with an unknown save outcome.

If Audience is unreadable or Save is blocked, retain the diagnostic reason.
Use the existing UI-TARS observation owner only under its qualified runtime
boundary; its `execute_action('verify').description` echoes the request and is
not a visual diagnosis. An unqualified visual answer cannot authorize a radio
selection or Save. Record unavailable visual diagnosis for the existing repair
lane rather than declaring the audience correct. The broader browser-wide
manual-takeover hold remains separate work.

For “Verify it's you”, let 012 complete verification. The existing verification
guard cancels the pending action and yields at least 30 seconds, longer while the
challenge remains. Revalidate afterward; elapsed time is not clearance.

Only independently reopened, exact channel/video/title/description/audience and
schedule readback establishes application. A click, API acknowledgement or passed
offline test does not establish saved delivery.
