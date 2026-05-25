"""Distance utilities."""

from __future__ import annotations

import math
from collections.abc import Sequence


def euclidean_distance(
    point1: Sequence[float],
    point2: Sequence[float],
) -> float:
    """Return the Euclidean distance between two 2D points."""

    delta_x = float(point1[0]) - float(point2[0])
    delta_y = float(point1[1]) - float(point2[1])
    return math.hypot(delta_x, delta_y)

