"""Read Bottrop's municipal WFS point layer for local review only."""

import json
from typing import Any
from xml.etree.ElementTree import ParseError

import aiohttp
from defusedxml.ElementTree import fromstring

from app.cities import City
from app.records import Collection, SourceError

URL = "https://gis.bottrop.de/arcgis/services/Themenkarten/Parkplaetze/MapServer/WFSServer"
LAYER = "Behinderten_Parkplaetze__Punkte_"
QUERY = {
    "SERVICE": "WFS",
    "VERSION": "2.0.0",
    "REQUEST": "GetFeature",
    "TYPENAMES": f"Parkplaetze:{LAYER}",
}


def source_count(body: bytes) -> int:
    """Reject service errors and unknown WFS totals."""
    hits = fromstring(body, forbid_dtd=True)
    total = hits.attrib["numberMatched"]
    if (
        hits.tag != "{http://www.opengis.net/wfs/2.0}FeatureCollection"
        or not total.isdecimal()
        or not 0 < int(total) <= 10000
    ):
        msg = "Invalid Bottrop WFS count"
        raise ValueError(msg)
    return int(total)


def normalize(feature: dict[str, Any]) -> dict[str, Any]:
    """Keep the layer-qualified ID because polygon numbers overlap point numbers."""
    attrs = feature["properties"]
    identifier = attrs["OBJECTID"]
    if (
        not isinstance(identifier, int)
        or isinstance(identifier, bool)
        or identifier <= 0
    ):
        msg = "Invalid Bottrop OBJECTID"
        raise ValueError(msg)
    if (
        feature["type"] != "Feature"
        or attrs["GmlID"] != f"{LAYER}.{identifier}"
        or attrs["Art"] != "Behinderten Parkplatz"
    ):
        msg = "Invalid Bottrop point identity or category"
        raise ValueError(msg)
    geometry = feature["geometry"]
    coords = geometry["coordinates"]
    street = attrs["Strasse"]
    if (
        geometry["type"] != "Point"
        or not isinstance(coords, list)
        or len(coords) != 2
        or any(type(value) not in (int, float) for value in coords)
    ):
        msg = f"Invalid Bottrop point {identifier}"
        raise ValueError(msg)
    if not isinstance(street, str) or not street.strip() or len(street) > 255:
        msg = f"Invalid Bottrop street {identifier}"
        raise ValueError(msg)
    return {
        "external_id": attrs["GmlID"],
        "geometry": geometry,
        "street": street,
        "number": None,
        "access_category": "unknown",
        "orientation": None,
        "source_attributes": attrs,
        "source_updated_at": None,
    }


def parse(data: dict[str, Any], total: int) -> Collection:
    """Check the WFS count before the shared writer checks unique IDs and bounds."""
    if (
        data["type"] != "FeatureCollection"
        or data["crs"]["properties"]["name"] != "EPSG:4326"
        or not isinstance(data["features"], list)
        or len(data["features"]) != total
    ):
        msg = "Unexpected or incomplete Bottrop point collection"
        raise ValueError(msg)
    records = [normalize(feature) for feature in data["features"]]
    return Collection(records, total, pages_fetched=1, complete=True)


class Municipality(City):
    """Count and fetch only points, never the combined GeoJSON download."""

    def __init__(self) -> None:
        """Identify the municipality."""
        super().__init__(name="Bottrop", country="Germany", geo_code="DE-NW")

    async def collect(self) -> Collection:
        """Require a complete response matching the independent WFS count."""
        try:
            async with aiohttp.ClientSession(
                trust_env=True, raise_for_status=True
            ) as client:
                async with client.get(
                    URL, params={**QUERY, "resultType": "hits"}
                ) as response:
                    total = source_count(await response.read())
                async with client.get(
                    URL, params={**QUERY, "outputFormat": "GeoJSON"}
                ) as response:
                    data = json.loads(await response.read())
            return parse(data, total)
        except (
            aiohttp.ClientError,
            TimeoutError,
            ParseError,
            KeyError,
            TypeError,
            ValueError,
        ) as error:
            msg = f"Bottrop WFS retrieval or mapping failed: {error}"
            raise SourceError(msg) from error
