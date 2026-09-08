import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from skillforge.cache import (
    CACHE_AUTHORITY,
    CACHE_REBUILDABLE,
    CACHE_ROLE,
    CACHE_SCHEMA_VERSION,
    CacheBoundaryError,
    CacheBuildError,
    CacheCorruptionError,
    CacheSource,
    CacheSourceError,
    delete_cache,
    initialize_cache,
    open_cache,
    query_metadata,
    query_records,
    rebuild_cache,
)


FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "cache"


class CacheBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.temp_path = Path(self.tempdir.name)
        self.cache_path = self.temp_path / "quality.db"
        self.manifest_path = FIXTURE_DIR / "manifest.json"
        self.jsonl_path = FIXTURE_DIR / "records.jsonl"
        self.sources = (
            CacheSource("fixture-manifest", self.manifest_path, "manifest"),
            CacheSource("fixture-records", self.jsonl_path, "jsonl"),
        )

    def test_initialize_creates_explicit_derived_read_only_cache(self):
        result = initialize_cache(self.cache_path)
        metadata = query_metadata(self.cache_path)

        self.assertEqual(result.source_count, 0)
        self.assertEqual(result.record_count, 0)
        self.assertEqual(metadata["cache_role"], CACHE_ROLE)
        self.assertEqual(metadata["rebuildable"], CACHE_REBUILDABLE)
        self.assertEqual(metadata["authority"], CACHE_AUTHORITY)
        self.assertEqual(metadata["cache_schema_version"], str(CACHE_SCHEMA_VERSION))
        self.assertEqual(metadata["source_count"], "0")
        self.assertEqual(metadata["record_count"], "0")

        with open_cache(self.cache_path) as connection:
            with self.assertRaises(sqlite3.OperationalError):
                connection.execute("INSERT INTO cache_metadata VALUES ('x', 'y')")

    def test_rebuild_from_manifest_and_jsonl_supports_query(self):
        result = rebuild_cache(self.cache_path, self.sources)
        rows = query_records(self.cache_path)
        metadata = query_metadata(self.cache_path)

        self.assertEqual(result.source_count, 2)
        self.assertEqual(result.record_count, 3)
        self.assertEqual(len(rows), 3)
        self.assertEqual(
            [(row.source_name, row.record_index) for row in rows],
            [
                ("fixture-manifest", 0),
                ("fixture-records", 0),
                ("fixture-records", 1),
            ],
        )
        self.assertEqual(rows[0].record["capsule_id"], "fixture-capsule-001")
        self.assertEqual(rows[1].record["case_id"], "fixture-case-001")
        self.assertEqual(rows[2].record["outcome"], "revision_pass")
        self.assertEqual(metadata["source_count"], "2")
        self.assertEqual(metadata["record_count"], "3")

        expected_manifest_sha = hashlib.sha256(self.manifest_path.read_bytes()).hexdigest()
        self.assertEqual(rows[0].source_sha256, expected_manifest_sha)

    def test_delete_then_rebuild_is_logically_equivalent(self):
        rebuild_cache(self.cache_path, self.sources)
        before_rows = query_records(self.cache_path)
        before_metadata = query_metadata(self.cache_path)

        delete_cache(self.cache_path)
        self.assertFalse(self.cache_path.exists())

        rebuild_cache(self.cache_path, self.sources)
        self.assertEqual(query_records(self.cache_path), before_rows)
        self.assertEqual(query_metadata(self.cache_path), before_metadata)

    def test_source_order_does_not_change_cache_identity_or_rows(self):
        first_path = self.temp_path / "first.db"
        second_path = self.temp_path / "second.db"
        first = rebuild_cache(first_path, self.sources)
        second = rebuild_cache(second_path, reversed(self.sources))

        self.assertEqual(first.source_set_sha256, second.source_set_sha256)
        self.assertEqual(query_metadata(first_path), query_metadata(second_path))
        self.assertEqual(query_records(first_path), query_records(second_path))

    def test_corrupt_jsonl_is_rejected_without_replacing_existing_cache(self):
        rebuild_cache(self.cache_path, self.sources)
        before_rows = query_records(self.cache_path)
        corrupt_path = self.temp_path / "corrupt.jsonl"
        corrupt_path.write_bytes(b'{"case_id":"truncated"}')
        corrupt_before = corrupt_path.read_bytes()
        bad_sources = (
            self.sources[0],
            CacheSource("broken-records", corrupt_path, "jsonl"),
        )

        with self.assertRaisesRegex(CacheSourceError, "invalid JSONL source"):
            rebuild_cache(self.cache_path, bad_sources)

        self.assertEqual(corrupt_path.read_bytes(), corrupt_before)
        self.assertEqual(query_records(self.cache_path), before_rows)

    def test_invalid_manifest_is_rejected_fail_closed(self):
        invalid_path = self.temp_path / "invalid-manifest.json"
        invalid_path.write_bytes(b'{"id":1,"id":2}')
        before = invalid_path.read_bytes()

        with self.assertRaisesRegex(CacheSourceError, "duplicate object key"):
            rebuild_cache(
                self.cache_path,
                (CacheSource("invalid-manifest", invalid_path, "manifest"),),
            )

        self.assertEqual(invalid_path.read_bytes(), before)
        self.assertFalse(self.cache_path.exists())

    def test_transaction_failure_preserves_sources_and_previous_cache(self):
        rebuild_cache(self.cache_path, self.sources)
        before_rows = query_records(self.cache_path)
        source_bytes = {
            source.path: source.path.read_bytes()
            for source in self.sources
        }

        with patch(
            "skillforge.cache.boundary._insert_snapshot_rows",
            side_effect=sqlite3.OperationalError("simulated transaction failure"),
        ):
            with self.assertRaisesRegex(CacheBuildError, "failed to build derived cache"):
                rebuild_cache(self.cache_path, self.sources)

        self.assertEqual(query_records(self.cache_path), before_rows)
        for source_path, before in source_bytes.items():
            self.assertEqual(source_path.read_bytes(), before)

    def test_cache_target_cannot_alias_source_of_truth(self):
        source_path = self.temp_path / "source.json"
        source_path.write_text('{"id":"authoritative"}\n', encoding="utf-8")
        before = source_path.read_bytes()

        with self.assertRaisesRegex(CacheSourceError, "must not alias"):
            rebuild_cache(
                source_path,
                (CacheSource("authoritative", source_path, "manifest"),),
            )

        self.assertEqual(source_path.read_bytes(), before)

    def test_initialize_refuses_to_overwrite_non_cache_target(self):
        target = self.temp_path / "important.json"
        target.write_text('{"authoritative":true}\n', encoding="utf-8")
        before = target.read_bytes()

        with self.assertRaisesRegex(CacheBuildError, "refusing to overwrite"):
            initialize_cache(target)

        self.assertEqual(target.read_bytes(), before)

    def test_delete_refuses_to_remove_non_cache_target(self):
        target = self.temp_path / "important.jsonl"
        target.write_text('{"id":"keep"}\n', encoding="utf-8")
        before = target.read_bytes()

        with self.assertRaisesRegex(CacheBoundaryError, "refusing to delete"):
            delete_cache(target)

        self.assertEqual(target.read_bytes(), before)

    def test_open_rejects_sqlite_without_derived_metadata(self):
        connection = sqlite3.connect(self.cache_path)
        connection.execute("CREATE TABLE unrelated(id INTEGER PRIMARY KEY)")
        connection.commit()
        connection.close()

        with self.assertRaises(CacheCorruptionError):
            with open_cache(self.cache_path):
                self.fail("plain SQLite file must not be accepted as a derived cache")


if __name__ == "__main__":
    unittest.main()
