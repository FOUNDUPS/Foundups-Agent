"""Weekly supply and host pricing, using integer counts and cents."""

from dataclasses import dataclass


def count(value: int, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"expected an integer >= {minimum}")
    return value


@dataclass(frozen=True)
class Coop:
    code: str
    hens: int
    eggs: int

    def __post_init__(self):
        if not self.code.strip() or count(self.hens, 1) > 3:
            raise ValueError("a demo coop requires a label and one to three hens")
        count(self.eggs)


def inventory(coops: list[Coop]) -> tuple[int, int]:
    """Pool recorded eggs into dozens. Carry any remainder separately."""
    if len({c.code for c in coops}) != len(coops):
        raise ValueError("duplicate coop")
    return divmod(sum(c.eggs for c in coops), 12)


def price_cents(regular: int, *, host: bool) -> int:
    """Round the half-price host charge up to the nearest cent."""
    count(regular)
    return (regular + 1) // 2 if host else regular
