import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from skillforge.jsonl import (
    DuplicateKeyError,
    JsonlCorruptionError,
    JsonlKeyError,
    append_record,
    compact_jsonl,
    read_records,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class JsonlHelperTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.path = Path(self.tempdir.name) / "records.jsonl"

    def test_append_preserves_existing_bytes_and_reads_records(self):
        append_record(self.path, {"id": "one", "value": 1}, key_field="id")
        before = self.path.read_bytes()
        append_record(self.path, {"id": "two", "value": "สวัสดี"}, key_field="id")
        after = self.path.read_bytes()

        self.assertTrue(after.startswith(before))
        self.assertTrue(after.endswith(b"\n"))
        self.assertEqual(
            read_records(self.path),
            [
                {"id": "one", "value": 1},
                {"id": "two", "value": "สวัสดี"},
            ],
        )

    def test_duplicate_key_is_rejected_without_mutation(self):
        append_record(self.path, {"id": "same", "value": 1}, key_field="id")
        before = self.path.read_bytes()
        with self.assertRaisesRegex(DuplicateKeyError, "duplicate id"):
            append_record(self.path, {"id": "same", "value": 2}, key_field="id")
        self.assertEqual(self.path.read_bytes(), before)

    def test_missing_or_empty_key_is_rejected(self):
        with self.assertRaises(JsonlKeyError):
            append_record(self.path, {"value": 1}, key_field="id")
        with self.assertRaises(JsonlKeyError):
            append_record(self.path, {"id": " "}, key_field="id")
        self.assertFalse(self.path.exists())

    def test_corruption_is_detected_and_append_fails_closed(self):
        original = b'{"id":"one"}\n{"id":"broken"'
        self.path.write_bytes(original)
        with self.assertRaises(JsonlCorruptionError):
            read_records(self.path)
        with self.assertRaises(JsonlCorruptionError):
            append_record(self.path, {"id": "two"}, key_field="id")
        self.assertEqual(self.path.read_bytes(), original)

    def test_blank_or_non_object_records_are_corruption(self):
        for payload in (b'{"id":"one"}\n\n', b'[1,2,3]\n'):
            with self.subTest(payload=payload):
                self.path.write_bytes(payload)
                with self.assertRaises(JsonlCorruptionError):
                    read_records(self.path)

    def test_nonstandard_constants_and_duplicate_object_keys_are_corruption(self):
        for payload in (b'{"id":"one","value":NaN}\n', b'{"id":"one","id":"two"}\n'):
            with self.subTest(payload=payload):
                self.path.write_bytes(payload)
                with self.assertRaises(JsonlCorruptionError):
                    read_records(self.path)

    def test_compaction_uses_valid_unique_records(self):
        append_record(self.path, {"id": "one", "drop": True}, key_field="id")
        append_record(self.path, {"id": "two", "drop": False}, key_field="id")
        compact_jsonl(
            self.path,
            [{"id": "two", "drop": False}],
            key_field="id",
        )
        self.assertEqual(read_records(self.path), [{"drop": False, "id": "two"}])

        before = self.path.read_bytes()
        with self.assertRaises(DuplicateKeyError):
            compact_jsonl(
                self.path,
                [{"id": "two"}, {"id": "two"}],
                key_field="id",
            )
        self.assertEqual(self.path.read_bytes(), before)

    def test_compaction_refuses_to_overwrite_corrupt_source(self):
        original = b'{"id":"broken"'
        self.path.write_bytes(original)
        with self.assertRaises(JsonlCorruptionError):
            compact_jsonl(self.path, [{"id": "replacement"}], key_field="id")
        self.assertEqual(self.path.read_bytes(), original)

    def test_process_interruption_before_replace_keeps_original_valid(self):
        append_record(self.path, {"id": "one", "value": 1}, key_field="id")
        before = self.path.read_bytes()
        script = """
import os
import sys
import skillforge.jsonl as jsonl

def interrupt_before_replace(source, destination):
    os._exit(73)

jsonl.os.replace = interrupt_before_replace
jsonl.append_record(sys.argv[1], {"id": "two", "value": 2}, key_field="id")
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", script, str(self.path)],
            cwd=PROJECT_ROOT,
            check=False,
        )
        self.assertEqual(result.returncode, 73)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(read_records(self.path), [{"id": "one", "value": 1}])

    def test_compaction_interruption_before_replace_keeps_original_valid(self):
        append_record(self.path, {"id": "one", "value": 1}, key_field="id")
        append_record(self.path, {"id": "two", "value": 2}, key_field="id")
        before = self.path.read_bytes()
        script = """
import os
import sys
import skillforge.jsonl as jsonl

def interrupt_before_replace(source, destination):
    os._exit(74)

jsonl.os.replace = interrupt_before_replace
jsonl.compact_jsonl(sys.argv[1], [{"id": "two", "value": 2}], key_field="id")
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", script, str(self.path)],
            cwd=PROJECT_ROOT,
            check=False,
        )
        self.assertEqual(result.returncode, 74)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(
            read_records(self.path),
            [{"id": "one", "value": 1}, {"id": "two", "value": 2}],
        )

    def test_two_processes_do_not_lose_distinct_appends(self):
        script = """
import sys
from skillforge.jsonl import append_record
append_record(sys.argv[1], {"id": sys.argv[2]}, key_field="id")
"""
        processes = [
            subprocess.Popen(
                [sys.executable, "-B", "-c", script, str(self.path), f"id-{index}"],
                cwd=PROJECT_ROOT,
            )
            for index in range(4)
        ]
        returncodes = [process.wait(timeout=15) for process in processes]
        self.assertEqual(returncodes, [0, 0, 0, 0])
        self.assertEqual(
            {row["id"] for row in read_records(self.path)},
            {"id-0", "id-1", "id-2", "id-3"},
        )


if __name__ == "__main__":
    unittest.main()