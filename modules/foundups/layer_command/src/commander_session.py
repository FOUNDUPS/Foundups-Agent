"""One foreground commander session over existing quote/ask and game owners.

This module creates no model client, native budget, scheduler or admission.
LIVE_NATIVE requires an already allocated exact NativeRuntime instance; the
worker and the optional CLI never construct one. CannedRuntime is test data.
"""
from __future__ import annotations

import copy
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import time

from . import arena, commander_lab, commander_policy, commander_task, experiment as lab
from . import model_comparison_plan, policy_diagnostics
from .native_runtime import NativeRuntime

VERSION = "layer-command-commander-session-1"
ROOT = Path(__file__).resolve().parents[4]
PLAN_SOURCES = {"arena.py", "experiment.py", "commander_policy.py", "commander_lab.py",
                "policy_diagnostics.py", "commander_task.py", "model_comparison_plan.py"}


class CannedRuntime:
    """Explicit offline data responder: no transport, filesystem or budget."""
    def __init__(self, responses):
        if type(responses) not in (list, tuple) or not 1 <= len(responses) <= 2:
            raise ValueError("require one or two canned response strings")
        if any(type(text) is not str or len(text.encode("utf-8")) > 12000 for text in responses):
            raise ValueError("bounded canned response strings required")
        self._responses, self._used = tuple(responses), 0
        self._digest = "sha256:" + lab.digest(dict(kind="CANNED_DATA_ONLY", responses=list(responses)))

    def quote(self, prompt, role):
        return dict(ok=self._used < len(self._responses), reservation_usd="0",
            max_input_tokens=12000, max_output_tokens=12000,
            remaining_calls=len(self._responses)-self._used, remaining_usd="0",
            timeout_seconds=1, budget_contract_digest=self._digest)

    def ask(self, prompt, role):
        if role != "proposer" or self._used >= len(self._responses):
            raise ValueError("canned data exhausted or invalid role")
        content = self._responses[self._used]
        self._used += 1
        return dict(ok=True, content=content, evidence=dict(
            provider_runtime="CANNED_DATA_ONLY", model="CANNED_OFFLINE_FIXTURE",
            synthetic_fixture=True, native_runtime_executed=False, made_network_call=False,
            accounting_complete=True, cost_accounting_complete=True, cost_usd="0",
            accounting_kind="SYNTHETIC_ZERO_SPEND", usage_kind="SYNTHETIC_FIXTURE_COUNTS",
            usage=dict(prompt_tokens=0, completion_tokens=0, total_tokens=0)))


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path, maximum=2*1024*1024):
    if path.stat().st_size > maximum:
        raise ValueError("session input exceeds bound")
    value = lab.parse_json(path.read_text(encoding="utf-8")) if maximum <= 12000 else json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=lab._unique_object, parse_constant=lab._reject_constant)
    json.dumps(value, allow_nan=False)
    return value


def _money(value):
    if type(value) not in (str, int, float):
        raise ValueError("invalid runtime amount")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("invalid runtime amount") from exc
    if not result.is_finite() or result < 0:
        raise ValueError("invalid runtime amount")
    return result


def _sources():
    names = PLAN_SOURCES | {"commander_session.py", "native_runtime.py"}
    return {name: _sha(Path(__file__).with_name(name)) for name in sorted(names)}


