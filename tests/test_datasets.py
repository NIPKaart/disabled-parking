"""Exercise registration through the same CLI and collector used by real sources."""
# ruff: noqa: PT009, PT027

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

import boto3
from botocore.stub import ANY, Stubber

from app.datasets import DATASETS, Dataset, SourceDescription, source_names
from app.proposals.netherlands import ndw
from app.records import Collection, SourceError
from collector import run_once
from export import main


class ExampleSource:
    """Supply a normalized fixture without importing a city-specific package."""

    async def collect(self) -> Collection:
        """Return complete source evidence for a registered test dataset."""
        return Collection(
            [
                {
                    "external_id": "source-1",
                    "geometry": {"type": "Point", "coordinates": [5, 51]},
                }
            ],
            total_count=1,
            pages_fetched=1,
            complete=True,
        )


class DatasetTests(unittest.TestCase):
    """A new registration alone must route both export and collection."""

    def test_proposal_admission(self) -> None:
        """Apply the same delivery policy to national proposals."""
        with patch.object(ndw, "ADMISSION", "candidate"):
            self.assertNotIn("ndw", source_names())
            self.assertIn("ndw", source_names(local=True))
        with patch.object(ndw, "ADMISSION", "rejected"):
            self.assertNotIn("ndw", source_names(local=True))

    def test_rejected_municipal_sources(self) -> None:
        """Keep rejected sources out of both CLIs, scheduling and pending retries."""
        client = MagicMock()
        with tempfile.TemporaryDirectory() as directory:
            for city in ("bottrop", "dusseldorf"):
                self.assertEqual(DATASETS[city].admission, "rejected")
                self.assertNotIn(city, source_names())
                self.assertNotIn(city, source_names(local=True))
                with self.assertRaisesRegex(SourceError, "disabled"):
                    run_once(client, "test", Path(directory), city)
            self.assertFalse(list(Path(directory).iterdir()))
        self.assertFalse(client.mock_calls)

    def test_admission(self) -> None:
        """Allow local review but prevent pending retries for inactive sources."""
        dataset = DATASETS["amsterdam"]
        candidate = Dataset(
            dataset.code, dataset.selection, dataset.source, dataset.description
        )
        client = MagicMock()
        with tempfile.TemporaryDirectory() as directory:
            pending = Path(directory) / dataset.code / "pending.json"
            pending.parent.mkdir()
            pending.write_bytes(b"pending")
            for item in (candidate, replace(candidate, admission="rejected")):
                with patch.dict(DATASETS, {"amsterdam": item}):
                    self.assertNotIn("amsterdam", source_names())
                    self.assertEqual(
                        "amsterdam" in source_names(local=True), item == candidate
                    )
                    with self.assertRaisesRegex(SourceError, "disabled"):
                        run_once(client, "test", Path(directory))
                    self.assertEqual(pending.read_bytes(), b"pending")
        self.assertFalse(client.mock_calls)

    def test_registered_source_reaches_cli_and_its_own_bucket_prefix(self) -> None:
        """No exporter, CLI or collector city branch is needed for another source."""
        description = SourceDescription(
            name="Example",
            publisher="Example municipality",
            source_url="https://example.test/data",
            licence=None,
            terms_url="https://example.test/terms",
            attribution="Example municipality",
            country="NL",
            subdivision="NL-NB",
            municipality_scheme="nl-cbs",
            municipality_code="GM9999",
            municipality_name="Example",
            bounds=(4.5, 50.5, 5.5, 51.5),
            expected_interval_hours=24,
        )
        dataset = Dataset(
            "nl-example", "all", ExampleSource, description, admission="active"
        )
        client = boto3.client(
            "s3",
            region_name="auto",
            aws_access_key_id="test",
            aws_secret_access_key="test",  # noqa: S106 - dummy SDK stub credentials
        )
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.dict(DATASETS, {"example": dataset}),
            redirect_stdout(io.StringIO()),
        ):
            output = Path(directory) / "example.json"
            with patch(
                "sys.argv", ["export.py", "--city", "example", "--output", str(output)]
            ):
                main()
            payload = json.loads(output.read_bytes())
            self.assertEqual(payload["dataset"], "nl-example")
            self.assertEqual(payload["selection"], "all")
            self.assertEqual(payload["source"], description.as_dict())
            with Stubber(client) as stub:
                stub.add_response(
                    "put_object",
                    {},
                    {
                        "Bucket": "test",
                        "Key": ANY,
                        "Body": ANY,
                        "ContentType": "application/json",
                        "ContentMD5": ANY,
                        "Metadata": ANY,
                        "IfNoneMatch": "*",
                    },
                )
                key = run_once(client, "test", Path(directory), "example")
                saved = json.loads(
                    (Path(directory) / "nl-example" / "last.json").read_bytes()
                )
                self.assertEqual(
                    key, f"municipal/nl-example/{saved['delivery_id']}.json"
                )
                stub.assert_no_pending_responses()
