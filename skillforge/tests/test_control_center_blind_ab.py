"""SF-C3-T01 blind A/B presentation mechanics tests.

J5 audit data in this suite is deterministic fixture mechanics only.  No human
audit, model evaluation, certification, or Control Center mutation is performed.
"""

from __future__ import annotations

import ast
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
from typing import Any
import unittest

from skillforge.cli import main
import skillforge.control_center.adapters.rex_boss_review as rex_boss_review
from skillforge.identifiers import generate_identifier
from skillforge.judges.audit import (
    build_audit_ledger,
    build_audit_plan,
    load_frozen_audit_policy,
)
from skillforge.judges.feedback import BossFeedbackReviewSession


PROJECT_ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = (
    PROJECT_ROOT
    / "skillforge"
    / "judges"
    / "config"
    / "certification-policies"
    / "sf-j5-t00.v1.json"
)
_SENSITIVE_PATHS = (
    "skillforge/current_state.md",
    "skillforge/registry",
    "skillforge/arena-packs",
    "skillforge/capsules",
    "skillforge/champions",
    "skillforge/seasons",
    "skillforge/judges",
    "pipeline/run.py",
    "teremetry/current_state.md",
)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _population(count: int = 24) -> list[dict[str, Any]]:
    decisions: list[dict[str, Any]] = []
    patterns = (("PASS", "high"), ("FAIL", "high"), ("PASS", "lower"), ("FAIL", "lower"))
    for index in range(count):
        verdict, confidence = patterns[index % len(patterns)]
        triggers: list[str] = []
        if index in {0, 5, 10}:
            triggers.append("critical_finding")
        if index in {3, 8}:
            triggers.append("clean_work_rejected")
        decisions.append(
            {
                "decision_id": f"decision-{index:03d}",
                "judgment_sha256": _digest(f"judgment-{index}"),
                "verdict": verdict,
                "confidence_band": confidence,
                "in_scope": True,
                "random_eligible": True,
                "strata": {
                    "criterion": f"A{1 + (index % 3)}",
                    "locale": "en" if index % 2 == 0 else "th",
                },
                "risk_triggers": triggers,
            }
        )
    return decisions


