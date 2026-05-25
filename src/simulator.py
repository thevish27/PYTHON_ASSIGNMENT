"""Delivery simulation logic."""

from __future__ import annotations

from src.distance import euclidean_distance
from src.models import AgentMetrics, AssignmentDecision, DeliveryDataset, DeliveryEvent, SimulationResult
from src.utils import identifier_sort_key


def simulate_deliveries(
    data: DeliveryDataset,
    assignments: tuple[AssignmentDecision, ...],
) -> SimulationResult:
    """Execute assignments and accumulate per-agent delivery metrics."""

    agent_metrics = {
        agent_id: AgentMetrics(
            agent_id=agent_id,
            start_location=agent.location,
            current_location=agent.location,
        )
        for agent_id, agent in sorted(data.agents.items(), key=lambda item: identifier_sort_key(item[0]))
    }
    package_lookup = {package.id: package for package in data.packages}
    delivery_events: list[DeliveryEvent] = []

    for assignment in assignments:
        metrics = agent_metrics[assignment.agent_id]
        package = package_lookup[assignment.package_id]
        warehouse = data.warehouses[package.warehouse_id]

        pickup_distance = euclidean_distance(metrics.current_location, warehouse.location)
        delivery_distance = euclidean_distance(warehouse.location, package.destination)
        total_distance = pickup_distance + delivery_distance

        metrics.total_distance += total_distance
        metrics.completed_deliveries += 1
        metrics.delivered_package_ids.append(package.id)
        metrics.current_location = package.destination

        delivery_events.append(
            DeliveryEvent(
                package_id=package.id,
                agent_id=assignment.agent_id,
                warehouse_id=package.warehouse_id,
                pickup_distance=pickup_distance,
                delivery_distance=delivery_distance,
                total_distance=total_distance,
                pickup_location=warehouse.location,
                dropoff_location=package.destination,
            )
        )

    ordered_metrics = tuple(
        agent_metrics[agent_id]
        for agent_id in sorted(agent_metrics, key=identifier_sort_key)
    )
    return SimulationResult(
        assignments=assignments,
        delivery_events=tuple(delivery_events),
        agent_metrics=ordered_metrics,
    )

