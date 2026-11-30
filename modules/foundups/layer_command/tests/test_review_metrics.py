"""Advisory text cannot override measured novelty, gain or research retention."""
import copy
import json

import pytest

from modules.foundups.layer_command.src import review_metrics as review


def audit():
    return dict(accepted=True, contexts_per_profile=16, parent_candidate_changed_contexts=16,
                metrics={name: dict(fitness=.5, contexts=16) for name in
                         ("legacy-initial", "unchanged-parent", "local-priority-candidate")})


def test_changed_behavior_with_tied_score_is_not_improvement():
    data = audit()
    expected = review.expected_review(data)
    assert expected["changed_contexts"] == 16 and expected["outcome"] == "UNCHANGED"
    assert expected["gain_vs_parent"] == expected["gain_vs_fixed_control"] == 0
    assert review.validate_review(json.dumps(expected), data) == expected


def test_fresh_suite_loss_is_derived_from_profile_metrics():
    data = audit()
    for name, value in zip(data["metrics"], (.46875, .59375, .3125)):
        data["metrics"][name]["fitness"] = value
    expected = review.expected_review(data)
    assert expected["gain_vs_parent"] == -.28125
    assert expected["gain_vs_fixed_control"] == -.15625 and expected["outcome"] == "WORSE"
    assert review.validate_review(json.dumps(expected), data) == expected


@pytest.mark.parametrize("field,value", [("changed_contexts", 0), ("changed_contexts", True),
    ("gain_vs_parent", .5), ("gain_vs_parent", True), ("gain_vs_fixed_control", float("nan")),
    ("outcome", "IMPROVED"), ("contexts", 32)])
def test_wrong_review_claims_reject(field, value):
    data = audit(); response = review.expected_review(data); response[field] = value
    with pytest.raises(ValueError):
        review.validate_review(json.dumps(response), data)


@pytest.mark.parametrize("change", ["missing", "narrative", "duplicate"])
def test_unaccepted_or_ambiguous_fields_reject(change):
    data = audit(); response = review.expected_review(data)
    if change == "missing": del response["outcome"]
    if change == "narrative": response["reason"] = "The policy improved by .5."
    text = json.dumps(response)
    if change == "duplicate": text = text[:-1] + ',"contexts":16}'
    with pytest.raises(ValueError): review.validate_review(text, data)


@pytest.mark.parametrize("change", ["unaccepted", "count", "fitness", "missing"])
def test_invalid_measurement_input_is_not_review_authority(change):
    data = copy.deepcopy(audit())
    if change == "unaccepted": data["accepted"] = False
    if change == "count": data["metrics"]["unchanged-parent"]["contexts"] = True
    if change == "fitness": data["metrics"]["unchanged-parent"]["fitness"] = float("inf")
    if change == "missing": del data["metrics"]["unchanged-parent"]
    with pytest.raises(ValueError): review.expected_review(data)
