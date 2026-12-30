"""Collect municipal disabled parking points from Gelsenkirchen's OGC API."""

from typing import Any

import aiohttp

from app.cities import City
from app.records import Collection, SourceError

URL = (
    "https://maps.gelsenkirchen.de/geoserver/infrastrukturdatenbank/ogc/"
    "features/v1/collections/behindertenparkplatz/items"
)
PAGE_SIZE = 100
EXCLUDED_ID = 126696  # Access to the private forecourt is unresolved (#856).
BOUNDS = (6.98, 51.47, 7.17, 51.64)


def positive_integer(value: object) -> bool:
    """JSON booleans are not counts or identifiers."""
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def normalize(feature: dict[str, Any]) -> dict[str, Any]:
    """Preserve both municipal identifiers and the original address and point."""
    attributes = feature["properties"]
    identifier = attributes["ID"]
    if (
        feature["type"] != "Feature"
        or not positive_integer(identifier)
        or feature["id"] != f"behindertenparkplatz.{identifier}"
        or attributes["ARTBEZ"] != "Behindertenparkplatz"
    ):
        msg = "Invalid Gelsenkirchen feature identity or category"
        raise ValueError(msg)
    geometry = feature["geometry"]
    point = geometry["coordinates"]
    west, south, east, north = BOUNDS
    if (
        geometry["type"] != "Point"
        or not isinstance(point, list)
        or len(point) != 2
        or any(type(value) not in (int, float) for value in point)
    ):
        msg = f"Invalid Gelsenkirchen point {identifier}"
        raise ValueError(msg)
    if not (west <= point[0] <= east and south <= point[1] <= north):
        msg = f"Gelsenkirchen point outside reviewed bounds: {identifier}"
        raise ValueError(msg)
    name = attributes["Name"]
    street = attributes["Strasse"]
    if (
        not isinstance(name, str)
        or not name.strip()
        or not isinstance(street, str)
        or not street.strip()
        or len(street) > 255
    ):
        msg = f"Invalid Gelsenkirchen name or address {identifier}"
        raise ValueError(msg)
    if (
        identifier == EXCLUDED_ID
        or "privat" in name.casefold()
        or attributes.get("Zugang")
    ):
        msg = f"Unverified public access for Gelsenkirchen point {identifier}"
        raise ValueError(msg)
    return {
        "external_id": feature["id"],
        "geometry": geometry,
        "number": None,
        "street": street,
        "access_category": "general",
        "orientation": None,
        "source_attributes": attributes.copy(),
        "source_updated_at": None,
    }


def add_page(data: dict[str, Any], records: dict[str, dict], total: int | None) -> int:
    """Require a stable total and exactly the requested slice, including the tail."""
    matched = data["numberMatched"]
    returned = data["numberReturned"]
    if (
        data["type"] != "FeatureCollection"
        or data["crs"]["properties"]["name"] != "urn:ogc:def:crs:EPSG::4326"
    ):
        msg = "Unexpected Gelsenkirchen collection or CRS"
        raise ValueError(msg)
    if (
        not positive_integer(matched)
        or matched > 10000
        or (total is not None and matched != total)
    ):
        msg = "Invalid or changed Gelsenkirchen total"
        raise ValueError(msg)
    if (
        not positive_integer(returned)
        or not isinstance(data["features"], list)
        or len(data["features"]) != returned
        or returned != min(PAGE_SIZE, matched - len(records))
    ):
        msg = "Invalid or incomplete Gelsenkirchen page"
        raise ValueError(msg)
    for feature in data["features"]:
        row = normalize(feature)
        key = row["external_id"]
        if key in records:
            msg = f"Duplicate ID {key}"
            raise ValueError(msg)
        records[key] = row
    return matched


class Municipality(City):
    """Use only the original city distribution, with GeoServer startIndex."""

    def __init__(self) -> None:
        """Identify the municipality."""
        super().__init__(name="Gelsenkirchen", country="Germany", geo_code="DE-NW")

    async def collect(self) -> Collection:
        """Validate all pages before passing any points to the writer."""
        records = {}
        total = None
        pages = 0
        try:
            async with aiohttp.ClientSession(trust_env=True) as client:
                while total is None or len(records) < total:
                    start = len(records)
                    params = {
                        "f": "json",
                        "limit": PAGE_SIZE,
                        "startIndex": start,
                        "filter": f"ID <> {EXCLUDED_ID}",
                        "filter-lang": "cql2-text",
                    }
                    async with client.get(
                        URL, params=params, allow_redirects=False
                    ) as response:
                        response.raise_for_status()
                        data = await response.json()
                    total = add_page(data, records, total)
                    pages += 1
        except (
            aiohttp.ClientError,
            TimeoutError,
            ValueError,
            TypeError,
            KeyError,
        ) as error:
            msg = f"Gelsenkirchen page {pages + 1} failed: {error}"
            raise SourceError(msg) from error
        return Collection(
            [records[key] for key in sorted(records)], total, pages, complete=True
        )
