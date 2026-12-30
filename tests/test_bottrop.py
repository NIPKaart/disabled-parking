"""Check the point-only Bottrop selection through the local export contract."""
# ruff: noqa: PT009, PT027

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from app.cities.germany import bottrop
from app.datasets import DATASETS
from app.export import export_dataset
from app.records import SourceError

POINTS = (Path(__file__).parent / "fixtures" / "bottrop.json").read_bytes()
HITS = (
    b'<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0" '
    b'numberMatched="2" numberReturned="0"/>'
)


def response(body: bytes) -> MagicMock:
    """Return a WFS response at the HTTP boundary."""
    request = MagicMock()
    request.__aenter__.return_value = MagicMock(read=AsyncMock(return_value=body))
    return request


class BottropTests(unittest.IsolatedAsyncioTestCase):
    """Preserve qualified IDs without assuming public access."""

    def setUp(self) -> None:
        """Replay the independent count and the two real municipal points."""
        session = self.enterContext(patch.object(bottrop.aiohttp, "ClientSession"))
        self.get = MagicMock()
        session.return_value.__aenter__.return_value = MagicMock(get=self.get)

    async def test_local_points(self) -> None:
        """Retain the original point IDs and unknown access."""
        self.assertNotIn("bottrop", DATASETS)
        self.get.side_effect = [response(HITS), response(POINTS)]
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "snapshot.json"
            self.assertEqual(await export_dataset("bottrop", output), 2)
            payload = json.loads(output.read_bytes())
        hits, points = self.get.call_args_list
        self.assertEqual(hits.kwargs["params"]["resultType"], "hits")
        self.assertEqual(points.kwargs["params"]["outputFormat"], "GeoJSON")
        for request in (hits, points):
            self.assertEqual(request.args, (bottrop.URL,))
            self.assertEqual(
                request.kwargs["params"]["TYPENAMES"],
                "Parkplaetze:Behinderten_Parkplaetze__Punkte_",
            )
        self.assertEqual(payload["source"]["area"]["municipality"]["code"], "05512000")
        for row, feature in zip(
            payload["records"], json.loads(POINTS)["features"], strict=True
        ):
            self.assertEqual(row["external_id"], feature["properties"]["GmlID"])
            self.assertEqual(row["source_attributes"], feature["properties"])
            self.assertEqual(row["geometry"], feature["geometry"])
            self.assertEqual(row["street"], feature["properties"]["Strasse"])
            self.assertEqual(row["access_category"], "unknown")
            self.assertIsNone(row["number"])

    async def test_invalid_wfs_preserves_last_export(self) -> None:
        """Reject foreign layer IDs even if the numeric ID and geometry look valid."""
        cases = [
            [response(HITS.replace(b'"2"', b'"0"'))],
            [response(HITS.replace(b'"2"', b'"3"')), response(POINTS)],
            [response(HITS), response(POINTS + POINTS)],
            [
                response(HITS),
                response(POINTS.replace(b"Behinderten Parkplatz", b"Parkplatz")),
            ],
            [response(HITS), response(POINTS.replace(b'"Point"', b'"Polygon"'))],
            [response(HITS), response(POINTS.replace(b"Punkte_.41", b"Polygone_.41"))],
            [response(HITS), response(POINTS.replace(b"EPSG:4326", b"EPSG:25832"))],
            [response(HITS), TimeoutError()],
        ]
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "snapshot.json"
            output.write_bytes(b"previous")
            for index, replies in enumerate(cases):
                with self.subTest(case=index):
                    self.get.side_effect = replies
                    with self.assertRaises(SourceError):
                        await export_dataset("bottrop", output)
                    self.assertEqual(output.read_bytes(), b"previous")
