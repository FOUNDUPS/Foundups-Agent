"""Independent local verification of feedback plans and completed research games.

No runtime, allocation, provider client, promotion or scheduler is supplied.
An accepted audit binds research evidence; it is not execution authority.
"""
from __future__ import annotations

import contextlib
import copy
from decimal import Decimal
import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import sqlite3

from . import arena, commander_lab, commander_policy, commander_task, experiment as lab
from . import policy_diagnostics as diagnostics

VERSION = "layer-command-feedback-verifier-1"
ROOT = Path(__file__).resolve().parents[4]
BASE = {"arena.py", "experiment.py", "commander_policy.py", "commander_lab.py",
        "policy_diagnostics.py", "commander_task.py", "model_comparison_plan.py"}
SESSION = BASE | {"commander_session.py", "native_runtime.py"}
ACTIONS = ("baseline", "observe", "move")
HASH = re.compile(r"[0-9a-f]{64}\Z")


def _check(condition, reason):
    if not condition:
        raise ValueError(reason)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read(path):
    path = Path(path)
    _check(path.is_file() and path.stat().st_size <= 8 * 1024 * 1024, "bounded_artifact_required")
    raw = path.read_bytes()
    _check(len(raw) <= 8 * 1024 * 1024, "artifact_size_bound")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=lab._unique_object,
                           parse_constant=lab._reject_constant)
        json.dumps(value, allow_nan=False)
    except (ValueError, UnicodeError, RecursionError, TypeError) as exc:
        raise ValueError("invalid_artifact_json") from exc
    return value


def _path(path):
    result = Path(path).resolve()
    _check(result != ROOT and ROOT not in result.parents, "research_artifact_must_be_outside_repo")
    return result


def _money(value):
    _check(type(value) in (str, int, float), "invalid_amount")
    try:
        result = Decimal(str(value))
    except Exception as exc:
        raise ValueError("invalid_amount") from exc
    _check(result.is_finite() and result >= 0, "invalid_amount")
    return result


def _archive(path, contract, owners):
    _check(type(contract.get("source_hashes")) is dict and set(contract["source_hashes"]) == owners,
           "source_owner_set_mismatch")
    _check(_read(path / "source-snapshot" / "contract.json") == contract, "archived_contract_mismatch")
    for name, digest in contract["source_hashes"].items():
        _check(Path(name).name == name and type(digest) is str and HASH.fullmatch(digest)
               and _sha(path / "source-snapshot" / name) == digest, "archived_source_mismatch")
        if name in BASE | {"native_runtime.py"}:
            _check(_sha(Path(__file__).with_name(name)) == digest, "frozen_owner_changed")


def _memory(path):
    database = path / "pattern_memory.db"
    _check(database.is_file(), "run_local_memory_missing")
    with contextlib.closing(sqlite3.connect("file:" + database.as_posix() + "?mode=ro", uri=True)) as db:
        counts = {name: db.execute("SELECT COUNT(*) FROM " + name).fetchone()[0]
                  for name in ("learning_events", "skill_outcomes", "skill_variations")}
        _check(counts == dict(learning_events=1, skill_outcomes=0, skill_variations=0),
               "research_memory_scope_mismatch")
        kind, raw = db.execute("SELECT event_type,description FROM learning_events").fetchone()
        event = json.loads(raw)
        _check(kind == "research_observation" and event.get("policy_selected", False) is False
               and event.get("production_promotion") is False, "memory_promotion_claim")
    return counts, event


def _write(path, audit):
    """Only write a positive, deterministic audit after all independent checks."""
    target = path / "independent-audit.json"
    raw = json.dumps(audit, sort_keys=True, allow_nan=False, indent=2).encode("utf-8")
    if target.exists():
        _check(_read(target) == audit, "existing_audit_differs_preserve_it")
        return audit
    pending = target.with_name(target.name + ".pending")
    with pending.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    pending.replace(target)
    return audit


