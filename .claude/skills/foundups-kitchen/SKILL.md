---
name: foundups-kitchen
description: Check the FoundUps Kitchen, enforce active-only queue and 00A closeout rules, reconcile the Menu PR monitor, or hand off an admitted FoundUp build.
---

# FoundUps Kitchen

Start with live `00B` from the Kitchen working directory (`00B` communication
rules: no filler, no regurgitation, no trailing questions; silent session entry;
every agent handoff loads `WSP_00` then `WSP_97` independently and never inherits
a parent gate pass). For full intake, dispatch, narration/storyboard and `00A`
closeout procedures, use the
[FoundUp setup and PR pipeline](../../../modules/foundups/pfmall/skillz/foundup_setup_and_pr_pipeline/SKILLz.md)
(on a host missing that file, open “FoundUp setup skill” in the Kitchen Drive
directory).

## Active-only queue, claim register & 00A closeout

- Read `ACTIVE 0102 TICKET QUEUE` at the top of `00 — 0102 Moshpit` inside its
  active window; report a stale or truncated snapshot as `UNKNOWN`, never empty.
- Before creating a ticket ID, match `project + outcome + acceptance` to reuse
  or link instead of duplicating; keep one recipient-free Prometheus recipe keyed
  by stable `draft_id` across rotating `message_id` values.
- Under live 00B, the exact Drive ACTIVE row is the sole claim record.
  Select eligible work by capability, scope and access. Preserve existing
  claims and holds. Reread the row, use requiredRevisionId for one scoped
  claim and verify the claimant, task, JST time and capability by readback.
  On conflict, refresh before proceeding. Do not strike the row on claim.
- Keep the unsent Gmail draft as a recipe. Follow 00B for applicable direct or
  legacy mirrors. Drive workers need no Gmail claim. Never send a draft.
- Dispatch under WSP 00 and WSP 97 with the original scope and acceptance
  criteria. Require each worker's own bootstrap evidence and a separate
  independent review where required. Follow 00B §3b for reviewer eligibility
  and exact artifact readback. Keep partial work active with its owner,
  holds and next action.
- For routine documentation, use 00B §3d. Trace one task through the affected
  instructions, check continuity and drift, and retain the result once in
  the existing record. Reuse it until the evidence or instructions change.
  Changes to controls and executable code retain their review requirements.
- **Receipt-Bound 00A Closeout** follows the linked pipeline's review and
  archival gates. Preserve the original ACTIVE row and full receipt. Verify
  the authorized archive and index readbacks before revision-guarded removal
  of the exact completed row. Verify removal. Hold archival while writer or
  cutover approval is outstanding. Handle eligible legacy Gmail cleanup
  separately under live 00B.

## Concatenated repository owners & discovery

- For ticket/PR/work-order audits and `CAN-20261213-001` Trash Can RSI
  failure-to-regression learning (never Gmail/Drive deletion), use the
  [Kitchen auditor interface](../../../modules/infrastructure/wre_core/recursive_improvement/INTERFACE.md)
  on minimal projections (`work_authority=False`). Compare the Menu's active PR
  numbers with the live open PR set, including drafts, and keep product
  acceptance separate from PR status. For a guarded workbook replacement, require
  the writer to reject a stale base on the server; preserve the candidate and
  record the blocker if it cannot.
- Reuse merged read-only/staged owners rather than parallel mechanisms:
  [foundup_memex_ticket_recall.py](../../../modules/communication/moltbot_bridge/src/foundup_memex_ticket_recall.py)
  (Memex ticket recall),
  [reddog_readonly_worker_prompt.py](../../../modules/communication/moltbot_bridge/src/reddog_readonly_worker_prompt.py)
  (`WSP_00`/`WSP_97` worker contract),
  [conversation_plane_policy.js](../../../extensions/reddog/conversation_plane_policy.js)
  (quiet voice-turn admission), and
  [kitchen_wave_adapter.py](../../../modules/communication/moltbot_bridge/src/kitchen_wave_adapter.py)
  (staged Kitchen WAVE pilot; the Drive ACTIVE row controls ownership).

For an admitted local build, continue through [FoundUps work](../foundups-work/SKILL.md).

When auditing skill discovery on PC, run `scripts/generate_codex_tooling_projection.py --check`
with the repository interpreter and `node extensions/reddog/tests/test_work_skill_discovery.js`
on the implementation checkout. Check both a normal Kitchen request and an
unrelated request. Compare the command Rolodex with its source scan when
checking CLI coverage. Record the tested revision and host. A catalog entry
alone grants no permission to execute a command.
