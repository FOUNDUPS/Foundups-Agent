# Compute Access Paywall Spec (FAM + pAVS)

## Status
- Phase: Prototype in progress (P0 in-memory and persistence-adapter enforcement merged; registry/task pipeline wiring done; remaining service paths pending)
- Scope: Access and pricing model for building FoundUps with shared agent compute
- WSP References: WSP 11, WSP 15, WSP 22, WSP 26, WSP 29, WSP 50

## Objective
Define a simple, scalable paywall where users pay for coordinated build compute, not for idea submission or passive browsing.

This is the commercial access layer for FoundUps:
- FAM provides venture workflow (launch, tasks, proof, verify, payout)
- pAVS provides treasury lanes and allocation accounting
- CABR gates quality and benefit validity (PoB)

## First-Principles Constraints
1. The scarce resource is coordinated agent compute and verification bandwidth.
2. Ideas should be cheap to start; execution should be metered.
3. Reward distribution must follow validated benefit (PoB), not vanity activity.
4. One accounting unit should drive enforcement (Occam rule).

## Occam Model (Single Meter)
Use one normalized internal meter for all chargeable execution:
- Unit: `compute_credits` (CC)
- Funding rails:
  - plan subscription (monthly CC allotment)
  - UPS conversion to CC
  - earned CC rebates from verified PoB contribution

No secondary hidden meters in prototype.

## Access Policy (What is Free vs Metered)

### Free (Low-Risk Discovery)
- Browse FoundUps and public dashboards
- Draft idea canvas
- Join waitlist / interest graph

### Metered (Execution Surface)
- Launch FoundUp workspace with active agents
- Run orchestration flows (task decomposition, assignment, verification passes)
- Trigger distribution and promotion automations
- Use premium analytics, scenario runs, and CABR advisory loops

## Proposed Access Tiers
All tier numbers are config-managed and can change without interface changes.

1. `scout` (free)
   - Read/discover only
   - No autonomous orchestration actions
2. `builder` (paid)
   - Single FoundUp active workspace
   - Monthly CC allocation and UPS top-up
3. `swarm` (paid)
   - Multi-FoundUp orchestration
   - Higher CC cap and priority queueing
4. `sovereign` (paid/team)
   - Team seats, governance controls, advanced observability
   - pAVS treasury controls and incident tooling

## RedDog member compute

**Proposed product policy.** The 2011 [Foundup Manifesto and Open Incubator manual](../../../../WSP_knowledge/docs/Papers/Foundup-Manifesto-and-OF-Manual-v2-Intro%20%281%29.pdf)
describes open participation and, on pp. 14–15, a closed alpha with invited
team members. [WSP 26 §4.9](../../../../WSP_framework/src/WSP_26_FoundUPS_DAE_Tokenization.md)
later specifies a base UPS allocation and subscription-dependent replenishment.
The [simulator](../../simulator/README.md) models that system. For RedDog the
transferable idea is a replenishing allowance. FAM compute credits measure
service usage. A dollar of RedDog revenue cannot be counted both as compute
funding and as a full contribution to the BTC reserve.

1. After server admission, allocate a configurable free compute budget to the
   member for the UTC calendar month. On the first request in a new month,
   replace the previous free balance once. Show the next reset time. Apply a
   verified paid upgrade once per provider payment event as a separate grant.
   Replaying the event or crossing month-end must preserve the paid grant and
   respect its disclosed expiry. Price and grant size are independent decisions.
2. Route automatically by required capability, data policy and maximum total
   cost. Serve local navigation and authored lessons directly. For inference,
   the internal portal selects an approved model/endpoint and calls the
   [existing AI Gateway](../../../ai_intelligence/ai_gateway/README.md). Its
   OpenRouter route currently requires explicit selection. Do not expose a key
   or model proxy to the member. If price or capability is unknown, decline
   the route. Reserve the worst-case input, output, tools and retry cost before
   dispatch. Settle actual usage once. Keep ambiguous provider timeouts reserved
   until reconciled. Use atomic member and service-wide budgets.