def _micro(policy, derivation):
    candidate = commander_policy.validate_policy(policy)
    _check(type(derivation) is dict and derivation.get("version") == "layer-command-feedback-plan-1",
           "micro_derivation_missing")
    micro = derivation.get("microchange", {})
    prior = commander_policy.validate_policy(micro.get("prior_policy"))
    allowed = [a for a in ACTIONS if a != prior["scout_action"]]
    _check(micro.get("version") == "layer-command-scout-action-microchange-1"
           and micro.get("allowed_field") == "scout_action" and micro.get("allowed_actions") == allowed
           and micro.get("forbid_prior_policy") is True
           and micro.get("selected_action") in (None, *allowed), "micro_contract_mismatch")
    _check(all(candidate[k] == prior[k] for k in ("version", "base_policy", "role_order"))
           and candidate["scout_action"] in allowed
           and (micro["selected_action"] is None or candidate["scout_action"] == micro["selected_action"]),
           "candidate_outside_microchange")
    return candidate


def _evaluation(path):
    contract, report = _read(path / "contract.json"), _read(path / "report.json")
    _archive(path, contract, set(commander_lab._sources()))
    _check(contract["source_hashes"] == commander_lab._sources()
           and contract["config"] == arena.validate_config()
           and contract.get("seed_role") == "PUBLIC_DEVELOPMENT_ONLY"
           and report.get("status") == "complete" and report.get("contract_digest") == lab.digest(contract)
           and report.get("policy_selected") is False and report.get("production_promotion") is False
           and report.get("provider_calls") == 0, "evaluation_contract_mismatch")
    profiles, seeds = commander_lab._validate(contract["profiles"], contract["development_seeds"], 300)
    _check(profiles[0] == dict(id="legacy-initial", controller="legacy", policy=lab.INITIAL),
           "fixed_legacy_control_changed")
    expected_refs = {style: dict(id=style, controller="legacy", policy=lab.validate_policy(dict(
        style=style, parameters=copy.deepcopy(arena.STYLES[style])))) for style in lab.STYLES}
    refs = {r["id"]: r for r in contract["references"]}
    _check(refs == expected_refs and len(contract["references"]) == len(expected_refs)
           and contract["sides"] == list(arena.TEAMS), "reference_schedule_changed")
    comparisons = {r["profile_id"]: r for r in report["comparisons"]}
    summaries = {r["id"]: r for r in report["profiles"]}
    names = {p["id"] for p in profiles}
    _check(set(comparisons) == set(summaries) == names and len(comparisons) == len(report["comparisons"])
           and len(summaries) == len(report["profiles"]), "profile_summary_join")
    baseline, metrics, groups = {}, {}, {}
    schedule = set(itertools.product(seeds, refs, arena.TEAMS))
    games = decisions = 0
    for profile in profiles:
        comparison = comparisons[profile["id"]]
        seen, points, signatures = set(), [], []
        same = matched = 0
        for row in comparison["contexts"]:
            key = (row["seed"], row["opponent"], row["side"])
            _check(key in schedule and key not in seen and Path(row["replay"]).name == row["replay"],
                   "replay_schedule_join")
            seen.add(key)
            file = path / "replays" / row["replay"]
            opponent = refs[row["opponent"]]
            _check(_sha(file) == row["replay_sha256"] and row["profile_digest"] == lab.digest(profile)
                   and row["reference_digest"] == lab.digest(opponent), "replay_policy_binding")
            record = _read(file)
            _check(set(record) == {"version", "seed", "config", "initial_hash", "turns"}
                   and record["seed"] == str(row["seed"]) and record["config"] == contract["config"],
                   "arena_record_binding")
            verified = arena.replay(record)
            state = arena.reset(row["seed"], contract["config"])
            other = "B" if row["side"] == "A" else "A"
            controllers = {row["side"]: profile, other: opponent}
            for tick in record["turns"]:
                for team in arena.TEAMS:
                    observation = arena.observe(state, team)
                    before = copy.deepcopy(observation)
                    expected = commander_lab._orders(observation, controllers[team])
                    expected["orders"].sort(key=lambda order: order["unit_id"])
                    actual = copy.deepcopy(tick["orders"][team])
                    actual["orders"].sort(key=lambda order: order["unit_id"])
                    _check(expected == actual and observation == before, "declared_controller_mismatch")
                    decisions += 1
                state = arena.step(state, tick["orders"])
                _check(arena.audit_hash(state) == tick["audit_hash"], "turn_audit_mismatch")
            _check(state == verified and state["ended"] and state["winner"] == row["winner"], "terminal_replay_mismatch")
            trajectory = diagnostics.canonical_trajectory(dict(final_state=state))
            if profile is profiles[0]:
                baseline[key] = (trajectory, state["winner"])
            previous, previous_winner = baseline[key]
            difference = diagnostics.first_difference(previous, trajectory)
            _check(row["first_difference_turn"] == difference and row["same_trajectory"] is (difference is None)
                   and row["matched_outcome"] is (state["winner"] == previous_winner), "trajectory_summary_mismatch")
            same += difference is None
            matched += state["winner"] == previous_winner
            points.append(.5 if state["winner"] == "draw" else float(state["winner"] == row["side"]))
            signatures.append(dict(context=key, trajectory=lab.digest(trajectory)))
            games += 1
        suite, fitness = lab.digest(signatures), sum(points) / len(points)
        summary = summaries[profile["id"]]
        _check(seen == schedule and comparison["total_contexts"] == len(schedule)
               and comparison["changed_match_count"] == len(schedule) - same
               and comparison["same_trajectory_count"] == same and comparison["matched_outcome_count"] == matched
               and summary["profile_digest"] == lab.digest(profile) and summary["fitness"] == fitness
               and summary["suite_trajectory_digest"] == suite and summary["group"] == "group-" + suite,
               "fitness_or_suite_mismatch")
        groups.setdefault(summary["group"], []).append(profile["id"])
        metrics[profile["id"]] = dict(fitness=fitness, changed_contexts=len(schedule)-same,
            same_winner_contexts=matched, contexts=len(schedule), trajectory_group=summary["group"])
    _check(games == report["matches_completed"] == len(profiles)*len(schedule)
           and len(report["groups"]) == len(groups)
           and {g["id"]: g["profiles"] for g in report["groups"]} == groups, "evaluation_count_or_group_mismatch")
    _memory(path)
    return contract, report, profiles, metrics, games, decisions


