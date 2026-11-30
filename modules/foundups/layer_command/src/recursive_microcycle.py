"""Bounded foreground AI strategy -> micro-skill -> game -> feedback loop.

Existing NativeRuntime owns every paid effect. WRE owns skill loading and
research memory; the game owners retain referee/evaluation. No daemon, model
client, budget creation, source generation or production promotion lives here.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import time
import uuid

from . import commander_lab, commander_session as session, commander_task
from . import experiment as lab, feedback_plan, feedback_plan_verifier as verifier
from .native_runtime import NativeRuntime
from .local_runtime import LocalRuntime

VERSION = "layer-command-recursive-microcycle-1"
ROOT = session.ROOT
MODULE = Path(__file__).resolve().parents[1]
SKILL = "layer-command-scout-microchange"
REGISTRY = MODULE / "skills_registry.json"
SKILL_FILE = MODULE / "skillz/scout_microchange/SKILLz.md"


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sources():
    paths = [Path(__file__), Path(session.__file__), Path(feedback_plan.__file__),
        Path(verifier.__file__), Path(__file__).with_name("native_runtime.py"),
        Path(__file__).with_name("local_runtime.py"), REGISTRY, SKILL_FILE,
        ROOT/"modules/infrastructure/wre_core/skillz/wre_skills_loader.py",
        ROOT/"modules/infrastructure/wre_core/src/pattern_memory.py"]
    paths += [Path(__file__).with_name(name) for name in session.PLAN_SOURCES]
    return {path.relative_to(ROOT).as_posix(): _sha(path) for path in sorted(set(paths))}


def _skill():
    from modules.infrastructure.wre_core.skillz.wre_skills_loader import WRESkillsLoader
    loader = WRESkillsLoader(registry_path=REGISTRY, repo_root=ROOT)
    return loader.load_skill(SKILL, "qwen", inject_context=False)


def _memory(output):
    from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory
    memory = PatternMemory(db_path=output/"pattern_memory.db")
    try:
        rows = memory.get_evolution_history("layer_command_policy_research")
    finally:
        memory.close()
    result = []
    for row in rows:
        value = lab.parse_json(row["description"])
        if value.get("kind") == "recursive_policy_microcycle":
            result.append(dict(event_id=row["event_id"], scout_action=value["scout_action"],
                gain=value["gain"], classification=value["classification"],
                policy_digest=value["policy_digest"]))
    return result


def _retain_observation(output, payload):
    """Recover a committed WRE event without inserting the same event twice."""
    from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory
    memory = PatternMemory(db_path=output/"pattern_memory.db")
    try:
        event_id = "lc_"+lab.digest(payload)[:24]
        matches = [row for row in memory.get_evolution_history("layer_command_policy_research")
                   if row["event_id"] == event_id]
    finally:
        memory.close()
    if matches:
        if len(matches) != 1 or lab.parse_json(matches[0]["description"]) != payload:
            raise ValueError("research_observation_conflict")
        return
    lab._record_wre(output, payload)


def _decision(text, remaining):
    value = lab.parse_json(text)
    if (type(value) is not dict or set(value) != {"scout_action", "hypothesis"}
            or value["scout_action"] not in remaining
            or type(value["hypothesis"]) is not str or not value["hypothesis"].isascii()
            or not 1 <= len(value["hypothesis"]) <= 600 or not value["hypothesis"].strip()):
        raise ValueError("INVALID_DECISION: choose one remaining scout action with a bounded hypothesis")
    return value


def _route(runtime, fixtures, index, phase, mode):
    if mode in {"LIVE_NATIVE","LOCAL_NATIVE"}:
        return runtime
    return session.CannedRuntime([fixtures[index][phase]])


def _strategy(folder, runtime, prompt, remaining, state, save, mode, deadline):
    response_path = folder/"strategy-response.json"
    quote_path = folder/"strategy-quote.json"
    if not response_path.exists():
        if state["pending"] is not None:
            raise ValueError("pending_strategy_effect_unknown_no_retry")
        quote = session._quote(runtime, prompt, 1, mode)
        if quote["timeout_seconds"] > deadline-time.monotonic():
            raise ValueError("wall_cap_before_strategy")
        commander_lab._write(quote_path, quote)
        state["pending"] = dict(phase="strategy", cycle=state["next_cycle"],
            prompt_sha256=hashlib.sha256(prompt.encode("ascii")).hexdigest(), quote=quote)
        save()  # durable effect marker BEFORE existing owner entry
        response = runtime.ask(prompt, "reviewer") if mode != "OFFLINE_FIXTURE" else runtime.ask(prompt, "proposer")
        if type(response) is not dict:
            raise ValueError("strategy_response_invalid")
        evidence = session._content_free(response.get("evidence"))
        commander_lab._write(response_path, dict(ok=response.get("ok"),
            content=response.get("content"), evidence=evidence))
    response, quote = session._read(response_path), session._read(quote_path)
    evidence = session._content_free(response["evidence"])
    cost, tokens = session._account(evidence, quote, mode, runtime, response.get("ok") is True)
    commander_lab._write(folder/"strategy-settled.json", dict(evidence=evidence,
        debit_usd=str(cost), tokens=tokens, response_sha256=_sha(response_path)))
    if state["pending"] is None or state["pending"].get("phase") == "strategy":
        state["pending"] = None
    save()  # known accounting survives even invalid strategy JSON
    if response.get("ok") is not True:
        raise ValueError("strategy_owner_failed_accounted")
    if type(response.get("content")) is not str or len(response["content"].encode("utf-8")) > 12000:
        raise ValueError("strategy_content_bound")
    decision = _decision(response["content"], remaining)
    decision_path = folder/"strategy-decision.json"
    if decision_path.exists() and session._read(decision_path) != decision:
        raise ValueError("strategy_decision_drift")
    if not decision_path.exists():
        commander_lab._write(decision_path, decision)
    return decision


def _validate_fixtures(fixtures, cycles):
    if type(fixtures) is not list or len(fixtures) != cycles:
        raise ValueError("explicit strategy/commander fixture pair per cycle required")
    for pair in fixtures:
        if type(pair) is not dict or set(pair) != {"strategy", "commander"}:
            raise ValueError("explicit offline role fixtures required")
        for value in pair.values():
            session.CannedRuntime([value])  # existing strict data-only bounds


def _checkpoint(state, contract, output, initial_summary):
    rows = state.get("results")
    if (type(rows) is not list or type(state.get("next_cycle")) is not int
            or state["next_cycle"] != len(rows) or not 0 <= len(rows) <= contract["cycles"]
            or state.get("status") not in {"running", "complete", "halted"}):
        raise ValueError("loop_checkpoint_sequence_mismatch")
    visited = list(contract.get("initial_visited_actions", [initial_summary["prior_policy"]["scout_action"]]))
    retired = set(contract.get("initial_retired_additional", [93001,93002]))
    for index, row in enumerate(rows):
        name = f"cycle-{index+1:03d}"
        if row.get("cycle") != name:
            raise ValueError("loop_checkpoint_cycle_order_mismatch")
        value = session._read(output/name/"result.json")
        if value.get("cycle") != index+1 or any(row.get(k) != value.get(k) for k in
                ("classification", "gain", "retained_research_candidate")):
            raise ValueError("loop_checkpoint_result_mismatch")
        visited.append(value["scout_action"])
        retired.update(contract["development_seed_sets"][index])
    plan = contract["parent_plan_path"] if not rows else str(output/rows[-1]["cycle"]/"plan")
    prior = contract["prior_session_path"] if not rows else str(output/rows[-1]["cycle"]/"session")
    if (state.get("visited_actions") != visited or len(set(visited)) != len(visited)
            or state.get("retired_additional") != sorted(retired)
            or state.get("current_plan") != plan or state.get("current_session") != prior):
        raise ValueError("loop_checkpoint_lineage_mismatch")
    pending = state.get("pending")
    if pending is not None and (type(pending) is not dict or pending.get("phase") not in {"strategy","commander"}
            or pending.get("cycle") != len(rows)):
        raise ValueError("loop_checkpoint_pending_mismatch")
    if state["status"] == "complete" and (pending is not None or
            (len(rows) != contract["cycles"] and set(visited) != set(feedback_plan.ACTIONS))):
        raise ValueError("loop_checkpoint_unexecuted_completion")


def _repair_parent(path, runtime, mode):
    """Consume a known rejected strategy as a NEW bounded logical task."""
    path = Path(path).resolve()
    contract, state = session._read(path/"contract.json"), session._read(path/"report.json")
    if (state.get("contract_digest") != lab.digest(contract) or contract.get("mode") != mode
            or state.get("status") != "halted" or state.get("pending") is not None
            or not str(state.get("reason", "")).startswith("INVALID_DECISION")
            or contract.get("parent_loop_binding") is not None):
        raise ValueError("only_one_accounted_strategy_repair_allowed")
    if mode == "LIVE_NATIVE" and (type(runtime) is not NativeRuntime
            or contract.get("allocation_contract_digest") != runtime.budget_contract_digest):
        raise ValueError("repair_requires_same_existing_allocation")
    if mode == "LOCAL_NATIVE" and (type(runtime) is not LocalRuntime
            or contract.get("allocation_contract_digest") != runtime.budget_contract_digest):
        raise ValueError("repair_requires_same_local_execution")
    if type(contract.get("source_hashes")) is not dict or set(contract["source_hashes"]) != set(_sources()):
        raise ValueError("repair_parent_source_owner_set_mismatch")
    for name, expected in contract["source_hashes"].items():
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or _sha(path/"source-snapshot"/relative) != expected:
            raise ValueError("repair_parent_source_archive_mismatch")
    initial = feedback_plan.public_summary(contract["prior_session_path"])
    _checkpoint(state, contract, path, initial)
    for row in state["results"]:
        folder = path/row["cycle"]
        if _sha(folder/"result.json") != row["result_sha256"]:
            raise ValueError("repair_parent_result_mismatch")
        verifier.verify_session(folder/"session")
    folder = path/f"cycle-{state['next_cycle']+1:03d}"
    response, quote = session._read(folder/"strategy-response.json"), session._read(folder/"strategy-quote.json")
    # The existing allocation remains authoritative. This is evidence checking,
    # never re-entry into an already consumed provider effect.
    owner = runtime if mode != "OFFLINE_FIXTURE" else session.CannedRuntime(["{}"])
    cost, tokens = session._account(session._content_free(response["evidence"]), quote, mode, owner, response.get("ok") is True)
    settled = session._read(folder/"strategy-settled.json")
    if (settled.get("response_sha256") != _sha(folder/"strategy-response.json")
            or settled.get("evidence") != response["evidence"]
            or session._money(settled.get("debit_usd")) != cost or settled.get("tokens") != tokens):
        raise ValueError("repair_parent_settlement_mismatch")
    if mode == "LIVE_NATIVE" and Path(response["evidence"].get("ledger_path", "")).resolve() != runtime.ledger_path:
        raise ValueError("repair_requires_original_ledger_path")
    if mode == "LOCAL_NATIVE" and Path(response["evidence"].get("trace_root", "")).resolve() != runtime.campaign_root:
        raise ValueError("repair_requires_original_local_trace")
    attempted = lab.parse_json(response["content"])
    remaining = [v for v in feedback_plan.ACTIONS if v not in state["visited_actions"]]
    if (not (folder/"strategy-settled.json").is_file() or response.get("ok") is not True
            or type(attempted) is not dict or attempted.get("scout_action") in remaining or not remaining):
        raise ValueError("repair_requires_a_known_outside_choice")
    return dict(path=str(path), contract_sha256=_sha(path/"contract.json"),
        report_sha256=_sha(path/"report.json"), memory_sha256=_sha(path/"pattern_memory.db"),
        rejected_response_sha256=_sha(folder/"strategy-response.json"),
        visited_actions=state["visited_actions"], retired_additional=state["retired_additional"],
        current_plan=state["current_plan"], current_session=state["current_session"],
        completed_parent_cycles=len(state["results"]), remaining_cycles=contract["cycles"]-state["next_cycle"],
        rejected_action=attempted.get("scout_action"))


def run(output, runtime, parent_plan_path, prior_session_path, development_seed_sets,
        *, cycles=2, wall_seconds=900, mode="LIVE_NATIVE", resume=False, offline_responses=None,
        parent_loop_path=None):
    """Run/resume 1..4 tiny experiments. Every valid loss feeds the next cycle.

    Two existing owner entries per cycle: strategy and commander. Completed
    phases reuse durable artifacts; a missing uncertain response never retries.
    """
    if type(cycles) is not int or not 1 <= cycles <= 4 or type(wall_seconds) is not int or not 1 <= wall_seconds <= 1200:
        raise ValueError("bounded cycles/wall required")
    if type(resume) is not bool or mode not in {"LIVE_NATIVE", "OFFLINE_FIXTURE", "LOCAL_NATIVE"}:
        raise ValueError("invalid loop mode/resume")
    if mode == "LIVE_NATIVE" and (type(runtime) is not NativeRuntime or offline_responses is not None):
        raise ValueError("live loop requires exact existing NativeRuntime owner")
    if mode == "LOCAL_NATIVE" and (type(runtime) is not LocalRuntime or offline_responses is not None):
        raise ValueError("local loop requires local resident-model adapter")
    if mode == "OFFLINE_FIXTURE":
        if runtime is not None:
            raise ValueError("offline loop cannot accept a live runtime")
        _validate_fixtures(offline_responses, cycles)
    if type(development_seed_sets) is not list or len(development_seed_sets) != cycles:
        raise ValueError("explicit public seed suite per cycle required")
    seeds = []
    for suite in development_seed_sets:
        _, values = commander_lab._validate([commander_lab.default_profiles()[0]], suite, 300)
        if set(values).intersection(seeds):
            raise ValueError("later public cycle must use fresh development inputs")
        seeds.extend(values)
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("outside-repository loop directory required")
    parent_plan_path, prior_session_path = Path(parent_plan_path).resolve(), Path(prior_session_path).resolve()
    repair = None if parent_loop_path is None else _repair_parent(parent_loop_path, runtime, mode)
    if repair is not None and (str(parent_plan_path) != repair["current_plan"]
            or str(prior_session_path) != repair["current_session"] or cycles != repair["remaining_cycles"]):
        raise ValueError("repair_must_continue_exact_remaining_work")
    _, retired, parent_binding = session._plan(parent_plan_path)
    summary = feedback_plan.public_summary(prior_session_path)
    if retired.intersection(seeds) or set(seeds).intersection({93001,93002,94001,94002}):
        raise ValueError("retired/exposed input cannot be a fresh loop suite")
    if mode in {"LIVE_NATIVE","LOCAL_NATIVE"} and not resume:
        session._quote(runtime, json.dumps(summary, sort_keys=True), 2*cycles, mode)
    sources = _sources()
    fixture_digests = None if offline_responses is None else lab.digest(offline_responses)
    contract = dict(version=VERSION, mode=mode, source_hashes=sources, cycles=cycles,
        wall_seconds=wall_seconds, development_seed_sets=development_seed_sets,
        seed_role="PUBLIC_DEVELOPMENT_ONLY", parent_plan_path=str(parent_plan_path),
        prior_session_path=str(prior_session_path), parent_plan_binding=parent_binding,
        prior_summary_digest=lab.digest(summary), fixture_digests=fixture_digests,
        skill_name=SKILL, skill_loader="WRESkillsLoader.load_skill",
        role_routes=dict(strategy="existing.quote/ask:reviewer", commander="existing.quote/ask:proposer"),
        allocation_contract_digest=None if runtime is None else runtime.budget_contract_digest,
        parent_loop_binding=repair,
        initial_visited_actions=[summary["prior_policy"]["scout_action"]] if repair is None else repair["visited_actions"],
        initial_retired_additional=[93001,93002] if repair is None else repair["retired_additional"],
        fixed_control=dict(controller="legacy", policy=lab.INITIAL), production_promotion=False)
    if not resume:
        output.mkdir(parents=True, exist_ok=False)
        commander_lab._write(output/"contract.json", contract)
        for name, expected in sources.items():
            target = output/"source-snapshot"/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT/name).read_bytes())
            if _sha(target) != expected:
                raise ValueError("loop_source_snapshot_drift")
        state = dict(version=VERSION, contract_digest=lab.digest(contract), status="running",
            reason=None, next_cycle=0, pending=None, results=[],
            current_plan=str(parent_plan_path), current_session=str(prior_session_path),
            visited_actions=copy.deepcopy(contract["initial_visited_actions"]),
            retired_additional=copy.deepcopy(contract["initial_retired_additional"]), policy_promoted=False)
        commander_lab._write(output/"report.json", state)
    elif not output.is_dir():
        raise ValueError("resume requires an existing owned loop")
    token = uuid.uuid4().hex
    lock = output/"runner.lock"
    shared_lock = None if runtime is None else runtime.campaign_root/"runner.lock"
    locks = []
    try:
        for path in (lock, shared_lock):
            if path is not None:
                with path.open("x", encoding="ascii") as stream:
                    stream.write(token)
                locks.append(path)
        if session._read(output/"contract.json") != contract or _sources() != sources:
            raise ValueError("loop contract/source drift")
        state = session._read(output/"report.json")
        if state["contract_digest"] != lab.digest(contract):
            raise ValueError("loop checkpoint contract mismatch")
        _checkpoint(state, contract, output, summary)
        for row in state["results"]:
            folder = output/row["cycle"]
            if _sha(folder/"result.json") != row["result_sha256"]:
                raise ValueError("completed_cycle_checkpoint_drift")
            completed = session._read(folder/"result.json")
            for name, key in (("strategy-decision.json", "strategy_decision_sha256"),
                    ("plan/plan.json", "plan_sha256"), ("session/report.json", "session_report_sha256"),
                    ("session/independent-audit.json", "session_audit_sha256")):
                if _sha(folder/name) != completed[key]:
                    raise ValueError("completed_cycle_evidence_drift")
            verifier.verify_plan(folder/"plan")
            verifier.verify_session(folder/"session")
        if state["status"] in {"complete", "halted"}:
            return state
        save = lambda: commander_lab._write(output/"report.json", state)
        deadline = time.monotonic()+wall_seconds
        try:
            for index in range(state["next_cycle"], cycles):
                if _sources() != sources or time.monotonic() >= deadline:
                    raise ValueError("loop_source_or_wall_drift")
                remaining = [action for action in feedback_plan.ACTIONS if action not in state["visited_actions"]]
                if not remaining:
                    state.update(status="complete", reason="micro_skill_domain_exhausted")
                    break
                folder = output/f"cycle-{index+1:03d}"
                folder.mkdir(exist_ok=True)
                context_path = folder/"strategy-context.json"
                if not context_path.exists():
                    observed = feedback_plan.public_summary(state["current_session"])
                    memory = ([] if repair is None else _memory(Path(repair["path"])))+_memory(output)
                    context = dict(skill=_skill(), public_observation=observed, remaining_actions=remaining,
                        prior_loop_observations=[{k:r[k] for k in ("scout_action","gain","classification","policy_digest")} for r in memory],
                        memory_event_ids=[row["event_id"] for row in memory])
                    if repair is not None:
                        context["previous_strategy_rejection"] = dict(reason="action_not_remaining",
                            rejected_action=repair["rejected_action"], only_allowed=remaining)
                    commander_lab._write(context_path, context)
                context = session._read(context_path)
                if context["remaining_actions"] != remaining:
                    raise ValueError("remaining micro-skill choices drifted")
                # Internal event IDs remain private; the model gets only the
                # allowlisted measured observations actually recalled from WRE.
                public_context = {key:value for key,value in context.items() if key != "memory_event_ids"}
                prompt = ("Fictional game micro-task. ROLE: strategy. ALLOWED scout_action VALUES: "+json.dumps(remaining)+". "
                    "Return only JSON with exactly "
                    "scout_action and hypothesis. Choose one remaining_actions value; hypothesis is nonempty "
                    "ASCII at most600 bytes. The commander policy/reflection output belongs to a later role.\n"
                    +json.dumps(public_context, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
                    +"\nYour scout_action MUST be one of "+json.dumps(remaining)+". No previously tested action is allowed.")
                if not 1 <= len(prompt.encode("ascii")) <= 10000:
                    raise ValueError("strategy_prompt_bound")
                (folder/"strategy-prompt.txt").write_bytes(prompt.encode("ascii"))
                owner = _route(runtime, offline_responses, index, "strategy", mode)
                decision = _strategy(folder, owner, prompt, remaining, state, save, mode, deadline)
                plan_path = folder/"plan"
                if not plan_path.exists():
                    feedback_plan.stage(plan_path, state["current_plan"], state["current_session"],
                        decision_path=folder/"strategy-decision.json", additional_retired_ids=state["retired_additional"])
                verifier.verify_plan(plan_path)
                if _sources() != sources:
                    raise ValueError("loop source drift before commander")
                target = folder/"session"
                if target.exists():
                    result = session._read(target/"report.json")
                    if result.get("status") != "complete":
                        raise ValueError("prior_commander_effects_incomplete_no_retry")
                else:
                    if state["pending"] is not None:
                        raise ValueError("prior_commander_effects_unknown_no_retry")
                    state["pending"] = dict(phase="commander", cycle=index)
                    save()
                    commander = _route(runtime, offline_responses, index, "commander", mode)
                    result = session.run(target, commander, plan_path, development_seed_sets[index],
                        max_calls=1, wall_seconds=min(300, max(1,int(deadline-time.monotonic()))), mode=mode)
                if result.get("status") != "complete":
                    if result.get("pending_call") is None and result.get("provider_evidence"):
                        state["pending"] = None
                        state["last_rejection"] = dict(phase="commander", reason=result.get("reason"),
                            accounting="SETTLED_BY_EXISTING_SESSION_OWNER")
                        save()
                    raise ValueError("commander_session_failed:"+str(result.get("reason")))
                verifier.verify_session(target)
                observed = feedback_plan.public_summary(target)
                gain = observed["prior_fitness"]-observed["control_fitness"]
                classification = "GAIN" if gain > 0 else "LOSS" if gain < 0 else "TIE"
                proposal = commander_task.parse_proposal((target/"proposals/agent-a.txt").read_text(encoding="utf-8"))
                lineage = dict(kind="recursive_policy_microcycle", cycle=index+1,
                    scout_action=decision["scout_action"], gain=gain, classification=classification,
                    policy_digest=lab.digest(proposal["policy"]), parent_policy_digest=lab.digest(context["public_observation"]["prior_policy"]),
                    retained_research_candidate=gain > 0, production_promotion=False,
                    control_fitness=observed["control_fitness"], candidate_fitness=observed["prior_fitness"],
                    matches_completed=result["evaluation"]["matches_completed"],
                    strategy_decision_sha256=_sha(folder/"strategy-decision.json"),
                    plan_sha256=_sha(plan_path/"plan.json"), session_report_sha256=_sha(target/"report.json"),
                    session_audit_sha256=_sha(target/"independent-audit.json"),
                    memory_event_ids_consumed=context["memory_event_ids"])
                commander_lab._write(folder/"result.json", lineage)
                _retain_observation(output, lineage)
                state["results"].append(dict(cycle=folder.name, result_sha256=_sha(folder/"result.json"),
                    classification=classification, gain=gain, retained_research_candidate=gain > 0))
                state["pending"] = None
                state["visited_actions"].append(decision["scout_action"])
                state["retired_additional"] = sorted(set(state["retired_additional"]) | set(development_seed_sets[index]))
                state.update(next_cycle=index+1, current_plan=str(plan_path), current_session=str(target))
                save()
            if state["status"] == "running":
                state.update(status="complete", reason="bounded_recursive_microcycles_finished")
        except Exception as exc:
            state.update(status="halted", reason=str(exc) if type(exc) is ValueError else "loop_effects_unknown")
        save()
        return state
    finally:
        for path in reversed(locks):
            if path.exists() and path.read_text(encoding="ascii") == token:
                path.unlink()


def continue_rejected(output, runtime, parent_loop_path, development_seed_sets, *,
        mode="LIVE_NATIVE", wall_seconds=900, offline_responses=None, resume=False):
    """One logical repair successor; the rejected request/ledger stay intact."""
    binding = _repair_parent(parent_loop_path, runtime, mode)
    return run(output, runtime, binding["current_plan"], binding["current_session"],
        development_seed_sets, cycles=binding["remaining_cycles"], wall_seconds=wall_seconds,
        mode=mode, offline_responses=offline_responses, resume=resume, parent_loop_path=parent_loop_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--budget-root", help="Historical paid ledger; cannot be used by the local-only CLI")
    parser.add_argument("--local-runtime-root")
    parser.add_argument("--parent-plan")
    parser.add_argument("--prior-session")
    parser.add_argument("--repair-from")
    parser.add_argument("--cycles", type=int, default=2)
    parser.add_argument("--seed-base", type=int, default=95001)
    parser.add_argument("--wall-seconds", type=int, default=900)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.budget_root:
        parser.error("Cloud calls are disabled by 012; use --local-runtime-root")
    local_root = Path(args.local_runtime_root) if args.local_runtime_root else Path(args.output).with_name(Path(args.output).name+"-local-runtime")
    runtime = LocalRuntime(campaign_root=local_root)
    mode = "LOCAL_NATIVE"
    started = time.monotonic()
    if args.repair_from:
        count = _repair_parent(args.repair_from, runtime, mode)["remaining_cycles"]
        suites = [[args.seed_base+2*i,args.seed_base+2*i+1] for i in range(count)]
        result = continue_rejected(args.output, runtime, args.repair_from, suites,
            wall_seconds=args.wall_seconds, resume=args.resume, mode=mode)
        inherited = session._read(Path(args.output)/"contract.json")["parent_loop_binding"]["completed_parent_cycles"]
    else:
        if not args.parent_plan or not args.prior_session:
            parser.error("--parent-plan and --prior-session are required without --repair-from")
        suites = [[args.seed_base+2*i,args.seed_base+2*i+1] for i in range(args.cycles)]
        result = run(args.output, runtime, args.parent_plan, args.prior_session, suites,
            cycles=args.cycles, wall_seconds=args.wall_seconds, resume=args.resume, mode=mode)
        inherited = 0
        # A settled semantic refusal is a new, bounded AI repair task. Never
        # retry an uncertain transport effect or discard the rejected response.
        if (result["status"] == "halted" and result["pending"] is None
                and str(result["reason"]).startswith("INVALID_DECISION")):
            count = args.cycles-result["next_cycle"]
            repair_output = Path(args.output)/"strategy-repair"
            fresh = args.seed_base+2*args.cycles
            suites = [[fresh+2*i,fresh+2*i+1] for i in range(count)]
            inherited = result["next_cycle"]
            repair_wall = (session._read(repair_output/"contract.json")["wall_seconds"] if repair_output.exists()
                else max(1,int(args.wall_seconds-(time.monotonic()-started))))
            result = continue_rejected(repair_output, runtime, args.output, suites,
                wall_seconds=repair_wall,
                resume=repair_output.exists(),mode=mode)
    print(json.dumps(dict(status=result["status"], reason=result["reason"],
        completed_cycles=inherited+len(result["results"]))))
    return 0 if result["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
