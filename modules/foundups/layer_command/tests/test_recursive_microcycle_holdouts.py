"""Independent offline acceptance: real games/WRE, explicit synthetic role text.

No runtime construction, providers, native budget writes or production effects.
Only parent/prior input setup is shared with author tests; assertions below join
the actual emitted evidence and inject independent durable-effect boundaries.
"""
import copy
import hashlib
import json
import sqlite3
import sys
from types import SimpleNamespace

import pytest

from modules.foundups.layer_command.src import arena
from modules.foundups.layer_command.src import recursive_microcycle as micro
from modules.foundups.layer_command.tests.test_feedback_plan import inputs


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def responses(policy, actions=("observe", "baseline")):
    result = []
    for action in actions:
        candidate = copy.deepcopy(policy)
        candidate["scout_action"] = action
        result.append({"strategy": json.dumps({"scout_action": action,
            "hypothesis": "Test one scout decision; measured referee fitness decides the result."}),
            "commander": json.dumps({"policy": candidate,
                "reflection": "Only the scout mode changes. This fixture makes no outcome claim."})})
    return result


@pytest.fixture(autouse=True)
def forbid_native_construction(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Offline holdout must not construct a native runtime")
    monkeypatch.setattr(micro.NativeRuntime, "__init__", forbidden)


def run(path, parent, prior, fixtures, suites, **kwargs):
    return micro.run(path, None, parent, prior, suites, cycles=len(fixtures),
        wall_seconds=120, mode="OFFLINE_FIXTURE", offline_responses=fixtures, **kwargs)


def event_rows(path):
    with sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True) as conn:
        conn.row_factory = sqlite3.Row
        events = [dict(row) for row in conn.execute("SELECT * FROM learning_events")]
        counts = {name: conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
                  for name in ("skill_outcomes", "skill_variations")}
    return events, counts


def test_two_real_cycles_loss_continues_and_second_consumes_first_wre(tmp_path, monkeypatch):
    parent, prior, policy = inputs(tmp_path)
    output = tmp_path / "loop"
    fixtures = responses(policy)
    result = run(output, parent, prior, fixtures, [[95601], [95602]])
    assert result["status"] == "complete", result
    assert result["next_cycle"] == 2 and result["pending"] is None
    assert result["policy_promoted"] is False
    events, counts = event_rows(output / "pattern_memory.db")
    assert len(events) == 2 and counts == {"skill_outcomes": 0, "skill_variations": 0}
    payloads = {row["event_id"]: json.loads(row["description"]) for row in events}
    assert all(row["event_type"] == "research_observation" for row in events)
    first = read(output / "cycle-001/result.json")
    second = read(output / "cycle-002/result.json")
    assert first["classification"] == "LOSS" and first["gain"] < 0
    assert first["retained_research_candidate"] is False
    context = read(output / "cycle-002/strategy-context.json")
    assert second["memory_event_ids_consumed"] == context["memory_event_ids"]
    assert len(context["memory_event_ids"]) == 1
    assert payloads[context["memory_event_ids"][0]] == first
    assert context["prior_loop_observations"] == [{key: first[key] for key in
        ("scout_action", "gain", "classification", "policy_digest")}]
    prompt = (output / "cycle-002/strategy-prompt.txt").read_text(encoding="ascii")
    assert '"classification":"LOSS"' in prompt
    for hidden in context["memory_event_ids"] + [str(tmp_path), "95601", "95602"]:
        assert hidden not in prompt
    for number, expected in ((1, "observe"), (2, "baseline")):
        folder = output / f"cycle-{number:03d}"
        cycle = read(folder / "result.json")
        evaluation = read(folder / "session/evaluation/report.json")
        metrics = {row["id"]: row["fitness"] for row in evaluation["profiles"]}
        assert cycle["gain"] == metrics["agent-a"] - metrics["legacy-initial"]
        assert cycle["matches_completed"] == evaluation["matches_completed"] == 16
        proposal = read(folder / "session/proposals/agent-a.txt")["policy"]
        assert proposal == dict(policy, scout_action=expected)
        replays = list((folder / "session/evaluation/replays").glob("*.json"))
        assert len(replays) == 16
        for replay_path in replays:
            record = read(replay_path)
            final = arena.replay(record)
            assert final["ended"] is True
            assert arena.export_replay(final) == record
    before = hashes(output)
    monkeypatch.setattr(micro, "_route", lambda *args: pytest.fail("Completed resume cannot route an effect"))
    assert run(output, parent, prior, fixtures, [[95601], [95602]], resume=True) == result
    assert hashes(output) == before


