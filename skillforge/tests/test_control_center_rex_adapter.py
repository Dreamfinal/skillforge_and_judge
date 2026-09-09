from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import skillforge.control_center.adapters.rex as rex_adapter
from skillforge.control_center.query_api import (
    ControlQueryError,
    all_control_query_targets,
    query_control_center,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
_SENSITIVE_PATHS = (
    "skillforge/current_state.md",
    "skillforge/registry",
    "skillforge/arena-packs",
    "skillforge/capsules",
    "skillforge/champions",
    "skillforge/seasons",
    "skillforge/judges",
    "skillforge/control_center",
)


def _fingerprint(path: Path) -> tuple[int, int, str]:
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot() -> dict[str, tuple[object, ...]]:
    snapshot: dict[str, tuple[object, ...]] = {}
    for relative in _SENSITIVE_PATHS:
        path = PROJECT_ROOT / relative
        if not path.exists():
            snapshot[relative] = ("missing",)
            continue
        if path.is_file():
            snapshot[relative] = ("file", *_fingerprint(path))
            continue
        snapshot[relative] = ("dir",)
        for child in sorted(path.rglob("*"), key=lambda item: item.as_posix()):
            child_relative = child.relative_to(PROJECT_ROOT).as_posix()
            if child.is_dir():
                snapshot[child_relative] = ("dir",)
            elif child.is_file():
                snapshot[child_relative] = ("file", *_fingerprint(child))
    return snapshot


def _cli_query(target: str) -> subprocess.CompletedProcess[bytes]:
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


class RexFrontendAdapterTests(unittest.TestCase):
    def test_contract_is_read_only_and_delegates_to_c1_query_api_unchanged(self) -> None:
        contract = rex_adapter.rex_frontend_adapter_contract()
        self.assertEqual(contract["schema_version"], "skillforge-rex-frontend-adapter.v1")
        self.assertEqual(contract["mode"], "read_only")
        self.assertEqual(contract["source_of_truth"], "skillforge.control_center.query_api")
        self.assertEqual(tuple(contract["query_targets"]), all_control_query_targets())
        self.assertEqual(tuple(contract["mutation_actions"]), ())
        self.assertFalse(contract["frontend_owns_domain_state"])

        sentinel = {
            "schema_version": "control-center-query.v1",
            "query": "seasons",
            "data": {"state": "partial", "limitations": ["backend truth"]},
        }
        with patch.object(rex_adapter, "query_control_center", return_value=sentinel) as backend:
            actual = rex_adapter.query_rex_frontend(PROJECT_ROOT, "seasons")
        self.assertIs(actual, sentinel)
        backend.assert_called_once_with(PROJECT_ROOT, "seasons")

    def test_real_backend_truth_and_redaction_are_preserved_without_frontend_logic(self) -> None:
        for target in all_control_query_targets():
            with self.subTest(target=target):
                self.assertEqual(
                    rex_adapter.query_rex_frontend(PROJECT_ROOT, target),
                    query_control_center(PROJECT_ROOT, target),
                )

        encoded = json.dumps(rex_adapter.query_rex_frontend(PROJECT_ROOT, "all"), sort_keys=True)
        self.assertNotIn("hidden_label", encoded)
        self.assertNotIn("hidden_labels", encoded)
        self.assertNotIn("ai_recommendation", encoded)
        self.assertNotIn("ai_rationale", encoded)

    def test_adapter_import_boundary_and_reads_create_no_domain_state(self) -> None:
        source = (PROJECT_ROOT / "skillforge/control_center/adapters/rex.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                prefix = "." * node.level
                imported_modules.add(prefix + (node.module or ""))

        self.assertIn("..query_api", imported_modules)
        forbidden = (
            "read_models",
            "registry",
            "judges",
            "champions",
            "seasons",
            "action_contract",
        )
        self.assertFalse(any(any(term in module for term in forbidden) for module in imported_modules))

        before = _snapshot()
        rex_adapter.query_rex_frontend(PROJECT_ROOT, "all")
        rex_adapter.rex_frontend_adapter_contract()
        self.assertEqual(before, _snapshot())

    def test_invalid_query_fails_closed_and_cli_does_not_depend_on_frontend_adapter(self) -> None:
        before = _snapshot()
        with self.assertRaises(ControlQueryError):
            rex_adapter.query_rex_frontend(PROJECT_ROOT, "__c2_t01_invalid__")
        self.assertEqual(before, _snapshot())

        cli_source = (PROJECT_ROOT / "skillforge/cli.py").read_text(encoding="utf-8")
        self.assertNotIn("control_center.adapters", cli_source)
        completed = _cli_query("overview")
        self.assertEqual(completed.returncode, 0, completed.stderr.decode("utf-8", errors="replace"))
        self.assertEqual(completed.stderr, b"")


if __name__ == "__main__":
    unittest.main()
