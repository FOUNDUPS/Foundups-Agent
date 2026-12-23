# -*- coding: utf-8 -*-
"""
WRE ROC Auto-Researcher Orchestrator (WSP 48)
Slice Name: WRE_AUTORESEARCH_GIT_RUNNER_CONTRACT_PHASE1

Implements the contract and dry-run loop interface for the ROC auto-researcher.
This is a governed contract boundary under WSP 97 (Truth Boundaries).
All direct git operations and shell execution (subprocess/os.system) are banned
and replaced by an injected mockable Git runner interface.

================================================================================
KARPATHY AUTORESEARCH ARCHITECTURE REFERENCE (DOCUMENTATION)
================================================================================
The Auto-Researcher pattern (originally designed by Andrej Karpathy) uses an
autonomous edit-evaluate-commit/rollback loop:
1. Instruction Agenda (program.md): Guidelines for the LLM agent.
2. Immutable Oracle (prepare.py): Oracle code defining data, validation, and scoring.
3. Mutable Target (train.py): Target script modified by the AI agent.
4. Git Memory: Reverting (rollback) when validation metrics degrade, and committing
   (git commit) when validation metrics improve.

In this governed WRE implementation, the live workspace cannot be directly modified
by the agent. All operations flow through a dry-run command generator contract.
================================================================================
"""

import abc
import sys
import json
import argparse
import random
import time
import tempfile
import difflib
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Add repo root to sys.path
REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from modules.infrastructure.shared_utilities.ai_engine_singletons import get_qwen_engine
from modules.infrastructure.wre_core.src.wre_research_evaluator import (
    evaluate_target,
    load_target_config_from_source,
    snapshot_cost_catalog,
    snapshot_comparison_basis,
)


class IGitRunner(abc.ABC):
    """
    Abstract interface for Git operations inside the Auto-Researcher.
    Ensures clear separation of authority and guards against direct shell execution.
    """

    @abc.abstractmethod
    def restore(self, path: Path, fallback_code: str) -> Dict:
        """Rollback modifications to the target file."""
        pass

    @abc.abstractmethod
    def commit(self, path: Path, iteration: int, metrics: Dict) -> Dict:
        """Commit progress of the optimized target file."""
        pass

    @abc.abstractmethod
    def diff(self, original_code: str, proposed_code: str, filename: str) -> str:
        """Generate a clean unified diff between two code strings."""
        pass


class DryRunGitRunner(IGitRunner):
    """
    Default safe dry-run/fake runner that performs no live repository mutation.
    Returns planned operations only.
    
    Any future real/live runner must require:
      - signed work authority
      - fresh permission snapshot
      - signed receipt chain
      - VALVE_OPEN_WORKTREE_CREATE
      - isolated absolute worktree outside main
      - no protected branch
      - scoped allowed paths
      - cleanup/rollback plan
      - no merge authority
    """

    def __init__(self):
        self.planned_operations: List[Dict] = []

    def restore(self, path: Path, fallback_code: str) -> Dict:
        digest = hashlib.sha256(fallback_code.encode("utf-8")).hexdigest()
        op = {
            "operation": "restore",
            "relative_path": path.name,
            "path_digest": digest,
            "no_execution_performed": True
        }
        self.planned_operations.append(op)
        return op

    def commit(self, path: Path, iteration: int, metrics: Dict) -> Dict:
        # Non-dry-run live commits from the researcher are prohibited
        raise NotImplementedError("SPECIFIED_NOT_IMPLEMENTED")

    def diff(self, original_code: str, proposed_code: str, filename: str) -> str:
        original_lines = original_code.splitlines(keepends=True)
        proposed_lines = proposed_code.splitlines(keepends=True)
        diff = difflib.unified_diff(
            original_lines, proposed_lines, fromfile=f"a/{filename}", tofile=f"b/{filename}"
        )
        return "".join(diff)


