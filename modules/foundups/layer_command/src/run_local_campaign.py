"""Run the existing campaign with managed PC models and no provider spending."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import uuid

from . import campaign
from .local_runtime import LocalRuntime, MODEL, BASE_URL
from modules.infrastructure.shared_utilities.lm_studio_native_transport import inspect_lm_studio_model, LMStudioResidencyState


def model_ready():
    state=inspect_lm_studio_model(MODEL,base_url=BASE_URL,api_token=os.environ.get("LM_API_TOKEN") or None,timeout=5)
    ready=(state.state is LMStudioResidencyState.RESIDENT or
           state.state is LMStudioResidencyState.INSTALLED_NOT_RESIDENT and state.total_resident_instances==0)
    if not ready:
        print(json.dumps(dict(status="waiting",reason="local_model_"+state.state.value,model=MODEL)))
    return ready


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--runtime-root", type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--history-runtime-root", type=Path)
    parser.add_argument("--warmup", type=Path)
    parser.add_argument("--retired-inputs", type=Path)
    parser.add_argument("--batches", type=int, default=4)
    parser.add_argument("--stop-after-batches", type=int)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--export-history", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.batches <= 8:
        parser.error("require 1..8 bounded batches")
    if args.status:
        print(json.dumps(campaign._report(campaign.load_campaign(args.output)), sort_keys=True))
        return 0
    runtime_root = args.runtime_root or args.output.with_name(args.output.name+"-runtime")
    if not args.resume:
        if not model_ready(): return 0  # No campaign/call slot created while the shared node is unavailable.
        extra = []
        if args.retired_inputs:
            packet=campaign._read_json(args.retired_inputs,limit=262144)
            if packet.get("seed_role") != "RETIRED_NEVER_REUSE":
                raise ValueError("retirement packet required")
            extra=packet["seeds"]
        campaign.create_campaign(args.output, caps=dict(max_batches=args.batches, max_calls=2*args.batches,
            wall_seconds=1800, train_seeds=8, validation_seeds=4, test_seeds=4, max_matches=4000),
            seed_namespace="local-game-"+uuid.uuid4().hex, history=args.history,
            runtime_root=args.history_runtime_root, warmup=args.warmup, local_only=True, additional_retired=extra)
    state = campaign.load_campaign(args.output)
    if state["contract"].get("local_only") is not True:
        raise ValueError("local CLI requires explicit local-only campaign")
    if state["status"] in {"complete", "halted"}:
        if args.export_history and state["status"]=="complete": campaign.export_history(args.output)
        print(json.dumps(campaign._report(state), sort_keys=True))
        return 0 if state["status"] == "complete" else 2
    if args.resume and not model_ready(): return 0
    runtime = LocalRuntime(campaign_root=runtime_root, max_calls=state["contract"]["caps"]["max_calls"],
        timeout_seconds=90, profile="policy_campaign", managed_load=True)
    report = campaign.run_campaign(args.output, runtime, max_batches=args.stop_after_batches, resume=args.resume)
    if args.export_history and report["status"]=="complete": campaign.export_history(args.output)
    print(json.dumps({key:report.get(key) for key in ("status", "stop_reason", "calls_used", "matches_completed",
        "accepted_batches", "tokens_used", "usd_used", "incumbent_digest")}, sort_keys=True))
    return 2 if report["status"] == "halted" else 0


if __name__ == "__main__":
    raise SystemExit(main())
