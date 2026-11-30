"""Pure adjacent role-priority admission over the existing frozen grammar."""
def validate_priority_microchange(prior: dict, candidate: dict) -> dict:
    from . import commander_policy
    try:
        prior_validated = commander_policy.validate_policy(prior)
        candidate_validated = commander_policy.validate_policy(candidate)
    except ValueError as e:
        raise ValueError(f"Policy validation failed: {e}")

    if candidate_validated["version"] != prior_validated["version"]:
        raise ValueError("Version mismatch")
    if candidate_validated["base_policy"] != prior_validated["base_policy"]:
        raise ValueError("Base policy changed")
    if candidate_validated["scout_action"] != prior_validated["scout_action"]:
        raise ValueError("Scout action changed")

    roles = candidate_validated["role_order"]
    prior_roles = prior_validated["role_order"]

    diff_indices = []
    for i in range(4):
        if roles[i] != prior_roles[i]:
            diff_indices.append(i)

    if len(diff_indices) != 2:
        raise ValueError("Exactly two positions must differ")

    idx1, idx2 = sorted(diff_indices)
    if abs(idx1 - idx2) != 1:
        raise ValueError("Differing positions must be adjacent")

    return candidate_validated
