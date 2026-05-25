"""Deterministic package-to-agent assignment logic."""

from __future__ import annotations

from dataclasses import dataclass

from src.distance import euclidean_distance
from src.models import Agent, AssignmentDecision, DeliveryDataset
from src.utils import identifier_sort_key


@dataclass
class _AgentShadowState:
    """Mutable planning state used during assignment."""

    agent: Agent
    current_location: tuple[float, float]
    completed_deliveries: int = 0


def assign_packages(data: DeliveryDataset) -> tuple[AssignmentDecision, ...]:
    """Assign each package greedily to the nearest agent.

    Packages are processed in natural ID order. For each package, the selected
    agent minimizes the current route cost:

    agent_current_position -> package_warehouse -> package_destination

    Ties are broken deterministically by:
    1. lower pickup distance
    2. fewer completed deliveries so far
    3. natural agent ID order
    """

    if not data.agents or not data.packages:
        return ()

    shadow_states = {
        agent_id: _AgentShadowState(agent=agent, current_location=agent.location)
        for agent_id, agent in data.agents.items()
    }

    decisions: list[AssignmentDecision] = []
    for package in sorted(data.packages, key=lambda item: identifier_sort_key(item.id)):
        warehouse = data.warehouses[package.warehouse_id]

        ranked_candidates = []
        for state in shadow_states.values():
            pickup_distance = euclidean_distance(state.current_location, warehouse.location)
            delivery_distance = euclidean_distance(warehouse.location, package.destination)
            total_distance = pickup_distance + delivery_distance
            ranked_candidates.append(
                (
                    total_distance,
                    pickup_distance,
                    state.completed_deliveries,
                    identifier_sort_key(state.agent.id),
                    state.agent.id,
                    pickup_distance,
                    delivery_distance,
                )
            )

        (
            _,
            _,
            _,
            _,
            chosen_agent_id,
            pickup_distance,
            delivery_distance,
        ) = min(ranked_candidates)
        chosen_state = shadow_states[chosen_agent_id]
        chosen_state.current_location = package.destination
        chosen_state.completed_deliveries += 1
        decisions.append(
            AssignmentDecision(
                package_id=package.id,
                agent_id=chosen_agent_id,
                warehouse_id=package.warehouse_id,
                pickup_distance=pickup_distance,
                delivery_distance=delivery_distance,
                total_distance=pickup_distance + delivery_distance,
            )
        )

    return tuple(decisions)