class WREAutoResearcher:
    """
    Orchestrates the autonomous ROC optimization loop using an injected IGitRunner.
    """

    @staticmethod
    def review_studio_repair_route(ticket, directed):
        """Describe the observed repair and ask the existing gateway for evaluation candidates."""
        from modules.ai_intelligence.ai_gateway.src.model_intelligence_catalog import build_canonical_model_catalog
        from modules.ai_intelligence.ai_gateway.src.model_intelligence_selection import ModelTaskRequirements, select_models_for_task
        from modules.infrastructure.wre_core.src.repair_operation_contract import RepairOperationState

        job = directed.job
        route = {
            "ticket_id": ticket, "improvement_job_id": job.job_id,
            "repair_state": RepairOperationState.OBSERVED.value, "direction": directed.direction.value,
            "ready_to_advance": directed.ready_to_advance, "dry_run": job.dry_run,
            "next_required_evidence": "failure_reproduction", "builder_run_receipt": None,
            "independent_verifier_receipt": None, "retained_repair_receipt": None,
        }
        # Selection is for an isolated evaluation only. The worker's own
        # benchmark and independent verifier decide whether the repair earned credit.
        catalog = build_canonical_model_catalog()
        candidates = {}
        for family in ("local_code", "coding"):
            selected = select_models_for_task(catalog, ModelTaskRequirements(task_family=family))
            candidates[family] = {"decision": selected.decision.value,
                                  "model_ids": list(selected.selected_model_ids),
                                  "selection_receipt_id": selected.receipt_id,
                                  "purpose": selected.requirements.purpose.value}
        route["evaluation_candidates"] = candidates
        route["catalog_snapshot_id"] = catalog.snapshot_id
        return route

    @staticmethod
    def review_studio_history(observation, earlier_tasks):
        """Compare local DAE episodes on the same browser, channel, step and cause."""
        from modules.communication.livechat.src.studio_stall import validate_stall

        if validate_stall(observation) is None:
            raise ValueError("invalid_studio_review_observation")
        keys = ("browser", "channel", "phase", "reason", "outcome")
        related = []
        for task in earlier_tasks:
            previous = validate_stall(task.get("observation")) if isinstance(task, dict) else None
            if (previous and previous["observed_at"] < observation["observed_at"]
                    and all(previous[key] == observation[key] for key in keys)
                    and isinstance(task.get("ticket_id"), str)):
                related.append((previous["observed_at"], task["ticket_id"]))
        submitted, verified = observation["submitted"], observation["verified"]
        outstanding = None if submitted is None or verified is None else max(0, submitted - verified)
        return {"prior_matching_episodes": len(related), "last_related_ticket": max(related)[1] if related else None,
                "unverified_submission_lower_bound": outstanding, "repair_verified": False}

    def __init__(
        self,
        target_path: Path,
        program_path: Path,
        max_iterations: int = 5,
        dry_run: bool = True,
        runner: Optional[IGitRunner] = None,
        results_dir: Optional[Path] = None,
    ):
        if type(max_iterations) is not int or max_iterations < 0:
            raise ValueError("max_iterations must be a non-negative integer")
        self.target_path = Path(target_path)
        self.program_path = Path(program_path)
        self.max_iterations = max_iterations
        self.dry_run = dry_run
        
        # Use DryRunGitRunner by default
        self.runner = runner or DryRunGitRunner()

        # Enforce fail-closed check
        if self.dry_run is not True:
            raise NotImplementedError("SPECIFIED_NOT_IMPLEMENTED")

        # Initialize original content (Read-Only template)
        self.original_code = self.target_path.read_text(encoding="utf-8")

        # Load program instructions
        self.program_instructions = self.program_path.read_text(encoding="utf-8")

        # Each instance owns its scratch and log, even with the same parent.
        self.results_dir = _isolated_run_directory(results_dir)
        self.working_target_path = self.results_dir / "target" / self.target_path.name
        self.working_target_path.parent.mkdir()

        # Prepare scratch from the captured text, without rereading a live source.
        self.working_target_path.write_text(self.original_code, encoding="utf-8")

        self.results_path = self.results_dir / "results.tsv"
        self._init_results_file()
        print(f"[AUTO-RESEARCHER] Results: {self.results_path}")

        # Attempt to load LLM engine
        self.llm = get_qwen_engine()
        if self.llm:
            print(f"[AUTO-RESEARCHER] Initialized with Qwen/Gemma backend: {self.llm.backend_name}")
        else:
            print("[AUTO-RESEARCHER] No LLM engine available. Falling back to heuristic optimizer.")

    def _init_results_file(self):
        """Create results.tsv log file with headers if it does not exist."""
        if not self.results_path.exists():
            headers = "timestamp\titeration\tstatus\tfitness\troc_ratio\tmonthly_margin\tinfo\n"
            self.results_path.write_text(headers, encoding="utf-8")

    def _log_to_tsv(self, iteration: int, status: str, metrics: Dict, info: str = ""):
        """Log iteration results in a TSV format in the isolated directory."""
        timestamp = int(time.time())
        values = (metrics.get("fitness"), metrics.get("roc_ratio"), metrics.get("monthly_margin_usd"))
        numbers = "\t".join(
            "" if value is None else format(value, spec)
            for value, spec in zip(values, (".6f", ".6f", ".2f"))
        )
        safe_info = _sanitize_tsv_field(info)
        row = f"{timestamp}\t{iteration}\t{status}\t{numbers}\t{safe_info}\n"
        with open(self.results_path, "a", encoding="utf-8") as f:
            f.write(row)

    def run(self) -> Dict:
        """Persist this invocation's terminal evidence after scratch cleanup."""
        return _run_with_report(self)

    def _run_loop(self, report: Dict, baseline_code: str):
        """Evaluate proposals only after a valid baseline has been established."""
        requested = report["attempts_requested"]
        if type(requested) is not int or requested < 0:
            raise ValueError("max_iterations must be a non-negative integer")
        print(f"[AUTO-RESEARCHER] Starting research loop (max_iterations={requested}, dry_run={self.dry_run})")
        baseline_metrics, evaluation_context = _evaluate_baseline(self, report)

        best_code = baseline_code
        best_metrics = report["optimized"] = baseline_metrics
        history = report["history"]

        for iteration in range(1, requested + 1):
            print(f"\n--- Iteration {iteration}/{requested} ---")
            
            report["phase"] = "proposal"
            report["attempts_started"] += 1
            proposed_code = _propose_for_report(self, report, iteration, best_code, best_metrics, history)
            if not proposed_code:
                print("[WARNING] Could not generate new proposal. Skipping.")
                self._log_to_tsv(iteration, "no_proposal", {}, "No proposal generated")
                history.append({"iteration": iteration, "status": "no_proposal"})
                continue

            report["phase"] = "candidate_preparation"
            _prepare_proposal(self, report, iteration, proposed_code)

            # Calculate and display diff using injected runner
            diff_text = self.runner.diff(best_code, proposed_code, self.target_path.name)
            print("[DIFF OF PROPOSAL]:")
            print(diff_text)

            try:
                report["phase"] = "evaluation"
                report["candidate_evaluations"] += 1
                metrics = evaluate_target(self.working_target_path, **evaluation_context)
                print(f"[EVALUATION] Fitness: {metrics.get('fitness'):.4f} (ROC: {metrics.get('roc_ratio'):.4f})")

                # If error in evaluation
                if "error" in metrics:
                    print(f"[REJECTED] Validation failed: {metrics['error']}. Rolling back.")
                    self._rollback(best_code)
                    self._log_to_tsv(iteration, "failed_validation", metrics, metrics["error"])
                    history.append({"iteration": iteration, "status": "failed_validation", "error": metrics["error"]})
                    continue

                # 4. Compare and commit/rollback
                if metrics["fitness"] > best_metrics["fitness"]:
                    print(f"[ACCEPTED] Fitness improved: {best_metrics['fitness']:.4f} -> {metrics['fitness']:.4f}")
                    self._commit(iteration, metrics)
                    self._log_to_tsv(iteration, "accepted", metrics, f"Improved from {best_metrics['fitness']:.4f}")
                    best_code = proposed_code
                    best_metrics = report["optimized"] = metrics
                    history.append({
                        "iteration": iteration,
                        "status": "accepted",
                        "fitness": metrics["fitness"],
                        "roc_ratio": metrics["roc_ratio"],
                    })
                else:
                    print(f"[REJECTED] Fitness did not improve. Rolling back.")
                    self._rollback(best_code)
                    self._log_to_tsv(iteration, "rejected", metrics, "No improvement")
                    history.append({
                        "iteration": iteration,
                        "status": "rejected",
                        "fitness": metrics["fitness"],
                        "roc_ratio": metrics["roc_ratio"],
                    })

            except Exception as eval_err:
                print(f"[REJECTED] Evaluation crashed: {eval_err}. Rolling back.")
                self._rollback(best_code)
                self._log_to_tsv(iteration, "crashed", {}, str(eval_err))
                history.append({"iteration": iteration, "status": "crashed", "error": str(eval_err)})

    def _rollback(self, fallback_code: str):
        """Rollback modifications using injected Git runner and restore file state."""
        try:
            self.runner.restore(self.working_target_path, fallback_code)
        finally:
            # A runner/receipt failure must not skip local scratch restoration.
            # Write failures still propagate; cleanup is never silently certified.
            self.working_target_path.write_text(fallback_code, encoding="utf-8")

    def _commit(self, iteration: int, metrics: Dict):
        """Record a planned commit only; Phase 1 never delegates live commits."""
        _require_dry_run(self)
        if hasattr(self.runner, "planned_operations"):
            code = self.working_target_path.read_text(encoding="utf-8")
            digest = hashlib.sha256(code.encode("utf-8")).hexdigest()
            op = {
                "operation": "commit",
                "relative_path": self.target_path.name,
                "path_digest": digest,
                "iteration": iteration,
                "metrics": {
                    "fitness": metrics.get("fitness", 0.0),
                    "roc_ratio": metrics.get("roc_ratio", 0.0)
                },
                "no_execution_performed": True
            }
            self.runner.planned_operations.append(op)

    def _propose_change(self, current_code: str, current_metrics: Dict, history: List[Dict]) -> Optional[str]:
        """Propose the next iteration of code."""
        if self.llm:
            return self._propose_via_llm(current_code, current_metrics, history)
        else:
            return self._propose_via_heuristic(current_code)

    def _propose_via_llm(self, current_code: str, current_metrics: Dict, history: List[Dict]) -> Optional[str]:
        """Ask the LLM to propose optimizations."""
        return _propose_llm(self, current_code, current_metrics, history)

    def _propose_via_heuristic(self, current_code: str) -> Optional[str]:
        """Perturb values slightly to simulate heuristic optimization."""
        try:
            alloc, multipliers = load_target_config_from_source(current_code)
            if not alloc or not multipliers:
                raise ValueError("missing target configuration constants")

            # Random perturbation of allocation (maintain sum = 1.0)
            keys = list(alloc.keys())
            if len(keys) >= 2:
                k1, k2 = random.sample(keys, 2)
                shift = round(random.uniform(0.01, 0.05), 3)
                if alloc[k1] > shift:
                    alloc[k1] = round(alloc[k1] - shift, 3)
                    alloc[k2] = round(alloc[k2] + shift, 3)

            # Random perturbation of multipliers (bound to [1.0, 5.0])
            for k in multipliers.keys():
                change = round(random.uniform(-0.3, 0.3), 2)
                multipliers[k] = round(max(1.0, min(5.0, multipliers[k] + change)), 2)

            # Generate python code string
            new_code = f"""# -*- coding: utf-8 -*-
# Generated by WRE ROC Auto-Researcher heuristic perturbation.

AGENT_ALLOCATION = {repr(alloc)}

AGENT_PREMIUM_MULTIPLIERS = {repr(multipliers)}
"""
            return new_code

        except Exception as e:
            print(f"[HEURISTIC ERROR] Perturbation failed: {e}")
            return None

    def _parse_python_block(self, text: str) -> str:
        """Parse raw LLM response, returning only the python block."""
        # Remove code fence formatting if present
        lines = text.strip().split("\n")
        parsed_lines = []
        in_code_block = False

        for line in lines:
            if line.startswith("```"):
                in_code_block = not in_code_block
                continue
            # Accumulate lines
            if in_code_block or not line.startswith("```"):
                parsed_lines.append(line)

        return "\n".join(parsed_lines)


