"""Check municipal WFS integrity and the local Bielefeld review export."""
# ruff: noqa: PT009, PT027

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp

from app.cities.germany import bielefeld
from app.datasets import DATASETS
from app.export import export_dataset
from app.records import SourceError

GML = (Path(__file__).parent / "fixtures" / "bielefeld.gml").read_bytes()
HITS = (
    b'<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs" '
    b'numberOfFeatures="2"/>'
)


def response(body: bytes) -> MagicMock:
    """Return the raw WFS response through the async HTTP boundary."""
    request = MagicMock()
    request.__aenter__.return_value = MagicMock(read=AsyncMock(return_value=body))
    return request


class BielefeldTests(unittest.IsolatedAsyncioTestCase):
    """Keep distinct source points even when a point represents several bays."""

    def setUp(self) -> None:
        """Use a fixed source to verify the two requests and atomic file writer."""
        session = self.enterContext(patch.object(bielefeld.aiohttp, "ClientSession"))
        self.get = MagicMock()
        session.return_value.__aenter__.return_value = MagicMock(get=self.get)

    async def test_export(self) -> None:
        """Transform positions without rewriting the time window or splitting bays."""
        self.assertNotIn("bielefeld", DATASETS)
        self.get.side_effect = [response(HITS), response(GML)]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "snapshot.json"
            self.assertEqual(await export_dataset("bielefeld", output), 2)
            payload = json.loads(output.read_bytes())
        hits, points = self.get.call_args_list
        self.assertEqual(hits.kwargs["params"]["resultType"], "hits")
        self.assertEqual(points.kwargs["params"]["SRSNAME"], "EPSG:25832")
        for request in (hits, points):
            self.assertEqual(request.args, (bielefeld.URL,))
            self.assertEqual(
                request.kwargs["params"]["TYPENAME"], "parken_schwerbehinderte_p"
            )
            self.assertEqual(request.kwargs["params"]["VERSION"], "1.1.0")
        self.assertEqual(payload["source"]["licence"], "CC-BY-4.0")
        self.assertEqual(payload["source"]["area"]["municipality"]["code"], "05711000")
        self.assertEqual(payload["source_count"], 2)
        row = next(r for r in payload["records"] if r["external_id"] == "51")
        self.assertEqual(
            row["source_attributes"],
            {
                "gid": "51",
                "standort": "Prinzenstraße 14",
                "stadtbez": "Mitte",
                "anzahlpl": "2",
                "zeitlbeg": "Mo.- Fr. 8-17 h (mit Parkscheibe 2 Std.)",
            },
        )
        self.assertEqual(row["number"], 2)
        self.assertIsNone(row["source_updated_at"])
        self.assertEqual(row["geometry"]["type"], "Point")
        x, y = row["geometry"]["coordinates"]
        self.assertAlmostEqual(x, 8.54249374, places=7)
        self.assertAlmostEqual(y, 52.02653492, places=7)

    def test_capacity(self) -> None:
        """Distinguish zero and unknown while retaining the original value."""
        field = b"<ms:anzahlpl>2</ms:anzahlpl>"
        for value, expected in (("0", 0), ("", None), (None, None)):
            replacement = b"" if value is None else field.replace(b"2", value.encode())
            row = bielefeld.parse(GML.replace(field, replacement), 2).records[0]
            self.assertEqual(row["number"], expected)
            self.assertEqual(row["source_attributes"].get("anzahlpl"), value)

    async def test_invalid_download_preserves_previous_file(self) -> None:
        """Reject invalid service responses, identities, locations and restrictions."""
        duplicate = GML.replace(b'.51"', b'.123"').replace(b">51<", b">123<")
        invalid = [
            b"<html/>",
            b"<ServiceExceptionReport/>",
            GML[:-50],
            duplicate,
            GML.replace(b">51<", b">99<"),
            GML.replace(b"EPSG:25832", b"EPSG:4326"),
            GML.replace(b"468610.600000", b"nan"),
            GML.replace(b"5764088.300000", b"4000000"),
            GML.replace(b"gml:Point", b"gml:LineString"),
            GML.replace(b">2</ms:anzahlpl>", b">-1</ms:anzahlpl>"),
            GML.replace(b"Prinzenstra", b"personenbezogen Prinzenstra"),
        ]
        cases = [
            [response(b"<html/>")],
            [response(HITS.replace(b'"2"', b'"0"'))],
            [response(HITS.replace(b'"2"', b'"3"')), response(GML)],
            [response(HITS), aiohttp.ClientConnectionError()],
            [response(HITS), TimeoutError()],
            *([response(HITS), response(body)] for body in invalid),
        ]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "snapshot.json"
            output.write_bytes(b"previous")
            for index, replies in enumerate(cases):
                with self.subTest(case=index):
                    self.get.reset_mock()
                    self.get.side_effect = replies
                    with self.assertRaises(SourceError):
                        await export_dataset("bielefeld", output)
                    self.assertEqual(self.get.call_count, len(replies))
                    self.assertEqual(output.read_bytes(), b"previous")
