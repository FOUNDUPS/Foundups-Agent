from . import feedback_plan as feedback, commander_session as session, commander_lab, experiment as lab, priority_microchange
import hashlib, copy, json
from pathlib import Path
VERSION = "layer-command-priority-feedback-plan-1"

def stage(output, parent_plan_path, prior_session_path, decision_path, additional_retired_ids=()):
    output = Path(output).resolve()
    if output == session.ROOT or session.ROOT in output.parents:
        raise ValueError("priority plan output must be outside repository")
    if output.exists():
        raise FileExistsError("priority plan output must be new")
    data = feedback.inspect_inputs(parent_plan_path, prior_session_path, additional_retired_ids=additional_retired_ids)
    decision_path = Path(decision_path).resolve()
    decision_raw = decision_path.read_bytes()
    decision = session._read(decision_path, maximum=12000)
    if type(decision) is not dict or set(decision) != {"role_order", "hypothesis"}:
        raise ValueError("exact priority decision fields required")
    role_order, hypothesis = decision["role_order"], decision["hypothesis"]
    if type(hypothesis) is not str or not hypothesis.isascii() or not hypothesis.strip() or not 1 <= len(hypothesis) <= 600:
        raise ValueError("bounded nonempty ASCII hypothesis required")
    candidate = copy.deepcopy(data["public_summary"]["prior_policy"])
    candidate["role_order"] = role_order
    prior = data["public_summary"]["prior_policy"]
    allowed_orders = [list(prior["role_order"]) for _ in range(3)]
    for i in range(3):
        allowed_orders[i][i], allowed_orders[i][i+1] = allowed_orders[i][i+1], allowed_orders[i][i]
    microchange_data = {
        "version": "layer-command-role-priority-microchange-1",
        "prior_policy": prior,
        "allowed_field": "role_order",
        "allowed_orders": allowed_orders,
        "selected_order": role_order,
        "forbid_prior_policy": True,
        "behavioral_equivalence": "MEASURE_AFTER_EVALUATION"
    }
    priority_microchange.validate_priority_microchange(prior, candidate)
    compact = {key:value for key,value in data["public_summary"].items() if key != "prior_policy"}
    appendix = ("\nPUBLIC MEASURED FEEDBACK: "+json.dumps(compact, sort_keys=True, separators=(",", ":"))+
        "\nONE MICROCHANGE ONLY: change role_order by one adjacent swap; freeze version, base_policy and scout_action exactly.\nPRIOR POLICY: "+
        json.dumps(prior, sort_keys=True, separators=(",", ":"))+
        "\nREQUIRED ROLE ORDER: "+json.dumps(role_order)+
        "\nReturn exactly policy/reflection JSON; all other fields must equal PRIOR POLICY.\n")
    full_prompt = data["base_prompt"] + appendix
    if not (0 < len(full_prompt.encode('ascii')) <= 10000):
        raise ValueError("generated prompt exceeds size limit")
    derivation_inputs = copy.deepcopy(data["derivation"]["inputs"])
    derivation_inputs["decision_sha256"] = hashlib.sha256(decision_raw).hexdigest()
    derivation_sources = {name:Path(__file__).with_name(name).read_bytes()
        for name in ("priority_plan.py", "priority_microchange.py", "feedback_plan.py")}
    derivation = {
        "version": VERSION,
        "inputs": derivation_inputs,
        "source_hashes": {name:hashlib.sha256(raw).hexdigest() for name,raw in derivation_sources.items()},
        "base_prompt_sha256": hashlib.sha256(data["base_prompt"].encode("ascii")).hexdigest(),
        "public_summary_sha256": lab.digest(data["public_summary"]),
        "microchange": microchange_data
    }
    plan = copy.deepcopy(data["parent_plan"])
    plan.update(derivation=derivation, shared_prompt_sha256=hashlib.sha256(full_prompt.encode("ascii")).hexdigest())
    plan["future_evaluation"].update(
        retired_seed_count=len(data["retired"]),
        retired_seed_digest=lab.digest(data["retired"])
    )
    plan["proposed_only"].update(native_invocations=1, replicates_per_profile=1, authorization=False)
    source_files = {name: Path(__file__).with_name(name).read_bytes() for name in session.PLAN_SOURCES}
    if {name: hashlib.sha256(raw).hexdigest() for name, raw in source_files.items()} != plan["source_hashes"]:
        raise ValueError("source hash mismatch")
    output.mkdir(parents=True, exist_ok=False)
    (output / "source-snapshot").mkdir(); (output / "derivation-snapshot").mkdir()
    for name, raw in source_files.items(): (output / "source-snapshot" / name).write_bytes(raw)
    for name, raw in derivation_sources.items(): (output / "derivation-snapshot" / name).write_bytes(raw)
    write = commander_lab._write
    write(output / "plan.json", plan); write(output / "source-snapshot" / "plan.json", plan)
    (output / "prompt.txt").write_bytes(full_prompt.encode("ascii"))
    (output / "base-prompt.txt").write_bytes(data["base_prompt"].encode("ascii"))
    write(output / "public-context.json", data["public_summary"])
    write(output / "private-retired-seeds.json", dict(seed_role="RETIRED_NEVER_REUSE", seeds=data["retired"]))
    (output / "decision.json").write_bytes(decision_raw)
    input_paths_copy = copy.deepcopy(data["input_paths"])
    input_paths_copy["decision_path"] = str(decision_path)
    write(output / "inputs.json", input_paths_copy)
    write(output / "feedback-input.json", data["feedback"])
    wre_observation = lab._record_wre(output, {
        "kind": "priority_plan_staged",
        "plan_digest": lab.digest(plan),
        "stage_only": True,
        "actual_authorized_calls": 0,
        "provider_calls": 0,
        "production_promotion": False
    })
    write(output / "receipt.json", dict(
        plan_digest=lab.digest(plan),
        wre_observation=wre_observation,
        provider_calls=0,
        independent_acceptance_required=True
    ))
    artifacts = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir() if p.is_file() and p.suffix != ".db"}
    write(output / "audit-request.json", dict(
        version=VERSION,
        accepted=False,
        plan_digest=lab.digest(plan),
        artifact_bindings=artifacts,
        spending_authority=False
    ))
    final_check = feedback.inspect_inputs(parent_plan_path, prior_session_path, additional_retired_ids=additional_retired_ids)
    if (final_check != data or decision_path.read_bytes() != decision_raw
            or any(Path(__file__).with_name(name).read_bytes() != raw for name,raw in derivation_sources.items())
            or any(Path(__file__).with_name(name).read_bytes() != raw for name,raw in source_files.items())):
        raise RuntimeError("data drift detected after staging")
    return plan
