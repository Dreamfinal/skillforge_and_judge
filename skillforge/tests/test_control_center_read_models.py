from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from skillforge.control_center.query_contract import QueryName, QueryState, make_query_result
from skillforge.control_center.read_models import (
    build_from_canonical_sources,
    build_read_models,
    load_canonical_query_results,
    project_judge_presentation,
)
from skillforge.identifiers import generate_identifier


class ControlCenterReadModelTests(unittest.TestCase):
    def _root(self, temp: str) -> Path:
        root = Path(temp)
        (root / "skillforge" / "registry").mkdir(parents=True)
        (root / "skillforge" / "seasons").mkdir(parents=True)
        (root / "skillforge" / "current_state.md").write_text(
            "\n".join(
                (
                    "# Skill Forge — Current State",
                    "",
                    "**Document ID:** `SF-CURRENT-STATE`  ",
                    "**Version:** `0.5.12`  ",
                    "**อัปเดต:** 2026-09-09  ",
                    "",
                    "- Active Phase: provider-independent slice",
                    "- Status: WAITING_PROVIDER — deterministic leaves available",
                    "- Next Task: SF-C1-T01",
                    "- Next Task File: [C1-T01](plan/control-01.md#sf-c1-t01)",
                    "- Next Judge Task: NONE_READY",
                    "- SF-J5-T06 actual audit = BLOCKED_OWNER_HUMAN_POLICY",
                )
            ),
            encoding="utf-8",
        )
        return root

    def _empty_results(self):
        return {
            QueryName.STATUS: make_query_result(
                QueryName.STATUS,
                QueryState.AVAILABLE,
                source_ref="skillforge/current_state.md",
                source_complete=True,
                data={"next_task": "SF-C1-T01", "version": "0.5.12"},
            ),
            QueryName.PACKS: make_query_result(
                QueryName.PACKS,
                QueryState.EMPTY,
                source_ref="skillforge/registry/arena-registry.jsonl",
                source_complete=True,
                data=(),
            ),
            QueryName.JUDGES: make_query_result(
                QueryName.JUDGES,
                QueryState.EMPTY,
                source_ref="skillforge/registry/judge-registry.jsonl",
                source_complete=True,
                data=(),
            ),
            QueryName.CHAMPIONS: make_query_result(
                QueryName.CHAMPIONS,
                QueryState.EMPTY,
                source_ref="skillforge/registry/champion-registry.jsonl",
                source_complete=True,
                data=(),
            ),
            QueryName.SEASONS: make_query_result(
                QueryName.SEASONS,
                QueryState.EMPTY,
                source_ref="skillforge/seasons",
                source_complete=True,
                data=(),
            ),
            QueryName.BOSS_QUEUE: make_query_result(
                QueryName.BOSS_QUEUE,
                QueryState.EMPTY,
                source_ref="skillforge.judges.feedback.BossFeedbackInbox.records",
                source_complete=True,
                data=(),
            ),
            QueryName.AUDIT: make_query_result(
                QueryName.AUDIT,
                QueryState.PARTIAL,
                source_ref="skillforge.judges.audit.summary",
                data={"renewal_status": "PENDING", "evidence_claim": "NO_COMPLETE_REAL_HUMAN_RANDOM_AUDIT_EVIDENCE"},
                limitations=("live human audit is incomplete",),
            ),
        }

    def test_missing_registry_is_unavailable_not_empty_but_complete_store_can_be_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            results = load_canonical_query_results(root)
            self.assertEqual(results[QueryName.PACKS].state, QueryState.UNAVAILABLE)
            self.assertIsNone(results[QueryName.PACKS].data)
            self.assertEqual(results[QueryName.JUDGES].state, QueryState.UNAVAILABLE)
            self.assertEqual(results[QueryName.CHAMPIONS].state, QueryState.UNAVAILABLE)
            self.assertEqual(results[QueryName.SEASONS].state, QueryState.EMPTY)
            self.assertEqual(results[QueryName.SEASONS].data, ())
            self.assertTrue(results[QueryName.SEASONS].source_complete)
            self.assertEqual(results[QueryName.BOSS_QUEUE].state, QueryState.NOT_IMPLEMENTED)
            self.assertEqual(results[QueryName.AUDIT].state, QueryState.NOT_IMPLEMENTED)

    def test_existing_empty_registry_is_legitimate_empty_success(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            path = root / "skillforge" / "registry" / "arena-registry.jsonl"
            path.write_text("", encoding="utf-8")
            result = load_canonical_query_results(root)[QueryName.PACKS]
            self.assertEqual(result.state, QueryState.EMPTY)
            self.assertEqual(result.data, ())
            self.assertTrue(result.source_complete)

    def test_arena_pack_read_model_derives_from_valid_canonical_registry(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            record = {
                "schema_version": "arena-pack.v1",
                "created_at": "2026-09-09T12:00:00Z",
                "source_id": "test",
                "source_version": "1",
                "source_sha256": "a" * 64,
                "status": "SEALED",
                "arena_pack_id": generate_identifier("arena_pack_id", fixture="canonical-pack"),
                "station_id": "06",
                "capsule_ids": ["capsule-a", "capsule-b"],
                "case_ids": ["case-a"],
                "dataset_sha256": "b" * 64,
                "split_manifest_sha256": "c" * 64,
                "sealed": True,
                "balanced_categories": {"failure": 0, "borderline": 0, "clean": 1, "exceptional": 0},
            }
            path = root / "skillforge" / "registry" / "arena-registry.jsonl"
            path.write_text(json.dumps(record, sort_keys=True) + "\n", encoding="utf-8")
            model = build_from_canonical_sources(root)
            self.assertEqual(model["arena_packs"]["state"], "available")
            item = model["arena_packs"]["items"][0]
            self.assertEqual(item["arena_pack_id"], record["arena_pack_id"])
            self.assertEqual(item["capsule_count"], 2)
            self.assertEqual(item["case_count"], 1)
            self.assertNotIn("capsule_ids", item)
            self.assertNotIn("case_ids", item)

    def test_overview_never_turns_source_gap_into_zero_count(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            model = build_from_canonical_sources(self._root(temp))
            counts = model["overview"]["counts"]
            self.assertIsNone(counts["arena_packs"])
            self.assertIsNone(counts["judges"])
            self.assertIsNone(counts["champions"])
            self.assertEqual(counts["seasons"], 0)
            self.assertIsNone(counts["open_boss_reviews"])
            self.assertEqual(model["overview"]["mutation_capabilities"]["counts"]["NOT_IMPLEMENTED"], 8)
            self.assertEqual(model["overview"]["mutation_capabilities"]["counts"]["UNAVAILABLE"], 1)

    def test_rebuild_is_deterministic_and_does_not_write_canonical_sources(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            arena = root / "skillforge" / "registry" / "arena-registry.jsonl"
            arena.write_text("", encoding="utf-8")
            before_files = sorted(
                (path.relative_to(root).as_posix(), path.read_bytes())
                for path in root.rglob("*") if path.is_file()
            )
            first = build_from_canonical_sources(root)
            second = build_from_canonical_sources(root)
            after_files = sorted(
                (path.relative_to(root).as_posix(), path.read_bytes())
                for path in root.rglob("*") if path.is_file()
            )
            self.assertEqual(first, second)
            self.assertEqual(before_files, after_files)

    def test_boss_queue_projection_does_not_leak_ai_recommendation_or_rationale(self) -> None:
        results = self._empty_results()
        results[QueryName.BOSS_QUEUE] = make_query_result(
            QueryName.BOSS_QUEUE,
            QueryState.AVAILABLE,
            source_ref="skillforge.judges.feedback.BossFeedbackInbox.records",
            source_complete=True,
            data=(
                {
                    "boss_review_id": "review-1",
                    "case_id": "case-1",
                    "feedback_version": 1,
                    "scope": "case_specific",
                    "verdict": "TIE",
                    "confirmation_status": "pending_confirmation",
                    "created_at": "2026-09-09T12:00:00Z",
                    "first_pass_abstained": False,
                    "feedback_origin": "owner_entered",
                    "explicit_owner_confirmation": False,
                    "ai_recommendation": "SECRET AI PICK",
                    "ai_rationale": "SECRET AI RATIONALE",
                    "rationale": "private rationale",
                    "feedback_text": "private text",
                    "hidden_label": "secret",
                },
            ),
        )
        model = build_read_models(results)
        encoded = json.dumps(model["boss_queue"], sort_keys=True)
        self.assertNotIn("SECRET AI PICK", encoded)
        self.assertNotIn("SECRET AI RATIONALE", encoded)
        self.assertNotIn("private rationale", encoded)
        self.assertNotIn("private text", encoded)
        self.assertNotIn("hidden_label", encoded)
        self.assertEqual(model["boss_queue"]["pending_review_count"], 1)

    def test_audit_health_separates_real_synthetic_coverage_and_does_not_invent_accuracy(self) -> None:
        results = self._empty_results()
        results[QueryName.AUDIT] = make_query_result(
            QueryName.AUDIT,
            QueryState.PARTIAL,
            source_ref="skillforge.judges.audit.summary",
            data={
                "renewal_status": "PENDING_BLOCK_RENEWAL_OR_SCOPE_EXPANSION",
                "evidence_claim": "NO_COMPLETE_REAL_HUMAN_RANDOM_AUDIT_EVIDENCE",
                "random_audit_estimate": {
                    "status": "UNAVAILABLE_SYNTHETIC_MECHANICS_NOT_HUMAN_ACCURACY",
                    "population_error_rate": None,
                    "uncertainty": None,
                    "coverage": {
                        "completed_real_decisive": 0,
                        "completed_synthetic_fixture": 5,
                        "pending": 2,
                    },
                },
                "risk_queue_metrics": {
                    "status": "MECHANICS_ONLY_SYNTHETIC_RISK_QUEUE",
                    "selected_count": 3,
                    "completed_real_human_decisive": 0,
                    "completed_synthetic_fixture_decisive": 3,
                    "risk_queue_mismatch_count": None,
                    "population_error_rate_claim_allowed": False,
                },
                "human_review_workload": {
                    "human_review_minutes": {"status": "UNAVAILABLE_NO_REAL_HUMAN_AUDIT", "minutes": None},
                    "real_human_completed_review_units": 0,
                    "synthetic_fixture_completed_review_units": 5,
                    "queue_backlog_count": 2,
                    "queue_backlog_status": "AVAILABLE_FROM_LEDGER",
                    "missing_workload_is_zero": False,
                },
                "hidden_labels": ["secret"],
                "ai_recommendation": "secret",
            },
            limitations=("actual human audit is not complete",),
        )
        model = build_read_models(results)
        audit = model["audit_health"]["data"]
        coverage = audit["verified_random_audit"]["coverage"]
        self.assertEqual(coverage["completed_real_decisive"], 0)
        self.assertEqual(coverage["completed_synthetic_fixture"], 5)
        self.assertIsNone(audit["verified_random_audit"]["population_error_rate"])
        self.assertEqual(audit["certificate"], {"status": "UNAVAILABLE"})
        encoded = json.dumps(audit, sort_keys=True)
        self.assertNotIn("hidden_labels", encoded)
        self.assertNotIn("ai_recommendation", encoded)

    def test_judge_presentation_keeps_dimensions_separate_and_inconclusive_is_not_fail(self) -> None:
        view = project_judge_presentation(
            {
                "aggregation_status": "INSUFFICIENT_EVIDENCE",
                "raw_score": None,
                "final_score": None,
                "score_cap": 69,
                "publication_blocker": "missing-image-authority",
                "relative_regression": "NOT_EVALUATED",
                "execution_error": None,
                "match_outcome": None,
                "candidate_result": "FAIL",
            }
        )
        self.assertEqual(view["candidate_result"], "INCONCLUSIVE")
        self.assertEqual(view["score_cap"], 69)
        self.assertEqual(view["publication_blocker"], "missing-image-authority")
        self.assertIsNone(view["raw_score"])
        self.assertIsNone(view["final_score"])
        out_of_scope = project_judge_presentation({"status": "OUT_OF_SCOPE", "candidate_result": "FAIL"})
        self.assertEqual(out_of_scope["candidate_result"], "INCONCLUSIVE")

    def test_all_read_model_source_refs_remain_outside_control_center_domain_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            results = load_canonical_query_results(self._root(temp))
            for result in results.values():
                if result.source_ref is not None:
                    self.assertFalse(result.source_ref.startswith("skillforge/control_center/"))


if __name__ == "__main__":
    unittest.main()
