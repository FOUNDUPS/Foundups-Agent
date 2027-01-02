# SoftProto co-design package 0.1.0

**Candidate for private tests.** This package specifies a handoff. It installs
no editor, checker, WRE worker or production rule. The stable design boundary
is [WSP 102 §§8 and 8A](../../../../WSP_framework/src/WSP_102_FoundUps_Web_Design_Protocol.md#8-softproto-direction).
Keep its grading and mobile reach criteria. Any later skeleton change follows
WSP 31 and WSP 81 with independently reviewed, byte-identical mirrors.

## Start with one task

1. Use the existing work order and its single private crosswalk. Name the
   content owner (stable IDs and copy), interface owner (layout and assets)
   and interaction owner (events and return state). They supply scoped evidence.
   One admitted integrator holds the shared source write lease. Preserve the
   last verified source across changes of model or workspace.
2. Follow the [action walkthrough](../../docs/SOFTPROTO_LIVE_CODESIGN_PREVIEW_EXTENSION.md#mandatory-softproto-to-live-crosswalk).
   Copy the [synthetic example](crosswalk.example.json) into the private
   project record, replacing every fixture value. Its asset is the nine UTF-8
   bytes of `demo-card`. Scope the command namespace to the project.
   Keep credentials, personal identifiers and unpublished assets out of Git.
3. For each interaction, record the intended result and an observable failure.
   Use stable action IDs, unique within the project revision. Join feedback
   by that ID. Record an issue's resolution revision and retest before closing.
   Never treat missing observations as a pass. The example maps a visual
   control to a potential owner without claiming its event is bound.
4. Freeze the accepted candidate, exact feedback and tests. Keep private
   iteration separate from backend authorization, live integration and release.

## Three-tile sprint and regression diagnosis

Start with three representative tiles in one shared component: a short
heading, a wrapping bilingual heading with secondary metadata, and a card
with instructional artwork. Preserve fixed geometry and meaningful content.
Compare the grid with the **opened reader** on the same revision. Capture
the actual container bounds, visual viewport, zoom, safe areas, orientation,
input method, selected tile, caller, focus, scroll and visible overlays.

Exercise top-right feedback, the floating navigation above Search, a contextual
mode switch, Up and one direct dismissal without a redundant Close. Confirm
that focus remains visible and return restores the same item. Test the pad
with clicks alone as well as drag. Switch viewport and repeat the same path.
Record the small private smoke result and owner feedback before generalizing.

If the grid passes and the reader fails, reproduce the same tile and event
in both contexts. Change one factor at a time: inherited container styles,
viewport height, keyboard, dock stacking or stale selected ID. Trace from
the event to its actual handler and rendered bounds. Record expected versus
observed behavior, the first divergent state, competing explanations and
a failing case. Confirm the cause by reversing the suspected change and
retesting both contexts. Keep the cause unknown until reproduced. Retain
a regression case for the failing context and an unaffected control.
A grid screenshot cannot establish a reader result. Physical device checks
remain separate before live merge.

## Contract decisions for this candidate

| Evidence | Proposed resolution and boundary |
|---|---|
| [Foundation](../../docs/SOFTPROTO_FOUNDATION_ARCHITECTURE_2026-04-01.md) shows `app.mall.*`. [Command paths §2](../../docs/SOFTPROTO_COMMAND_PATH_AND_PROTECTED_MODULE_CONTRACT.md) specify `foundup.*`. | New handoffs use the latter grammar only. Treat legacy IDs as historical input. Require a reviewed one-to-one mapping by project and stable ID. Reject unknown, ambiguous or cross-project mappings. Never rewrite by prefix substitution. |
| The command contract allows last-writer-wins and partial commit on timeout. [Preview collaboration](../../docs/SOFTPROTO_LIVE_CODESIGN_PREVIEW_EXTENSION.md#collaboration-and-truth-contract) requires the expected revision. | Require the actor, current lease and exact expected revision at commit. A concurrent edit, timeout or expired grant aborts the entire batch. Reload, reconcile and revalidate. No partial save or silent overwrite. |
| [WSP 48 §8](../../../../WSP_framework/src/WSP_48_Recursive_Self_Improvement_Protocol.md) is specification-only. [WSP 95](../../../../WSP_framework/src/WSP_95_WRE_SKILLz_Wardrobe_Protocol.md) controls Skillz. | JSON is configuration. Only a separately admitted canonical `SKILLz.md` can enter the Skillz process. No implicit registration, promotion or activation from `execution_feedback`, scores or visual interactions. |

These decisions constrain the proposal. Existing runtime behavior and the
original contracts remain unchanged. Bring unresolved policy conflicts to
012 before promotion.

## Offline validation and future verifier boundary

[Manifest](manifest.json) pins this release's files, including the locked
[rules](rules.json) and schemas. Hash exact Git blob bytes using SHA-256.
Verify the manifest itself against a separately approved immutable revision
and digest. A new digest supplied by the same candidate proves no authority.
Reject duplicate JSON keys, unknown versions, missing or additional inventory,
unexpected paths, stale reviewer or checker pins and changed bytes before
consuming a candidate. Require a complete replacement manifest for any edit.
Do not run code or resolve remote references from these files.

Apply JSON Schema Draft 2020-12 offline with the version-matched
[manifest](schemas/manifest.schema.json), [rules](schemas/rules.schema.json)
and [crosswalk](schemas/crosswalk.schema.json) schemas. Schema validation
checks structure only. The following tests separate file checks from
requirements for a future verifier. No runtime enforcement is shipped.

| Negative case | Required observation |
|---|---|
| Set runtime enabled, change the conflict policy, add a permission field or omit a required action field | Schema rejects each mutation independently. |
| Substitute a legacy namespace, reserved segment, seventh level or uppercase ID | Crosswalk schema rejects each command. |
| Alter one rule byte or omit one file | Digest or exact inventory check fails even if the JSON parses. |
| Pair a historical snapshot with a new source label, stale skill, checker, dependency or policy revision | Require independent pin comparison. Block until requalified. |
| Two writers submit the same expected revision, a permission conflicts or access changes mid-batch | At most one authorized complete commit. Reject stale or conflicting changes and retain prior state. |
| Fail migration after the first tile, corrupt the rollback snapshot or omit an asset | No activation. Restore only a complete verified last-good set. If unavailable, stop and escalate without replacing the current source. |
| Reuse a reviewer as author, replay an approval on changed bytes or pass feedback as promotion authority | Reject promotion. Require a distinct verifier and explicit authority for the exact revision. |

The [negative fixtures](acceptance.json) are synthetic inputs for offline
review. Start each case from a fresh copy of the baseline and apply its
single replacement. Compare skill, checker and dependency against the
unchanged v1 pins, require current source, all three tiles, verified
recovery, equal revisions, no denial, a distinct reviewer and explicit
authorization. Expect a hold for every case. The unmodified fixture is
eligible for review only. No fixture authorizes a real action.

For recovery, the admitted integrator selects the prior independently pinned
source, assets and configuration together. Verify every digest and grant,
restore to an isolated preview, rerun the failed path and its control, and
record the outcome before any separately authorized switch. Do not infer
rollback success from the presence of a snapshot.

## Evidence lifecycle

Proposal → versioned candidate → negative and regression tests → independent
review → explicit promotion decision or rollback. Preserve rejections and
failures. WSP 48 evidence should bind the original prediction, baseline,
task, revision and later unseen comparable tasks, including counterexamples,
regressions and reversals. Separate observed reuse from causal attribution.
An improvement can propose another candidate. It cannot change its own
mandatory rules, grant permissions or promote itself.

## Related contracts

Use the [registry](../../docs/SOFTPROTO_MODULE_REGISTRY_CONTRACT.md),
[interior guardrails](../../docs/SOFTPROTO_FOUNDUP_INTERIOR_GUARDRAIL_CONTRACT.md),
[gesture ownership](../../docs/SOFTPROTO_GESTURE_RESOLUTION_AND_OVERRIDE_CONTRACT.md),
[migration](../../docs/SOFTPROTO_SCHEMA_BUNDLE_AND_MIGRATION_CONTRACT.md),
[validation errors](../../docs/SOFTPROTO_VALIDATION_AND_ERROR_ENVELOPE_CONTRACT.md)
and [rollout](../../docs/SOFTPROTO_ROLLOUT_PLAN_2026-04-01.md) alongside
the command and preview contracts. The [domain index](../../docs/doc_index.json)
covers these SoftProto documents only. The [module index](../doc_index.json)
attaches the package. WSP 83 discovery is independent of implementation status.
