---
name: foundup_setup_and_pr_pipeline
description: Set up a FoundUp in Drive, hand an admitted build to Codex and reconcile a monitored PR with its original ticket.
version: 0.1.0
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

## 1. Read the order and locate the project

Read live 00B, the Fractal Mall Guide and moshpit-recursive-wave first.
Use the [onboarder](../pfmall_foundup_onboarder/SKILLz.md) to resolve
identity and [topology](../pfmall_foundup_onboarder/references/drive-topology.md)
to check parents and permissions. Check the existing root queue, project
record, unsent claim register and repository before creating anything.

Scan the delimited active queue bottom up. Select the oldest eligible OPEN
row. Break ties by WSP 15 priority then higher score. Respect holds, existing
claims and review-only roles. Claim under the live 00B revision and short
lock protocol. Preserve plain and HTML draft parts, verify both copies and
release only your own lock before work. Never send the register. If a write
races another worker, reread the row and register before retrying.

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
| Delivery verified | Strike the monitor and your own draft claim under 00B. Retain the PR, merge SHA and receipt on the struck DONE row. No separate routine completion post. |

For example, a merged slide-deck PR does not finish a new game or ordering
prototype that uses its artwork. Keep that implementation ticket open.
Never equate a merge with a live release or take another worker's claim.
