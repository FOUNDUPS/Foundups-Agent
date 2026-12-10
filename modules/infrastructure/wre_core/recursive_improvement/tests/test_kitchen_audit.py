"""Synthetic checks for the read-only Kitchen comparison."""

from io import StringIO
import json

import pytest

from modules.infrastructure.wre_core.recursive_improvement.src.kitchen_audit import audit, main


@pytest.fixture
def snapshot():
    return dict(
        menu=[{
            "Key": "sample", "Kitchen order": "EXAMPLE", "scope": "public",
            "Ready?": "Yes", "Subdomain?": "Yes", "Landing page?": "Yes",
            "Pop-up?": "Yes", "Theme skill?": "Yes", "Mall opens?": "Yes",
            "identity": True, "guest": True, "member": True, "tenant": True, "tls": True,
            "pr": 100, "reviewed_head": "a" * 40,
        }],
        work=[{"Ticket": "EXAMPLE", "Status": "DONE", "Owner": "worker"}],
        claims=[], pr_review=[],
        prs=[dict(number=100, state="MERGED", main_verified=True, headRefOid="a" * 40)],
    )


def codes(snapshot):
    return {p.error_message for p in audit(snapshot)}


def test_consistent_snapshot_is_read_only(snapshot):
    before = json.dumps(snapshot)
    assert audit(snapshot) == []
    assert json.dumps(snapshot) == before


@pytest.mark.parametrize("owners", [[], ["someone"], ["worker", "worker"]])
def test_claim_agreement(snapshot, owners):
    snapshot["work"][0]["Status"] = "CLAIMED"
    snapshot["claims"] = [dict(Ticket="EXAMPLE", Owner=o) for o in owners]
    assert "claim_disagreement" in codes(snapshot)


def test_private_values_never_returned(snapshot):
    snapshot["claims"] = [dict(Ticket="private", Owner="secret")]
    result = json.dumps([p.to_dict() for p in audit(snapshot)])
    assert "orphan_claim" in result and "secret" not in result and "private" not in result


def test_open_pr_cannot_complete_work(snapshot):
    snapshot["prs"][0].update(state="OPEN", mergeStateStatus="DIRTY")
    assert {"open_pr", "blocked_pr", "review_pending", "completion_conflict"} <= codes(snapshot)


@pytest.mark.parametrize("field", ["tls", "guest", "member", "identity", "tenant", "Pop-up?",
                                   "Theme skill?", "Mall opens?", "Landing page?", "Subdomain?"])
def test_no_single_signal_implies_ready(snapshot, field):
    del snapshot["menu"][0][field]
    assert "completion_conflict" in codes(snapshot)


def test_review_head_and_main_must_be_verified(snapshot):
    snapshot["prs"][0].update(headRefOid="b" * 40, main_verified="true")
    assert {"head_review_needed", "merge_unverified", "completion_conflict"} <= codes(snapshot)


def test_duplicate_rows_and_unknown_pr(snapshot):
    snapshot["menu"] *= 2
    snapshot["prs"][0]["state"] = "OPEN"
    assert {"duplicate_menu_id", "untracked_pr"} <= codes(snapshot)


def test_hold_is_never_ready(snapshot):
    snapshot["menu"][0]["scope"] = "hold"
    assert "hold_conflict" in codes(snapshot)


def test_invalid_input_has_no_echo(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", StringIO('{"secret": 1}'))
    assert main() == 2
    assert json.loads(capsys.readouterr().out) == {"error": "invalid_snapshot"}


def test_all_open_prs_monitored_independently_of_menu(snapshot):
    for number in range(101, 139):
        snapshot["prs"].append(dict(number=number, state="OPEN", headRefOid="c" * 40))
        snapshot["pr_review"].append(dict(PR=str(number), Head="c" * 40))
    assert codes(snapshot) == {"open_pr", "review_pending"}
    snapshot["pr_review"].pop()
    snapshot["pr_review"][0]["Head"] = "d" * 40
    assert {"untracked_pr", "monitor_head_stale"} <= codes(snapshot)


def test_unavailable_monitor_is_not_no_monitors(snapshot):
    del snapshot["pr_review"]
    snapshot["prs"][0]["state"] = "OPEN"
    assert "pr_review_unavailable" in codes(snapshot)
    assert "untracked_pr" not in codes(snapshot)


def test_each_dependency_checked_including_legacy(snapshot):
    row = snapshot["menu"][0]
    row["pr_dependencies"] = [{"pr": 200, "reviewed_head": "b" * 40}]
    assert "pr_missing_or_ambiguous" in codes(snapshot)
    snapshot["prs"].append(dict(number=200, state="MERGED", main_verified=True, headRefOid="b" * 40))
    assert not codes(snapshot)
    snapshot["prs"][0]["state"] = "OPEN"
    assert "merge_unverified" in codes(snapshot)
    snapshot["prs"][0]["state"] = "MERGED"
    snapshot["prs"][1]["headRefOid"] = "c" * 40
    assert {"head_review_needed", "completion_conflict"} <= codes(snapshot)


@pytest.mark.parametrize("status", ["CLAIMED", "CLAIMED:worker 2026-01-01 12:00 JST"])
def test_absent_claim_source_is_not_a_disagreement(snapshot, status):
    snapshot["work"][0]["Status"] = status
    snapshot["menu"][0]["Ready?"] = "No"
    snapshot["claims"] = None
    assert codes(snapshot) == {"claims_unavailable"}
    del snapshot["claims"]
    assert codes(snapshot) == {"claims_unavailable"}
    snapshot["claims"] = []
    assert codes(snapshot) == {"claim_disagreement"}


def test_held_not_applicable(snapshot):
    snapshot["menu"] = [{"Key": "held", "scope": "hold", "Ready?": "N/A"}]
    assert not codes(snapshot)
