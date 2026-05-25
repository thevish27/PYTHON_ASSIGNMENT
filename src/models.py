"""Domain models used by the delivery system."""

from __future__ import annotations

from dataclasses import dataclass, field

Coordinate = tuple[float, float]


@dataclass(frozen=True)
class Warehouse:
    """A package pickup location."""

    id: str
    location: Coordinate


@dataclass(frozen=True)
class Agent:
    """A delivery agent with a starting position."""

    id: str
    location: Coordinate


@dataclass(frozen=True)
class Package:
    """A package to be delivered from a warehouse to a destination."""

    id: str
    warehouse_id: str
    destination: Coordinate


@dataclass(frozen=True)
class DeliveryDataset:
    """Normalized input data used by the planner and simulator."""

    warehouses: dict[str, Warehouse]
    agents: dict[str, Agent]
    packages: tuple[Package, ...]


@dataclass(frozen=True)
class AssignmentDecision:
    """A deterministic assignment for one package."""

    package_id: str
    agent_id: str
    warehouse_id: str
    pickup_distance: float
    delivery_distance: float
    total_distance: float


@dataclass
class DeliveryEvent:
    """A completed pickup and drop-off action."""

    package_id: str
    agent_id: str
    warehouse_id: str
    pickup_distance: float
    delivery_distance: float
    total_distance: float
    pickup_location: Coordinate
    dropoff_location: Coordinate


@dataclass
class AgentMetrics:
    """Accumulated metrics for one agent across the simulation."""

    agent_id: str
    start_location: Coordinate
    current_location: Coordinate
    total_distance: float = 0.0
    completed_deliveries: int = 0
    delivered_package_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SimulationResult:
    """The full outcome of a delivery simulation."""

    assignments: tuple[AssignmentDecision, ...]
    delivery_events: tuple[DeliveryEvent, ...]
    agent_metrics: tuple[AgentMetrics, ...]