def test_known_response_recovers_without_repeating_strategy_call(tmp_path, monkeypatch):
    parent, prior, policy = inputs(tmp_path)
    fixtures = responses(policy, ("observe",))
    output = tmp_path / "known"
    with monkeypatch.context() as interrupt:
        interrupt.setattr(micro.session, "_account", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))
        with pytest.raises(KeyboardInterrupt):
            run(output, parent, prior, fixtures, [[95701]])
    assert (output / "cycle-001/strategy-response.json").is_file()
    assert read(output / "report.json")["pending"]["phase"] == "strategy"
    calls = []
    ask = micro.session.CannedRuntime.ask
    def counted(owner, prompt, role):
        calls.append((prompt, role))
        return ask(owner, prompt, role)
    monkeypatch.setattr(micro.session.CannedRuntime, "ask", counted)
    resumed = run(output, parent, prior, fixtures, [[95701]], resume=True)
    assert resumed["status"] == "complete", resumed
    assert len(calls) == 1  # only the not-yet-started commander phase
    assert len(event_rows(output / "pattern_memory.db")[0]) == 1


def test_unknown_pending_never_retries_and_source_pin_refuses(tmp_path, monkeypatch):
    parent, prior, policy = inputs(tmp_path)
    fixtures = responses(policy, ("observe",))
    output = tmp_path / "unknown"
    with monkeypatch.context() as interrupt:
        interrupt.setattr(micro.session.CannedRuntime, "ask", lambda *a: (_ for _ in ()).throw(KeyboardInterrupt()))
        with pytest.raises(KeyboardInterrupt):
            run(output, parent, prior, fixtures, [[95801]])
    before = hashes(output)
    assert not (output / "cycle-001/strategy-response.json").exists()
    monkeypatch.setattr(micro.session.CannedRuntime, "ask", lambda *a: pytest.fail("Unknown effect cannot retry"))
    actual_sources = micro._sources
    with monkeypatch.context() as drift:
        altered = actual_sources()
        altered[next(iter(altered))] = "0" * 64
        drift.setattr(micro, "_sources", lambda: altered)
        with pytest.raises(ValueError, match="contract/source drift"):
            run(output, parent, prior, fixtures, [[95801]], resume=True)
    assert hashes(output) == before
    resumed = run(output, parent, prior, fixtures, [[95801]], resume=True)
    assert resumed["status"] == "halted"
    assert resumed["reason"] == "pending_strategy_effect_unknown_no_retry"
    assert resumed["pending"]["phase"] == "strategy"
    assert resumed["next_cycle"] == 0


def test_committed_wre_before_checkpoint_recovers_idempotently(tmp_path, monkeypatch):
    parent, prior, policy = inputs(tmp_path)
    fixtures = responses(policy, ("observe",))
    output = tmp_path / "committed"
    record = micro.lab._record_wre
    def committed_then_interrupted(path, payload):
        result = record(path, payload)
        if payload.get("kind") == "recursive_policy_microcycle":
            raise KeyboardInterrupt("after WRE commit, before loop checkpoint")
        return result
    with monkeypatch.context() as interrupt:
        interrupt.setattr(micro.lab, "_record_wre", committed_then_interrupted)
        with pytest.raises(KeyboardInterrupt):
            run(output, parent, prior, fixtures, [[95901]])
    assert len(event_rows(output / "pattern_memory.db")[0]) == 1
    assert read(output / "report.json")["next_cycle"] == 0
    monkeypatch.setattr(micro.session.CannedRuntime, "ask", lambda *a: pytest.fail("Settled phases cannot repeat"))
    resumed = run(output, parent, prior, fixtures, [[95901]], resume=True)
    assert resumed["status"] == "complete", resumed
    assert resumed["next_cycle"] == 1
    assert len(event_rows(output / "pattern_memory.db")[0]) == 1


