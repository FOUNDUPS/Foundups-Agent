"""A synthetic rota. Assignments require separate local review."""

from .coop_mesh import count


def rota(crews: list[str], day: int) -> dict[str, str]:
    if not crews or any(not c.strip() for c in crews) or len(set(crews)) != len(crews):
        raise ValueError("use distinct, nonempty crew labels")
    count(day)
    tasks = ("feed", "clean", "deliver")
    return {task: crews[(day + i) % len(crews)] for i, task in enumerate(tasks)}