def _plan(path):
    path = Path(path).resolve()
    plan, receipt, audit = (_read(path/name) for name in ("plan.json", "receipt.json", "independent-audit.json"))
    if any(type(value) is not dict for value in (plan, receipt, audit)):
        raise ValueError("staged plan objects required")
    digest = lab.digest(plan)
    if (plan.get("version") != model_comparison_plan.VERSION or plan.get("status") != "PLAN_ONLY"
            or plan.get("admission") != "NOT_ADMITTED" or plan.get("funding") != "UNFUNDED"
            or plan.get("actual_authorized_calls") != 0 or plan.get("provider_calls") != 0
            or receipt.get("plan_digest") != digest or audit.get("accepted") is not True
            or audit.get("plan_digest") != digest or set(plan.get("source_hashes", {})) != PLAN_SOURCES):
        raise ValueError("source-bound staged plan required; plan is not spending authority")
    if _read(path/"source-snapshot"/"plan.json") != plan:
        raise ValueError("staged plan snapshot mismatch")
    for name, expected in plan["source_hashes"].items():
        if _sha(path/"source-snapshot"/name) != expected or _sha(Path(__file__).with_name(name)) != expected:
            raise ValueError("staged owner source mismatch")
    bindings = audit.get("artifact_bindings", {})
    required = {"plan.json", "receipt.json", "prompt.txt", "public-context.json", "private-retired-seeds.json"}
    if type(bindings) is not dict or not required <= bindings.keys():
        raise ValueError("staged audit bindings incomplete")
    for name, expected in bindings.items():
        if Path(name).name != name or _sha(path/name) != expected:
            raise ValueError("staged audit artifact mismatch")
    raw = (path/"prompt.txt").read_bytes()
    if not 1 <= len(raw) <= 12000 or not raw.isascii() or hashlib.sha256(raw).hexdigest() != plan["shared_prompt_sha256"]:
        raise ValueError("bounded staged prompt mismatch")
    retired = _read(path/"private-retired-seeds.json")
    seeds = retired.get("seeds")
    if (retired.get("seed_role") != "RETIRED_NEVER_REUSE" or type(seeds) is not list
            or any(type(seed) is not int or not 0 <= seed < 2**48 for seed in seeds)
            or len(set(seeds)) != len(seeds)):
        raise ValueError("invalid retired input binding")
    binding = dict(plan_digest=digest,
        plan_sha256=_sha(path/"plan.json"), audit_sha256=_sha(path/"independent-audit.json"),
        prompt_sha256=hashlib.sha256(raw).hexdigest(), retired_seed_digest=lab.digest(seeds))
    if "derivation" in plan:
        from . import feedback_plan
        derivation = plan["derivation"]
        if (type(derivation) is not dict or derivation.get("version") != feedback_plan.VERSION
                or derivation.get("source_hashes") != {"feedback_plan.py": _sha(Path(feedback_plan.__file__))}
                or _sha(path/"derivation-snapshot"/"feedback_plan.py") != derivation["source_hashes"]["feedback_plan.py"]):
            raise ValueError("feedback derivation owner mismatch")
        binding.update(derivation_digest=lab.digest(derivation),
            microchange_derivation=dict(version=derivation["version"], microchange=copy.deepcopy(derivation["microchange"])))
    return raw.decode("ascii"), set(seeds), binding


def _quote(runtime, prompt, remaining, mode):
    quote = runtime.quote(prompt, "proposer")
    fields = {"ok", "reservation_usd", "max_input_tokens", "max_output_tokens", "remaining_calls",
              "remaining_usd", "budget_contract_digest", "timeout_seconds"}
    if type(quote) is not dict or not fields <= quote.keys() or quote["ok"] is not True:
        raise ValueError("runtime_quote_unavailable")
    for key in ("max_input_tokens", "max_output_tokens", "remaining_calls", "timeout_seconds"):
        if type(quote[key]) is not int or quote[key] < 0:
            raise ValueError("invalid_runtime_quote")
    if not 1 <= quote["timeout_seconds"] <= 180 or quote["remaining_calls"] < remaining:
        raise ValueError("runtime_capacity_insufficient")
    reservation, available = _money(quote["reservation_usd"]), _money(quote["remaining_usd"])
    if available < reservation * remaining or (mode == "OFFLINE_FIXTURE" and reservation != 0):
        raise ValueError("runtime_allocation_insufficient")
    if type(quote["budget_contract_digest"]) is not str or not quote["budget_contract_digest"]:
        raise ValueError("runtime_budget_identity_missing")
    return copy.deepcopy(quote)


def _assert_plan(path, binding):
    if _plan(path)[2] != binding:
        raise ValueError("staged_plan_binding_drift")


