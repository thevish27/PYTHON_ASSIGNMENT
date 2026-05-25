"""Shared helpers for validation, sorting, and serialization."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from src.models import Coordinate

_IDENTIFIER_PARTS_PATTERN = re.compile(r"(\d+)")


class DataValidationError(ValueError):
    """Raised when the input data cannot be validated."""


def identifier_sort_key(identifier: str) -> tuple[Any, ...]:
    """Return a natural sort key for IDs like A2 before A10."""

    parts = _IDENTIFIER_PARTS_PATTERN.split(identifier)
    key: list[Any] = []
    for part in parts:
        if not part:
            continue
        key.append(int(part) if part.isdigit() else part.lower())
    return tuple(key)


def validate_non_empty(name: str, items: Sequence[Any] | dict[str, Any]) -> None:
    """Ensure a required collection is not empty."""

    if not items:
        raise DataValidationError(f"'{name}' must not be empty.")


def normalize_coordinate(raw_value: Any, field_name: str) -> Coordinate:
    """Convert a raw coordinate into a validated numeric tuple."""

    if not isinstance(raw_value, Sequence) or isinstance(raw_value, (str, bytes)):
        raise DataValidationError(f"'{field_name}' must be a coordinate pair.")
    if len(raw_value) != 2:
        raise DataValidationError(f"'{field_name}' must contain exactly two values.")

    normalized: list[float] = []
    for index, item in enumerate(raw_value):
        if not isinstance(item, (int, float)):
            raise DataValidationError(
                f"'{field_name}[{index}]' must be numeric, got {type(item).__name__}."
            )
        if not math.isfinite(item):
            raise DataValidationError(f"'{field_name}[{index}]' must be finite.")
        normalized.append(float(item))
    return (normalized[0], normalized[1])


def ensure_unique_ids(entity_name: str, identifiers: Iterable[str]) -> None:
    """Raise when duplicate IDs are found."""

    seen: set[str] = set()
    duplicates: set[str] = set()
    for identifier in identifiers:
        if identifier in seen:
            duplicates.add(identifier)
        seen.add(identifier)
    if duplicates:
        ordered_duplicates = ", ".join(sorted(duplicates, key=identifier_sort_key))
        raise DataValidationError(
            f"Duplicate {entity_name} ID(s) found: {ordered_duplicates}."
        )


def round_metric(value: float) -> float:
    """Round floating point values for stable reports."""

    return round(value, 4)


def coordinate_to_list(point: Coordinate) -> list[float]:
    """Convert a coordinate tuple into a JSON-friendly list."""

    return [round_metric(point[0]), round_metric(point[1])]


def ensure_directory(path: Path) -> Path:
    """Create a directory if needed and return it."""

    path.mkdir(parents=True, exist_ok=True)
    return path

