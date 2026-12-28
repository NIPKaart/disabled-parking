"""Collect Eindhoven's general disabled parking polygons."""

from __future__ import annotations

from typing import Any

from eindhoven import ODPEindhoven, ParkingSpot, ParkingType
from eindhoven.exceptions import ODPEindhovenError

from app.cities import City
from app.records import Collection, SourceError, polygon

PARKING_TYPE = "Algemene gehandicaptenparkeerplaats"
MAX_RECORDS = 9900


class Municipality(City):
    """Keep original E6a polygons and exclude plate-specific parking."""

    def __init__(self) -> None:
        """Initialize the existing municipality identity."""
        super().__init__(name="Eindhoven", country="Netherlands", geo_code="NL-NB")
        self.cbs_code = "0772"

    async def collect(self) -> Collection:
        """Map a complete selection retrieved and verified by the source package."""
        try:
            async with ODPEindhoven() as client:
                collection = await client.parking_collection(
                    parking_type=ParkingType.DISABLED_PARKING,
                    max_records=MAX_RECORDS,
                )
            normalized = [
                self.normalize_collection_record(item) for item in collection.records
            ]
        except (
            ODPEindhovenError,
            TimeoutError,
            ValueError,
            TypeError,
            KeyError,
        ) as error:
            msg = "Eindhoven source retrieval or mapping failed"
            raise SourceError(msg) from error
        return Collection(
            normalized,
            collection.total_count,
            collection.pages_fetched,
            collection.complete,
        )

    def normalize_collection_record(self, item: ParkingSpot) -> dict[str, Any]:
        """Check source identity while mapping a package record to NIPKaart."""
        record = self.normalize(item.source_attributes)
        if item.id != record["external_id"]:
            msg = "Eindhoven package ID differs from the original objectid"
            raise ValueError(msg)
        return record

    def normalize(self, item: dict[str, Any]) -> dict[str, Any]:
        """Keep the original object ID, polygon rings and source claims."""
        object_id = item["objectid"]
        if (
            not isinstance(object_id, int)
            or isinstance(object_id, bool)
            or object_id <= 0
        ):
            msg = "Invalid Eindhoven objectid"
            raise ValueError(msg)
        if item["type"] != "e6a" or item["type_parkeerplaats"] != PARKING_TYPE:
            msg = "Unexpected Eindhoven parking category"
            raise ValueError(msg)
        geometry = item["geo_shape"]["geometry"]
        if not isinstance(geometry, dict):
            msg = "Expected an Eindhoven geometry object"
            raise TypeError(msg)
        street = item["straatnaam"]
        if street is not None and (not isinstance(street, str) or len(street) > 255):
            msg = "Invalid Eindhoven street"
            raise ValueError(msg)
        return {
            "external_id": str(object_id),
            "geometry": polygon(geometry),
            "number": None,
            "street": street,
            "access_category": "general",
            "orientation": None,
            "source_attributes": item.copy(),
            "source_updated_at": None,
        }
