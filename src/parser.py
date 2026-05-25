"""Input parsing and normalization for delivery datasets."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.models import Agent, DeliveryDataset, Package, Warehouse
from src.utils import (
    DataValidationError,
    ensure_unique_ids,
    normalize_coordinate,
    validate_non_empty,
)


def load_data(filepath: str | Path) -> DeliveryDataset:
    """Load, validate, and normalize delivery data from JSON."""

    path = Path(filepath)
    try:
        raw_data = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicate_json_keys,
        )
    except FileNotFoundError as exc:
        raise DataValidationError(f"Input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise DataValidationError(f"Malformed JSON in '{path}': {exc.msg}") from exc

    if not isinstance(raw_data, dict):
        raise DataValidationError("Top-level JSON document must be an object.")

    required_keys = ("warehouses", "agents", "packages")
    missing_keys = [key for key in required_keys if key not in raw_data]
    if missing_keys:
        missing_label = ", ".join(missing_keys)
        raise DataValidationError(f"Missing required top-level key(s): {missing_label}.")

    warehouses = _parse_warehouses(raw_data["warehouses"])
    agents = _parse_agents(raw_data["agents"])
    packages = _parse_packages(raw_data["packages"], warehouses)
    return DeliveryDataset(warehouses=warehouses, agents=agents, packages=packages)


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate object keys while decoding JSON."""

    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DataValidationError(f"Duplicate JSON key found: '{key}'.")
        result[key] = value
    return result


def _parse_warehouses(raw_warehouses: Any) -> dict[str, Warehouse]:
    if isinstance(raw_warehouses, Mapping):
        validate_non_empty("warehouses", raw_warehouses)
        warehouses: dict[str, Warehouse] = {}
        for warehouse_id, location in raw_warehouses.items():
            _ensure_mapping_identifier(warehouse_id, "warehouses")
            warehouses[warehouse_id] = Warehouse(
                id=warehouse_id,
                location=normalize_coordinate(location, f"warehouses.{warehouse_id}"),
            )
        return warehouses

    if not isinstance(raw_warehouses, list):
        raise DataValidationError("'warehouses' must be either a list or an object.")
    validate_non_empty("warehouses", raw_warehouses)

    warehouses: dict[str, Warehouse] = {}
    identifiers: list[str] = []
    for index, item in enumerate(raw_warehouses):
        if not isinstance(item, dict):
            raise DataValidationError(f"'warehouses[{index}]' must be an object.")
        warehouse_id = _require_string(item, "id", f"warehouses[{index}]")
        identifiers.append(warehouse_id)
        warehouses[warehouse_id] = Warehouse(
            id=warehouse_id,
            location=normalize_coordinate(item.get("location"), f"warehouses[{index}].location"),
        )
    ensure_unique_ids("warehouse", identifiers)
    return warehouses


def _parse_agents(raw_agents: Any) -> dict[str, Agent]:
    if isinstance(raw_agents, Mapping):
        validate_non_empty("agents", raw_agents)
        agents: dict[str, Agent] = {}
        for agent_id, location in raw_agents.items():
            _ensure_mapping_identifier(agent_id, "agents")
            agents[agent_id] = Agent(
                id=agent_id,
                location=normalize_coordinate(location, f"agents.{agent_id}"),
            )
        return agents

    if not isinstance(raw_agents, list):
        raise DataValidationError("'agents' must be either a list or an object.")
    validate_non_empty("agents", raw_agents)

    agents: dict[str, Agent] = {}
    identifiers: list[str] = []
    for index, item in enumerate(raw_agents):
        if not isinstance(item, dict):
            raise DataValidationError(f"'agents[{index}]' must be an object.")
        agent_id = _require_string(item, "id", f"agents[{index}]")
        identifiers.append(agent_id)
        agents[agent_id] = Agent(
            id=agent_id,
            location=normalize_coordinate(item.get("location"), f"agents[{index}].location"),
        )
    ensure_unique_ids("agent", identifiers)
    return agents


def _parse_packages(
    raw_packages: Any,
    warehouses: dict[str, Warehouse],
) -> tuple[Package, ...]:
    if not isinstance(raw_packages, list):
        raise DataValidationError("'packages' must be a list.")
    validate_non_empty("packages", raw_packages)

    packages: list[Package] = []
    identifiers: list[str] = []
    for index, item in enumerate(raw_packages):
        if not isinstance(item, dict):
            raise DataValidationError(f"'packages[{index}]' must be an object.")

        package_id = _require_string(item, "id", f"packages[{index}]")
        identifiers.append(package_id)
        warehouse_id = _resolve_package_warehouse_id(item, index)
        if warehouse_id not in warehouses:
            raise DataValidationError(
                f"'packages[{index}]' references unknown warehouse '{warehouse_id}'."
            )
        packages.append(
            Package(
                id=package_id,
                warehouse_id=warehouse_id,
                destination=normalize_coordinate(
                    item.get("destination"),
                    f"packages[{index}].destination",
                ),
            )
        )
    ensure_unique_ids("package", identifiers)
    return tuple(packages)


def _resolve_package_warehouse_id(item: dict[str, Any], index: int) -> str:
    warehouse_id = item.get("warehouse_id")
    warehouse_alias = item.get("warehouse")
    if warehouse_id is not None and warehouse_alias is not None and warehouse_id != warehouse_alias:
        raise DataValidationError(
            f"'packages[{index}]' contains conflicting 'warehouse' and 'warehouse_id' values."
        )

    resolved_value = warehouse_id if warehouse_id is not None else warehouse_alias
    if not isinstance(resolved_value, str) or not resolved_value.strip():
        raise DataValidationError(
            f"'packages[{index}]' must contain a non-empty 'warehouse' or 'warehouse_id'."
        )
    return resolved_value


def _require_string(item: dict[str, Any], key: str, field_prefix: str) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise DataValidationError(f"'{field_prefix}.{key}' must be a non-empty string.")
    return value


def _ensure_mapping_identifier(value: Any, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise DataValidationError(
            f"'{field_name}' object keys must be non-empty strings."
        )
