"""One weekly route, integer cents. All unpaid effort has a cost."""

from dataclasses import dataclass

from .coop_mesh import count, price_cents


@dataclass(frozen=True)
class Costs:
    feed: int
    coop_and_supplies: int
    labor: int
    delivery: int
    compute: int

    @property
    def total(self) -> int:
        return sum(count(value) for value in vars(self).values())


def ledger(capacity: int, regular: int, hosts: int, price: int, costs: Costs) -> dict:
    cartons = count(regular) + count(hosts)
    if cartons > count(capacity):
        raise ValueError("orders exceed weekly supply")
    revenue = regular * price_cents(price, host=False) + hosts * price_cents(price, host=True)
    total = costs.total
    return {
        "cartons": cartons,
        "revenue_cents": revenue,
        "total_cents": total,
        "cost_per_carton_cents": (total + cartons - 1) // cartons if cartons else None,
        "margin_cents": revenue - total,
    }
