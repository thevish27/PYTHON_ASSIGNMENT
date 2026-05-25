from __future__ import annotations

from src.assignment import assign_packages
from src.models import Agent, DeliveryDataset, Package, Warehouse


def test_assignment_prefers_lowest_incremental_route_cost() -> None:
    data = DeliveryDataset(
        warehouses={"W1": Warehouse(id="W1", location=(0.0, 0.0))},
        agents={
            "A1": Agent(id="A1", location=(0.0, 0.0)),
            "A2": Agent(id="A2", location=(10.0, 10.0)),
        },
        packages=(
            Package(id="P1", warehouse_id="W1", destination=(1.0, 0.0)),
            Package(id="P2", warehouse_id="W1", destination=(2.0, 0.0)),
        ),
    )

    assignments = assign_packages(data)

    assert [assignment.agent_id for assignment in assignments] == ["A1", "A1"]
    assert [assignment.package_id for assignment in assignments] == ["P1", "P2"]


def test_assignment_uses_agent_id_as_final_tie_breaker() -> None:
    data = DeliveryDataset(
        warehouses={"W1": Warehouse(id="W1", location=(0.0, 0.0))},
        agents={
            "A2": Agent(id="A2", location=(0.0, 0.0)),
            "A1": Agent(id="A1", location=(0.0, 0.0)),
        },
        packages=(Package(id="P1", warehouse_id="W1", destination=(1.0, 1.0)),),
    )

    assignments = assign_packages(data)

    assert len(assignments) == 1
    assert assignments[0].agent_id == "A1"

