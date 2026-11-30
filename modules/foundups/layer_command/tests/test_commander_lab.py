"""Offline commander consumer tests; all policies are scripted fixtures."""
import contextlib
import copy
import json
import sqlite3
import time

import pytest

from modules.foundups.layer_command.src import arena, experiment as legacy
from modules.foundups.layer_command.src import commander_lab as lab


def test_default_contract_is_one_legacy_and_twelve_scripted_grammars():
    rows = lab.default_profiles()
    assert len(rows) == 13
    assert rows[0] == dict(id="legacy-initial", controller="legacy", policy=legacy.INITIAL)
    assert len({tuple(row["policy"]["role_order"]) for row in rows[1:]}) == 4
    assert {row["policy"]["scout_action"] for row in rows[1:]} == {"baseline", "observe", "move"}
    assert lab.DEFAULT_SEEDS == tuple(range(92001, 92009))


def test_invalid_inputs_reject_before_artifacts(tmp_path):
    for profiles, seeds, wall in [([], None, 300), ([{}], None, 300),
            (lab.default_profiles() * 3, None, 300), (None, [True], 300),
            (None, [legacy.FINAL_SEEDS[0]], 300), (None, [92001, 92001], 300),
            (None, None, 301)]:
        path = tmp_path / "invalid"
        with pytest.raises(ValueError):
            lab.run(path, profiles, seeds, wall)
        assert not path.exists()


def test_legacy_control_uses_unchanged_referee_and_owner_replay():
    control = lab.default_profiles()[0]
    config = arena.validate_config({"horizon": 2})
    record, state = lab._play(92001, {"A": control, "B": control}, config, time.monotonic() + 10)
    original = legacy.play(92001, {"A": legacy.INITIAL, "B": legacy.INITIAL}, config)
    assert state == original["final_state"]
    assert record == arena.export_replay(original["final_state"])
    assert set(record) == {"version", "seed", "config", "initial_hash", "turns"}


def test_real_games_have_policy_agnostic_replays_and_isolated_wre(tmp_path):
    path = tmp_path / "run"
    report = lab.run(path, lab.default_profiles()[:2], [92001])
    assert report["status"] == "complete"
    assert report["matches_completed"] == 16
    assert report["provider_calls"] == 0
    assert not report["policy_selected"] and not report["production_promotion"]
    assert len(report["profiles"]) == 2
    assert len(json.loads((path / "contract.json").read_text())["source_hashes"]) == 5
    assert len(list((path / "source-snapshot").glob("*.py"))) == 5
    for comparison in report["comparisons"]:
        assert comparison["total_contexts"] == 8
        for context in comparison["contexts"]:
            record = json.loads((path / "replays" / context["replay"]).read_text())
            assert set(record) == {"version", "seed", "config", "initial_hash", "turns"}
            assert arena.replay(record)["ended"]
            assert context["profile_digest"] and context["reference_digest"]
    with contextlib.closing(sqlite3.connect(f"file:{path / 'pattern_memory.db'}?mode=ro", uri=True)) as db:
        assert db.execute("SELECT COUNT(*) FROM learning_events").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM skill_outcomes").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM skill_variations").fetchone()[0] == 0
    with pytest.raises(FileExistsError):
        lab.run(path, lab.default_profiles()[:1], [92001])


def test_replay_rejection_and_timeout_cannot_form_groups(tmp_path, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(arena, "replay", lambda record: {})
        report = lab.run(tmp_path / "bad-replay", lab.default_profiles()[:1], [92001])
        assert report["status"] == "incomplete" and report["matches_completed"] == 0
        assert report["groups"] == []
    with monkeypatch.context() as patch:
        def timeout(*args):
            raise TimeoutError("fixture wall cap")
        patch.setattr(lab, "_play", timeout)
        report = lab.run(tmp_path / "timeout", lab.default_profiles()[:1], [92001])
        assert report["status"] == "incomplete" and report["groups"] == []
        assert not report["policy_selected"]


def test_source_drift_after_game_discards_groups(tmp_path, monkeypatch):
    original = lab._sources
    calls = 0
    def sources():
        nonlocal calls
        calls += 1
        value = original()
        if calls >= 3:
            value["commander_lab.py"] = "0" * 64
        return value
    monkeypatch.setattr(lab, "_sources", sources)
    report = lab.run(tmp_path / "drift", lab.default_profiles()[:1], [92001])
    assert report["status"] == "incomplete" and report["groups"] == []


def test_late_source_drift_after_observation_cannot_remain_complete(tmp_path, monkeypatch):
    original_sources, original_record = lab._sources, legacy._record_wre
    finished = False
    def sources():
        value = original_sources()
        if finished:
            value["commander_lab.py"] = "0" * 64
        return value
    def record(*args):
        nonlocal finished
        result = original_record(*args)
        finished = True
        return result
    monkeypatch.setattr(lab, "_sources", sources)
    monkeypatch.setattr(legacy, "_record_wre", record)
    report = lab.run(tmp_path / "late", lab.default_profiles()[:1], [92001])
    assert report["status"] == "incomplete" and report["groups"] == []
    assert json.loads((tmp_path / "late" / "report.json").read_text())["status"] == "incomplete"
