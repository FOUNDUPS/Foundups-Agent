"""Run-local WRE observations, including explicitly marked historical backfills.

This is receipt projection only: no model entry, skill outcome, variation,
promotion, scheduler, admission or mutation of the source campaign checkpoint.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re

from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory
from . import experiment as lab

SKILL = "layer_command_native_campaign"
ROOT = Path(__file__).resolve().parents[4]
_HASH = re.compile(r"[0-9a-f]{64}\Z")
_GENERATION = re.compile(r"gen-[A-Za-z0-9._:-]{1,156}\Z")


def _read(path):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("campaign receipt too large")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=lab._unique_object,
                      parse_constant=lab._reject_constant)


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _count(value):
    if type(value) is not int or value < 0:
        raise ValueError("invalid campaign observation counter")
    return value


def _money(value):
    if type(value) not in (str,int,float):
        raise ValueError("invalid campaign observation amount")
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("invalid campaign observation amount") from exc
    if not amount.is_finite() or amount < 0:
        raise ValueError("invalid campaign observation amount")
    return amount


def _bound_state(path, supplied):
    state = _read(path / "checkpoint.json")
    if state.get("version") not in {"layer-command-campaign-1", "layer-command-campaign-2"}:
        raise ValueError("unsupported historical campaign")
    if (state.get("checkpoint_digest") != lab.digest({k:v for k,v in state.items() if k != "checkpoint_digest"})
            or state.get("contract_digest") != lab.digest(state["contract"])):
        raise ValueError("campaign observation binding mismatch")
    historical = supplied is None
    if not historical and supplied != state:
        raise ValueError("supplied observation differs from saved checkpoint")
    contract = state["contract"]
    source = path / "source-snapshot" if historical else Path(__file__).resolve().parent
    if historical and _read(source / "contract.json") != contract:
        raise ValueError("historical source contract mismatch")
    # Historical contracts own their exact source set, including older six-file sets.
    hashes = contract["source_hashes"]
    if type(hashes) is not dict or not hashes:
        raise ValueError("missing campaign source binding")
    for name, digest in hashes.items():
        if (type(name) is not str or Path(name).name != name or type(digest) is not str
                or not _HASH.fullmatch(digest) or _sha(source / name) != digest):
            raise ValueError("campaign observation source mismatch")
    provenance = dict(mode="BACKFILL" if historical else "LIVE_CHECKPOINT",
                      logged_during_trial=not historical, checkpoint_sha256=_sha(path / "checkpoint.json"),
                      archived_source_verified=historical)
    if historical:
        if state.get("pending_call") or state.get("inflight_match") or state.get("current"):
            raise ValueError("historical campaign is not a settled receipt")
        report = _read(path / "report.json")
        for key in ("version","contract_digest","status","stop_reason","calls_used","tokens_used",
                    "usd_used","matches_started","matches_completed","incumbent","provider_evidence"):
            if report.get(key) != state.get(key):
                raise ValueError("historical report/checkpoint mismatch")
        if (report.get("pending_effects") is not False or report.get("batches_completed") != len(state["batches"])
                or report.get("accepted_batches") != sum(b.get("accepted") is True for b in state["batches"])
                or report.get("incumbent_digest") != lab.digest(state["incumbent"])):
            raise ValueError("historical report summary mismatch")
        provenance["report_sha256"] = _sha(path / "report.json")
        if state["status"] == "ready":
            disposition = _read(path / "coordinator-disposition.json")
            if (disposition.get("status") != "superseded_settled_prefix"
                    or disposition.get("pending_effects") is not False
                    or any(disposition.get(k) != state[k] for k in ("calls_used","matches_completed"))
                    or disposition.get("batches_completed") != len(state["batches"])):
                raise ValueError("historical ready prefix lacks bound disposition")
            provenance.update(disposition="superseded_settled_prefix",
                              disposition_sha256=_sha(path / "coordinator-disposition.json"))
        elif state["status"] not in {"complete","halted"}:
            raise ValueError("unsupported historical disposition")
    return state, provenance


def persist_campaign_observation(path, state=None):
    """Validate before opening a run-local DB; None means historical BACKFILL.

    A supplied current state must equal its saved checkpoint and current source.
    Historical validation uses archived hashes, never current resume admission.
    Exceptions are explicit to callers; the future runner connection is fail-soft.
    """
    path = Path(path).resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError("campaign observation must remain outside the repository")
    saved, provenance = _bound_state(path,state)
    evidence = saved["provider_evidence"]
    if type(evidence) is not list or len(evidence) > 24:
        raise ValueError("invalid campaign provider observation")
    providers, measured, measured_complete = [], Decimal("0"), True
    for item in evidence:
        if type(item) is not dict:
            raise ValueError("invalid campaign provider record")
        ids = item.get("generation_ids", [])
        if type(ids) is not list or len(ids) > 3:
            raise ValueError("invalid campaign generation list")
        ids = [s for s in ids if type(s) is str and _GENERATION.fullmatch(s)]
        cost = item.get("measured_provider_cost_usd")
        amount = _money(cost) if cost is not None else None
        measured_complete = measured_complete and amount is not None
        if amount is not None:
            measured += amount
        providers.append(dict(generation_ids=ids, measured_provider_cost_usd=str(amount) if amount is not None else None,
                              ledger_debit_usd=str(_money(item["cost_usd"])) if "cost_usd" in item else None))
    payload = dict(schema="layer-command-campaign-observation-1", provenance=provenance,
                   source_contract_digest=saved["contract_digest"], source_hashes=saved["contract"]["source_hashes"],
                   checkpoint_digest=saved["checkpoint_digest"], status=saved["status"],
                   counters={k:_count(saved[k]) for k in ("calls_used","tokens_used","matches_started","matches_completed")},
                   batches_completed=len(saved["batches"]), local_accepted=sum(b.get("accepted") is True for b in saved["batches"]),
                   incumbent_digest=lab.digest(saved["incumbent"]), ledger_debit_usd=str(_money(saved["usd_used"])),
                   measured_provider_cost_usd=str(measured) if measured_complete else None,
                   provider_observations=providers, production_promotion=False, trained_weights=False,
                   skill_outcome_write=False, variation_write=False, shared_memory_write=False)
    event_id = "lc_campaign_" + lab.digest(payload)
    db = path / "pattern_memory.db"
    if db.resolve().parent != path:
        raise ValueError("campaign memory must be run-local")
    memory = PatternMemory(db_path=db)
    try:
        history = memory.get_evolution_history(SKILL)
        exists = any(row["event_id"] == event_id for row in history)
        if not exists:
            memory.record_learning_event(event_id=event_id,skill_name=SKILL,event_type="research_observation",
                description=json.dumps(payload,sort_keys=True,allow_nan=False),continuity_id=saved["contract_digest"])
    finally:
        memory.close()
    return dict(ok=True,owner="WRE PatternMemory.record_learning_event",event_id=event_id,
                path=str(db),mode=provenance["mode"],already_recorded=exists,
                production_promotion=False,skill_outcome_write=False,variation_write=False)
