from __future__ import annotations

from pathlib import Path

from src.assignment import assign_packages
from src.models import Agent, AssignmentDecision, DeliveryDataset, Package, Warehouse
from src.parser import load_data
from src.simulator import simulate_deliveries


def test_simulation_updates_agent_distance_and_position() -> None:
    data = DeliveryDataset(
        warehouses={"W1": Warehouse(id="W1", location=(0.0, 0.0))},
        agents={"A1": Agent(id="A1", location=(3.0, 4.0))},
        packages=(Package(id="P1", warehouse_id="W1", destination=(6.0, 8.0)),),
    )
    assignments = (
        AssignmentDecision(
            package_id="P1",
            agent_id="A1",
            warehouse_id="W1",
            pickup_distance=5.0,
            delivery_distance=10.0,
            total_distance=15.0,
        ),
    )

    result = simulate_deliveries(data, assignments)

    assert len(result.delivery_events) == 1
    assert result.agent_metrics[0].completed_deliveries == 1
    assert result.agent_metrics[0].current_location == (6.0, 8.0)
    assert result.agent_metrics[0].total_distance == 15.0


def test_simulation_handles_empty_assignments() -> None:
    data = DeliveryDataset(
        warehouses={"W1": Warehouse(id="W1", location=(0.0, 0.0))},
        agents={"A1": Agent(id="A1", location=(0.0, 0.0))},
        packages=(),
    )

    result = simulate_deliveries(data, ())

    assert result.delivery_events == ()
    assert result.agent_metrics[0].completed_deliveries == 0
    assert result.agent_metrics[0].total_distance == 0.0


def test_all_provided_cases_load_assign_and_simulate() -> None:
    data_dir = Path(__file__).resolve().parents[1] / "data"
    for input_path in sorted(data_dir.glob("*.json")):
        dataset = load_data(input_path)
        assignments = assign_packages(dataset)
        result = simulate_deliveries(dataset, assignments)

        assert len(assignments) == len(dataset.packages)
        assert len(result.delivery_events) == len(dataset.packages)
        assert sum(agent.completed_deliveries for agent in result.agent_metrics) == len(
            dataset.packages
        )

