"""Stage one scout-action change from measured public development feedback.

No model, allocation or execution entry lives here. Independent verification
must accept each new plan; this writer never supplies an accepted audit.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
import math
from pathlib import Path, PurePosixPath

from . import arena, commander_lab, commander_policy, commander_session as session
from . import experiment as lab

VERSION = "layer-command-feedback-plan-1"
MICRO_VERSION = "layer-command-scout-action-microchange-1"
ACTIONS = ("baseline", "observe", "move")
MAX_PROMPT_BYTES = 10000


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path):
    return session._read(path)


def _archive(path, contract, required):
    if set(contract.get("source_hashes", {})) != required:
        raise ValueError("unexpected archived owner set")
    if _read(path/"source-snapshot"/"contract.json") != contract:
        raise ValueError("archived contract mismatch")
    for name, expected in contract["source_hashes"].items():
        if Path(name).name != name or _sha(path/"source-snapshot"/name) != expected:
            raise ValueError("archived owner mismatch")
        if name in session.PLAN_SOURCES and _sha(Path(__file__).with_name(name)) != expected:
            raise ValueError("frozen base owner changed")


def _audit(path):
    candidates = (path/"independent-audit.json", path.parent/"independent-audit.json")
    audit_path = next((candidate for candidate in candidates if candidate.is_file()), None)
    if audit_path is None:
        raise ValueError("prior session needs independent acceptance")
    audit = _read(audit_path)
    if type(audit) is not dict or audit.get("accepted") is not True:
        raise ValueError("prior session not independently accepted")
    bindings = audit.get("artifact_bindings")
    if type(bindings) is not dict:
        raise ValueError("prior audit bindings missing")
    normalized = {}
    for name, digest in bindings.items():
        if type(name) is not str:
            raise ValueError("invalid prior audit binding")
        relative = PurePosixPath(name.replace("\\", "/"))
        if relative.is_absolute() or ".." in relative.parts or str(relative) in normalized:
            raise ValueError("invalid prior audit path")
        normalized[str(relative)] = digest
    # Mutable coordinator/ledger checkpoints are not reinterpreted as current
    # authority. Bind only the immutable observation this derivation consumes.
    names = ("contract.json", "report.json", "session-origin.json",
             "evaluation/contract.json", "evaluation/report.json")
    for name in names:
        source = path/name
        key = source.relative_to(audit_path.parent).as_posix()
        if normalized.get(key) != _sha(source):
            raise ValueError("prior independent observation binding mismatch")
    return audit, audit_path


def _observation(path):
    path = Path(path).resolve()
    contract, report = (_read(path/name) for name in ("contract.json", "report.json"))
    owners = session.PLAN_SOURCES | {"commander_session.py", "native_runtime.py"}
    _archive(path, contract, owners)
    if (contract.get("version") != session.VERSION or report.get("version") != session.VERSION
            or report.get("status") != "complete" or report.get("pending_call") is not None
            or report.get("contract_digest") != lab.digest(contract)
            or report.get("policy_selected") is not False or report.get("production_promotion") is not False
            or report.get("parsed_proposals") not in (1, 2)):
        raise ValueError("complete unselected commander observation required")
    audit, audit_path = _audit(path)
    if audit.get("source_hashes") != contract["source_hashes"]:
        raise ValueError("prior audit owner binding mismatch")
    eval_path = path/"evaluation"
    evaluation, result = (_read(eval_path/name) for name in ("contract.json", "report.json"))
    _archive(eval_path, evaluation, set(commander_lab._sources()))
    if (evaluation.get("source_hashes") != commander_lab._sources()
            or evaluation.get("seed_role") != "PUBLIC_DEVELOPMENT_ONLY"
            or result.get("status") != "complete" or result.get("contract_digest") != lab.digest(evaluation)
            or result.get("policy_selected") is not False or result.get("production_promotion") is not False
            or result.get("provider_calls") != 0 or report["evaluation"]["report_sha256"] != _sha(eval_path/"report.json")
            or report["evaluation"]["contract_digest"] != result["contract_digest"]):
        raise ValueError("bound complete public evaluation required")
    profiles, seeds = commander_lab._validate(evaluation["profiles"], evaluation["development_seeds"], 300)
    if profiles[0] != dict(id="legacy-initial", controller="legacy", policy=lab.INITIAL):
        raise ValueError("fixed legacy INITIAL control changed")
    candidates = profiles[1:]
    if (not 1 <= len(candidates) <= 2 or len(candidates) != report["parsed_proposals"]
            or any(row["controller"] != "commander" for row in candidates)
            or any(row["policy"] != candidates[0]["policy"] for row in candidates)):
        raise ValueError("one unambiguous prior commander policy required")
    prior = commander_policy.validate_policy(candidates[0]["policy"])
    proposals = {row["id"]: row for row in report["proposals"]}
    for row in candidates:
        if proposals[row["id"]]["policy_digest"] != lab.digest(row["policy"]):
            raise ValueError("prior proposal policy binding mismatch")
    rows = {row["id"]: row for row in result["profiles"]}
    comparisons = {row["profile_id"]: row for row in result["comparisons"]}
    references = {row["id"]: row for row in evaluation["references"]}
    expected_refs = {style: dict(id=style, controller="legacy", policy=lab.validate_policy(dict(
        style=style, parameters=copy.deepcopy(arena.STYLES[style])))) for style in lab.STYLES}
    if references != expected_refs or evaluation["sides"] != list(arena.TEAMS):
        raise ValueError("frozen reference schedule mismatch")
    names = {row["id"] for row in profiles}
    if set(rows) != names or len(rows) != len(result["profiles"]) or set(comparisons) != names:
        raise ValueError("public profile joins mismatch")
    schedule = set(itertools.product(seeds, references, arena.TEAMS))
    for profile in profiles:
        name = profile["id"]
        contexts = comparisons[name]["contexts"]
        seen, fitness = set(), []
        for context in contexts:
            key = (context["seed"], context["opponent"], context["side"])
            replay = context["replay"]
            if (key not in schedule or key in seen or Path(replay).name != replay
                    or _sha(eval_path/"replays"/replay) != context["replay_sha256"]
                    or context["profile_digest"] != lab.digest(profile)
                    or context["reference_digest"] != lab.digest(references[context["opponent"]])
                    or context["winner"] not in (*arena.TEAMS, "draw")
                    or type(context["same_trajectory"]) is not bool or type(context["matched_outcome"]) is not bool):
                raise ValueError("public context binding mismatch")
            seen.add(key)
            fitness.append(.5 if context["winner"] == "draw" else float(context["winner"] == context["side"]))
        comparison = comparisons[name]
        if (seen != schedule or comparison["total_contexts"] != len(schedule)
                or comparison["changed_match_count"] != sum(not c["same_trajectory"] for c in contexts)
                or comparison["matched_outcome_count"] != sum(c["matched_outcome"] for c in contexts)
                or rows[name]["profile_digest"] != lab.digest(profile)
                or not math.isclose(rows[name]["fitness"], sum(fitness)/len(fitness), abs_tol=1e-12)):
            raise ValueError("public summary mismatch")
    if result["matches_completed"] != len(profiles)*len(schedule):
        raise ValueError("public match count mismatch")
    representative = candidates[0]["id"]
    group_members = [name for group in result["groups"] for name in group["profiles"]]
    if sorted(group_members) != sorted(names):
        raise ValueError("public group partition mismatch")
    summary = dict(kind="PUBLIC_DEVELOPMENT_ONLY", prior_proposals=len(candidates),
        prior_policy=prior, contexts_per_policy=len(schedule),
        control_fitness=rows["legacy-initial"]["fitness"], prior_fitness=rows[representative]["fitness"],
        changed_contexts=comparisons[representative]["changed_match_count"],
        same_winner_contexts=comparisons[representative]["matched_outcome_count"],
        tested_trajectory_groups=len(result["groups"]), global_equivalence_claim=False)
    bindings = dict(contract_digest=report["contract_digest"], evaluation_contract_digest=result["contract_digest"],
        session_report_sha256=_sha(path/"report.json"), session_contract_sha256=_sha(path/"contract.json"),
        evaluation_report_sha256=_sha(eval_path/"report.json"), evaluation_contract_sha256=_sha(eval_path/"contract.json"),
        independent_audit_sha256=_sha(audit_path))
    return summary, seeds, bindings, contract["source_hashes"]


def public_feedback(prior_session_path):
    """Return structured, content-free public feedback data; never write or ask."""
    summary, _, binding, sources = _observation(prior_session_path)
    return dict(version="layer-command-next-task-feedback-2", status="STAGED_NOT_EXECUTABLE",
        execution_authority=False, actual_authorized_calls=0, submitted=False,
        source_sha256=sources, session_binding=binding, public_summary=summary)


def public_summary(prior_session_path):
    """Allowlisted game aggregates/policy only; no identifiers or private data."""
    return _observation(prior_session_path)[0]


def _feedback(path, summary, binding, sources):
    value = _read(path)
    if (type(value) is not dict or value.get("status") != "STAGED_NOT_EXECUTABLE"
            or value.get("execution_authority") is not False or value.get("actual_authorized_calls") != 0
            or value.get("submitted") is not False or value.get("source_sha256") != sources):
        raise ValueError("feedback is not staged data")
    if value.get("version") == "layer-command-next-task-feedback-2":
        if value.get("session_binding") != binding or value.get("public_summary") != summary:
            raise ValueError("feedback observation mismatch")
    elif value.get("version") == "layer-command-next-task-feedback-1":
        prior = value.get("session_binding", {})
        artifacts = prior.get("artifact_sha256", {})
        if (prior.get("contract_digest") != binding["contract_digest"]
                or prior.get("evaluation_contract_digest") != binding["evaluation_contract_digest"]
                or any(artifacts.get(key) != binding[key+"_sha256"] for key in
                    ("session_report", "session_contract", "evaluation_report", "evaluation_contract"))):
            raise ValueError("legacy feedback observation mismatch")
        fragment = value.get("fragment")
        if type(fragment) is not str or not fragment.isascii() or not 1 <= len(fragment) <= 900:
            raise ValueError("invalid bounded feedback fragment")
    else:
        raise ValueError("unknown feedback data version")
    # Free text/reflections, file paths, provider and ledger data never enter
    # the prompt. Its numeric summary is regenerated from the bound observation.
    return value


def validate_microchange(candidate_policy, derivation):
    """Require one scout-action delta; behavioral novelty needs measured play."""
    candidate = commander_policy.validate_policy(candidate_policy)
    if type(derivation) is not dict or derivation.get("version") != VERSION:
        raise ValueError("microchange derivation required")
    micro = derivation.get("microchange", {})
    prior = commander_policy.validate_policy(micro.get("prior_policy"))
    allowed = [action for action in ACTIONS if action != prior["scout_action"]]
    if (micro.get("version") != MICRO_VERSION or micro.get("allowed_field") != "scout_action"
            or micro.get("allowed_actions") != allowed or micro.get("forbid_prior_policy") is not True
            or micro.get("selected_action") not in (None, *allowed)
            or any(candidate[key] != prior[key] for key in ("version", "base_policy", "role_order"))
            or candidate["scout_action"] not in allowed
            or (micro["selected_action"] is not None and candidate["scout_action"] != micro["selected_action"])):
        raise ValueError("candidate violates one-field scout microchange")
    return candidate


def inspect_inputs(parent_plan_path, prior_session_path, feedback_path=None, decision_path=None, additional_retired_ids=()):
    """Read and derive bounded data without output, network or allocation."""
    parent_path, prior_path = map(lambda value: Path(value).resolve(), (parent_plan_path, prior_session_path))
    feedback_path = None if feedback_path is None else Path(feedback_path).resolve()
    parent_prompt, retired, parent_binding = session._plan(parent_path)
    parent = _read(parent_path/"plan.json")
    summary, seeds, prior_binding, prior_sources = _observation(prior_path)
    if type(additional_retired_ids) not in (list, tuple):
        raise ValueError("explicit additional public retirement list required")
    additional = []
    if additional_retired_ids:
        _, additional = commander_lab._validate([commander_lab.default_profiles()[0]], additional_retired_ids, 300)
        additional = sorted(additional)
    if _read(prior_path/"contract.json")["plan_binding"] != parent_binding:
        raise ValueError("prior session did not consume the parent plan")
    feedback = (dict(version="layer-command-next-task-feedback-2", status="STAGED_NOT_EXECUTABLE",
        execution_authority=False, actual_authorized_calls=0, submitted=False,
        source_sha256=prior_sources, session_binding=prior_binding, public_summary=summary)
        if feedback_path is None else _feedback(feedback_path, summary, prior_binding, prior_sources))
    decision = None
    if decision_path is not None:
        decision = _read(Path(decision_path))
        if (type(decision) is not dict or set(decision) != {"scout_action", "hypothesis"}
                or decision["scout_action"] not in ACTIONS or decision["scout_action"] == summary["prior_policy"]["scout_action"]
                or type(decision["hypothesis"]) is not str or not 1 <= len(decision["hypothesis"]) <= 600
                or not decision["hypothesis"].isascii() or not decision["hypothesis"].strip()):
            raise ValueError("invalid strategic one-field decision")
    base = parent_prompt.encode("ascii")
    if "derivation" in parent:
        base = (parent_path/"base-prompt.txt").read_bytes()
        if hashlib.sha256(base).hexdigest() != parent["derivation"]["base_prompt_sha256"]:
            raise ValueError("base prompt binding mismatch")
    if not base.isascii() or not base:
        raise ValueError("bounded ASCII base prompt required")
    prior = summary["prior_policy"]
    micro = dict(version=MICRO_VERSION, prior_policy=prior, allowed_field="scout_action",
        allowed_actions=[action for action in ACTIONS if action != prior["scout_action"]],
        selected_action=None if decision is None else decision["scout_action"],
        forbid_prior_policy=True, behavioral_equivalence="MEASURE_AFTER_EVALUATION")
    compact = {key: value for key, value in summary.items() if key != "prior_policy"}
    appendix = ("\nPUBLIC MEASURED FEEDBACK: "+json.dumps(compact, sort_keys=True, separators=(",", ":"))+
        "\nONE MICROCHANGE ONLY: change scout_action; freeze version, base_policy and role_order exactly. "
        "Do not repeat the prior policy. Use prior measurements as context; test against fixed legacy INITIAL on new public seeds. "
        "Cross-suite score changes are not causal evidence or held-out gain. No claim that scout mode alone caused the prior deficit.\nPRIOR POLICY: "+
        json.dumps(prior, sort_keys=True, separators=(",", ":"))+
        "\nALLOWED SCOUT ACTIONS: "+json.dumps(micro["allowed_actions"])+
        ("\nREQUIRED SCOUT ACTION: "+micro["selected_action"] if decision is not None else "")+
        "\nReturn exactly the existing policy/reflection JSON; all non-scout fields must equal PRIOR POLICY.\n")
    prompt = base.decode("ascii")+appendix
    if not prompt.isascii() or not 1 <= len(prompt.encode("ascii")) <= MAX_PROMPT_BYTES:
        raise ValueError("derived prompt exceeds qualified 10000-byte envelope")
    derivation = dict(version=VERSION, inputs=dict(parent_plan_binding=parent_binding,
        prior_session_binding=prior_binding, feedback_sha256=lab.digest(feedback) if feedback_path is None else _sha(feedback_path),
        feedback_origin="GENERATED_BOUND_OBSERVATION" if feedback_path is None else "EXPLICIT_STAGED_DATA",
        additional_retired_ids=additional,
        decision_sha256=None if decision_path is None else _sha(Path(decision_path))),
        source_hashes={"feedback_plan.py": _sha(Path(__file__))},
        base_prompt_sha256=hashlib.sha256(base).hexdigest(), public_summary_sha256=lab.digest(summary), microchange=micro)
    return dict(parent_plan=parent, derivation=derivation, public_summary=summary, feedback=feedback,
        prompt=prompt, base_prompt=base.decode("ascii"), retired=sorted(retired|set(seeds)|set(additional)),
        input_paths=dict(parent_plan_path=str(parent_path), prior_session_path=str(prior_path),
            feedback_path=None if feedback_path is None else str(feedback_path),
            decision_path=None if decision_path is None else str(Path(decision_path).resolve()),
            additional_retired_ids=additional))


def stage(output, parent_plan_path, prior_session_path, feedback_path=None, decision_path=None, additional_retired_ids=()):
    """Stage a NEW immutable plan; an independent owner must accept it later."""
    output = Path(output).resolve()
    if output == session.ROOT or session.ROOT in output.parents:
        raise ValueError("feedback plan output must be outside repository")
    if output.exists():
        raise FileExistsError("feedback plan output must be new")
    data = inspect_inputs(parent_plan_path, prior_session_path, feedback_path, decision_path, additional_retired_ids)
    plan = copy.deepcopy(data["parent_plan"])
    plan.update(derivation=data["derivation"], shared_prompt_sha256=hashlib.sha256(data["prompt"].encode("ascii")).hexdigest())
    plan["future_evaluation"].update(retired_seed_count=len(data["retired"]), retired_seed_digest=lab.digest(data["retired"]))
    plan["proposed_only"].update(native_invocations=1, replicates_per_profile=1, authorization=False)
    source = {name: Path(__file__).with_name(name).read_bytes() for name in session.PLAN_SOURCES}
    if {name: hashlib.sha256(raw).hexdigest() for name, raw in source.items()} != plan["source_hashes"]:
        raise ValueError("feedback base source drift")
    derivation_source = Path(__file__).read_bytes()
    output.mkdir(parents=True, exist_ok=False)
    (output/"source-snapshot").mkdir(); (output/"derivation-snapshot").mkdir()
    for name, raw in source.items(): (output/"source-snapshot"/name).write_bytes(raw)
    (output/"derivation-snapshot"/"feedback_plan.py").write_bytes(derivation_source)
    write = commander_lab._write
    write(output/"plan.json", plan); write(output/"source-snapshot"/"plan.json", plan)
    (output/"prompt.txt").write_bytes(data["prompt"].encode("ascii"))
    (output/"base-prompt.txt").write_bytes(data["base_prompt"].encode("ascii"))
    write(output/"public-context.json", data["public_summary"])
    write(output/"private-retired-seeds.json", dict(seed_role="RETIRED_NEVER_REUSE", seeds=data["retired"]))
    write(output/"inputs.json", data["input_paths"])
    if feedback_path is None: write(output/"feedback-input.json", data["feedback"])
    else: (output/"feedback-input.json").write_bytes(Path(feedback_path).read_bytes())
    if decision_path is not None: (output/"decision.json").write_bytes(Path(decision_path).read_bytes())
    observation = lab._record_wre(output, dict(kind="feedback_plan_staged", plan_digest=lab.digest(plan),
        stage_only=True, actual_authorized_calls=0, provider_calls=0, production_promotion=False))
    write(output/"receipt.json", dict(plan_digest=lab.digest(plan), wre_observation=observation,
        provider_calls=0, independent_acceptance_required=True))
    artifacts = {p.name: _sha(p) for p in output.iterdir() if p.is_file() and p.suffix != ".db"}
    write(output/"audit-request.json", dict(version=VERSION, accepted=False, plan_digest=lab.digest(plan),
        artifact_bindings=artifacts, spending_authority=False))
    if inspect_inputs(parent_plan_path, prior_session_path, feedback_path, decision_path, additional_retired_ids) != data:
        raise RuntimeError("feedback derivation changed during staging")
    if (Path(__file__).read_bytes() != derivation_source or
            any(Path(__file__).with_name(name).read_bytes() != raw for name, raw in source.items())):
        raise RuntimeError("feedback source changed during staging")
    return plan
