"""Verify Dortmund delivery fields and fail-closed exports."""
# ruff: noqa: PT009, PT027

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from dortmund import DortmundError, ParkingCollection, ParkingRecord, ParkingType

from app.export import export_dataset
from app.records import SourceError


def point() -> ParkingRecord:
    """Represent a public point with a leading zero and nullable source fields."""
    return ParkingRecord(
        "001a",
        {"type": "Point", "coordinates": [7.45, 51.51]},
        {
            "recordid": "001a",
            "zugang": "öffentlich",
            "strassenname": "Schmiedingstraße",
            "strassenklasse": None,
            "geo_point_2d": {"lon": 7.45, "lat": 51.51},
        },
    )


class DortmundTests(unittest.IsolatedAsyncioTestCase):
    """Use the same registry, source and file writer as the scheduled collector."""

    async def test_export(self) -> None:
        """Keep all original claims and distinguish public access from availability."""
        item = point()
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("app.cities.germany.dortmund.StadtDortmund") as factory,
        ):
            client = factory.return_value.__aenter__.return_value
            client.parking_collection = AsyncMock(
                return_value=ParkingCollection([item], 1, 1, "revision")
            )
            output = Path(directory) / "dortmund.json"
            self.assertEqual(await export_dataset("dortmund", output), 1)
            data = json.loads(output.read_bytes())
        client.parking_collection.assert_awaited_once_with(
            parking_type=ParkingType.PUBLIC
        )
        self.assertEqual(data["dataset"], "de-dortmund")
        self.assertEqual(data["selection"], "oeffentlich-all")
        self.assertEqual(
            data["source"]["area"]["municipality"],
            {"scheme": "de-ags", "code": "05913000", "name": "Dortmund"},
        )
        self.assertEqual(data["source"]["licence"], "DL-DE-ZERO-2.0")
        self.assertEqual(
            data["records"],
            [
                {
                    "external_id": "001a",
                    "street": "Schmiedingstraße",
                    "geometry": item.geometry,
                    "source_attributes": item.source_attributes,
                    "access_category": "general",
                    "number": None,
                    "orientation": None,
                    "source_updated_at": None,
                }
            ],
        )

    async def test_preserve_last_export(self) -> None:
        """Never replace a complete file with an invalid or partial selection."""
        private = point()
        private.source_attributes["zugang"] = "privat"
        conflict = point()
        conflict.source_attributes["recordid"] = "changed"
        outside = point()
        outside.geometry["coordinates"] = [51.51, 7.45]
        for result in [
            DortmundError("changed revision"),
            ParkingCollection([], 0, 1, "revision"),
            ParkingCollection([point()], 2, 1, "revision"),
            ParkingCollection([point(), point()], 2, 1, "revision"),
            ParkingCollection([private], 1, 1, "revision"),
            ParkingCollection([conflict], 1, 1, "revision"),
            ParkingCollection([outside], 1, 1, "revision"),
        ]:
            with (
                self.subTest(result=result),
                tempfile.TemporaryDirectory() as directory,
                patch("app.cities.germany.dortmund.StadtDortmund") as factory,
            ):
                output = Path(directory) / "last.json"
                output.write_bytes(b"previous")
                client = factory.return_value.__aenter__.return_value
                client.parking_collection = AsyncMock(side_effect=[result])
                with self.assertRaises((SourceError, ValueError)):
                    await export_dataset("dortmund", output)
                self.assertEqual(output.read_bytes(), b"previous")
