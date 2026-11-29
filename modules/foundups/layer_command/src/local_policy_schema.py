"""Bounded data schemas for the existing policy campaign, never code output."""


def policy_schema(role):
    text = dict(type="string", minLength=1, maxLength=160, pattern="^[ -~]+$")
    if role == "reviewer":
        return dict(type="object", properties=dict(accept=dict(type="boolean"), reason=text),
                    required=["accept", "reason"], additionalProperties=False)
    if role != "proposer":
        raise ValueError("unsupported policy role")
    parameters = {name: dict(type="number", minimum=0, maximum=1) for name in
                  ("objective_weight", "aggression", "repair_threshold", "scout_bias")}
    policy = dict(type="object", properties=dict(
        style=dict(type="string", enum=["objective", "aggressive", "support", "recon"]),
        parameters=dict(type="object", properties=parameters, required=list(parameters), additionalProperties=False)),
        required=["style", "parameters"], additionalProperties=False)
    return dict(type="object", properties=dict(policy=policy, reflection=text),
                required=["policy", "reflection"], additionalProperties=False)
