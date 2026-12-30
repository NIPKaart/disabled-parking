"""Review Düsseldorf's general disabled parking points from the city WFS."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

import aiohttp
from dusseldorf import ODPDusseldorf, ODPDusseldorfError

from app.cities import City
from app.records import Collection, SourceError, capacity

if TYPE_CHECKING:
    from dusseldorf import ParkingRecord

BOUNDS = (6.60, 51.10, 7.00, 51.40)
RESERVED = re.compile(
    r"personenbezogen|persönlich|reserviert|ausweis[ -]?(?:nr|nummer)|privat",
    re.IGNORECASE,
)


def normalize(record: ParkingRecord) -> dict[str, Any]:
    """Keep each original point, including coincident points and time limits."""
    attrs = record.source_attributes
    spot = record.parking
    if (
        attrs["_dic_id"] != "behplz"
        or attrs["stadt"] != "Düsseldorf"
        or not spot.address
        or len(spot.address) > 255
        or RESERVED.search(
            " ".join((spot.address, spot.note or "", spot.time_limit or ""))
        )
    ):
        msg = f"Review Düsseldorf selection for {record.id}"
        raise ValueError(msg)
    return {
        "external_id": record.id,
        "geometry": {
            "type": "Point",
            "coordinates": [spot.longitude, spot.latitude],
        },
        "number": capacity(spot.number),
        "street": spot.address,
        "access_category": "general",
        "orientation": None,
        "source_attributes": attrs.copy(),
        "source_updated_at": spot.last_update.date().isoformat(),
    }


class Municipality(City):
    """Use only the municipal behplz layer linked by the general parking catalog."""

    def __init__(self) -> None:
        """Identify the city independently of its telephone area code."""
        super().__init__(name="Düsseldorf", country="Germany", geo_code="DE-NW")

    async def collect(self) -> Collection:
        """Require complete client evidence before the atomic local export."""
        try:
            async with (
                aiohttp.ClientSession(trust_env=True) as session,
                ODPDusseldorf(session=session) as client,
            ):
                result = await client.parking_collection()
            records = [normalize(item) for item in result.records]
        except (
            ODPDusseldorfError,
            TimeoutError,
            ValueError,
            KeyError,
            TypeError,
        ) as error:
            msg = "Düsseldorf retrieval or selection failed"
            raise SourceError(msg) from error
        records.sort(key=lambda row: row["external_id"])
        return Collection(
            records, result.total_count, result.pages_fetched, result.complete
        )
