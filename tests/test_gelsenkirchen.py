"""Replay Gelsenkirchen through the local writer without any network access."""
# ruff: noqa: PT009, PT027

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp

from app.cities.germany import gelsenkirchen
from app.datasets import DATASETS
from app.export import export_dataset
from app.records import SourceError

FIXTURE = Path(__file__).parent / "fixtures" / "gelsenkirchen.json"


def response(data: dict) -> MagicMock:
    """Supply a single GeoServer response."""
    request = MagicMock()
    request.__aenter__.return_value = MagicMock(json=AsyncMock(return_value=data))
    return request


class GelsenkirchenTests(unittest.IsolatedAsyncioTestCase):
    """Check page continuity, feature identity and atomic export."""

    def setUp(self) -> None:
        """Split the reduced real fixture into two pages."""
        self.data = json.loads(FIXTURE.read_bytes())
        features = self.data["features"]
        self.first = {**self.data, "features": features[:2], "numberReturned": 2}
        self.last = {**self.data, "features": features[2:], "numberReturned": 1}
        self.enterContext(patch.object(gelsenkirchen, "PAGE_SIZE", 2))
        session = self.enterContext(
            patch.object(gelsenkirchen.aiohttp, "ClientSession")
        )
        self.get = MagicMock()
        session.return_value.__aenter__.return_value = MagicMock(get=self.get)

    async def test_complete_export(self) -> None:
        """Request the reviewed selection on every page and preserve source points."""
        self.assertIn("gelsenkirchen", DATASETS)
        self.get.side_effect = [response(self.first), response(self.last)]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "snapshot.json"
            self.assertEqual(await export_dataset("gelsenkirchen", output), 3)
            payload = json.loads(output.read_bytes())
        self.assertEqual(self.get.call_count, 2)
        for start, call in zip((0, 2), self.get.call_args_list, strict=True):
            self.assertEqual(call.args, (gelsenkirchen.URL,))
            self.assertEqual(
                call.kwargs["params"],
                {
                    "f": "json",
                    "limit": 2,
                    "startIndex": start,
                    "filter": "ID <> 126696",
                    "filter-lang": "cql2-text",
                },
            )
        self.assertEqual(payload["dataset"], "de-gelsenkirchen-public")
        self.assertEqual(payload["selection"], "reviewed-public")
        self.assertEqual(payload["source_count"], 3)
        self.assertEqual(payload["source"]["licence"], "DL-DE-ZERO-2.0")
        self.assertEqual(payload["source"]["area"]["municipality"]["code"], "05513000")
        rows = {r["external_id"]: r for r in payload["records"]}
        for feature in self.data["features"]:
            row = rows[feature["id"]]
            self.assertEqual(row["geometry"], feature["geometry"])
            self.assertEqual(row["source_attributes"], feature["properties"])
            self.assertEqual(row["street"], feature["properties"]["Strasse"])
            self.assertIsNone(row["number"])
            self.assertIsNone(row["source_updated_at"])
            self.assertEqual(row["access_category"], "general")

    async def test_repeated_full_page(self) -> None:
        """Detect a server ignoring startIndex even when page sizes agree."""
        page = {**self.first, "numberMatched": 4, "totalFeatures": 4}
        self.get.side_effect = [response(page), response(page)]
        with self.assertRaisesRegex(SourceError, "Duplicate ID"):
            await gelsenkirchen.Municipality().collect()

    async def test_failed_pages_preserve_previous_snapshot(self) -> None:
        """Reject count drift, repeated IDs and broken points even on the last page."""
        feature = self.last["features"][0]
        cases = [
            {**self.first, "numberMatched": 4},
            {**self.last, "features": self.first["features"][:1]},
            {**self.last, "numberMatched": 4},
            {**self.last, "numberReturned": True},
            {**self.last, "numberReturned": 0, "features": []},
            {**self.last, "numberReturned": 2},
            {**self.last, "crs": None},
            {**self.last, "features": [{**feature, "id": "behindertenparkplatz.7"}]},
            {
                **self.last,
                "features": [
                    {
                        **feature,
                        "geometry": {"type": "Point", "coordinates": [51.6, 7.1]},
                    }
                ],
            },
        ]
        for change in (
            {"ID": 126696},
            {"Name": "Privatfläche"},
            {"Zugang": "Nur Besucher"},
        ):
            properties = {**feature["properties"], **change}
            point = {
                **feature,
                "properties": properties,
                "id": f"behindertenparkplatz.{properties['ID']}",
            }
            cases.append({**self.last, "features": [point]})
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "snapshot.json"
            output.write_bytes(b"previous")
            for index, failure in enumerate(
                [
                    *(response(data) for data in cases),
                    aiohttp.ClientConnectionError(),
                    TimeoutError(),
                ]
            ):
                with self.subTest(case=index):
                    self.get.reset_mock()
                    self.get.side_effect = [response(self.first), failure]
                    with self.assertRaisesRegex(SourceError, "page 2"):
                        await export_dataset("gelsenkirchen", output)
                    self.assertEqual(self.get.call_count, 2)
                    self.assertEqual(output.read_bytes(), b"previous")
