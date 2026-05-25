from __future__ import annotations

import math

from src.distance import euclidean_distance


def test_euclidean_distance_returns_expected_value() -> None:
    assert euclidean_distance((0, 0), (3, 4)) == 5.0


def test_euclidean_distance_supports_same_point() -> None:
    assert euclidean_distance((2.5, -1.5), (2.5, -1.5)) == 0.0


def test_euclidean_distance_handles_float_coordinates() -> None:
    result = euclidean_distance((1.5, 2.5), (4.5, 6.5))
    assert math.isclose(result, 5.0)

