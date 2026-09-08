from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from skillforge.capture.object_store import (
    InvalidObjectDigestError,
    ObjectIntegrityError,
    ObjectNotFoundError,
    ObjectStore,
    hash_file,
    hash_stream,
)


class _GuardedStream(io.BytesIO):
    def __init__(self, payload: bytes, max_read: int) -> None:
        super().__init__(payload)
        self.max_read = max_read
        self.read_sizes: list[int] = []

    def read(self, size: int | None = -1) -> bytes:
        if size is None or size <= 0 or size > self.max_read:
            raise AssertionError(f"unbounded read requested: {size}")
        self.read_sizes.append(size)
        return super().read(size)


class ObjectStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.tempdir.name)
        self.store_root = self.workspace / "objects"
        self.store = ObjectStore(self.store_root, chunk_size=7)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def _source(self, name: str, payload: bytes) -> Path:
        path = self.workspace / name
        path.write_bytes(payload)
        return path

    def test_identical_sources_deduplicate_to_one_canonical_payload(self) -> None:
        payload = b"same immutable evidence\n" * 9
        first = self._source("first.md", payload)
        second = self._source("second.md", payload)

        first_record = self.store.put_file(first, source_ref="fixture:first")
        second_record = self.store.put_file(second, source_ref="fixture:second")

        expected_hash = hashlib.sha256(payload).hexdigest()
        expected_path = self.store_root / "sha256" / expected_hash[:2] / expected_hash[2:]
        self.assertEqual(first_record.sha256, expected_hash)
        self.assertEqual(second_record.sha256, expected_hash)
        self.assertTrue(first_record.created_new)
        self.assertFalse(second_record.created_new)
        self.assertEqual(first_record.object_relpath, f"sha256/{expected_hash[:2]}/{expected_hash[2:]}")
        self.assertEqual(expected_path.read_bytes(), payload)
        payload_files = [path for path in (self.store_root / "sha256").rglob("*") if path.is_file()]
        self.assertEqual(payload_files, [expected_path])

    def test_hash_stream_reads_only_bounded_chunks(self) -> None:
        payload = bytes(range(64)) * 4
        stream = _GuardedStream(payload, max_read=13)

        digest, size_bytes = hash_stream(stream, chunk_size=13)

        self.assertEqual(digest, hashlib.sha256(payload).hexdigest())
        self.assertEqual(size_bytes, len(payload))
        self.assertGreater(len(stream.read_sizes), 1)
        self.assertTrue(all(size == 13 for size in stream.read_sizes))

    def test_metadata_record_contains_hash_size_name_and_source_reference(self) -> None:
        payload = b"metadata"
        source = self._source("source.txt", payload)

        record = self.store.put_file(source, original_name="original.txt", source_ref="manual:source-a")
        serialized = record.as_record()

        self.assertEqual(serialized["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(serialized["size_bytes"], len(payload))
        self.assertEqual(serialized["original_name"], "original.txt")
        self.assertEqual(serialized["source_ref"], "manual:source-a")
        self.assertTrue(str(serialized["object_relpath"]).startswith("sha256/"))

    def test_atomic_finalization_publishes_only_complete_temp_payload(self) -> None:
        payload = b"atomic payload" * 23
        source = self._source("atomic.bin", payload)
        expected_hash = hashlib.sha256(payload).hexdigest()
        final_path = self.store.object_path(expected_hash)
        real_replace = os.replace
        observations: list[tuple[bool, bytes]] = []

        def checked_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
            observations.append((Path(dst).exists(), Path(src).read_bytes()))
            real_replace(src, dst)

        with mock.patch("skillforge.capture.object_store.os.replace", side_effect=checked_replace):
            self.store.put_file(source)

        self.assertEqual(observations, [(False, payload)])
        self.assertEqual(final_path.read_bytes(), payload)

    def test_failed_finalization_leaves_no_completed_object_or_temp_payload(self) -> None:
        payload = b"interrupted write"
        source = self._source("fail.bin", payload)
        expected_hash = hashlib.sha256(payload).hexdigest()
        final_path = self.store.object_path(expected_hash)

        with mock.patch("skillforge.capture.object_store.os.replace", side_effect=OSError("simulated failure")):
            with self.assertRaises(OSError):
                self.store.put_file(source)

        self.assertFalse(final_path.exists())
        staging_dir = self.store_root / ".tmp"
        self.assertEqual([path for path in staging_dir.iterdir() if path.is_file()], [])

    def test_failed_temp_write_never_publishes_final_object(self) -> None:
        payload = b"write failure before publish"
        source = self._source("write-fail.bin", payload)
        expected_hash = hashlib.sha256(payload).hexdigest()
        final_path = self.store.object_path(expected_hash)

        with mock.patch("skillforge.capture.object_store.os.fsync", side_effect=OSError("simulated fsync failure")):
            with self.assertRaises(OSError):
                self.store.put_file(source)

        self.assertFalse(final_path.exists())
        staging_dir = self.store_root / ".tmp"
        self.assertEqual([path for path in staging_dir.iterdir() if path.is_file()], [])

    def test_verify_object_passes_for_untampered_object(self) -> None:
        source = self._source("verify.bin", b"verified bytes")
        record = self.store.put_file(source)

        self.assertTrue(self.store.verify_object(record.sha256))

    def test_tamper_fails_closed_and_rehash_does_not_validate_old_object(self) -> None:
        source = self._source("tamper.bin", b"trusted bytes")
        record = self.store.put_file(source)
        object_path = self.store.object_path(record.sha256)
        object_path.write_bytes(b"tampered bytes")

        with self.assertRaises(ObjectIntegrityError):
            self.store.verify_object(record.sha256)

        tampered_hash, _ = hash_file(object_path, chunk_size=3)
        self.assertNotEqual(tampered_hash, record.sha256)
        with self.assertRaises(ObjectNotFoundError):
            self.store.verify_object(tampered_hash)
        with self.assertRaises(ObjectIntegrityError):
            self.store.put_file(source)
        self.assertEqual(object_path.read_bytes(), b"tampered bytes")

    def test_retrieval_is_read_only_and_does_not_mutate_object(self) -> None:
        payload = b"read-only object"
        source = self._source("read.bin", payload)
        record = self.store.put_file(source)
        before_hash, before_size = hash_file(self.store.object_path(record.sha256), chunk_size=4)

        with self.store.open_object(record.sha256) as handle:
            self.assertFalse(handle.writable())
            self.assertEqual(handle.read(), payload)
        self.assertEqual(b"".join(self.store.iter_object(record.sha256, chunk_size=5)), payload)

        after_hash, after_size = hash_file(self.store.object_path(record.sha256), chunk_size=4)
        self.assertEqual((after_hash, after_size), (before_hash, before_size))
        self.assertTrue(self.store.verify_object(record.sha256))

    def test_source_file_is_not_modified(self) -> None:
        payload = b"source remains untouched\n"
        source = self._source("source.md", payload)
        before_stat = source.stat()

        self.store.put_file(source)

        after_stat = source.stat()
        self.assertEqual(source.read_bytes(), payload)
        self.assertEqual(after_stat.st_size, before_stat.st_size)
        self.assertEqual(after_stat.st_mtime_ns, before_stat.st_mtime_ns)

    def test_artifact_is_stored_as_data_and_never_imported_or_executed(self) -> None:
        marker = self.workspace / "executed.marker"
        script = f"from pathlib import Path\nPath({str(marker)!r}).write_text('executed')\n".encode("utf-8")
        source = self._source("untrusted.py", script)

        record = self.store.put_file(source)

        self.assertFalse(marker.exists())
        with self.store.open_object(record.sha256) as handle:
            self.assertEqual(handle.read(), script)
        self.assertFalse(marker.exists())

    def test_invalid_digest_cannot_escape_content_address_layout(self) -> None:
        with self.assertRaises(InvalidObjectDigestError):
            self.store.object_path("../../production")
        with self.assertRaises(InvalidObjectDigestError):
            self.store.verify_object("not-a-sha256")


if __name__ == "__main__":
    unittest.main()
