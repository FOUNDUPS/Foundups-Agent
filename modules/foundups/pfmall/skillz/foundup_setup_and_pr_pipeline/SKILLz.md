---
name: foundup_setup_and_pr_pipeline
description: Set up a FoundUp in Drive, hand an admitted build to Codex and reconcile a monitored PR with its original ticket.
version: 0.2.0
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

Read live 00B, the Fractal Mall Guide and moshpit-recursive-wave first.
Use the [onboarder](../pfmall_foundup_onboarder/SKILLz.md) to resolve
identity and [topology](../pfmall_foundup_onboarder/references/drive-topology.md)
to check parents and permissions. Check the existing root queue, project
record, unsent claim register and repository before creating anything.

Scan the delimited active queue bottom up. Select the oldest eligible OPEN
row. Break ties by WSP 15 priority then higher score. Respect holds, existing
claims and review-only roles. Follow live 00B. Check the single unsent
0102 Ticket Gmail draft, prepend and verify your claim before setting CLAIMED,
owner and time and striking the same Drive row with revision control.
Refresh both before work or retry. Preserve other lines and formatting.
Never send the register.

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
