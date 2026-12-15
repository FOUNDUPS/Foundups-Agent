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
- Claim via the single unsent `0102 Ticket` Gmail draft (claim-only; never send)
  and verify readback, then record `CLAIMED`, claimant and time on the exact
  `ACTIVE` row in `00`. **Do not strike the Drive row on claim.** Written status is
  authoritative (`OPEN`/`READY`, `CLAIMED`, `VERIFY`=`review_state=PENDING`,
  `BLOCKED`, `DONE`); legacy strikethrough alone proves neither claim nor completion.
- **Receipt-bound `00A` closeout**: crossed-out or `[RELEASED]` lines are
  closeout candidates, never proof by themselves. Archive the closeout receipt
  (verbatim claim + original `ACTIVE` row) to private recipient-free
  `00A — 0102 Kitchen Closeout Archive` and verify readback first; then clear
  only your own verified released claim from `0102 Ticket` and read back; remove
  the `ACTIVE` row in `00` (logging historical rollups in
  `00A — Kitchen History Archive`) only when full root scope is verified
  complete and release holds are clear. Never alter other agents' live claims.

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
  (staged Kitchen WAVE pilot; Drive/Gmail stay authoritative).

For an admitted local build, continue through [FoundUps work](../foundups-work/SKILL.md).

When auditing skill discovery on PC, run `scripts/generate_codex_tooling_projection.py --check`
with the repository interpreter and `node extensions/reddog/tests/test_work_skill_discovery.js`
on the implementation checkout. Check both a normal Kitchen request and an
unrelated request. Compare the command Rolodex with its source scan when
checking CLI coverage. Record the tested revision and host. A catalog entry
alone grants no permission to execute a command.