def _propose_llm(researcher: WREAutoResearcher, current_code: str, current_metrics: Dict, history: List[Dict]) -> Optional[str]:
    """Render once; identify the local attempted-call input, not a provider receipt."""
    history_summary = ""
    for h in history[-3:]:  # Last 3 attempts for context
        status = h.get("status")
        fit = h.get("fitness", 0.0)
        roc = h.get("roc_ratio", 0.0)
        err = f" (Error: {h['error']})" if "error" in h else ""
        history_summary += f"- Iteration {h['iteration']}: status={status}, fitness={fit:.4f}, ROC={roc:.4f}{err}\n"

    instructions = str.__str__(f"{researcher.program_instructions}")
    prompt = f"""{instructions}

### CURRENT CONFIGURATION CODE:
```python
{current_code}
```

### CURRENT PERFORMANCE METRICS:
- Fitness score: {current_metrics.get('fitness'):.4f}
- ROC Ratio: {current_metrics.get('roc_ratio'):.4f}
- Is ROI Sustainable: {current_metrics.get('is_roi_sustainable')}
- Monthly Margin: ${current_metrics.get('monthly_margin_usd', 0.0):,.2f}

### HISTORY OF RECENT ATTEMPTS:
{history_summary or "No previous attempts yet."}

### TASK:
Optimize the `AGENT_ALLOCATION` and `AGENT_PREMIUM_MULTIPLIERS` in `wre_research_target.py` to achieve a higher fitness score.
You must output ONLY valid Python source containing the two literal dictionaries.
Do not include imports, function calls, file access, network access, shell access,
markdown formatting, or explanations.
"""

    try:
        generate = researcher.llm.generate_response
        _record_program_input(researcher, instructions)
        response = generate(prompt, max_tokens=1024)
        return researcher._parse_python_block(response)
    except Exception as e:
        print(f"[LLM ERROR] Prompt generation failed: {e}")
        return None


