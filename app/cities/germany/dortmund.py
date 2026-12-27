"""Map Dortmund's public municipal disabled parking points."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from dortmund import AccessType, ODPDortmund, ODPDortmundError

from app.cities import City
from app.records import Collection, SourceError

if TYPE_CHECKING:
    from dortmund import ParkingSpot


class Municipality(City):
    """Keep the original portal identity and public access claim."""

    def __init__(self) -> None:
        """Identify the city independently of individual source IDs."""
        super().__init__(name="Dortmund", country="Germany", geo_code="DE-NW")

    async def collect(self) -> Collection:
        """Request the entire public selection or fail without a delivery."""
        try:
            async with ODPDortmund() as client:
                result = await client.parking_collection(access_type=AccessType.PUBLIC)
            records = [self.normalize(item) for item in result.records]
        except (
            ODPDortmundError,
            TimeoutError,
            ValueError,
            TypeError,
            KeyError,
        ) as error:
            message = "Dortmund source retrieval or mapping failed"
            raise SourceError(message) from error
        return Collection(
            records, result.total_count, result.pages_fetched, result.complete
        )

    @staticmethod
    def normalize(item: ParkingSpot) -> dict[str, Any]:
        """Retain source evidence without inferring capacity or observation dates."""
        attributes = item.source_attributes
        if (
            not isinstance(item.id, str)
            or not item.id
            or item.id.strip() != item.id
            or attributes.get("recordid") != item.id
            or attributes.get("zugang") != "öffentlich"
        ):
            message = "Invalid Dortmund identity or access claim"
            raise ValueError(message)
        return {
            "external_id": item.id,
            "geometry": item.geometry,
            "number": None,
            "street": attributes.get("strassenname"),
            "access_category": "general",
            "orientation": None,
            "source_attributes": attributes.copy(),
            "source_updated_at": None,
        }