3. On exhaustion, offer a bounded open-weight text mode for eligible requests,
   the reset time and a paid upgrade. Proposed pilot caps are 1,024 input and
   128 output tokens, 15 seconds, one active request per member, one worker
   with 2 vCPU and 4 GiB, and a configured global daily spend ceiling. At
   capacity return busy. If the model, licence, memory or time budget cannot
   support the request, keep authored cards available and identify the missing
   capability. Disable tools, vision, private retrieval and Kitchen execution
   on this route. A candidate for qualification is [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct).
   Throughput, quality and memory fit need measurement on the chosen host.
4. Reuse FAM's plan, wallet and ledger. The [SQLite adapter](../src/persistence/sqlite_adapter.py)
   records purchases and debits. A payment reference field alone does not
   establish exactly-once payment handling. Production acceptance requires
   concurrent last-credit requests, duplicate/out-of-order webhooks, restart,
   month-end, refund, late settlement and member revocation tests. Paid
   credit never grants membership or permission to run a tool.

### Is $4.95/month viable?

**Scenario in USD, official rates read 2026-12-31 UTC.** No member volume,
conversion rate, fixed allowance or model quality is assumed. A US domestic
card and pay-as-you-go subscription billing leave **$4.4718** of $4.95 after
2.9% + $0.30 for payment and 0.7% for billing. Other countries, taxes, disputes
and refunds change that amount. [Stripe pricing](https://stripe.com/pricing)

One example turn uses 1,000 input and 250 output tokens. At $0.40/$1.60 per
million, GPT-4.1 Mini costs $0.0008 per turn. GPT-4.1 at $2/$8 costs $0.004.
The table adds the 5.5% Standard card funding fee, assuming pooled credit
purchases large enough to clear the $0.80 minimum. A $5 credit purchase costs
$5.80. These models are price comparators, not configured RedDog defaults.
[Mini rates](https://openrouter.ai/openai/gpt-4.1-mini) · [GPT-4.1 rates](https://openrouter.ai/openai/gpt-4.1) · [OpenRouter funding terms](https://openrouter.ai/docs/faq)

| Example mix for 1,000 turns per paying member in a month | Funded inference | Request compute | Contribution before shared costs | % of $4.95 |
|---|---:|---:|---:|---:|
| All Mini | $0.844 | $0.051 | $3.58 | 72.3% |
| 75% Mini, 25% GPT-4.1 | $1.688 | $0.051 | $2.73 | 55.2% |
| All GPT-4.1 | $4.220 | $0.051 | $0.20 | 4.1% |

Hosting assumes two billable seconds per turn at 1 vCPU and 0.5 GiB, at the
published default request-based rates of $0.000024/vCPU-second,
$0.0000025/GiB-second and $0.40/million requests. No free-tier discount is
assumed. At the fallback caps, 15 active seconds at 2 vCPU and 4 GiB cost
about $0.00087 per request before cold start, model storage, logs or egress.
This is a cost calculation, not a benchmark. Long streams change billable
time. At 20 seconds per normal turn, the same 1,000 requests cost about $0.51
in request compute. [Cloud Run pricing](https://cloud.google.com/run/pricing)

For pricing decisions, subtract shared SQL, storage, identity, backups,
observability, support and the free population from the contribution above.
For example, 1,000 additional Mini turns subsidized per payer consume about
$0.895 including request compute. A hypothetical $100/month of shared costs
adds $1.00 per payer at 100 payers or $0.10 at 1,000. The all-Mini example
would then leave $1.68 or $2.58 respectively after that free usage. These
examples are sensitivity inputs. Choose an allowance only after observing
input/output distributions, actual model mix, cost per fallback success,
fixed spend and paid-to-free usage. Meter audio, tools and long context separately.

**Commercial boundary.** OpenRouter's terms, updated August 31, 2026,
contemplate incorporating models into an application (§5) and prohibit
reselling model API access (§7). An internal RedDog feature with FoundUps
service credits needs per-model licence, customer terms, data handling and
commercial review before sale. A transferable provider balance or raw API
resale is outside this proposal. [OpenRouter terms](https://openrouter.ai/terms)

## Core Economic Loop (Paywall -> PoB)

1. User funds CC (plan or UPS conversion).
2. User runs build actions; CC debited per metered action.
3. Completed work enters FAM task->proof->verify->payout pipeline.
4. CABR evaluates benefit quality; PoB confirmed.
5. Rewards distributed:
   - contributor receives F_i rewards per policy
   - optional CC rebate for high-quality contribution windows
   - pAVS and network pools receive configured fees

## ROI Replacement: PoB Yield Signals
For protocol decisions, use PoB yield instead of traditional ROI/CAGR:

- `pob_yield = sum(validated_benefit_units) / sum(compute_credits_spent)`
- `cabr_weighted_yield = sum(cabr_score * benefit_units) / sum(compute_credits_spent)`

Interpretation:
- Higher yield means the system turns paid compute into validated benefit efficiently.
- Financial ROI remains a downstream reporting view, not the protocol control variable.

## FAM Contract Additions (Planned)
Add a `ComputeAccessService` contract with:
- `ensure_access(actor_id, capability, foundup_id) -> AccessDecision`
- `get_wallet(actor_id) -> ComputeWallet`
- `purchase_credits(actor_id, amount, rail) -> LedgerEntry`
- `debit_credits(actor_id, amount, reason, foundup_id) -> LedgerEntry`
- `record_compute_session(actor_id, foundup_id, workload) -> session_id`
- `rebate_credits(actor_id, amount, reason) -> LedgerEntry`

## Event Schema Additions (Planned)
Add to `fam_event_v1`:
- `compute_plan_activated`
- `compute_credits_purchased`
- `compute_credits_debited`
- `compute_session_recorded`
- `compute_credits_rebated`
- `paywall_access_denied`

All events require deterministic IDs, sequence IDs, and dedupe keys.

## WSP 15 Priority Build Order
Scores use MPS = Complexity + Importance + Deferability + Impact.

| Work Item | C | I | D | Im | Score | Priority |
|---|---:|---:|---:|---:|---:|---|
| Access gate + debit ledger enforcement | 3 | 5 | 5 | 5 | 18 | P0 |
| Metering hooks in orchestrator/task pipeline | 3 | 5 | 4 | 4 | 16 | P0 |
| Tier/plan management API + storage | 3 | 4 | 4 | 4 | 15 | P1 |
| UPS <-> CC conversion policy + limits | 4 | 4 | 3 | 4 | 15 | P1 |
| pAVS fee routing + rebate settlement | 4 | 4 | 3 | 4 | 15 | P1 |
| Simulator scenario pack for PoB yield stress tests | 3 | 4 | 3 | 4 | 14 | P1 |
| Dynamic pricing/queue optimization | 4 | 3 | 2 | 3 | 12 | P2 |

## Implementation Tranches

### Tranche A (P0)
- Add access/debit contracts and persistence tables.
- Enforce gate in launch/orchestration/task-mutating endpoints.
- Emit compute access events through FAMDaemon.

### Tranche B (P1)
- Add plan management and top-up rails.
- Add pAVS routing and rebate policies.
- Add simulator scenario pack for payout and yield testing.

### Tranche C (P2)
- Add adaptive pricing and queue controls from observed utilization.

## Security and Abuse Controls (Minimum)
- Fail-closed on insufficient CC balance.
- Idempotency keys on purchase/debit/rebate operations.
- Per-actor and per-foundup rate limits for metered endpoints.
- Audit trail from debit -> session -> proof -> verification -> payout.
- Separate operator override path with signed audit records.

## Acceptance Criteria
- Every metered action has a deterministic debit or explicit denial event.
- No payout event can exist without traceable workload/proof lineage.
- Same input and seed produce reproducible simulator yield outputs.
- Interface and roadmap docs remain aligned with implementation status.