def _backend_artifacts(*, with_skip: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    policy = load_frozen_audit_policy(POLICY_PATH, profile="proof_only", mechanics_only=True)
    plan = build_audit_plan(
        _population(),
        frozen_policy=policy,
        population_frame_id="c3-t01-fixture-frame",
        seed="c3-t01-seed",
        created_at="2026-09-10T02:00:00+07:00",
    )
    reviews: list[dict[str, Any]] = []
    if with_skip:
        first = plan["random_audit"]["queue"][0]
        reviews.append(
            {
                "decision_id": first["decision_id"],
                "review_id": "c3-t01-synthetic-skip",
                "status": "SKIPPED",
                "evidence_origin": "synthetic_fixture",
                "reason": "fixture-only missingness; no replacement and no completed audit",
            }
        )
    ledger = build_audit_ledger(
        plan,
        reviews=reviews,
        created_at="2026-09-10T02:01:00+07:00",
    )
    return plan, ledger


def _review_case(plan: dict[str, Any]) -> dict[str, Any]:
    selection = plan["random_audit"]["queue"][0]
    return {
        "selection_id": selection["selection_id"],
        "decision_id": selection["decision_id"],
        "output_a": "Anonymous output A",
        "output_b": "Anonymous output B",
        "admissible_evidence": [
            {
                "evidence_id": "source-span-1",
                "kind": "source_span",
                "source_ref": "fixture://source/1",
                "excerpt": "Admissible source evidence remains visible.",
            }
        ],
        "candidate_a_id": "candidate-secret-a",
        "candidate_b_id": "candidate-secret-b",
        "hidden_labels": ["hidden-test-label"],
        "ai_verdict": "A",
        "ai_rationale": "must stay hidden before lock",
    }


def _open_state() -> dict[str, Any]:
    return {
        "first_pass_locked": False,
        "blind_lock_sha256": None,
        "first_pass_abstained": None,
        "first_pass_verdict": None,
        "first_pass_locked_at": None,
        "ai_recommendation_revealed": False,
    }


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


class RexBlindABPresentationTests(unittest.TestCase):
    def test_random_and_risk_queues_stay_separate_with_backend_coverage(self) -> None:
        plan, ledger = _backend_artifacts(with_skip=True)
        view = rex_boss_review.project_rex_blind_ab_presentation(
            plan, ledger, _review_case(plan), _open_state()
        )

        queues = view["audit_queues"]
        self.assertEqual(set(queues), {"random", "risk"})
        self.assertEqual(queues["random"]["selection_channel"], "random")
        self.assertEqual(queues["risk"]["selection_channel"], "risk")
        self.assertEqual(queues["random"]["coverage"], ledger["counts"]["random"])
        self.assertEqual(queues["risk"]["coverage"], ledger["counts"]["risk"])
        self.assertGreater(queues["random"]["coverage"]["pending"], 0)
        self.assertGreaterEqual(queues["random"]["coverage"]["skipped"], 1)
        self.assertEqual(queues["random"]["coverage"]["completed_real_human"], 0)
        self.assertEqual(queues["risk"]["coverage"]["completed_real_human"], 0)
        self.assertFalse(queues["risk"]["population_estimate_allowed"])
        self.assertNotIn("population_error_rate", json.dumps(view, sort_keys=True))

    def test_first_pass_hides_identity_ai_and_preserves_admissible_evidence(self) -> None:
        plan, ledger = _backend_artifacts()
        case = _review_case(plan)
        assistance = {
            "suggestion": "prefer A",
            "rationale": "AI rationale must remain hidden",
            "provenance": "ai_proposed",
        }
        view = rex_boss_review.project_rex_blind_ab_presentation(
            plan,
            ledger,
            case,
            _open_state(),
            ai_assistance=assistance,
        )

        review = view["review"]
        self.assertEqual(review["candidate_identity"], {"state": "hidden"})
        self.assertEqual(review["independent_first_pass"]["state"], "open")
        self.assertEqual(review["assisted_second_pass"], {"state": "hidden"})
        self.assertEqual(review["admissible_evidence"], case["admissible_evidence"])
        self.assertEqual([item["anonymous_label"] for item in review["outputs"]], ["A", "B"])

        encoded = json.dumps(view, sort_keys=True)
        for secret in (
            "candidate-secret-a",
            "candidate-secret-b",
            "hidden-test-label",
            "prefer A",
            "AI rationale must remain hidden",
            "ai_proposed",
        ):
            self.assertNotIn(secret, encoded)
        self.assertNotIn("judge_verdict", encoded)
        self.assertNotIn("ai_verdict", encoded)

    def test_abstention_lock_enables_assisted_second_pass_without_rewriting_first_pass(self) -> None:
        plan, ledger = _backend_artifacts()
        session = BossFeedbackReviewSession(
            case_id=generate_identifier("case_id", fixture="c3-t01-abstain"),
            actor="boss",
            source_id="fixture-source",
            source_version="fixture-v1",
            source_sha256="a" * 64,
        )
        locked_at = "2026-09-10T02:05:00+07:00"
        lock_sha = session.lock_first_pass(locked_at=locked_at, abstain=True)
        session.reveal_ai_recommendation("post-lock fixture suggestion")
        state = {
            "first_pass_locked": session.first_pass_locked,
            "blind_lock_sha256": lock_sha,
            "first_pass_abstained": True,
            "first_pass_verdict": None,
            "first_pass_locked_at": locked_at,
            "ai_recommendation_revealed": session.ai_recommendation_revealed,
        }

        hidden = rex_boss_review.project_rex_blind_ab_presentation(
            plan, ledger, _review_case(plan), state
        )
        revealed = rex_boss_review.project_rex_blind_ab_presentation(
            plan,
            ledger,
            _review_case(plan),
            state,
            ai_assistance={
                "suggestion": "post-lock fixture suggestion",
                "rationale": "fixture assistance only",
                "provenance": "ai_proposed",
            },
            reveal_assistance=True,
        )

        self.assertEqual(
            hidden["review"]["independent_first_pass"],
            revealed["review"]["independent_first_pass"],
        )
        first_pass = revealed["review"]["independent_first_pass"]
        self.assertEqual(first_pass["state"], "locked")
        self.assertTrue(first_pass["abstained"])
        self.assertIsNone(first_pass["verdict"])
        self.assertEqual(first_pass["blind_lock_sha256"], lock_sha)
        assisted = revealed["review"]["assisted_second_pass"]
        self.assertEqual(assisted["state"], "revealed")
        self.assertEqual(assisted["provenance"], "ai_proposed")
        self.assertEqual(revealed["review"]["candidate_identity"], {"state": "hidden"})

    def test_suggestion_reveal_before_lock_fails_closed(self) -> None:
        plan, ledger = _backend_artifacts()
        with self.assertRaises(rex_boss_review.RexBlindABPresentationError):
            rex_boss_review.project_rex_blind_ab_presentation(
                plan,
                ledger,
                _review_case(plan),
                _open_state(),
                ai_assistance={
                    "suggestion": "must not reveal",
                    "rationale": "must not reveal",
                    "provenance": "ai_proposed",
                },
                reveal_assistance=True,
            )

        forged_state = _open_state()
        forged_state["ai_recommendation_revealed"] = True
        with self.assertRaises(rex_boss_review.RexBlindABPresentationError):
            rex_boss_review.project_rex_blind_ab_presentation(
                plan, ledger, _review_case(plan), forged_state
            )

    def test_forbidden_evidence_fails_closed_and_cli_backend_remains_independent(self) -> None:
        plan, ledger = _backend_artifacts()
        case = _review_case(plan)
        case["admissible_evidence"] = [
            {"evidence_id": "bad", "hidden_labels": ["must-not-enter-blind-view"]}
        ]
        with self.assertRaises(rex_boss_review.RexBlindABPresentationError):
            rex_boss_review.project_rex_blind_ab_presentation(
                plan, ledger, case, _open_state()
            )

        stdout = StringIO()
        stderr = StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(
                ["control", "query", "audit", "--project-root", str(PROJECT_ROOT)]
            )
        self.assertEqual(exit_code, 0, stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["query"], "audit")
        self.assertEqual(payload["data"]["state"], "not_implemented")

    def test_presentation_is_read_only_and_has_no_domain_backend_import(self) -> None:
        plan, ledger = _backend_artifacts()
        before = _snapshot()
        view = rex_boss_review.project_rex_blind_ab_presentation(
            plan, ledger, _review_case(plan), _open_state()
        )
        self.assertEqual(before, _snapshot())
        self.assertEqual(view["mode"], "read_only")

        source = (
            PROJECT_ROOT / "skillforge/control_center/adapters/rex_boss_review.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                prefix = "." * node.level
                imported_modules.add(prefix + (node.module or ""))
        forbidden = (
            "judges",
            "query_api",
            "read_models",
            "action_contract",
            "registry",
            "champions",
            "seasons",
        )
        self.assertFalse(any(any(term in module for term in forbidden) for module in imported_modules))


if __name__ == "__main__":
    unittest.main()
