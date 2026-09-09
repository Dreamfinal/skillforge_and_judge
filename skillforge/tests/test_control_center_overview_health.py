from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import skillforge.control_center.adapters.rex_views as rex_views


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


def _payload(query: str, data: object) -> dict[str, object]:
    return {
        "schema_version": "control-center-query.v1",
        "query": query,
        "data": data,
    }


class RexOverviewHealthViewTests(unittest.TestCase):
    def test_runtime_gap_is_explicit_and_read_only(self) -> None:
        before = _snapshot()
        view = rex_views.query_rex_overview_health(PROJECT_ROOT)
        self.assertEqual(before, _snapshot())
        self.assertEqual(view["mode"], "read_only")
        self.assertEqual(view["source_of_truth"], "skillforge.control_center.query_api")
        audit = view["audit_health"]
        self.assertEqual(audit["backend_state"], "not_implemented")
        self.assertEqual(audit["verified_error"]["population_error_rate"]["state"], "unavailable")
        self.assertEqual(audit["pending_audits"]["random"]["state"], "unavailable")
        self.assertEqual(audit["pending_audits"]["risk"]["state"], "unavailable")
        self.assertEqual(audit["human_workload"]["review_minutes"]["state"], "unavailable")
        self.assertEqual(audit["certificate"]["scope"]["state"], "unavailable")
        self.assertEqual(audit["certificate"]["expiry"]["state"], "unavailable")
        self.assertEqual(audit["proxy_signals"]["score"]["state"], "unavailable")
        self.assertIsNone(view["overview"]["counts"]["champions"])

        encoded = json.dumps(view, sort_keys=True)
        self.assertNotIn("hidden_label", encoded)
        self.assertNotIn("hidden_labels", encoded)
        self.assertNotIn("ai_recommendation", encoded)
        self.assertNotIn("ai_rationale", encoded)

    def test_available_backend_fields_stay_separate_without_frontend_calculation(self) -> None:
        overview = _payload(
            "overview",
            {
                "status": {"next_task": "SF-C2-T02"},
                "subsystem_health": {"audit": "partial"},
                "counts": {"judges": 1},
                "audit": {"state": "partial"},
                "mutation_capabilities": {"counts": {"AVAILABLE": 0}},
                "hidden_labels": ["must-not-render"],
            },
        )
        audit = _payload(
            "audit",
            {
                "query": "audit",
                "state": "partial",
                "source_ref": "skillforge.judges.audit.summary",
                "source_complete": True,
                "warnings": [],
                "limitations": ["fixture projection only"],
                "data": {
                    "renewal_status": "PENDING_REVIEW",
                    "evidence_claim": "REAL_HUMAN_AUDIT_EVIDENCE_PRESENT",
                    "verified_random_audit": {
                        "status": "AVAILABLE_REAL_HUMAN_RANDOM_AUDIT",
                        "population_error_rate": 0.125,
                        "uncertainty": {"low": 0.02, "high": 0.31},
                        "coverage": {
                            "required_review_count": 8,
                            "selected_count": 8,
                            "selection_shortfall": 0,
                            "completed_real_decisive": 2,
                            "completed_real_abstain": 1,
                            "completed_synthetic_fixture": 3,
                            "pending": 2,
                            "skipped": 0,
                        },
                    },
                    "risk_queue": {
                        "status": "AVAILABLE_RISK_QUEUE_DESCRIPTIVE_ONLY",
                        "selected_count": 4,
                        "completed_real_human_decisive": 1,
                        "completed_synthetic_fixture_decisive": 2,
                        "risk_queue_mismatch_rate": 0.5,
                        "risk_queue_mismatch_count": 1,
                        "population_error_rate_claim_allowed": False,
                    },
                    "workload": {
                        "human_review_minutes": {"status": "AVAILABLE", "minutes": 12.0},
                        "real_human_completed_review_units": 2,
                        "synthetic_fixture_completed_review_units": 3,
                        "selected_unique_decision_count": 9,
                        "queue_backlog_count": 4,
                        "queue_backlog_status": "AVAILABLE_FROM_LEDGER",
                        "missing_workload_is_zero": False,
                    },
                    "certificate": {
                        "scope": {"capability": "source_fidelity", "locale": "th"},
                        "expiry": "2026-10-01T00:00:00Z",
                    },
                    "ai_recommendation": "must-not-render",
                    "ai_rationale": "must-not-render",
                },
            },
        )
        warnings = _payload(
            "warnings",
            [
                {
                    "query": "audit",
                    "state": "partial",
                    "source_ref": "skillforge.judges.audit.summary",
                    "warnings": ["human audit incomplete"],
                    "limitations": ["fixture projection only"],
                    "hidden_labels": ["must-not-render"],
                }
            ],
        )
        view = rex_views.project_rex_overview_health(overview, audit, warnings)
        health = view["audit_health"]

        random = health["coverage"]["random_audit"]
        self.assertEqual(random["real"]["completed_decisive"], 2)
        self.assertEqual(random["real"]["completed_abstain"], 1)
        self.assertEqual(random["synthetic"]["completed_fixture"], 3)
        self.assertEqual(health["pending_audits"]["random"], 2)
        self.assertEqual(health["verified_error"]["population_error_rate"], 0.125)
        self.assertEqual(health["verified_error"]["uncertainty"], {"low": 0.02, "high": 0.31})
        self.assertEqual(health["coverage"]["risk_audit"]["descriptive_mismatch_rate"], 0.5)
        self.assertFalse(
            health["coverage"]["risk_audit"]["population_error_rate_claim_allowed"]
        )
        self.assertEqual(health["pending_audits"]["risk"]["state"], "unavailable")
        self.assertEqual(health["human_workload"]["review_minutes"]["minutes"], 12.0)
        self.assertEqual(health["human_workload"]["completed_units"]["real_human"], 2)
        self.assertEqual(health["human_workload"]["completed_units"]["synthetic_fixture"], 3)
        self.assertEqual(health["certificate"]["scope"]["capability"], "source_fidelity")
        self.assertEqual(health["certificate"]["expiry"], "2026-10-01T00:00:00Z")
        self.assertEqual(health["proxy_signals"]["score"]["state"], "unavailable")
        self.assertEqual(health["proxy_signals"]["coins"]["state"], "unavailable")
        self.assertEqual(health["proxy_signals"]["clicks"]["state"], "unavailable")
        self.assertNotEqual(
            health["verified_error"]["population_error_rate"],
            health["coverage"]["risk_audit"]["descriptive_mismatch_rate"],
        )

        encoded = json.dumps(view, sort_keys=True)
        self.assertNotIn("hidden_labels", encoded)
        self.assertNotIn("ai_recommendation", encoded)
        self.assertNotIn("ai_rationale", encoded)

    def test_runtime_uses_c2_t01_adapter_only_and_malformed_payload_fails_closed(self) -> None:
        responses = {
            "overview": _payload("overview", {}),
            "audit": _payload("audit", {"state": "unavailable"}),
            "warnings": _payload("warnings", []),
        }
        with patch.object(
            rex_views,
            "query_rex_frontend",
            side_effect=lambda root, query: responses[str(query)],
        ) as adapter:
            view = rex_views.query_rex_overview_health(PROJECT_ROOT)
        self.assertEqual(view["audit_health"]["backend_state"], "unavailable")
        self.assertEqual(
            [call.args[1] for call in adapter.call_args_list],
            ["overview", "audit", "warnings"],
        )

        with self.assertRaises(rex_views.RexOverviewHealthViewError):
            rex_views.project_rex_overview_health(
                _payload("audit", {}),
                _payload("audit", {}),
                _payload("warnings", []),
            )

        source = (
            PROJECT_ROOT / "skillforge/control_center/adapters/rex_views.py"
        ).read_text(encoding="utf-8")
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
            "action_contract",
        )
        self.assertFalse(any(any(term in module for term in forbidden) for module in imported_modules))

        package_source = (
            PROJECT_ROOT / "skillforge/control_center/adapters/__init__.py"
        ).read_text(encoding="utf-8")
        self.assertIn("query_rex_overview_health", package_source)
        self.assertIn("project_rex_overview_health", package_source)


if __name__ == "__main__":
    unittest.main()