def _propose_for_report(researcher: WREAutoResearcher, report: Dict, iteration: int,
                        code: str, metrics: Dict, history: List[Dict]):
    """Scope diagnostic collection without changing three-argument callbacks."""
    absent = object()
    previous = getattr(researcher, "_program_input_context", absent)
    researcher._program_input_context = (report["program_inputs"], iteration)
    try:
        return _propose_dry_run(researcher, code, metrics, history)
    finally:
        if previous is absent:
            del researcher._program_input_context
        else:
            researcher._program_input_context = previous


def _record_program_input(researcher: WREAutoResearcher, instructions: str):
    """Encoding diagnostics cannot suppress an otherwise possible backend call."""
    context = getattr(researcher, "_program_input_context", None)
    if context is None:
        return
    records, iteration = context
    digest, error = None, None
    try:
        digest = hashlib.sha256(str.encode(instructions, "utf-8")).hexdigest()
    except UnicodeEncodeError:
        error = "UnicodeEncodeError"
    records.append({"iteration": iteration, "call_ordinal": len(records) + 1,
                    "program_input_sha256": digest, "identity_error": error})


def _prepare_proposal(researcher: WREAutoResearcher, report: Dict, iteration: int, proposed_code: str):
    """Record returned text before preparation can fail; this is not authority."""
    if not isinstance(proposed_code, str):
        raise TypeError("proposal must be str")
    digest = hashlib.sha256(str.encode(proposed_code, "utf-8")).hexdigest()
    report["proposal_inputs"].append({"iteration": iteration, "proposal_input_sha256": digest})
    researcher.working_target_path.write_text(proposed_code, encoding="utf-8")


