"""Run or resume the isolated native-model game campaign selected by 012."""
from __future__ import annotations

import argparse
from decimal import Decimal
import json
from pathlib import Path
import uuid

from . import campaign


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--status", action="store_true", help="read state without any runtime/model entry")
    parser.add_argument("--stop-after-batches", type=int, help="yield after this many batches in this invocation")
    parser.add_argument("--native-budget-usd", help="immutable native ledger ceiling; existing ledger value is reused")
    parser.add_argument("--native-max-calls", type=int, help="immutable native ledger call ceiling; existing value is reused")
    parser.add_argument("--runtime-root", type=Path, help="reuse an existing native ledger; requires validated parent history")
    parser.add_argument("--history", type=Path, help="validated development-only history export for a NEW lane")
    parser.add_argument("--warmup", type=Path, help="public scripted training_table.json; four measured behavior groups")
    parser.add_argument("--batches", type=int, help="new-lane batch cap, defaults to 3 with history or 8")
    parser.add_argument("--calls", type=int, help="new-lane ask cap, defaults to 6 with history or 16")
    parser.add_argument("--campaign-budget-usd", help="new-lane ceiling within the unchanged native ledger remainder")
    args = parser.parse_args(argv)
    if args.stop_after_batches is not None and not 1 <= args.stop_after_batches <= 8:
        parser.error("--stop-after-batches must be 1..8")
    if args.status:
        state = campaign.load_campaign(args.output)
        print(json.dumps({key: state.get(key) for key in (
            "status", "stop_reason", "calls_used", "matches_completed", "usd_used", "tokens_used")},
            sort_keys=True))
        return 0
    if args.resume and any(v is not None for v in (args.history,args.warmup,args.batches,args.calls,args.campaign_budget_usd)):
        parser.error("resume uses its frozen history/caps; omit new-lane options")
    state = campaign.load_campaign(args.output) if args.resume else None
    lineage = state["contract"]["parent_history"] if state else None
    runtime_root = campaign._path(args.runtime_root or args.output)
    if lineage and runtime_root != Path(lineage["runtime_root"]).resolve():
        parser.error("resume requires --runtime-root matching its parent ledger")
    reuse = args.history is not None or lineage is not None
    if args.runtime_root is not None and not reuse:
        parser.error("--runtime-root reuse requires validated history")
    if reuse:
        # Read only. NativeRuntime independently locks/revalidates/reserves at ask.
        ledger = campaign._read_json(runtime_root / "native-budget.json")
        native_calls, native_usd = ledger["contract"]["max_calls"], ledger["contract"]["max_usd"]
        if ((args.native_max_calls is not None and args.native_max_calls != native_calls)
                or (args.native_budget_usd is not None and Decimal(args.native_budget_usd) != Decimal(native_usd))):
            parser.error("existing native budget contract cannot be changed")
        remaining_usd = Decimal(native_usd)-Decimal(ledger["cumulative_usd"])-Decimal(ledger["reserved_usd"])
    else:
        native_calls = 24 if args.native_max_calls is None else args.native_max_calls
        native_usd = "1.00" if args.native_budget_usd is None else args.native_budget_usd
        remaining_usd = Decimal(native_usd)
    if not args.resume:
        caps = dict(max_batches=args.batches if args.batches is not None else (3 if reuse else 8),
                    max_calls=args.calls if args.calls is not None else min(6 if reuse else 16,native_calls),
                    max_usd=args.campaign_budget_usd or str(remaining_usd))
        if Decimal(caps["max_usd"]) > remaining_usd:
            parser.error("campaign ceiling exceeds remaining native ledger")
        campaign.create_campaign(args.output, caps=caps,
            seed_namespace="native-game-" + uuid.uuid4().hex,
            history=args.history,warmup=args.warmup,runtime_root=runtime_root if reuse else None)
    # The native class uses public Hermes in a confined existing runtime. It is
    # distinct from the production advisory/signed-WRE path, which stays intact.
    from .native_runtime import NativeRuntime
    runtime = NativeRuntime(campaign_root=runtime_root, max_calls=native_calls,max_usd=native_usd)
    report = campaign.run_campaign(args.output, runtime,
        max_batches=args.stop_after_batches, resume=args.resume)
    print(json.dumps({key: report.get(key) for key in (
        "status", "stop_reason", "calls_used", "matches_completed", "usd_used", "tokens_used",
        "accepted_batches", "incumbent_digest")}, sort_keys=True))
    return 2 if report["status"] == "halted" else 0


if __name__ == "__main__":
    raise SystemExit(main())
