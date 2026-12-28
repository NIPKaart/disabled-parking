"""Validate source values without losing information."""

import math
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any


class SourceError(Exception):
    """A source request failed before a complete selection could be collected."""


def capacity(value: object) -> int | None:
    """Keep unknown separate from zero and reject lossy integer coercion."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise TypeError(value)
    try:
        number = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError(value) from error
    if not number.is_finite() or number < 0 or number != number.to_integral_value():
        raise ValueError(value)
    return int(number)


@dataclass
class Collection:
    """Normalized source claims accompanied by source completeness evidence."""

    records: list[dict[str, Any]]
    total_count: int
    pages_fetched: int
    complete: bool


def polygon(geometry: dict[str, Any]) -> dict[str, Any]:
    """Validate every original WGS84 ring without deriving a centroid."""
    if geometry.get("type") != "Polygon" or not geometry.get("coordinates"):
        message = "Expected an original polygon"
        raise ValueError(message)
    for ring in geometry["coordinates"]:
        if not isinstance(ring, list) or len(ring) < 4 or ring[0] != ring[-1]:
            message = "Invalid polygon ring"
            raise ValueError(message)
        for point in ring:
            if not isinstance(point, list) or len(point) != 2:
                message = "Invalid position"
                raise ValueError(message)
            for value, bound in zip(point, (180, 90), strict=True):
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    or not -bound <= value <= bound
                ):
                    message = "Invalid WGS84 coordinate"
                    raise ValueError(message)
    return geometry
