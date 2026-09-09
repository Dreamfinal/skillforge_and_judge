from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from skillforge.cli import main
from skillforge.control_center.query_api import ControlQueryError, query_control_center, query_from_results
from skillforge.control_center.query_contract import QueryName, QueryState, make_query_result
from skillforge.control_center.read_models import (
    build_read_models,
    load_canonical_query_results,
    project_query_result,
)


class ControlCenterCliQueryParityTests(unittest.TestCase):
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
                    "**Version:** `0.5.13`  ",
                    "**อัปเดต:** 2026-09-09  ",
                    "",
                    "- Active Phase: ช่วงทดสอบ provider-independent slice",
                    "- Status: WAITING_PROVIDER — deterministic leaves available",
                    "- Next Task: SF-C1-T02",
                    "- Next Task File: [C1-T02](plan/control-01.md#sf-c1-t02)",
                    "- Next Judge Task: NONE_READY",
                    "- SF-J5-T06 actual audit = BLOCKED_OWNER_HUMAN_POLICY",
                )
            ),
            encoding="utf-8",
        )
        return root

    def _run_cli(self, root: Path, query: str) -> tuple[int, str, str]:
        stdout = StringIO()
        stderr = StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(["control", "query", query, "--project-root", str(root)])
        return result, stdout.getvalue(), stderr.getvalue()

    def _empty_results(self):
        return {
            QueryName.STATUS: make_query_result(
                QueryName.STATUS,
                QueryState.AVAILABLE,
                source_ref="skillforge/current_state.md",
                source_complete=True,
                data={"next_task": "SF-C1-T02", "version": "0.5.13"},
            ),
            QueryName.PACKS: make_query_result(
                QueryName.PACKS, QueryState.EMPTY,
                source_ref="skillforge/registry/arena-registry.jsonl",
                source_complete=True, data=(),
            ),
            QueryName.JUDGES: make_query_result(
                QueryName.JUDGES, QueryState.EMPTY,
                source_ref="skillforge/registry/judge-registry.jsonl",
                source_complete=True, data=(),
            ),
            QueryName.CHAMPIONS: make_query_result(
                QueryName.CHAMPIONS, QueryState.EMPTY,
                source_ref="skillforge/registry/champion-registry.jsonl",
                source_complete=True, data=(),
            ),
            QueryName.SEASONS: make_query_result(
                QueryName.SEASONS, QueryState.EMPTY,
                source_ref="skillforge/seasons", source_complete=True, data=(),
            ),
            QueryName.BOSS_QUEUE: make_query_result(
                QueryName.BOSS_QUEUE, QueryState.EMPTY,
                source_ref="skillforge.judges.feedback.BossFeedbackInbox.records",
                source_complete=True, data=(),
            ),
            QueryName.AUDIT: make_query_result(
                QueryName.AUDIT, QueryState.PARTIAL,
                source_ref="skillforge.judges.audit.summary",
                data={"renewal_status": "PENDING", "evidence_claim": "NO_COMPLETE_REAL_HUMAN_RANDOM_AUDIT_EVIDENCE"},
                limitations=("live human audit is incomplete",),
            ),
        }

    def test_cli_domain_queries_match_c1_projection(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            results = load_canonical_query_results(root)
            model = build_read_models(results)
            expected = {
                "status": project_query_result(results[QueryName.STATUS]),
                "packs": model["arena_packs"],
                "judges": model["judge_registry"],
                "champions": model["champion_board"],
                "seasons": model["seasons"],
                "boss_queue": model["boss_queue"],
                "audit": model["audit_health"],
            }
            for query, expected_data in expected.items():
                with self.subTest(query=query):
                    code, stdout, stderr = self._run_cli(root, query)
                    self.assertEqual(code, 0, stderr)
                    payload = json.loads(stdout)
                    self.assertEqual(payload["query"], query)
                    expected_json = json.loads(json.dumps(expected_data, sort_keys=True))
                    self.assertEqual(payload["data"], expected_json)

    def test_missing_empty_and_not_implemented_states_survive_cli(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            packs = query_control_center(root, "packs")["data"]
            seasons = query_control_center(root, "seasons")["data"]
            boss = query_control_center(root, "boss_queue")["data"]
            audit = query_control_center(root, "audit")["data"]
            self.assertEqual(packs["state"], "unavailable")
            self.assertNotIn("items", packs)
            self.assertEqual(seasons["state"], "empty")
            self.assertEqual(seasons["items"], [])
            self.assertEqual(boss["state"], "not_implemented")
            self.assertNotIn("items", boss)
            self.assertEqual(audit["state"], "not_implemented")
            self.assertNotIn("data", audit)

            (root / "skillforge" / "registry" / "arena-registry.jsonl").write_text("", encoding="utf-8")
            packs = query_control_center(root, "packs")["data"]
            self.assertEqual(packs["state"], "empty")
            self.assertEqual(packs["items"], [])

    def test_warnings_limitations_and_capability_gaps_are_queryable(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            warnings = query_control_center(root, "warnings")["data"]
            pack_warning = next(row for row in warnings if row["query"] == "packs")
            self.assertEqual(pack_warning["state"], "unavailable")
            self.assertTrue(pack_warning["limitations"])

            capabilities = query_control_center(root, "capabilities")["data"]
            self.assertEqual(capabilities["counts"]["AVAILABLE"], 0)
            self.assertEqual(capabilities["counts"]["NOT_IMPLEMENTED"], 8)
            self.assertEqual(capabilities["counts"]["UNAVAILABLE"], 1)
            self.assertTrue(all(not row["auto_promote"] for row in capabilities["actions"]))

    def test_cli_query_is_deterministic_and_does_not_write_sources(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            (root / "skillforge" / "registry" / "arena-registry.jsonl").write_text("", encoding="utf-8")

            def snapshot() -> dict[str, bytes]:
                return {
                    path.relative_to(root).as_posix(): path.read_bytes()
                    for path in root.rglob("*")
                    if path.is_file()
                }

            before = snapshot()
            first = self._run_cli(root, "all")
            second = self._run_cli(root, "all")
            after = snapshot()
            self.assertEqual(first[0], 0, first[2])
            self.assertEqual(second[0], 0, second[2])
            self.assertEqual(first[1], second[1])
            self.assertEqual(before, after)

    def test_subprocess_cli_emits_utf8_even_when_text_stdout_is_cp1252(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "cp1252"
            result = subprocess.run(
                [
                    sys.executable, "-B", "-m", "skillforge", "control", "query", "status",
                    "--project-root", str(root),
                ],
                cwd=Path(__file__).resolve().parents[2],
                env=env,
                capture_output=True,
                check=False,
            )
            stderr = result.stderr.decode("utf-8", errors="replace")
            self.assertEqual(result.returncode, 0, stderr)
            payload = json.loads(result.stdout.decode("utf-8"))
            self.assertIn("ช่วงทดสอบ", payload["data"]["data"]["active_phase"])

    def test_serialized_boss_queue_does_not_leak_hidden_or_ai_fields(self) -> None:
        results = self._empty_results()
        results[QueryName.BOSS_QUEUE] = make_query_result(
            QueryName.BOSS_QUEUE, QueryState.AVAILABLE,
            source_ref="skillforge.judges.feedback.BossFeedbackInbox.records",
            source_complete=True,
            data=({
                "boss_review_id": "review-1",
                "case_id": "case-1",
                "feedback_version": "v1",
                "scope": "case_specific",
                "verdict": "tie",
                "confirmation_status": "pending_confirmation",
                "ai_recommendation": "SECRET AI PICK",
                "ai_rationale": "SECRET AI RATIONALE",
                "hidden_label": "SECRET LABEL",
            },),
        )
        payload = query_from_results(results, "boss_queue")
        encoded = json.dumps(payload, sort_keys=True)
        self.assertNotIn("SECRET AI PICK", encoded)
        self.assertNotIn("SECRET AI RATIONALE", encoded)
        self.assertNotIn("SECRET LABEL", encoded)
        self.assertNotIn("hidden_label", encoded)

    def test_inconclusive_judge_fields_cannot_surface_as_candidate_fail(self) -> None:
        for state in ("INSUFFICIENT_EVIDENCE", "OUT_OF_SCOPE"):
            with self.subTest(state=state):
                results = self._empty_results()
                results[QueryName.JUDGES] = make_query_result(
                    QueryName.JUDGES, QueryState.AVAILABLE,
                    source_ref="skillforge/registry/judge-registry.jsonl",
                    source_complete=True,
                    data=({
                        "judge_release_id": "JUDGE-RELEASE-0001",
                        "status": state,
                        "candidate_result": "FAIL",
                        "hidden_label": "SECRET",
                    },),
                )
                encoded = json.dumps(query_from_results(results, "judges"), sort_keys=True)
                self.assertIn(state, encoded)
                self.assertNotIn('"candidate_result": "FAIL"', encoded)
                self.assertNotIn("hidden_label", encoded)

    def test_invalid_query_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = self._root(temp)
            code, stdout, stderr = self._run_cli(root, "made_up")
            self.assertEqual(code, 2)
            self.assertEqual(stdout, "")
            self.assertIn("unknown Control Center query", stderr)

        results = self._empty_results()
        results[QueryName.PACKS] = results[QueryName.JUDGES]
        with self.assertRaises(ControlQueryError):
            query_from_results(results, "packs")


if __name__ == "__main__":
    unittest.main()
