from __future__ import annotations

import ast
import json
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from skillforge.cli import main
from skillforge.control_center.adapters import rex_views


PROJECT_ROOT = Path(__file__).resolve().parents[2]
_SENSITIVE_PATHS = (
    "skillforge/current_state.md",
    "skillforge/registry",
    "skillforge/arena-packs",
    "skillforge/capsules",
    "skillforge/champions",
    "skillforge/seasons",
    "skillforge/judges",
)


def _fingerprint(path: Path) -> tuple[int, int, str]:
    import hashlib

    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot() -> dict[str, tuple[int, int, str]]:
    snapshot: dict[str, tuple[int, int, str]] = {}
    for relative in _SENSITIVE_PATHS:
        path = PROJECT_ROOT / relative
        if path.is_file():
            snapshot[relative] = _fingerprint(path)
        elif path.is_dir():
            for item in sorted(candidate for candidate in path.rglob("*") if candidate.is_file()):
                snapshot[str(item.relative_to(PROJECT_ROOT))] = _fingerprint(item)
    return snapshot


def _payload(query: str, data: object) -> dict[str, object]:
    return {
        "schema_version": "control-center-query.v1",
        "query": query,
        "data": data,
    }


class RexWarningViewTests(TestCase):
    def test_runtime_keeps_specialized_warning_gaps_explicit_and_read_only(self) -> None:
        before = _snapshot()
        view = rex_views.query_rex_warnings(PROJECT_ROOT)
        self.assertEqual(before, _snapshot())

        self.assertEqual(view["mode"], "read_only")
        self.assertEqual(view["source_of_truth"], "skillforge.control_center.query_api")
        self.assertEqual(view["stale_documents"]["state"], "unavailable")
        self.assertEqual(view["stale_documents"]["backend_state"], "not_implemented")
        self.assertEqual(view["protected_paths"]["state"], "unavailable")
        self.assertEqual(view["protected_paths"]["backend_state"], "not_implemented")

        queries = {item["query"] for item in view["warnings"]}
        self.assertTrue({"packs", "judges", "champions", "boss_queue", "audit"}.issubset(queries))
        self.assertNotIn("docs", queries)
        self.assertNotIn("protected_paths", queries)

    def test_projection_whitelists_c1_warning_fields_and_does_not_fabricate_findings(self) -> None:
        payload = _payload(
            "warnings",
            [
                {
                    "query": "audit",
                    "state": "partial",
                    "source_ref": "skillforge.judges.audit.summary",
                    "warnings": ["human audit incomplete"],
                    "limitations": ["fixture projection only"],
                    "hidden_labels": ["must-not-render"],
                    "ai_recommendation": "must-not-render",
                    "stale_documents": ["must-not-render"],
                    "protected_paths": ["must-not-render"],
                    "git_status": ["must-not-render"],
                }
            ],
        )

        view = rex_views.project_rex_warnings(payload)
        self.assertEqual(
            set(view["warnings"][0]),
            {"query", "state", "source_ref", "warnings", "limitations"},
        )
        self.assertEqual(view["stale_documents"]["backend_state"], "not_implemented")
        self.assertEqual(view["protected_paths"]["backend_state"], "not_implemented")

        encoded = json.dumps(view, sort_keys=True)
        self.assertNotIn("must-not-render", encoded)
        self.assertNotIn("hidden_labels", encoded)
        self.assertNotIn("ai_recommendation", encoded)
        self.assertNotIn("git_status", encoded)

    def test_runtime_uses_rex_adapter_only_and_malformed_payload_fails_closed(self) -> None:
        response = _payload("warnings", [])
        with patch.object(rex_views, "query_rex_frontend", return_value=response) as adapter:
            view = rex_views.query_rex_warnings(PROJECT_ROOT)
        self.assertEqual(view["warnings"], [])
        adapter.assert_called_once_with(PROJECT_ROOT, "warnings")

        with self.assertRaises(rex_views.RexOverviewHealthViewError):
            rex_views.project_rex_warnings(_payload("audit", []))

        source = (PROJECT_ROOT / "skillforge/control_center/adapters/rex_views.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(source)
        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                prefix = "." * node.level
                imported_modules.add(prefix + (node.module or ""))
        self.assertIn(".rex", imported_modules)
        forbidden = (
            "query_api",
            "read_models",
            "registry",
            "judges",
            "champions",
            "seasons",
            "docs",
            "subprocess",
            "git",
        )
        self.assertFalse(any(any(term in module for term in forbidden) for module in imported_modules))

        package_source = (
            PROJECT_ROOT / "skillforge/control_center/adapters/__init__.py"
        ).read_text(encoding="utf-8")
        self.assertIn("query_rex_warnings", package_source)
        self.assertIn("project_rex_warnings", package_source)

    def test_cli_warning_query_still_works_when_frontend_query_fails(self) -> None:
        stdout = StringIO()
        stderr = StringIO()
        with patch.object(rex_views, "query_rex_frontend", side_effect=RuntimeError("frontend down")):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                result = main(
                    [
                        "control",
                        "query",
                        "warnings",
                        "--project-root",
                        str(PROJECT_ROOT),
                    ]
                )
        self.assertEqual(result, 0, stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["query"], "warnings")
        self.assertIsInstance(payload["data"], list)
