from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from skillforge.control_center.query_api import (
    ControlQueryError,
    all_control_query_targets,
    query_control_center,
)
from skillforge.control_center.query_contract import (
    QueryName,
    QueryState,
    all_query_specs,
)
from skillforge.control_center.read_models import (
    build_from_canonical_sources,
    load_canonical_query_results,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

_SENSITIVE_PATHS = (
    "skillforge/current_state.md",
    "skillforge/registry",
    "skillforge/arena-packs",
    "skillforge/capsules",
    "skillforge/champions",
    "skillforge/seasons",
    "skillforge/candidates",
    "skillforge/objects",
    "skillforge/vaults",
    "skillforge/arena",
    "skillforge/cache",
    "skillforge/judges",
    "skillforge/control_center",
)

_EXPECTED_MISSING_CANONICAL_SOURCES = (
    "skillforge/registry/arena-registry.jsonl",
    "skillforge/registry/judge-registry.jsonl",
    "skillforge/registry/champion-registry.jsonl",
)


def _file_fingerprint(path: Path) -> tuple[int, int, str]:
    stat = path.stat()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return stat.st_size, stat.st_mtime_ns, digest


def _snapshot_sensitive_tree(root: Path) -> dict[str, tuple[object, ...]]:
    snapshot: dict[str, tuple[object, ...]] = {}
    for relative in _SENSITIVE_PATHS:
        path = root / relative
        if not path.exists():
            snapshot[relative] = ("missing",)
            continue
        if path.is_file():
            snapshot[relative] = ("file", *_file_fingerprint(path))
            continue
        snapshot[relative] = ("dir",)
        for child in sorted(path.rglob("*"), key=lambda item: item.as_posix()):
            child_relative = child.relative_to(root).as_posix()
            if child.is_dir():
                snapshot[child_relative] = ("dir",)
            elif child.is_file():
                snapshot[child_relative] = ("file", *_file_fingerprint(child))
    return snapshot


def _run_cli(target: str) -> subprocess.CompletedProcess[bytes]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "skillforge",
            "control",
            "query",
            target,
            "--project-root",
            str(PROJECT_ROOT),
        ],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        check=False,
    )


class ControlCenterReadOnlySafetyTests(unittest.TestCase):
    def test_canonical_rebuild_and_every_cli_query_are_no_write(self) -> None:
        before = _snapshot_sensitive_tree(PROJECT_ROOT)

        first_rebuild = build_from_canonical_sources(PROJECT_ROOT)
        second_rebuild = build_from_canonical_sources(PROJECT_ROOT)
        self.assertEqual(first_rebuild, second_rebuild)

        for target in all_control_query_targets():
            with self.subTest(target=target):
                first_query = query_control_center(PROJECT_ROOT, target)
                second_query = query_control_center(PROJECT_ROOT, target)
                self.assertEqual(first_query, second_query)

                completed = _run_cli(target)
                self.assertEqual(completed.returncode, 0, completed.stderr.decode("utf-8", errors="replace"))
                self.assertEqual(completed.stderr, b"")
                expected = json.dumps(first_query, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8") + b"\n"
                self.assertEqual(completed.stdout, expected)

        after = _snapshot_sensitive_tree(PROJECT_ROOT)
        self.assertEqual(before, after)

    def test_current_source_gaps_remain_truthful_and_do_not_materialize_backends(self) -> None:
        for relative in _EXPECTED_MISSING_CANONICAL_SOURCES:
            self.assertFalse((PROJECT_ROOT / relative).exists(), relative)

        before = _snapshot_sensitive_tree(PROJECT_ROOT)
        results = load_canonical_query_results(PROJECT_ROOT)
        query_control_center(PROJECT_ROOT, "all")
        after = _snapshot_sensitive_tree(PROJECT_ROOT)

        self.assertEqual(results[QueryName.PACKS].state, QueryState.UNAVAILABLE)
        self.assertEqual(results[QueryName.JUDGES].state, QueryState.UNAVAILABLE)
        self.assertEqual(results[QueryName.CHAMPIONS].state, QueryState.UNAVAILABLE)
        self.assertEqual(results[QueryName.SEASONS].state, QueryState.EMPTY)
        self.assertEqual(results[QueryName.BOSS_QUEUE].state, QueryState.NOT_IMPLEMENTED)
        self.assertEqual(results[QueryName.AUDIT].state, QueryState.NOT_IMPLEMENTED)
        for relative in _EXPECTED_MISSING_CANONICAL_SOURCES:
            self.assertFalse((PROJECT_ROOT / relative).exists(), relative)
        self.assertEqual(before, after)

    def test_query_failure_is_fail_closed_without_partial_write(self) -> None:
        before = _snapshot_sensitive_tree(PROJECT_ROOT)

        with self.assertRaises(ControlQueryError):
            query_control_center(PROJECT_ROOT, "__c1_t03_invalid__")
        completed = _run_cli("__c1_t03_invalid__")

        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stdout, b"")
        self.assertIn(b"unknown Control Center query", completed.stderr)
        self.assertEqual(before, _snapshot_sensitive_tree(PROJECT_ROOT))

    def test_query_contract_and_views_do_not_create_ui_owned_domain_state(self) -> None:
        for spec in all_query_specs():
            self.assertTrue(spec.read_only)
            self.assertFalse(spec.domain_owner.startswith("skillforge/control_center/"))
            if spec.canonical_source is not None:
                self.assertFalse(spec.canonical_source.startswith("skillforge/control_center/"))

        payload = query_control_center(PROJECT_ROOT, "all")
        encoded = json.dumps(payload, sort_keys=True)
        self.assertNotIn("hidden_label", encoded)
        self.assertNotIn("hidden_labels", encoded)
        self.assertNotIn("ai_recommendation", encoded)
        self.assertNotIn("ai_rationale", encoded)

        capabilities = payload["data"]["overview"]["mutation_capabilities"]
        self.assertTrue(capabilities["actions"])
        self.assertTrue(all(action["auto_promote"] is False for action in capabilities["actions"]))


if __name__ == "__main__":
    unittest.main()
