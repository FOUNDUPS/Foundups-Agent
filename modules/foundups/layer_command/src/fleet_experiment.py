"""Record a local, verified Fleet Lab comparison through WRE research memory."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from . import experiment as lab, replay_export

MODULE = Path(__file__).resolve().parents[1]
REPO = MODULE.parents[2]
PROBE = """
import { runPlan, verify, metrics } from './frontend/fleet/sim.mjs';
const baseline = runPlan('survey');
const candidate = runPlan('clinic');
if (!verify(baseline) || !verify(candidate)) throw new Error('Fleet replay mismatch');
process.stdout.write(JSON.stringify({
  baseline, candidate, before: metrics(baseline), after: metrics(candidate)
}));
"""


def run(output):
    output = Path(output).resolve()
    if output.is_relative_to(REPO) or output.exists():
        raise ValueError("Use a new output directory outside the repository")
    sources = (MODULE / "frontend/fleet/sim.mjs", Path(__file__), Path(lab.__file__))

    def source_hashes():
        return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sources}

    pinned = source_hashes()
    result = subprocess.run(
        ["node", "--input-type=module", "-e", PROBE], cwd=MODULE,
        capture_output=True, text=True, encoding="utf-8", timeout=15, check=True,
    )
    comparison = json.loads(result.stdout)
    if source_hashes() != pinned:
        raise ValueError("Fleet experiment source changed")
    before, after = comparison["before"], comparison["after"]
    preferred = (
        before["completed"] == after["completed"] == 3
        and after["energyUsed"] <= before["energyUsed"]
        and after["clinic"] < before["clinic"]
    )
    report = {
        "kind": "fleet_dispatch_fixture",
        "simulator": comparison["baseline"]["version"],
        "source_hashes": pinned,
        "changed_field": "priority",
        "objective": "Earlier clinic delivery with all jobs complete and no extra energy",
        "baseline": before,
        "candidate": after,
        "preferred_for_fixture": "clinic" if preferred else "survey",
        "verified_replays": 2,
        "model_calls": 0,
        "production_promotion": False,
    }
    output.mkdir(parents=True, exist_ok=False)
    for name in ("baseline", "candidate"):
        replay_export._write(output / f"{name}.json", comparison[name])
    report["wre_observation"] = lab._record_wre(output, report)
    replay_export._write(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