def _require_dry_run(researcher: WREAutoResearcher):
    """A mutable flag cannot supply the unimplemented live-mode authority."""
    if researcher.dry_run is not True:
        raise NotImplementedError("SPECIFIED_NOT_IMPLEMENTED")


def _propose_dry_run(researcher: WREAutoResearcher, code: str, metrics: Dict, history: List[Dict]):
    """Validate mode around the backend callback before consuming a proposal."""
    _require_dry_run(researcher)
    proposed = researcher._propose_change(code, metrics, history)
    _require_dry_run(researcher)
    return proposed


def _evaluate_baseline(researcher: WREAutoResearcher, report: Dict):
    """Capture invocation costs and the profile guard before baseline evaluation."""
    report["phase"] = "cost_capture"
    context = {"cost_catalog": snapshot_cost_catalog()}
    report["phase"] = "comparison_capture"
    context["comparison_basis"] = snapshot_comparison_basis()
    report["phase"] = "baseline"
    report["baseline_evaluations"] += 1
    metrics = report["baseline"] = evaluate_target(researcher.working_target_path, **context)
    if "error" in metrics:
        researcher._log_to_tsv(0, "failed_baseline", metrics, metrics["error"])
        raise ValueError(f"Baseline validation failed: {metrics['error']}")
    print(f"[BASELINE] Fitness: {metrics.get('fitness'):.4f} (ROC: {metrics.get('roc_ratio'):.4f})")
    researcher._log_to_tsv(0, "baseline", metrics, "Initial baseline parameters")
    return metrics, context


