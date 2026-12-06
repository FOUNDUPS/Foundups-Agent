"""Stage-only commander comparison artifact; no inference or admission API.

Model IDs, prices and proposed schedules are planning data. This module cannot
ask a runtime, create a native budget, execute a candidate or grant allocation.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
from decimal import Decimal
from pathlib import Path
import re

from . import arena, experiment as lab, commander_policy, commander_lab, policy_diagnostics

VERSION="layer-command-model-comparison-plan-1"
ROOT=Path(__file__).resolve().parents[4]
HISTORY_NAMES=("layer-command-native-campaign-v3-20261102","layer-command-native-feedback-20261102",
               "layer-command-native-goal-trial-20261102")


def _read(path,limit=8*1024*1024):
    if path.stat().st_size>limit:
        raise ValueError("planning input exceeds bound")
    try:
        value=json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=lab._unique_object,parse_constant=lab._reject_constant)
        json.dumps(value,allow_nan=False)
        return value
    except (ValueError,TypeError,RecursionError) as exc:
        raise ValueError("invalid planning JSON") from exc


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _archive(path,contract):
    snapshot=path/"source-snapshot"
    if _read(snapshot/"contract.json")!=contract:
        raise ValueError("archived contract mismatch")
    for name,digest in contract["source_hashes"].items():
        if (type(name) is not str or Path(name).name!=name or type(digest) is not str
                or not re.fullmatch(r"[0-9a-f]{64}",digest) or _sha(snapshot/name)!=digest):
            raise ValueError("archived source mismatch")


def _profiles(profiles):
    profiles=([dict(id="qwen-replicate-a",model="qwen/qwen3-coder"),
               dict(id="qwen-replicate-b",model="qwen/qwen3-coder")] if profiles is None else profiles)
    if type(profiles) is not list or len(profiles)!=2:
        raise ValueError("require exactly two metadata-only model profiles")
    for row in profiles:
        if (type(row) is not dict or set(row)!={"id","model"} or type(row["id"]) is not str
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}",row["id"]) or type(row["model"]) is not str
                or not re.fullmatch(r"[A-Za-z0-9_./:@-]{1,160}",row["model"])):
            raise ValueError("invalid model metadata profile")
    if len({p["id"] for p in profiles})!=2:
        raise ValueError("model profile IDs must be distinct")
    return json.loads(json.dumps(profiles))


def _development(path):
    contract,report,audit=(_read(path/f) for f in ("contract.json","report.json","independent-audit.json"))
    if contract.get("source_hashes")!=commander_lab._sources():
        raise ValueError("development must bind the exact five frozen source owners")
    _archive(path,contract)
    if (report.get("status")!="complete" or report.get("contract_digest")!=lab.digest(contract)
            or report.get("provider_calls")!=0 or report.get("policy_selected") is not False
            or report.get("production_promotion") is not False or report.get("pending_effects",False) is not False
            or audit.get("accepted") is not True or audit.get("contract_digest")!=lab.digest(contract)
            or audit.get("native_budget_closed") is not True or audit.get("remaining_native_invocation_slots")!=0):
        raise ValueError("development is not a complete independently bound observation")
    for name,digest in audit["artifact_bindings"].items():
        if Path(name).name!=name or _sha(path/name)!=digest:
            raise ValueError("independent audit artifact mismatch")
    if not {"contract.json","report.json"}<=audit["artifact_bindings"].keys():
        raise ValueError("independent audit must bind contract and report")
    profiles=contract["profiles"]
    if type(profiles) is not list or not 1<=len(profiles)<=32:
        raise ValueError("invalid development profile count")
    seeds=contract["development_seeds"]
    if (type(seeds) is not list or not 1<=len(seeds)<=16 or len(set(seeds))!=len(seeds)
            or any(type(s) is not int or not 0<=s<2**48 for s in seeds)):
        raise ValueError("invalid exposed development schedule")
    schedule=set(itertools.product(seeds,[r["id"] for r in contract["references"]],arena.TEAMS))
    rows={r["id"]:r for r in report["profiles"]}
    comparisons={r["profile_id"]:r for r in report["comparisons"]}
    names=[p["id"] for p in profiles]
    if (len(names)!=len(set(names)) or set(rows)!=set(names) or set(comparisons)!=set(names)
            or len(rows)!=len(report["profiles"]) or len(comparisons)!=len(report["comparisons"])):
        raise ValueError("development profile join mismatch")
    references={r["id"]:r for r in contract["references"]}
    public=[]
    total=0
    for profile in profiles:
        (lab.validate_policy if profile["controller"]=="legacy" else commander_policy.validate_policy)(profile["policy"])
        row,comparison=rows[profile["id"]],comparisons[profile["id"]]
        contexts=comparison["contexts"]
        seen=set()
        fitness=[]
        for context in contexts:
            key=(context["seed"],context["opponent"],context["side"])
            if key in seen or key not in schedule:
                raise ValueError("development context schedule mismatch")
            seen.add(key)
            name=context["replay"]
            if (Path(name).name!=name or _sha(path/"replays"/name)!=context["replay_sha256"]
                    or context["profile_digest"]!=lab.digest(profile)
                    or context["reference_digest"]!=lab.digest(references[context["opponent"]])):
                raise ValueError("development replay/profile binding mismatch")
            winner=context["winner"]
            if winner not in (*arena.TEAMS,"draw") or type(context["same_trajectory"]) is not bool or type(context["matched_outcome"]) is not bool:
                raise ValueError("invalid development outcome")
            fitness.append(.5 if winner=="draw" else float(winner==context["side"]))
        same=sum(c["same_trajectory"] for c in contexts)
        changed=len(contexts)-same
        if (seen!=schedule or comparison["total_contexts"]!=len(schedule)
                or comparison["same_trajectory_count"]!=same or comparison["changed_match_count"]!=changed
                or comparison["matched_outcome_count"]!=sum(c["matched_outcome"] for c in contexts)
                or row["profile_digest"]!=lab.digest(profile)
                or not math.isclose(row["fitness"],sum(fitness)/len(fitness),rel_tol=0,abs_tol=1e-12)):
            raise ValueError("development summary totals mismatch")
        total+=len(contexts)
        public.append(dict(id=profile["id"],controller=profile["controller"],policy=profile["policy"],
                           fitness=row["fitness"],changed_match_count=changed,total_contexts=len(contexts)))
    if total!=report["matches_completed"] or total!=audit["arena_replays_verified"] or audit["profiles"]!=len(profiles):
        raise ValueError("independent replay totals mismatch")
    members=[name for group in report["groups"] for name in group["profiles"]]
    if sorted(members)!=sorted(names):
        raise ValueError("development group partition mismatch")
    context=dict(kind="PUBLIC_DEVELOPMENT_ONLY",matches_completed=total,profiles=public,
                 groups=[dict(profiles=g["profiles"]) for g in report["groups"]])
    bindings={f:_sha(path/f) for f in ("contract.json","report.json","independent-audit.json")}
    return context,bindings,seeds


def _retirement(parent):
    seeds=set(range(90001,90009))|set(range(91001,91009))|set(range(92001,92009))
    bindings=[]
    for name in HISTORY_NAMES:
        path=parent/name
        state=_read(path/"checkpoint.json")
        contract=state["contract"]
        if (state["checkpoint_digest"]!=lab.digest({k:v for k,v in state.items() if k!="checkpoint_digest"})
                or state["contract_digest"]!=lab.digest(contract)):
            raise ValueError("retired history binding mismatch")
        _archive(path,contract)
        report=_read(path/"report.json")
        for key in ("contract_digest","status","calls_used","matches_completed","usd_used"):
            if report.get(key)!=state.get(key):
                raise ValueError("retired history report mismatch")
        retired=state["used_seeds"]
        if type(retired) is not list or any(type(s) is not int or not 0<=s<2**48 for s in retired):
            raise ValueError("invalid retired seed IDs")
        seeds.update(retired)
        bindings.append(dict(checkpoint_sha256=_sha(path/"checkpoint.json"),report_sha256=_sha(path/"report.json"),
                             contract_digest=state["contract_digest"],pending_effects=state.get("pending_call") is not None))
    ledger_path=parent/HISTORY_NAMES[0]/"native-budget.json"
    ledger=_read(ledger_path)
    if (ledger["contract_digest"]!="sha256:"+lab.digest(ledger["contract"])
            or ledger["calls_used"]!=ledger["contract"]["max_calls"] or ledger["pending"] is not None):
        raise ValueError("shared native allocation is not closed")
    receipt_path=Path(__file__).resolve().parent.parent/"docs"/"NATIVE_CAMPAIGN_RECEIPT_20261103.json"
    receipt=_read(receipt_path)
    budgets=receipt["budgets"]
    if (budgets["initial_task_native_invocations"]!=24 or budgets["remaining_native_invocations"]!=0
            or budgets["no_refunds_resets_or_replenishment"] is not True):
        raise ValueError("historical task allocation is not closed")
    prior=[]
    debit=Decimal(ledger["cumulative_usd"])
    for name,key in (("layer-command-native-campaign-20261102","initial_refusal"),
                     ("layer-command-native-campaign-v2-20261102","accounting_repair")):
        path=parent/name
        state,report,native=(_read(path/f) for f in ("checkpoint.json","report.json","native-budget.json"))
        if (state["checkpoint_digest"]!=lab.digest({k:v for k,v in state.items() if k!="checkpoint_digest"})
                or state["contract_digest"]!=lab.digest(state["contract"])
                or receipt["summary"]["runs"][key]["contract_digest"]!=state["contract_digest"]
                or report["contract_digest"]!=state["contract_digest"]
                or native["contract_digest"]!="sha256:"+lab.digest(native["contract"])
                or native["calls_used"]!=1):
            raise ValueError("prior halted lane binding mismatch")
        seeds.update(state["used_seeds"])
        debit+=Decimal(native["cumulative_usd"])
        prior.append(dict(checkpoint_sha256=_sha(path/"checkpoint.json"),report_sha256=_sha(path/"report.json"),
            native_ledger_sha256=_sha(path/"native-budget.json"),contract_digest=state["contract_digest"],
            pending_effects=state["pending_call"] is not None,ledger_debit_usd=native["cumulative_usd"],
            archived_source_available=False,qualification_granted=False))
    if ledger["calls_used"]+2!=24 or debit!=Decimal(budgets["conservative_debit_usd"]):
        raise ValueError("historical task accounting join mismatch")
    return sorted(seeds),dict(histories=bindings,prior_halted_lanes=prior,
        native_task_receipt_sha256=_sha(receipt_path),shared_native_ledger_sha256=_sha(ledger_path),
        shared_native_slots=ledger["calls_used"],task_allocation_status="CLOSED_24_NO_RESET",
        conservative_debit_usd=str(debit),historical_unknown_effects_preserved=True)


def stage(output,development_path,profiles=None):
    """Write a new local plan only; never execute or admit the proposed comparison."""
    from . import commander_task as task
    output,development_path=Path(output).resolve(),Path(development_path).resolve()
    if output==ROOT or ROOT in output.parents:
        raise ValueError("comparison plan must remain outside the repository")
    if output.exists():
        raise FileExistsError("comparison plan output must be new")
    profiles=_profiles(profiles)
    public,bindings,development_seeds=_development(development_path)
    retired,lineage=_retirement(development_path.parent)
    retired=sorted(set(retired)|set(development_seeds))
    prompt=task.proposal_prompt(public)
    public=task.public_context(public)
    paths=(Path(arena.__file__),Path(lab.__file__),Path(commander_policy.__file__),Path(commander_lab.__file__),
           Path(policy_diagnostics.__file__),Path(task.__file__),Path(__file__))
    sources={p.name:p.read_bytes() for p in paths}
    hashes={name:hashlib.sha256(raw).hexdigest() for name,raw in sources.items()}
    plan=dict(version=VERSION,status="PLAN_ONLY",admission="NOT_ADMITTED",funding="UNFUNDED",
              profiles=profiles,shared_prompt_sha256=hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
              actual_authorized_calls=0,actual_spend_usd="0",provider_calls=0,production_promotion=False,
              historical_allocation=lineage,development_bindings=bindings,source_hashes=hashes,
              future_evaluation=dict(kind="paired_fresh_train_validation_then_sealed_test",generate_seeds_now=False,
                  retired_seed_count=len(retired),retired_seed_digest=lab.digest(retired),
                  controls="fixed legacy INITIAL; same config/reference/seed/side schedule; host evaluator owns retention",
                  admission_requires="fresh explicit human allocation plus model/runtime qualification"),
              proposed_only=dict(native_invocations=6,replicates_per_profile=3,max_http_requests_per_invocation=3,
                  input_tokens_per_request=16384,output_tokens_per_request=1800,conditional_usd_ceiling=None,
                  pricing_status="UNPRICED_REQUIRES_ROUTE_METADATA",
                  authorization=False),
              limitation="local corruption bindings; not signed authority, runtime qualification, model execution or improvement evidence")
    if any(p.read_bytes()!=sources[p.name] for p in paths):
        raise RuntimeError("comparison plan source drift")
    output.mkdir(parents=True,exist_ok=False)
    snapshot=output/"source-snapshot";snapshot.mkdir()
    for name,raw in sources.items(): (snapshot/name).write_bytes(raw)
    _write=commander_lab._write
    _write(output/"plan.json",plan)
    _write(snapshot/"plan.json",plan)
    (output/"prompt.txt").write_bytes(prompt.encode("utf-8"))
    _write(output/"public-context.json",public)
    _write(output/"examples.json",task.offline_fixtures())
    _write(output/"schema.json",dict(parser="commander_task.parse_proposal",exact_proposal_fields=["policy","reflection"],
        grammar_version=commander_policy.VERSION,exact_policy_fields=["version","base_policy","role_order","scout_action"],
        reflection_characters=dict(minimum=1,maximum=1800),additional_fields=False,executable_fields=False))
    _write(output/"private-retired-seeds.json",dict(seed_role="RETIRED_NEVER_REUSE",seeds=retired))
    receipt=lab._record_wre(output,dict(kind="model_comparison_plan_only",plan_digest=lab.digest(plan),
        status="PLAN_ONLY",admission="NOT_ADMITTED",actual_authorized_calls=0,actual_spend_usd="0",provider_calls=0,
        production_promotion=False,qualification_granted=False))
    _write(output/"receipt.json",dict(plan_digest=lab.digest(plan),wre_observation=receipt,provider_calls=0))
    return plan