def test_terminal_checkpoint_cannot_claim_unexecuted_or_pending_cycles(tmp_path, monkeypatch):
    parent, prior, policy = inputs(tmp_path)
    fixtures = responses(policy, ("observe",))
    output = tmp_path / "checkpoint"
    with monkeypatch.context() as interrupt:
        interrupt.setattr(micro.session.CannedRuntime, "ask", lambda *a: (_ for _ in ()).throw(KeyboardInterrupt()))
        with pytest.raises(KeyboardInterrupt):
            run(output, parent, prior, fixtures, [[95911]])
    original = read(output / "report.json")
    monkeypatch.setattr(micro.session.CannedRuntime, "ask", lambda *a: pytest.fail("Corrupt checkpoint cannot invoke an owner"))
    for changes in ({"status": "complete"},
                    {"status": "complete", "pending": None, "next_cycle": 1}):
        corrupt = dict(original, **changes)
        micro.commander_lab._write(output / "report.json", corrupt)
        try:
            result = run(output, parent, prior, fixtures, [[95911]], resume=True)
        except ValueError:
            pass
        else:
            assert result["status"] == "halted", "Unexecuted/pending cycle cannot be reported complete"


def test_automatic_repair_resume_reuses_bound_wall_contract(tmp_path, monkeypatch):
    """CLI composition only: a new process cannot reprice elapsed repair time.

    All effects are replaced before main entry; no real NativeRuntime is built.
    The existing successor is represented by its actual on-disk time contract.
    """
    output = tmp_path / "automatic"
    repair = output / "strategy-repair"
    repair.mkdir(parents=True)
    micro.commander_lab._write(repair / "contract.json", {"wall_seconds": 731})
    native_read = micro.session._read
    def read_fixture(path):
        if str(path).endswith("native-budget.json"):
            return {"contract": {"max_calls": 12, "max_usd": "1", "timeout_seconds": 120}}
        return native_read(path)
    monkeypatch.setattr(micro.session, "_read", read_fixture)
    sentinel = object()
    monkeypatch.setattr(micro, "LocalRuntime", lambda **kwargs: sentinel)
    monkeypatch.setattr(micro, "run", lambda *a, **k: {
        "status": "halted", "pending": None, "reason": "INVALID_DECISION: old known refusal",
        "next_cycle": 1, "results": [{}]})
    calls = []
    def continuation(path, owner, parent, suites, **kwargs):
        calls.append((path, parent, suites, kwargs))
        assert owner is sentinel
        assert kwargs["resume"] is True
        assert kwargs["wall_seconds"] == 731, "Resume must reuse the successor's immutable time contract"
        return {"status": "complete", "reason": "fixture", "results": [{}]}
    monkeypatch.setattr(micro, "continue_rejected", continuation)
    clock = iter((100.0, 101.0))
    monkeypatch.setattr(micro, "time", SimpleNamespace(monotonic=lambda: next(clock)))
    monkeypatch.setattr(sys, "argv", ["recursive_microcycle", "--output", str(output),
        "--local-runtime-root", str(tmp_path / "local-worker"), "--parent-plan", "unused-parent",
        "--prior-session", "unused-prior", "--cycles", "2", "--wall-seconds", "900", "--resume"])
    assert micro.main() == 0
    assert len(calls) == 1
