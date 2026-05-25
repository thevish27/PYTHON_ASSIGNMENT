from __future__ import annotations

import json

import pytest

from src.parser import load_data
from src.utils import DataValidationError


def test_parser_rejects_missing_required_keys(tmp_path) -> None:
    path = tmp_path / "missing_keys.json"
    path.write_text(json.dumps({"warehouses": {}, "agents": {}}), encoding="utf-8")

    with pytest.raises(DataValidationError, match="Missing required top-level key"):
        load_data(path)


def test_parser_rejects_duplicate_package_ids(tmp_path) -> None:
    path = tmp_path / "duplicate_packages.json"
    path.write_text(
        json.dumps(
            {
                "warehouses": {"W1": [0, 0]},
                "agents": {"A1": [0, 0]},
                "packages": [
                    {"id": "P1", "warehouse": "W1", "destination": [1, 1]},
                    {"id": "P1", "warehouse": "W1", "destination": [2, 2]},
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(DataValidationError, match="Duplicate package ID"):
        load_data(path)


def test_parser_rejects_invalid_coordinate_shape(tmp_path) -> None:
    path = tmp_path / "invalid_coordinates.json"
    path.write_text(
        json.dumps(
            {
                "warehouses": {"W1": [0]},
                "agents": {"A1": [0, 0]},
                "packages": [{"id": "P1", "warehouse": "W1", "destination": [1, 1]}],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(DataValidationError, match="must contain exactly two values"):
        load_data(path)