def _native(evidence, content, prompt_sha):
    from . import native_runtime as owner
    flags = ("accounting_complete", "cost_accounting_complete", "provider_accounting_complete", "usage_verified",
             "native_runtime_executed", "made_network_call")
    _check(all(evidence.get(key) is True for key in flags)
           and evidence.get("provider_runtime") == "native_hermes_supervised"
           and evidence.get("model") == owner.MODEL, "native_evidence_flags")
    ledger_path = Path(evidence.get("ledger_path", ""))
    _check(ledger_path.is_absolute() and ledger_path.name == "native-budget.json", "native_ledger_path")
    ledger = _read(ledger_path)
    _check(ledger["contract_digest"] == owner._digest(ledger["contract"]) == evidence["budget_contract_digest"]
           and ledger["contract"]["adapter_sha256"] == _sha(Path(owner.__file__)), "native_budget_binding")
    budget = ledger["contract"]
    _check(budget["model"] == owner.MODEL and budget["provider"] == "Venice"
           and budget["image"] == owner.IMAGE and budget["source_hashes"] == owner.SOURCE_HASHES
           and budget["provider_parameters"] == owner.PROVIDER
           and type(ledger["calls_used"]) is int and type(budget["max_calls"]) is int
           and 0 <= ledger["calls_used"] <= budget["max_calls"] <= 24
           and _money(ledger["cumulative_usd"]) + _money(ledger["reserved_usd"]) <= _money(budget["max_usd"]),
           "native_owner_caps_mismatch")
    ids = evidence.get("generation_ids")
    _check(type(ids) is list and 1 <= len(ids) <= 3 and len(set(ids)) == len(ids), "native_generation_ids")
    invocations = [row for row in ledger["invocations"] if row["evidence"].get("generation_ids") == ids]
    _check(len(invocations) == 1 and invocations[0]["ok"] is True, "native_invocation_join")
    invocation = invocations[0]
    job = ledger_path.parent / ("job-" + invocation["request_id"])
    request, packet = _read(job / "input/request.json"), _read(job / "output/result.json")
    _check(request["role"] == "proposer" and hashlib.sha256(request["prompt"].encode()).hexdigest() == prompt_sha,
           "native_prompt_join")
    actual_content, converted = owner.NativeRuntime._validate_packet(None, packet)
    _check(packet["ok"] is True and actual_content == content and invocation["content_digest"] == owner._digest(content),
           "native_response_content_join")
    for key, value in converted.items():
        _check(evidence.get(key) == value and invocation["evidence"].get(key) == value, "native_response_accounting_join")
    for row in converted["provider_responses"]:
        usage = row["usage"]
        _check(row["provider"] == "Venice" and row["requested_model"] == row["served_model"] == owner.MODEL
               and row["generation_id"].startswith("gen-") and row["status"] == "complete"
               and all(type(usage[k]) is int for k in ("prompt_tokens", "completion_tokens", "total_tokens"))
               and 0 <= usage["prompt_tokens"] <= 16384 and 0 <= usage["completion_tokens"] <= 1800
               and usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"], "native_provider_row")
    _check(sum((_money(r["cost_usd"]) for r in converted["provider_responses"]), Decimal(0)) <= owner.RESERVATION,
           "observed_cost_exceeds_reserved_bound")
    return ids


def _local(evidence, content, prompt_sha):
    from . import local_runtime as local_owner
    root = Path(evidence.get("trace_root", ""))
    contract = _read(root/"local-contract.json")
    ordinal = evidence.get("local_call_ordinal")
    _check(root.is_absolute() and type(ordinal) is int and 1<=ordinal<=contract["max_calls"], "local_trace_identity")
    _check(evidence.get("provider_runtime")=="local_lm_studio" and evidence.get("local_model_executed") is True
           and evidence.get("cloud_inference") is False and evidence.get("cloud_calls")==0
           and evidence.get("network_scope")=="LOOPBACK_ONLY" and _money(evidence["cost_usd"])==0
           and evidence["model"]==contract["model"] and contract["base_url"]=="http://localhost:1234"
           and all(evidence.get(k) is True for k in ("accounting_complete","cost_accounting_complete","usage_verified",
                "provider_accounting_complete","native_runtime_executed","made_network_call"))
           and contract["source_sha256"]==_sha(Path(local_owner.__file__)), "local_only_evidence")
    folder=root/f"call-{ordinal:03d}"
    request,packet,saved=(_read(folder/name) for name in ("request.json","response.json","result.json"))
    text="".join(p.get("content","") for p in packet["output"] if p.get("type")=="message").strip()
    usage=dict(prompt_tokens=packet["stats"]["input_tokens"],completion_tokens=packet["stats"]["total_output_tokens"])
    usage["total_tokens"]=usage["prompt_tokens"]+usage["completion_tokens"]
    _check(request["role"]=="proposer" and hashlib.sha256(request["prompt"].encode()).hexdigest()==prompt_sha
           and request["contract_digest"]==evidence["budget_contract_digest"]=="sha256:"+lab.digest(contract)
           and saved["evidence"]==evidence and saved["content"]==text==content
           and packet["model_instance_id"]==contract["model"] and usage==evidence["usage"], "local_response_trace_join")


def _verify_session(session_path, persist=True):
    """Replay every completed match and independently bind response provenance."""
    path = _path(session_path)
    contract, report = _read(path / "contract.json"), _read(path / "report.json")
    _archive(path, contract, SESSION)
    _check(contract.get("version") == report.get("version") == "layer-command-commander-session-1"
           and report.get("status") == "complete" and report.get("pending_call") is None
           and report.get("contract_digest") == lab.digest(contract)
           and contract.get("fixed_control") == dict(controller="legacy", policy=lab.INITIAL)
           and report.get("policy_selected") is False and report.get("production_promotion") is False,
           "completed_research_session_required")
    evaluation, result, profiles, metrics, games, decisions = _evaluation(path / "evaluation")
    proposals = report["proposals"]
    _check(type(proposals) is list and 1 <= len(proposals) <= 2 and len(proposals) == report["parsed_proposals"]
           == report["calls_used"] == len(report["provider_evidence"])
           and len(profiles) == len(proposals)+1
           and report["evaluation"]["report_sha256"] == _sha(path / "evaluation/report.json")
           and report["evaluation"]["contract_digest"] == lab.digest(evaluation), "session_evaluation_join")
    origin = _read(path / "session-origin.json")
    _check(origin["mode"] == report["mode"] and origin["profiles"] == proposals
           and origin["fixed_control"] == "legacy-initial"
           and report["evaluation"]["origin_sha256"] == _sha(path / "session-origin.json"), "session_origin_join")
    mode, costs, tokens, generations = report["mode"], Decimal(0), 0, []
    _check(mode in {"OFFLINE_FIXTURE", "LIVE_NATIVE", "LOCAL_NATIVE"}, "unknown_session_mode")
    by_id = {p["id"]: p for p in profiles[1:]}
    for index, proposal in enumerate(proposals):
        label = proposal["id"]
        _check(label in by_id and Path(label).name == label, "proposal_identity")
        content = (path / "proposals" / (label + ".txt")).read_text(encoding="utf-8")
        value = commander_task.parse_proposal(content)
        _check(value == _read(path / "proposals" / (label + ".json")) and value["policy"] == by_id[label]["policy"]
               and proposal["policy_digest"] == lab.digest(value["policy"])
               and proposal["content_sha256"] == hashlib.sha256(content.encode()).hexdigest(), "proposal_policy_join")
        micro = contract["plan_binding"].get("microchange_derivation")
        if micro is not None:
            _micro(value["policy"], micro)
        evidence = report["provider_evidence"][index]
        usage = evidence["usage"]
        _check(all(type(usage[k]) is int and usage[k] >= 0 for k in ("prompt_tokens", "completion_tokens", "total_tokens"))
               and usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"], "session_usage_join")
        if mode == "LIVE_NATIVE":
            _check(proposal["origin"] == "NATIVE_RUNTIME_RESPONSE"
                   and evidence["budget_contract_digest"] == contract["runtime_budget_contract_digest"], "native_origin_join")
            generations.extend(_native(evidence, content, contract["plan_binding"]["prompt_sha256"]))
        elif mode == "LOCAL_NATIVE":
            _check(proposal["origin"]=="LOCAL_MODEL_RESPONSE" and evidence["budget_contract_digest"]==contract["runtime_budget_contract_digest"], "local_origin_join")
            _local(evidence,content,contract["plan_binding"]["prompt_sha256"])
        else:
            _check(proposal["origin"] == "CANNED_DATA_ONLY" and evidence.get("synthetic_fixture") is True
                   and evidence.get("native_runtime_executed") is False and evidence.get("made_network_call") is False
                   and _money(evidence["cost_usd"]) == 0, "canned_origin_join")
        costs += _money(evidence["cost_usd"])
        tokens += usage["total_tokens"]
    _check(len(generations) == len(set(generations)) and report["provider_generations_observed"] == len(generations)
           and report["model_calls"] == (len(proposals) if mode != "OFFLINE_FIXTURE" else 0)
           and report["fixture_responses"] == (len(proposals) if mode == "OFFLINE_FIXTURE" else 0)
           and _money(report["usd_used"]) == costs and report["tokens_used"] == tokens
           and report["calls_used"] <= contract["max_calls"] and costs <= _money(contract["max_usd"])
           and tokens <= contract["max_tokens"], "session_counter_join")
    counts, event = _memory(path)
    _check(event.get("contract_digest") == report["contract_digest"] and event.get("status_at_observation") == "complete",
           "session_memory_join")
    baseline = metrics["legacy-initial"]["fitness"]
    candidates = [dict(id=p["id"], policy=p["policy"], gain_vs_fixed_control=metrics[p["id"]]["fitness"]-baseline,
        measurement="GAIN" if metrics[p["id"]]["fitness"] > baseline else "TIE" if metrics[p["id"]]["fitness"] == baseline else "LOSS",
        eligible_for_local_retention=metrics[p["id"]]["fitness"] > baseline) for p in profiles[1:]]
    binding_names = ("contract.json", "report.json", "session-origin.json", "evaluation/contract.json", "evaluation/report.json")
    audit = dict(schema=VERSION+"-session", accepted=True, acceptance_scope="RESEARCH_EVIDENCE_ONLY",
        contract_digest=report["contract_digest"], source_hashes=contract["source_hashes"],
        artifact_bindings={name: _sha(path/name) for name in binding_names},
        arena_replays_verified=games, declared_controller_team_turns_rebound=decisions, profiles=len(profiles),
        metrics=metrics, candidate_results=candidates, generation_ids=generations, wre_counts=counts,
        policy_selected=False, production_promotion=False, spending_authority=False,
        verifier_sha256=_sha(Path(__file__)))
    return _write(path, audit) if persist else audit


def verify_session(session_path):
    return _verify_session(session_path)


def _prior_audit(path, sources):
    file = next((p for p in (path/"independent-audit.json", path.parent/"independent-audit.json") if p.is_file()), None)
    _check(file is not None, "prior_independent_audit_missing")
    audit = _read(file)
    _check(audit.get("accepted") is True and audit.get("source_hashes") == sources,
           "prior_audit_source_join")
    bindings = audit.get("artifact_bindings", {})
    for name in ("contract.json", "report.json", "session-origin.json", "evaluation/contract.json", "evaluation/report.json"):
        key = (path/name).relative_to(file.parent).as_posix()
        _check(bindings.get(key) == _sha(path/name), "prior_immutable_audit_join")
    return file


def verify_plan(plan_path):
    """Recompute the author's derivation from immutable inputs, then accept locally."""
    from . import commander_session as session
    path = _path(plan_path)
    plan, inputs, request = _read(path/"plan.json"), _read(path/"inputs.json"), _read(path/"audit-request.json")
    _check(set(inputs) == {"parent_plan_path", "prior_session_path", "feedback_path", "decision_path", "additional_retired_ids"},
           "derivation_input_fields")
    parent_path, prior_path = _path(inputs["parent_plan_path"]), _path(inputs["prior_session_path"])
    parent_prompt, retired, parent_binding = session._plan(parent_path)
    parent = _read(parent_path/"plan.json")
    prior_audit = _verify_session(prior_path, persist=False)
    contract, report = _read(prior_path/"contract.json"), _read(prior_path/"report.json")
    prior_audit_path = _prior_audit(prior_path, contract["source_hashes"])
    _check(contract["plan_binding"] == parent_binding, "prior_did_not_consume_parent")
    evaluation, result = _read(prior_path/"evaluation/contract.json"), _read(prior_path/"evaluation/report.json")
    profiles = evaluation["profiles"]; candidates = profiles[1:]
    _check(all(p["policy"] == candidates[0]["policy"] for p in candidates), "ambiguous_prior_policy")
    prior = commander_policy.validate_policy(candidates[0]["policy"])
    metrics = prior_audit["metrics"]; representative = candidates[0]["id"]
    summary = dict(kind="PUBLIC_DEVELOPMENT_ONLY", prior_proposals=len(candidates), prior_policy=prior,
        contexts_per_policy=metrics[representative]["contexts"], control_fitness=metrics["legacy-initial"]["fitness"],
        prior_fitness=metrics[representative]["fitness"], changed_contexts=metrics[representative]["changed_contexts"],
        same_winner_contexts=metrics[representative]["same_winner_contexts"], tested_trajectory_groups=len(result["groups"]),
        global_equivalence_claim=False)
    prior_binding = dict(contract_digest=report["contract_digest"], evaluation_contract_digest=result["contract_digest"],
        session_report_sha256=_sha(prior_path/"report.json"), session_contract_sha256=_sha(prior_path/"contract.json"),
        evaluation_report_sha256=_sha(prior_path/"evaluation/report.json"), evaluation_contract_sha256=_sha(prior_path/"evaluation/contract.json"),
        independent_audit_sha256=_sha(prior_audit_path))
    feedback_path = None if inputs["feedback_path"] is None else Path(inputs["feedback_path"]).resolve()
    feedback = _read(path/"feedback-input.json")
    if feedback_path is not None:
        _check(feedback_path.suffix == ".json" and (path/"feedback-input.json").read_bytes() == feedback_path.read_bytes(), "feedback_copy_join")
    else:
        _check(feedback == dict(version="layer-command-next-task-feedback-2", status="STAGED_NOT_EXECUTABLE",
            execution_authority=False, actual_authorized_calls=0, submitted=False, source_sha256=contract["source_hashes"],
            session_binding=prior_binding, public_summary=summary), "generated_feedback_recomputation")
    _check(feedback.get("status") == "STAGED_NOT_EXECUTABLE" and feedback.get("execution_authority") is False
           and feedback.get("actual_authorized_calls") == 0 and feedback.get("submitted") is False
           and feedback.get("source_sha256") == contract["source_hashes"], "feedback_authority_or_source")
    if feedback.get("version") == "layer-command-next-task-feedback-2":
        _check(feedback["session_binding"] == prior_binding and feedback["public_summary"] == summary, "feedback_summary_join")
    else:
        _check(feedback.get("version") == "layer-command-next-task-feedback-1", "feedback_version")
        old = feedback["session_binding"]
        _check(old["contract_digest"] == prior_binding["contract_digest"] and old["evaluation_contract_digest"] == prior_binding["evaluation_contract_digest"]
               and all(old["artifact_sha256"].get(k) == prior_binding[k+"_sha256"] for k in
                       ("session_report", "session_contract", "evaluation_report", "evaluation_contract")), "legacy_feedback_join")
        fragment = feedback.get("fragment")
        _check(type(fragment) is str and fragment.isascii() and 1 <= len(fragment) <= 900, "legacy_feedback_text_bound")
    extra = inputs["additional_retired_ids"]
    sealed = set(lab.FINAL_SEEDS).union(*map(set, lab.VALIDATION_SEEDS))
    _check(type(extra) is list and len(extra) <= 16 and len(set(extra)) == len(extra)
           and all(type(s) is int and 0 <= s < 2**48 and s not in sealed for s in extra), "extra_retired_inputs")
    decision = None
    if inputs["decision_path"] is not None:
        decision_path = Path(inputs["decision_path"]).resolve(); decision = _read(decision_path)
        _check(decision_path.suffix == ".json" and (path/"decision.json").read_bytes() == decision_path.read_bytes() and set(decision) == {"scout_action", "hypothesis"}
               and decision["scout_action"] in ACTIONS and decision["scout_action"] != prior["scout_action"]
               and type(decision["hypothesis"]) is str and decision["hypothesis"].isascii()
               and 1 <= len(decision["hypothesis"].encode("ascii")) <= 600 and bool(decision["hypothesis"].strip()), "strategic_decision_join")
    base = (parent_path/"base-prompt.txt").read_bytes() if "derivation" in parent else parent_prompt.encode("ascii")
    if "derivation" in parent:
        _check(hashlib.sha256(base).hexdigest() == parent["derivation"]["base_prompt_sha256"], "ancestor_base_prompt")
    _check(base.isascii() and (path/"base-prompt.txt").read_bytes() == base, "base_prompt_join")
    micro = dict(version="layer-command-scout-action-microchange-1", prior_policy=prior, allowed_field="scout_action",
        allowed_actions=[a for a in ACTIONS if a != prior["scout_action"]], selected_action=None if decision is None else decision["scout_action"],
        forbid_prior_policy=True, behavioral_equivalence="MEASURE_AFTER_EVALUATION")
    owner_sha = _sha(Path(__file__).with_name("feedback_plan.py"))
    derivation = dict(version="layer-command-feedback-plan-1", inputs=dict(parent_plan_binding=parent_binding,
        prior_session_binding=prior_binding, feedback_sha256=lab.digest(feedback) if feedback_path is None else _sha(feedback_path),
        feedback_origin="GENERATED_BOUND_OBSERVATION" if feedback_path is None else "EXPLICIT_STAGED_DATA",
        decision_sha256=None if decision is None else _sha(Path(inputs["decision_path"])), additional_retired_ids=sorted(extra)),
        source_hashes={"feedback_plan.py": owner_sha}, base_prompt_sha256=hashlib.sha256(base).hexdigest(),
        public_summary_sha256=lab.digest(summary), microchange=micro)
    _check(plan.get("derivation") == derivation and _sha(path/"derivation-snapshot/feedback_plan.py") == owner_sha,
           "derivation_recomputation_mismatch")
    compact = {k:v for k,v in summary.items() if k != "prior_policy"}
    appendix = ("\nPUBLIC MEASURED FEEDBACK: "+json.dumps(compact,sort_keys=True,separators=(",", ":"))+
        "\nONE MICROCHANGE ONLY: change scout_action; freeze version, base_policy and role_order exactly. "
        "Do not repeat the prior policy. Use prior measurements as context; test against fixed legacy INITIAL on new public seeds. "
        "Cross-suite score changes are not causal evidence or held-out gain. No claim that scout mode alone caused the prior deficit.\nPRIOR POLICY: "+json.dumps(prior,sort_keys=True,separators=(",", ":"))+
        "\nALLOWED SCOUT ACTIONS: "+json.dumps(micro["allowed_actions"])+
        ("\nREQUIRED SCOUT ACTION: "+micro["selected_action"] if decision is not None else "")+
        "\nReturn exactly the existing policy/reflection JSON; all non-scout fields must equal PRIOR POLICY.\n")
    expected_prompt = base.decode("ascii")+appendix
    raw = (path/"prompt.txt").read_bytes()
    _check(raw.isascii() and 1 <= len(raw) <= 10000 and raw == expected_prompt.encode("ascii"), "prompt_recomputation_mismatch")
    retired = sorted(retired | set(evaluation["development_seeds"]) | set(extra))
    expected = copy.deepcopy(parent)
    expected.update(derivation=derivation, shared_prompt_sha256=hashlib.sha256(raw).hexdigest())
    expected["future_evaluation"].update(retired_seed_count=len(retired), retired_seed_digest=lab.digest(retired))
    expected["proposed_only"].update(native_invocations=1, replicates_per_profile=1, authorization=False)
    _check(plan == expected and _read(path/"source-snapshot/plan.json") == plan
           and _read(path/"public-context.json") == summary
           and _read(path/"private-retired-seeds.json") == dict(seed_role="RETIRED_NEVER_REUSE", seeds=retired), "staged_plan_recomputation_mismatch")
    _check(plan["status"] == "PLAN_ONLY" and plan["admission"] == "NOT_ADMITTED" and plan["funding"] == "UNFUNDED"
           and plan["actual_authorized_calls"] == plan["provider_calls"] == 0, "plan_spending_claim")
    for name,digest in plan["source_hashes"].items():
        _check(name in BASE and _sha(path/"source-snapshot"/name) == digest == _sha(Path(__file__).with_name(name)), "base_source_join")
    receipt = _read(path/"receipt.json")
    _check(receipt["plan_digest"] == lab.digest(plan) and receipt["provider_calls"] == 0 and receipt["independent_acceptance_required"] is True,
           "stage_receipt_join")
    files = {p.name:_sha(p) for p in path.iterdir() if p.is_file() and p.name not in {"independent-audit.json", "audit-request.json"} and p.suffix != ".db"}
    _check(request.get("accepted") is False and request.get("spending_authority") is False
           and request["plan_digest"] == lab.digest(plan) and request["artifact_bindings"] == files, "audit_request_join")
    counts,event = _memory(path)
    _check(event.get("kind") == "feedback_plan_staged" and event.get("plan_digest") == lab.digest(plan), "stage_memory_join")
    files["audit-request.json"] = _sha(path/"audit-request.json")
    return _write(path, dict(schema=VERSION+"-plan", accepted=True, acceptance_scope="RESEARCH_PLAN_DERIVATION_ONLY",
        plan_digest=lab.digest(plan), source_hashes=plan["source_hashes"], derivation_source_hashes=derivation["source_hashes"],
        artifact_bindings=files, microchange=micro, prior_session_binding=prior_binding,
        retired_seed_count=len(retired), prompt_bytes=len(raw), wre_counts=counts,
        spending_authority=False, policy_selected=False, production_promotion=False, verifier_sha256=_sha(Path(__file__))))


def verify(plan_path):
    return verify_plan(plan_path)
