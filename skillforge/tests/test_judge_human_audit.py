"""SF-J5-T06 deterministic audit/renewal mechanics tests.

All review records in this suite are fixtures.  They prove mechanics only and
must not be interpreted as completed human audit or certification evidence.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from skillforge.judges.audit import (
    AuditMechanicsError,
    AuditPolicyApprovalError,
    build_audit_ledger,
    build_audit_plan,
    load_frozen_audit_policy,
)
from skillforge.judges.metrics import summarize_audit_evidence


PROJECT_ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = (
    PROJECT_ROOT
    / "skillforge"
    / "judges"
    / "config"
    / "certification-policies"
    / "sf-j5-t00.v1.json"
)
POLICY_SHA256 = "41db7ba754c25415c936ff75c0e5d31ae8d6dcb88f3657551f5778b816da33c7"


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _population(count: int = 24) -> list[dict[str, object]]:
    decisions: list[dict[str, object]] = []
    patterns = [
        ("PASS", "high"),
        ("FAIL", "high"),
        ("PASS", "lower"),
        ("FAIL", "lower"),
    ]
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


def _frozen_policy() -> dict[str, Any]:
    return load_frozen_audit_policy(
        POLICY_PATH,
        profile="proof_only",
        mechanics_only=True,
    )


def _plan(*, seed: str = "fixture-seed", decisions: list[dict[str, object]] | None = None) -> dict[str, Any]:
    return build_audit_plan(
        decisions or _population(),
        frozen_policy=_frozen_policy(),
        population_frame_id="fixture-frame-v1",
        seed=seed,
        created_at="2026-09-09T00:00:00+07:00",
    )


def _fixture_review(
    decision_id: str,
    *,
    verdict: str = "PASS",
    minutes: float | None = 3.0,
    status: str = "COMPLETED",
) -> dict[str, object]:
    if status == "SKIPPED":
        return {
            "decision_id": decision_id,
            "review_id": f"review-{decision_id}",
            "status": "SKIPPED",
            "evidence_origin": "synthetic_fixture",
            "reason": "fixture demonstrates missingness without replacement",
        }
    review: dict[str, object] = {
        "decision_id": decision_id,
        "review_id": f"review-{decision_id}",
        "status": "COMPLETED",
        "evidence_origin": "synthetic_fixture",
        "reviewer_id": "fixture-reviewer-not-a-human-audit",
        "completed_at": "2026-09-09T00:10:00+07:00",
        "blind_lock_sha256": _digest(f"blind-{decision_id}"),
        "ai_revealed_before_lock": False,
        "abstained": False,
        "human_verdict": verdict,
        "criterion": "fixture-criterion",
        "evidence_refs": [f"fixture://{decision_id}"],
        "rationale": "Synthetic fixture for deterministic mechanics only.",
    }
    if minutes is not None:
        review["review_minutes"] = minutes
    return review


class JudgeHumanAuditMechanicsTests(unittest.TestCase):
    def test_proposed_policy_is_exact_hash_and_mechanics_only(self) -> None:
        policy = _frozen_policy()
        self.assertEqual(policy["policy_sha256"], POLICY_SHA256)
        self.assertEqual(policy["status"], "PROPOSED_NOT_APPROVED")
        self.assertFalse(policy["owner_approved"])
        self.assertFalse(policy["approved_for_live_audit"])
        self.assertTrue(policy["mechanics_only"])

    def test_proposed_policy_cannot_be_loaded_for_live_audit(self) -> None:
        with self.assertRaises(AuditPolicyApprovalError):
            load_frozen_audit_policy(
                POLICY_PATH,
                profile="proof_only",
                mechanics_only=False,
            )

    def test_queue_is_deterministic_and_seed_changes_selection(self) -> None:
        first = _plan(seed="same-seed")
        second = _plan(seed="same-seed")
        third = _plan(seed="different-seed")
        first_ids = [item["decision_id"] for item in first["random_audit"]["queue"]]
        second_ids = [item["decision_id"] for item in second["random_audit"]["queue"]]
        third_ids = [item["decision_id"] for item in third["random_audit"]["queue"]]
        self.assertEqual(first["population_frame"]["frame_sha256"], second["population_frame"]["frame_sha256"])
        self.assertEqual(first_ids, second_ids)
        self.assertNotEqual(first_ids, third_ids)

    def test_high_confidence_pass_and_fail_are_in_random_frame(self) -> None:
        plan = _plan()
        counts = plan["population_frame"]["random_frame_category_counts"]
        self.assertGreater(counts["high_confidence_pass"], 0)
        self.assertGreater(counts["high_confidence_fail"], 0)
        self.assertEqual(plan["population_frame"]["required_category_gaps"], [])
        selected = plan["random_audit"]["queue"]
        self.assertTrue(all(item["population_estimate_eligible"] for item in selected))

    def test_random_selection_has_seed_strata_and_inclusion_probability(self) -> None:
        plan = _plan()
        self.assertEqual(plan["random_audit"]["required_review_count"], 20)
        self.assertEqual(plan["random_audit"]["selected_count"], 20)
        self.assertEqual(plan["random_audit"]["selection_shortfall"], 0)
        for item in plan["random_audit"]["queue"]:
            self.assertEqual(item["seed"], "fixture-seed")
            self.assertIn("verdict", item["strata"])
            self.assertIn("confidence_band", item["strata"])
            self.assertIn("criterion", item["strata"])
            self.assertGreater(item["inclusion_probability"], 0.0)
            self.assertLessEqual(item["inclusion_probability"], 1.0)

    def test_risk_queue_is_separate_from_population_estimate(self) -> None:
        plan = _plan()
        risk = plan["risk_audit"]
        self.assertGreater(risk["selected_count"], 0)
        self.assertFalse(risk["population_estimate_allowed"])
        self.assertTrue(
            all(not item["population_estimate_eligible"] for item in risk["queue"])
        )
        random_ids = {item["decision_id"] for item in plan["random_audit"]["queue"]}
        risk_ids = {item["decision_id"] for item in risk["queue"]}
        self.assertTrue(random_ids & risk_ids)

    def test_empty_human_response_stays_pending_and_blocks_population_rate(self) -> None:
        plan = _plan()
        ledger = build_audit_ledger(
            plan,
            reviews=[],
            created_at="2026-09-09T00:20:00+07:00",
        )
        summary = summarize_audit_evidence(plan, ledger)
        self.assertEqual(ledger["human_audit_status"], "PENDING_NO_REAL_HUMAN_AUDIT")
        self.assertEqual(
            ledger["counts"]["random"]["missing_human_response"],
            plan["random_audit"]["selected_count"],
        )
        self.assertTrue(
            summary["random_audit_estimate"]["status"].startswith("UNAVAILABLE")
        )
        self.assertIsNone(summary["random_audit_estimate"]["population_error_rate"])
        self.assertEqual(summary["renewal_status"], "BLOCKED_POLICY_NOT_APPROVED")

    def test_synthetic_completed_reviews_never_become_human_accuracy(self) -> None:
        plan = _plan()
        selected_ids = sorted(
            {
                item["decision_id"]
                for item in plan["random_audit"]["queue"] + plan["risk_audit"]["queue"]
            }
        )
        reviews = [_fixture_review(decision_id) for decision_id in selected_ids]
        ledger = build_audit_ledger(
            plan,
            reviews=reviews,
            created_at="2026-09-09T00:30:00+07:00",
        )
        summary = summarize_audit_evidence(plan, ledger)
        self.assertEqual(ledger["human_audit_status"], "PENDING_NO_REAL_HUMAN_AUDIT")
        self.assertEqual(
            summary["random_audit_estimate"]["status"],
            "UNAVAILABLE_SYNTHETIC_MECHANICS_NOT_HUMAN_ACCURACY",
        )
        self.assertFalse(summary["synthetic_or_mock_evidence_can_certify_accuracy"])
        self.assertEqual(
            summary["human_review_workload"]["human_review_minutes"]["status"],
            "UNAVAILABLE_NO_REAL_HUMAN_AUDIT",
        )

    def test_skipped_selection_is_not_replaced(self) -> None:
        plan = _plan()
        selected = plan["random_audit"]["queue"][0]["decision_id"]
        ledger = build_audit_ledger(
            plan,
            reviews=[_fixture_review(selected, status="SKIPPED")],
            created_at="2026-09-09T00:40:00+07:00",
        )
        row = next(
            item
            for item in ledger["rows"]
            if item["selection_channel"] == "random" and item["decision_id"] == selected
        )
        self.assertEqual(row["status"], "SKIPPED")
        self.assertEqual(row["missingness"], "SKIPPED_NO_REPLACEMENT")
        self.assertFalse(ledger["convenient_replacement_allowed"])

    def test_review_for_unselected_case_is_rejected(self) -> None:
        plan = _plan()
        with self.assertRaises(AuditMechanicsError):
            build_audit_ledger(
                plan,
                reviews=[_fixture_review("not-selected")],
                created_at="2026-09-09T00:40:00+07:00",
            )

    def test_replacement_field_is_rejected(self) -> None:
        plan = _plan()
        selected = plan["random_audit"]["queue"][0]["decision_id"]
        review = _fixture_review(selected)
        review["replacement_for"] = "hard-case"
        with self.assertRaisesRegex(AuditMechanicsError, "replacement"):
            build_audit_ledger(
                plan,
                reviews=[review],
                created_at="2026-09-09T00:40:00+07:00",
            )

    def test_ai_reveal_before_blind_lock_is_rejected(self) -> None:
        plan = _plan()
        selected = plan["random_audit"]["queue"][0]["decision_id"]
        review = _fixture_review(selected)
        review["ai_revealed_before_lock"] = True
        with self.assertRaisesRegex(AuditMechanicsError, "first pass"):
            build_audit_ledger(
                plan,
                reviews=[review],
                created_at="2026-09-09T00:40:00+07:00",
            )

    def test_small_population_records_quota_shortfall_instead_of_faking_coverage(self) -> None:
        plan = _plan(decisions=_population(8))
        self.assertEqual(plan["random_audit"]["required_review_count"], 20)
        self.assertEqual(plan["random_audit"]["selected_count"], 8)
        self.assertEqual(plan["random_audit"]["selection_shortfall"], 12)
        ledger = build_audit_ledger(
            plan,
            reviews=[],
            created_at="2026-09-09T00:40:00+07:00",
        )
        summary = summarize_audit_evidence(plan, ledger)
        self.assertEqual(
            summary["random_audit_estimate"]["status"],
            "UNAVAILABLE_AUDIT_QUOTA_SELECTION_SHORTFALL",
        )

    def test_risk_only_reviews_never_claim_population_error_rate(self) -> None:
        decisions = _population(4)
        for item in decisions:
            item["random_eligible"] = False
            item["risk_triggers"] = ["critical_finding"]
        plan = _plan(decisions=decisions)
        risk_ids = [item["decision_id"] for item in plan["risk_audit"]["queue"]]
        reviews = [_fixture_review(decision_id) for decision_id in risk_ids]
        ledger = build_audit_ledger(
            plan,
            reviews=reviews,
            created_at="2026-09-09T00:50:00+07:00",
        )
        summary = summarize_audit_evidence(plan, ledger)
        self.assertFalse(summary["risk_queue_can_claim_population_error_rate"])
        self.assertIsNone(summary["risk_queue_metrics"]["population_error_rate"])
        self.assertIsNone(summary["random_audit_estimate"]["population_error_rate"])

    def test_synthetic_drift_trigger_uses_frozen_threshold_without_live_claim(self) -> None:
        plan = _plan()
        ledger = build_audit_ledger(
            plan,
            reviews=[],
            created_at="2026-09-09T01:00:00+07:00",
        )
        summary = summarize_audit_evidence(
            plan,
            ledger,
            drift_observations={
                "evidence_origin": "synthetic_fixture",
                "critical_false_pass_count": 1,
                "decisive_coverage_drop_absolute": 0.0,
                "operational_error_rate": 0.0,
                "source_hash_changed": False,
                "new_domain_or_locale": False,
            },
        )
        drift = summary["drift_evidence"]
        self.assertEqual(drift["live_status"], "UNAVAILABLE_NO_REAL_DRIFT_EVIDENCE")
        self.assertEqual(drift["mechanics_only_status"], "TRIGGERED")
        self.assertEqual(
            drift["mechanics_only_triggers"][0]["threshold"],
            plan["frozen_policy"]["drift_thresholds"]["critical_false_pass_count_pause_at"],
        )
        self.assertFalse(drift["synthetic_triggers_are_live_evidence"])

    def test_missing_workload_is_unavailable_not_zero(self) -> None:
        plan = _plan()
        ledger = build_audit_ledger(
            plan,
            reviews=[],
            created_at="2026-09-09T01:10:00+07:00",
        )
        summary = summarize_audit_evidence(plan, ledger)
        minutes = summary["human_review_workload"]["human_review_minutes"]
        self.assertEqual(minutes["status"], "UNAVAILABLE_NO_REAL_HUMAN_AUDIT")
        self.assertIsNone(minutes["minutes"])
        self.assertFalse(summary["human_review_workload"]["missing_workload_is_zero"])

    def test_unknown_risk_trigger_fails_closed(self) -> None:
        decisions = _population(4)
        decisions[0]["risk_triggers"] = ["invented_trigger"]
        with self.assertRaisesRegex(AuditMechanicsError, "unknown risk trigger"):
            _plan(decisions=decisions)

    def test_judgment_hash_is_required_to_freeze_population(self) -> None:
        decisions = _population(4)
        decisions[0]["judgment_sha256"] = "not-a-hash"
        with self.assertRaisesRegex(AuditMechanicsError, "SHA-256"):
            _plan(decisions=decisions)

    def test_cli_build_queue_and_summarize_remain_pending(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            population_path = tmp / "population.json"
            plan_path = tmp / "plan.json"
            reviews_path = tmp / "reviews.json"
            summary_path = tmp / "summary.json"
            population_path.write_text(json.dumps(_population()), encoding="utf-8")
            reviews_path.write_text("[]", encoding="utf-8")

            build = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "skillforge",
                    "judge",
                    "audit",
                    "build-queue",
                    "--population",
                    str(population_path),
                    "--policy",
                    str(POLICY_PATH),
                    "--profile",
                    "proof_only",
                    "--seed",
                    "cli-seed",
                    "--frame-id",
                    "cli-frame",
                    "--created-at",
                    "2026-09-09T01:20:00+07:00",
                    "--mechanics-only",
                    "--output",
                    str(plan_path),
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(build.returncode, 0, build.stderr)
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            self.assertEqual(plan["human_audit_status"], "PENDING_NO_HUMAN_FINDINGS")
            self.assertEqual(plan["evidence_scope"], "MECHANICS_ONLY_NOT_HUMAN_AUDIT")

            summarize = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "skillforge",
                    "judge",
                    "audit",
                    "summarize",
                    "--plan",
                    str(plan_path),
                    "--reviews",
                    str(reviews_path),
                    "--created-at",
                    "2026-09-09T01:21:00+07:00",
                    "--output",
                    str(summary_path),
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(summarize.returncode, 0, summarize.stderr)
            payload = json.loads(summary_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["ledger"]["human_audit_status"], "PENDING_NO_REAL_HUMAN_AUDIT")
            self.assertEqual(payload["summary"]["renewal_status"], "BLOCKED_POLICY_NOT_APPROVED")

    def test_cli_without_mechanics_flag_rejects_proposed_policy(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            population_path = Path(tmpdir) / "population.json"
            population_path.write_text(json.dumps(_population()), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "skillforge",
                    "judge",
                    "audit",
                    "build-queue",
                    "--population",
                    str(population_path),
                    "--policy",
                    str(POLICY_PATH),
                    "--profile",
                    "proof_only",
                    "--seed",
                    "cli-seed",
                    "--frame-id",
                    "cli-frame",
                    "--created-at",
                    "2026-09-09T01:20:00+07:00",
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("APPROVED_FROZEN", result.stderr)

    def test_runtime_source_has_no_model_provider_or_production_import(self) -> None:
        paths = [
            PROJECT_ROOT / "skillforge" / "judges" / "audit" / "core.py",
            PROJECT_ROOT / "skillforge" / "judges" / "metrics" / "audit.py",
        ]
        forbidden = [
            "openai",
            "anthropic",
            "teremetry",
            "pipeline.run",
            "05-news-factory",
        ]
        source = "\n".join(path.read_text(encoding="utf-8") for path in paths).lower()
        for token in forbidden:
            self.assertNotIn(token.lower(), source)


if __name__ == "__main__":
    unittest.main()