def _content_free(evidence):
    forbidden = {"content", "prompt", "messages", "headers", "authorization", "api_key", "body", "wire_body_utf8"}
    def inspect(value, depth=0):
        if depth > 12:
            raise ValueError("provider_evidence_nesting")
        if type(value) is dict:
            for key, item in value.items():
                if type(key) is not str or key.lower() in forbidden:
                    raise ValueError("provider_evidence_not_content_free")
                inspect(item, depth+1)
        elif type(value) is list:
            for item in value: inspect(item, depth+1)
        elif type(value) not in (str, int, float, bool, type(None)):
            raise ValueError("provider_evidence_type")
    if type(evidence) is not dict or len(json.dumps(evidence, allow_nan=False).encode("utf-8")) > 65536:
        raise ValueError("provider_evidence_bound")
    inspect(evidence)
    return copy.deepcopy(evidence)


def _account(evidence, quote, mode, runtime, response_ok=True):
    flags = ("accounting_complete", "cost_accounting_complete", "provider_accounting_complete", "usage_verified")
    required = set(flags) if mode in {"LIVE_NATIVE","LOCAL_NATIVE"} else {"accounting_complete", "cost_accounting_complete"}
    if (not required <= evidence.keys()
            or any(evidence[key] is not True for key in flags if key in evidence)):
        raise ValueError("provider_accounting_incomplete")
    if mode == "OFFLINE_FIXTURE":
        if evidence.get("synthetic_fixture") is not True or evidence.get("made_network_call") is not False or evidence.get("native_runtime_executed") is not False:
            raise ValueError("offline_fixture_claim_mismatch")
    elif mode == "LOCAL_NATIVE":
        if (evidence.get("provider_runtime") != "local_lm_studio" or evidence.get("model") != runtime.model
                or evidence.get("local_model_executed") is not True or evidence.get("cloud_inference") is not False
                or evidence.get("network_scope") != "LOOPBACK_ONLY" or evidence.get("made_network_call") is not True
                or evidence.get("budget_contract_digest") != quote["budget_contract_digest"]):
            raise ValueError("local_execution_evidence_mismatch")
    elif (evidence.get("provider_runtime") != "native_hermes_supervised"
            or evidence.get("native_runtime_executed") is not True
            or type(evidence.get("made_network_call")) is not bool
            or (response_ok and evidence["made_network_call"] is not True)
            or evidence.get("model") != runtime.model
            or evidence.get("budget_contract_digest") != quote["budget_contract_digest"]):
        raise ValueError("native_execution_evidence_mismatch")
    usage = evidence.get("usage")
    if (type(usage) is not dict or any(type(usage.get(key)) is not int or usage[key] < 0
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"))
            or usage["total_tokens"] != usage["prompt_tokens"] + usage["completion_tokens"]
            or usage["prompt_tokens"] > quote["max_input_tokens"] or usage["completion_tokens"] > quote["max_output_tokens"]):
        raise ValueError("provider_token_bound_mismatch")
    cost = _money(evidence.get("cost_usd"))
    if cost > _money(quote["reservation_usd"]) or (mode in {"OFFLINE_FIXTURE","LOCAL_NATIVE"} and cost != 0):
        raise ValueError("provider_cost_bound_mismatch")
    return cost, usage["total_tokens"]


def run(output, runtime, plan_path, development_seeds, max_calls=2, wall_seconds=300, mode="OFFLINE_FIXTURE"):
    """At most two independent proposals, then one existing referee league.

    No retries/resume/overwrite. LIVE callers supply an already allocated native
    owner; this function neither grants allocation nor constructs the owner.
    """
    if type(max_calls) is not int or not 1 <= max_calls <= 2 or type(wall_seconds) is not int or not 1 <= wall_seconds <= 300:
        raise ValueError("bounded session calls/wall required")
    if mode not in {"OFFLINE_FIXTURE", "LIVE_NATIVE", "LOCAL_NATIVE"}:
        raise ValueError("unsupported session mode")
    if mode == "OFFLINE_FIXTURE" and type(runtime) is not CannedRuntime:
        raise ValueError("offline mode requires explicit CannedRuntime data fixture")
    if mode == "LIVE_NATIVE" and type(runtime) is not NativeRuntime:
        raise ValueError("live mode requires exact existing NativeRuntime owner")
    if mode == "LOCAL_NATIVE":
        from .local_runtime import LocalRuntime
        if type(runtime) is not LocalRuntime:
            raise ValueError("local mode requires existing local adapter")
    prompt, retired, plan_binding = _plan(plan_path)
    if type(development_seeds) not in (list, tuple):
        raise ValueError("explicit public development seeds required")
    commander_lab._validate([commander_lab.default_profiles()[0]], development_seeds, wall_seconds)
    if set(development_seeds) & retired:
        raise ValueError("retired plan inputs cannot be exposed in this new development session")
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents or output == Path(plan_path).resolve():
        raise ValueError("fresh outside-repository session directory required")
    if output.exists():
        raise FileExistsError("session output must be new")
    sources = _sources()
    first_quote = _quote(runtime, prompt, max_calls, mode)
    _assert_plan(plan_path, plan_binding)
    if _sources() != sources:
        raise ValueError("session_source_drift_before_output")
    if first_quote["timeout_seconds"] > wall_seconds:
        raise ValueError("session_wall_cannot_contain_runtime")
    contract = dict(version=VERSION, mode=mode, plan_binding=plan_binding, source_hashes=sources,
        max_calls=max_calls, wall_seconds=wall_seconds, development_seeds=list(development_seeds),
        seed_role="PUBLIC_DEVELOPMENT_ONLY", runtime_budget_contract_digest=first_quote["budget_contract_digest"],
        max_usd=str(_money(first_quote["reservation_usd"])*max_calls),
        max_tokens=(first_quote["max_input_tokens"]+first_quote["max_output_tokens"])*max_calls,
        fixed_control=dict(controller="legacy", policy=copy.deepcopy(lab.INITIAL)),
        independent_calls=True, automatic_retries=False, selection_or_promotion=False)
    output.mkdir(parents=True, exist_ok=False)
    (output/"proposals").mkdir(); (output/"source-snapshot").mkdir()
    commander_lab._write(output/"contract.json", contract)
    for name, digest in sources.items():
        raw = Path(__file__).with_name(name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise RuntimeError("session source drift during snapshot")
        (output/"source-snapshot"/name).write_bytes(raw)
    commander_lab._write(output/"source-snapshot"/"contract.json", contract)
    report = dict(version=VERSION, mode=mode, contract_digest=lab.digest(contract), status="incomplete",
        reason=None, calls_used=0, tokens_used=0, usd_used="0", pending_call=None,
        provider_evidence=[], proposals=[], evaluation=None, policy_selected=False, production_promotion=False,
        model_calls=0, provider_generations_observed=0, parsed_proposals=0, fixture_responses=0)
    save = lambda: commander_lab._write(output/"report.json", report)
    save(); deadline = time.monotonic()+wall_seconds
    profiles = [commander_lab.default_profiles()[0]]
    try:
        for index in range(max_calls):
            if _sources() != sources:
                raise ValueError("session_source_drift")
            quote = _quote(runtime, prompt, max_calls-index, mode)
            _assert_plan(plan_path, plan_binding)
            if _sources() != sources:
                raise ValueError("session_source_drift_after_quote")
            for key in ("reservation_usd", "max_input_tokens", "max_output_tokens", "budget_contract_digest", "timeout_seconds"):
                if quote[key] != first_quote[key]:
                    raise ValueError("runtime_quote_contract_drift")
            if quote["timeout_seconds"] > deadline-time.monotonic():
                raise ValueError("wall_cap_before_call")
            label = "agent-a" if index == 0 else "agent-b"
            report["calls_used"] += 1
            report["pending_call"] = dict(id=label, quote=quote, prompt_sha256=plan_binding["prompt_sha256"])
            save()  # durable pending marker BEFORE owner entry
            response = runtime.ask(prompt, "proposer")
            try:
                evidence = _content_free(response.get("evidence") if type(response) is dict else None)
            except (ValueError, TypeError, RecursionError):
                report["provider_evidence"].append(dict(invalid_evidence=True, made_network_call=None));save()
                raise ValueError("provider_evidence_invalid") from None
            report["provider_evidence"].append(evidence);save()  # BEFORE output parsing
            if mode in {"LIVE_NATIVE","LOCAL_NATIVE"} and evidence.get("native_runtime_executed") is True:
                if evidence.get("made_network_call") is True:
                    report["model_calls"] += 1
                # The frozen owner derives its network flag from packet.ok;
                # known generations can still exist on a failed invocation.
                identifiers = evidence.get("generation_ids", [])
                if type(identifiers) is list:
                    report["provider_generations_observed"] += len(identifiers)
            elif mode == "OFFLINE_FIXTURE" and evidence.get("synthetic_fixture") is True:
                report["fixture_responses"] += 1
            save()  # Observed native activity remains counted even if accounting/parsing fails.
            cost, tokens = _account(evidence, quote, mode, runtime, response_ok=response.get("ok") is True)
            report["usd_used"] = str(_money(report["usd_used"])+cost)
            report["tokens_used"] += tokens
            report["pending_call"] = None;save()
            if response.get("ok") is not True:
                raise ValueError("runtime_call_failed")
            content = response.get("content")
            if type(content) is not str or len(content.encode("utf-8")) > 12000:
                raise ValueError("invalid_bounded_proposal")
            (output/"proposals"/(label+".txt")).write_bytes(content.encode("utf-8"))
            try:
                proposal = commander_task.parse_proposal(content)
            except ValueError:
                raise ValueError("invalid_commander_proposal") from None
            if "microchange_derivation" in plan_binding:
                from . import feedback_plan
                try:
                    feedback_plan.validate_microchange(proposal["policy"], plan_binding["microchange_derivation"])
                except ValueError:
                    raise ValueError("invalid_microchange_proposal") from None
            commander_lab._write(output/"proposals"/(label+".json"), proposal)
            profiles.append(dict(id=label, controller="commander", policy=proposal["policy"]))
            report["proposals"].append(dict(id=label, policy_digest=lab.digest(proposal["policy"]),
                content_sha256=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                origin="CANNED_DATA_ONLY" if mode=="OFFLINE_FIXTURE" else
                    "LOCAL_MODEL_RESPONSE" if mode=="LOCAL_NATIVE" else "NATIVE_RUNTIME_RESPONSE"))
            report["parsed_proposals"] += 1
            save()
        if _sources()!=sources or time.monotonic()>=deadline:
            raise ValueError("session_source_or_wall_before_evaluation")
        _assert_plan(plan_path, plan_binding)
        remaining = min(300, int(deadline-time.monotonic()))
        if remaining < 1:
            raise ValueError("wall_cap_before_evaluation")
        origin = dict(mode=mode, profiles=report["proposals"], fixed_control="legacy-initial",
            authority="session evidence binds origin; frozen standalone lab attribution is not model-origin evidence")
        commander_lab._write(output/"session-origin.json", origin)
        result = commander_lab.run(output/"evaluation", profiles, list(development_seeds), remaining)
        report["evaluation"] = dict(status=result["status"], matches_completed=result["matches_completed"],
            report_sha256=_sha(output/"evaluation"/"report.json"), contract_digest=result["contract_digest"],
            origin_sha256=_sha(output/"session-origin.json"), groups=result["groups"])
        if result["status"] != "complete" or _sources()!=sources or time.monotonic()>=deadline:
            raise ValueError("evaluation_incomplete_or_session_drift")
        report.update(status="complete", reason="bounded_commander_session_finished")
    except Exception as exc:
        reason = str(exc) if type(exc) is ValueError and re.fullmatch(r"[a-z][a-z0-9_]{1,96}",str(exc)) else "session_effects_unknown"
        report.update(status="halted", reason=reason)
    save()
    report["wre_observation"] = lab._record_wre(output, dict(kind="commander_session_observation", mode=mode,
        status_at_observation=report["status"], calls_used=report["calls_used"], model_calls=report["model_calls"],
        fixture_responses=report["fixture_responses"], contract_digest=report["contract_digest"],
        policy_selected=False, production_promotion=False))
    try:
        _assert_plan(plan_path, plan_binding)
        if _sources()!=sources or time.monotonic()>=deadline:
            raise ValueError("session_final_source_or_wall_mismatch")
    except (ValueError,OSError,TypeError,KeyError):
        report.update(status="halted", reason="session_final_source_plan_or_wall_mismatch")
    save()
    return report
