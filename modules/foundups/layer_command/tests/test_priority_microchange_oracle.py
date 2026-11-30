"""Independent exhaustive adjacent-permutation admission oracle; no models."""
import copy
import itertools

import pytest

from modules.foundups.layer_command.src import commander_lab
from modules.foundups.layer_command.src.priority_microchange import validate_priority_microchange


@pytest.mark.parametrize("order", list(itertools.permutations(("armor", "rover", "scout", "support"))))
def test_complete_permutation_graph_matches_adjacent_swap_spec(order):
    prior = copy.deepcopy(commander_lab.default_profiles()[1]["policy"])
    prior["role_order"] = list(order)
    allowed = set()
    for index in range(3):
        expected = list(order)
        expected[index:index+2] = reversed(expected[index:index+2])
        allowed.add(tuple(expected))
    admitted = 0
    for candidate_order in itertools.permutations(order):
        candidate = copy.deepcopy(prior)
        candidate["role_order"] = list(candidate_order)
        before = copy.deepcopy((prior, candidate))
        if candidate_order in allowed:
            result = validate_priority_microchange(prior, candidate)
            assert result == candidate
            result["role_order"].reverse()
            result["base_policy"]["parameters"]["aggression"] = .99
            admitted += 1
        else:
            with pytest.raises(ValueError):
                validate_priority_microchange(prior, candidate)
        assert (prior, candidate) == before
    assert admitted == 3


@pytest.mark.parametrize("field", ["version", "base_policy", "scout_action", "extra"])
def test_even_legal_swap_cannot_change_another_field(field):
    prior = commander_lab.default_profiles()[1]["policy"]
    candidate = copy.deepcopy(prior)
    candidate["role_order"][:2] = reversed(candidate["role_order"][:2])
    if field == "base_policy": candidate[field]["parameters"]["aggression"] = .7
    elif field == "scout_action": candidate[field] = "observe"
    else: candidate[field] = "outside-contract"
    before = copy.deepcopy((prior, candidate))
    with pytest.raises(ValueError): validate_priority_microchange(prior, candidate)
    assert (prior, candidate) == before


@pytest.mark.parametrize("malformed", [None, [], 1, True, {}, {"version": "bad"}])
def test_malformed_either_input_is_rejected(malformed):
    valid = commander_lab.default_profiles()[1]["policy"]
    with pytest.raises(ValueError): validate_priority_microchange(malformed, valid)
    with pytest.raises(ValueError): validate_priority_microchange(valid, malformed)
