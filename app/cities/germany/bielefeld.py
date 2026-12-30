"""Read Bielefeld's public disabled parking points from the municipal WFS."""

from __future__ import annotations

import asyncio
import re
from typing import TYPE_CHECKING, Any
from xml.etree.ElementTree import ParseError

import aiohttp
from defusedxml.ElementTree import fromstring
from pyproj import Transformer
from pyproj.exceptions import ProjError

from app.cities import City
from app.records import Collection, SourceError

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

URL = "https://www.bielefeld01.de/md/WFS/schwerbehindertenparkplatze/01"
LAYER = "parken_schwerbehinderte_p"
QUERY = {
    "SERVICE": "WFS",
    "VERSION": "1.1.0",
    "REQUEST": "GetFeature",
    "TYPENAME": LAYER,
}
MS = "{http://mapserver.gis.umn.edu/mapserver}"
GML = "{http://www.opengis.net/gml}"
BOUNDS = (8.35, 51.88, 8.72, 52.17)
FIELDS = ("gid", "standort", "stadtbez", "anzahlpl", "zeitlbeg")


def collection(body: bytes) -> Element:
    """Reject HTML and service exceptions even with HTTP 200."""
    root = fromstring(body, forbid_dtd=True)
    if root.tag != "{http://www.opengis.net/wfs}FeatureCollection":
        msg = "Expected a Bielefeld WFS FeatureCollection"
        raise ValueError(msg)
    return root


def source_count(body: bytes) -> int:
    """Use the WFS 1.1.0 hits response as the independent source total."""
    value = collection(body).attrib["numberOfFeatures"]
    if not value.isdecimal() or not 0 < int(value) <= 10000:
        msg = "Invalid Bielefeld source count"
        raise ValueError(msg)
    return int(value)


def point(row: Element, transformer: Transformer) -> dict[str, Any]:
    """Accept one original UTM point and preserve easting/northing order."""
    (geometry,) = row.findall(f"{MS}msGeometry")
    (location,) = geometry
    (position,) = location
    if (
        location.tag != f"{GML}Point"
        or location.get("srsName") != "EPSG:25832"
        or position.tag != f"{GML}pos"
        or not position.text
    ):
        msg = "Invalid Bielefeld point or coordinate system"
        raise ValueError(msg)
    east, north = map(float, position.text.split())
    lon, lat = transformer.transform(east, north, errcheck=True)
    west, south, east_bound, north_bound = BOUNDS
    if not (west <= lon <= east_bound and south <= lat <= north_bound):
        msg = "Bielefeld point outside the reviewed bounds"
        raise ValueError(msg)
    # Keep insignificant projection differences out of core’s point identity check.
    return {"type": "Point", "coordinates": [round(lon, 8), round(lat, 8)]}


def normalize(member: Element, transformer: Transformer) -> dict[str, Any]:
    """Keep raw text, including time limits, and one record per source point."""
    (row,) = member
    if row.tag != MS + LAYER:
        msg = "Unexpected Bielefeld layer"
        raise ValueError(msg)
    attributes = {}
    for field in FIELDS:
        elements = row.findall(MS + field)
        if not elements and field == "anzahlpl":
            continue
        (element,) = elements
        attributes[field] = element.text or ""
    gid = attributes["gid"]
    if not gid.isdecimal() or row.get(GML + "id") != f"{LAYER}.{gid}":
        msg = f"Invalid Bielefeld gid {gid!r}"
        raise ValueError(msg)
    count = attributes.get("anzahlpl")
    if count and (not count.isdecimal() or int(count) > 2147483647):
        msg = f"Invalid Bielefeld capacity {gid}"
        raise ValueError(msg)
    street = attributes["standort"]
    restriction = attributes["zeitlbeg"]
    if not street.strip() or len(street) > 255:
        msg = f"Invalid Bielefeld location {gid}"
        raise ValueError(msg)
    if re.search(
        r"privat|personenbezogen|kennzeichen|"
        r"ausweis[ -]?(?:nr|nummer)|reserviert für|persönlich",
        f"{street} {restriction}",
        re.IGNORECASE,
    ):
        msg = f"Review possible personal restriction at Bielefeld gid {gid}"
        raise ValueError(msg)
    return {
        "external_id": gid,
        "geometry": point(row, transformer),
        "number": int(count) if count else None,
        "street": street,
        "access_category": "general",
        "orientation": None,
        "source_attributes": attributes,
        "source_updated_at": None,
    }


def parse(body: bytes, total: int) -> Collection:
    """Require agreement with hits and distinct municipal IDs."""
    root = collection(body)
    members = root.findall(GML + "featureMember")
    if len(members) != total or root.get("numberOfFeatures", str(total)) != str(total):
        msg = "Bielefeld WFS count mismatch"
        raise ValueError(msg)
    transformer = Transformer.from_crs(25832, 4326, always_xy=True)
    records = [normalize(member, transformer) for member in members]
    if len({row["external_id"] for row in records}) != total:
        msg = "Duplicate Bielefeld gid"
        raise ValueError(msg)
    return Collection(records, total, pages_fetched=1, complete=True)


class Municipality(City):
    """Fetch one fixed layer without discovery, fallback or a second import."""

    def __init__(self) -> None:
        """Identify the municipality."""
        super().__init__(name="Bielefeld", country="Germany", geo_code="DE-NW")

    async def collect(self) -> Collection:
        """Count and fetch the same layer before handing the result to core."""
        try:
            async with aiohttp.ClientSession(
                trust_env=True, raise_for_status=True
            ) as client:
                async with client.get(
                    URL, params={**QUERY, "resultType": "hits"}
                ) as response:
                    total = source_count(await response.read())
                async with client.get(
                    URL, params={**QUERY, "SRSNAME": "EPSG:25832"}
                ) as response:
                    body = await response.read()
            return await asyncio.to_thread(parse, body, total)
        except (
            aiohttp.ClientError,
            TimeoutError,
            ValueError,
            KeyError,
            ParseError,
            ProjError,
        ) as error:
            msg = f"Bielefeld WFS retrieval or mapping failed: {error}"
            raise SourceError(msg) from error