def _new_run_report(researcher: WREAutoResearcher, baseline_code: str) -> Dict:
    """Reserve an invocation namespace; absence of report.json means incomplete."""
    directory = Path(tempfile.mkdtemp(prefix="invocation-", dir=researcher.results_dir))
    requested = researcher.max_iterations
    return {
        "schema": "wre_auto_research_report.v1", "invocation_id": directory.name,
        "report_path": str(directory / "report.json"), "status": "incomplete",
        "dry_run": researcher.dry_run is True, "phase": "preflight", "stop_reason": None,
        "attempts_requested": requested if type(requested) is int and requested >= 0 else None,
        "attempts_started": 0, "baseline_evaluations": 0, "candidate_evaluations": 0,
        "baseline": None, "optimized": None, "history": [], "proposal_inputs": [],
        "program_inputs": [],
        "baseline_input_sha256": hashlib.sha256(baseline_code.encode("utf-8")).hexdigest(),
        "failure": None, "cleanup_failure": None, "cleanup": "not_performed",
        "independently_verified": None, "retained_improvements": None, "resource_usage": None,
        "rsi_measurements": None,
    }


def _run_with_report(researcher: WREAutoResearcher) -> Dict:
    """Preserve ordinary exception chaining and publish only after cleanup settles."""
    report = None
    baseline_code = researcher.original_code
    try:
        try:
            report = _new_run_report(researcher, baseline_code)
            _require_dry_run(researcher)
            report["phase"] = "baseline_preparation"
            researcher.working_target_path.write_text(baseline_code, encoding="utf-8")
            researcher._run_loop(report, baseline_code)
            _require_dry_run(researcher)
        except BaseException as error:
            if report is not None:
                report["failure"] = {"type": type(error).__name__, "phase": report["phase"]}
            raise
        finally:
            try:
                researcher._rollback(baseline_code)
                if report is not None:
                    report["cleanup"] = "restored"
                print("\n[SAFETY] Scratch restored to original baseline.")
            except BaseException as error:
                if report is not None:
                    report["cleanup_failure"] = {"type": type(error).__name__}
                    if report["cleanup"] != "restored":
                        report["cleanup"] = "failed"
                raise
    except BaseException as error:
        if report is not None:
            report["status"] = "aborted"
            report["stop_reason"] = "interrupted" if isinstance(error, (KeyboardInterrupt, SystemExit)) else "error"
            _write_run_report(_summarize_run(report))
        raise
    report["status"], report["stop_reason"] = "completed", "attempt_limit"
    return _write_run_report(_summarize_run(report))


def _write_run_report(report: Dict) -> Dict:
    """Publish complete JSON via a same-directory replacement; errors propagate."""
    destination = Path(report["report_path"])
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(destination)
    return report


def _summarize_run(report: Dict) -> Dict:
    """Distinguish started work from recorded outcomes, including aborted calls."""
    baseline, best, history = report["baseline"], report["optimized"], report["history"]
    statuses = ("no_proposal", "accepted", "rejected", "failed_validation", "crashed")
    counts = {status: sum(row["status"] == status for row in history) for status in statuses}
    report.update(
        improvement=best["fitness"] - baseline["fitness"] if best is not None else None,
        iterations_run=report["attempts_started"], attempts_finished=len(history),
        outcome_counts=counts,
    )
    report["rsi_measurements"] = _build_rsi_measurements(report)
    return report


