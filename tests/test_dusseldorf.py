"""Check the Düsseldorf selection and atomic local review path."""
# ruff: noqa: PT009, PT027

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from dusseldorf import (
    ODPDusseldorf,
    ODPDusseldorfError,
    ParkingCollection,
    ParkingRecord,
)

from app.datasets import DATASETS, REVIEW_DATASETS
from app.export import export_dataset
from app.records import SourceError
from collector import run_once


def point(index: int, count: str | None, **properties: str) -> ParkingRecord:
    """Create distinct synthetic IDs at one location."""
    uid = f"00000000-0000-4000-8000-{index:012d}"
    return ParkingRecord.from_feature(
        {
            "id": f"behindertenparkplatz.{uid}",
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [6.8, 51.2]},
            "properties": {
                "_uuid": uid,
                "_dic_id": "behplz",
                "stadt": "Düsseldorf",
                "stadtteil": "Beispiel",
                "anzahl": count,
                "adresse": "Teststraße 1 ",
                "zeitbegrenzung": "werktags 8:00-18:00",
                "_last_update": "2025-07-01",
                **properties,
            },
        }
    )


class DusseldorfTests(unittest.IsolatedAsyncioTestCase):
    """The WFS selection stays outside scheduled delivery."""

    async def test_export(self) -> None:
        """Keep unknown, zero, aggregate capacity and original claims distinct."""
        self.assertNotIn("dusseldorf", DATASETS)
        self.assertIn("dusseldorf", REVIEW_DATASETS)
        records = (
            point(3, "28 Stellplätze"),
            point(1, None),
            point(2, "0 Stellplätze"),
        )
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                ODPDusseldorf,
                "parking_collection",
                return_value=ParkingCollection(records, 3),
            ),
        ):
            output = Path(tmp) / "snapshot.json"
            self.assertEqual(await export_dataset("dusseldorf", output), 3)
            data = json.loads(output.read_bytes())
        self.assertEqual(data["dataset"], "de-duesseldorf")
        self.assertIsNone(data["source"]["licence"])
        self.assertEqual(data["source"]["area"]["municipality"]["code"], "05111000")
        self.assertEqual([row["number"] for row in data["records"]], [None, 0, 28])
        row = data["records"][0]
        self.assertEqual(row["external_id"], records[1].id)
        self.assertEqual(row["source_attributes"], records[1].source_attributes)
        self.assertEqual(row["source_updated_at"], "2025-07-01")
        self.assertEqual(row["street"], "Teststraße 1")
        self.assertEqual(row["access_category"], "general")
        self.assertIsNone(row["orientation"])

    async def test_preserve_last_export(self) -> None:
        """Block selection drift, reservation signals, partial and failed reads."""
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(ODPDusseldorf, "parking_collection") as fetch,
        ):
            output = Path(tmp) / "snapshot.json"
            output.write_bytes(b"last")
            first = point(1, None)
            for record in (
                point(2, None, beschreibung="Personenbezogen"),
                point(2, None, zeitbegrenzung="Reserviert"),
                point(2, None, _dic_id="other"),
                point(2, None, stadt="Köln"),
                point(2, None, adresse=" "),
            ):
                fetch.return_value = ParkingCollection((first, record), 2)
                with self.assertRaises(SourceError):
                    await export_dataset("dusseldorf", output)
            fetch.return_value = ParkingCollection((first,), 2)
            with self.assertRaises(ValueError):
                await export_dataset("dusseldorf", output)
            fetch.side_effect = ODPDusseldorfError("failed")
            with self.assertRaises(SourceError):
                await export_dataset("dusseldorf", output)
            self.assertEqual(output.read_bytes(), b"last")


class DeliveryTests(unittest.TestCase):
    """Exercise the existing uploader with a temporary in-test registration."""

    def test_retry(self) -> None:
        """Retry the same bytes and UUID after an interrupted upload."""
        dataset = REVIEW_DATASETS["dusseldorf"]
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(DATASETS, dusseldorf=dataset),
            patch.object(
                ODPDusseldorf,
                "parking_collection",
                return_value=ParkingCollection((point(1, None),), 1),
            ) as fetch,
        ):
            client = MagicMock()
            client.put_object.side_effect = [TimeoutError, None]
            directory = Path(tmp) / dataset.code
            with self.assertRaises(TimeoutError):
                run_once(client, "test", Path(tmp), "dusseldorf")
            pending = (directory / "pending.json").read_bytes()
            key = run_once(client, "test", Path(tmp), "dusseldorf")
            fetch.assert_awaited_once()
            self.assertEqual(
                key,
                f"municipal/de-duesseldorf/{json.loads(pending)['delivery_id']}.json",
            )
            self.assertEqual((directory / "last.json").read_bytes(), pending)
            self.assertFalse((directory / "pending.json").exists())
            for call in client.put_object.call_args_list:
                self.assertEqual(call.kwargs["Body"], pending)
                self.assertEqual(call.kwargs["IfNoneMatch"], "*")
