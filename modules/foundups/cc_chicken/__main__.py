"""Print one synthetic route as JSON."""

import json

from .src.care_scheduler import rota
from .src.coop_mesh import Coop, inventory
from .src.unit_economics import Costs, ledger


def main():
    cartons, loose = inventory([Coop("Orchard", 3, 18), Coop("Willow", 3, 18)])
    print(json.dumps({
        "demo": True,
        "loose_eggs": loose,
        "rota": rota(["Oak", "Elm", "Ash"], 0),
        "ledger": ledger(cartons, 2, 1, 600, Costs(400, 200, 600, 200, 50)),
    }, indent=2))


if __name__ == "__main__":
    main()