def _build_rsi_measurements(report: Dict) -> Dict:
    """Emit the minimal RSI measurement bundle used by WRE diagnostics.

    The current AutoResearcher evaluator is execution feedback: it runs a bounded
    simulator/benchmark-like check over a candidate. It is not a formal verifier,
    an independent learned judge, a held-out evaluator, or human research judgment.
    The bundle records that truth instead of promoting a fitness delta into an RSI
    completion claim.
    """
    baseline = report.get("baseline")
    best = report.get("optimized")
    baseline_fitness = baseline.get("fitness") if isinstance(baseline, dict) else None
    best_fitness = best.get("fitness") if isinstance(best, dict) else None
    absolute_gain = (
        best_fitness - baseline_fitness
        if type(baseline_fitness) in (int, float) and type(best_fitness) in (int, float)
        else None
    )
    relative_gain = (
        absolute_gain / abs(baseline_fitness)
        if type(absolute_gain) in (int, float)
        and type(baseline_fitness) in (int, float)
        and baseline_fitness != 0
        else None
    )
    counts = report.get("outcome_counts") or {}
    return {
        "schema": "wre_rsi_measurements.v1",
        "verification_signal_class": "execution_feedback",
        "verification_hierarchy_weak_to_strong": [
            "intrinsic_signal",
            "learned_judge",
            "execution_feedback",
            "formal_verifier",
        ],
        "research_direction_judgment": "human_not_substituted",
        "verification_signal_independent": False,
        "held_out_evaluation": False,
        "baseline_fitness": baseline_fitness,
        "best_fitness": best_fitness,
        "absolute_gain": absolute_gain,
        "relative_gain": relative_gain,
        "candidate_evaluations": report.get("candidate_evaluations"),
        "accepted_candidates": counts.get("accepted", 0),
        "rejected_candidates": counts.get("rejected", 0),
        "invalid_candidates": counts.get("failed_validation", 0),
        "crashed_candidates": counts.get("crashed", 0),
        "no_proposal_attempts": counts.get("no_proposal", 0),
        "independently_verified": report.get("independently_verified"),
        "retained_improvements": report.get("retained_improvements"),
        "resource_usage": report.get("resource_usage"),
        "activation_rollback_verified": None,
        "successive_generation_gain": None,
        "production_rsi_eligible": False,
    }


def _isolated_run_directory(results_dir: Optional[Path]) -> Path:
    """Allocate a unique run under a validated output parent, before any copy."""

    parent = (
        Path(results_dir) if results_dir
        else Path(tempfile.gettempdir()) / "wre_autoresearch_runs"
    ).resolve()
    repo = REPO_ROOT.resolve()
    if parent == repo or repo in parent.parents:
        raise PermissionError(
            "WSP_97 violation: Writing to target file under REPO_ROOT is strictly prohibited."
        )
    parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="run-", dir=parent))


def _sanitize_tsv_field(value: object) -> str:
    """Keep one TSV event per row, even when an error string contains control chars."""

    return str(value).replace("\t", " ").replace("\r", " ").replace("\n", " ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WRE ROC Auto-Researcher CLI")
    parser.add_argument("--iterations", type=int, default=5, help="Max iterations for optimization")
    parser.add_argument("--commit", action="store_true", help="Prohibited in Phase 1 (Raises SPECIFIED_NOT_IMPLEMENTED)")
    args = parser.parse_args()

    src_dir = Path(__file__).parent
    target_file = src_dir / "wre_research_target.py"
    program_file = src_dir / "wre_research_program.md"

    # In CLI mode, always default to DryRunGitRunner
    runner = DryRunGitRunner()

    researcher = WREAutoResearcher(
        target_path=target_file,
        program_path=program_file,
        max_iterations=args.iterations,
        dry_run=not args.commit,
        runner=runner,
    )
    researcher.run()
