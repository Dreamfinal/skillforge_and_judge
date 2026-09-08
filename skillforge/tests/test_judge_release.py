from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Callable

from skillforge.identifiers import make_calibration_release_id
from skillforge.jsonl import read_records
from skillforge.judges.constitution_compiler import build_constitution_release_record
from skillforge.judges.judge_release import (
    JudgeReleaseError,
    assign_active_release_pointer,
    build_judge_release_bundle,
    detect_and_record_source_drift,
    project_active_release_pointer,
    project_release_state,
    seal_bundle_bytes,
    sealed_bundle_sha256,
    validate_frozen_bundle,
    validate_new_producer_season_release,
    verify_release_source_bindings,
)
from skillforge.schemas.validator import validate_record

REPO_ROOT = Path(__file__).resolve().parents[2]
COMPILED_PATH = (
    REPO_ROOT / "skillforge" / "judges" / "constitutions" / "company-news-v1" / "compiled.json"
)
CREATED_AT = "2026-09-08T06:00:00Z"


class JudgeReleaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.compiled = json.loads(COMPILED_PATH.read_text(encoding="utf-8"))
        self.constitution = build_constitution_release_record(
            self.compiled, created_at=CREATED_AT
        )
        self.calibration = self._fixture_calibration(self.constitution["constitution_id"])
        self.runner = {
            "runner_version": "fixture-runner-v1",
            "runner_artifact_sha256": "1" * 64,
            "model_version": "fixture-model-v1",
            "model_sha256": "2" * 64,
            "runtime_version": "fixture-runtime-v1",
            "runtime_sha256": "3" * 64,
        }
        provenance = self.compiled["provenance"]
        self.source_hashes = {
            "source_manifest.json": provenance["source_manifest_sha256"],
            "scorecard-v3.xlsx": provenance["scorecard_sha256"],
            "calibration_notes.md": provenance["calibration_notes_sha256"],
            "scoring_workflow.md": provenance["scoring_workflow_sha256"],
            "native-s06-rubric": provenance["native_s06_sha256"],
            "source-map": provenance["source_map_sha256"],
        }

    def _fixture_calibration(self, constitution_id: str) -> dict[str, Any]:
        calibration_sha256 = "4" * 64
        record = {
            "schema_version": "calibration-release.v1",
            "created_at": CREATED_AT,
            "source_id": "fixture.calibration",
            "source_version": "fixture-v1",
            "source_sha256": "5" * 64,
            "status": "FIXTURE_NOT_ACTIVE",
            "calibration_release_id": make_calibration_release_id(
                constitution_id=constitution_id,
                calibration_version="fixture-calibration-v1",
                calibration_sha256=calibration_sha256,
            ),
            "constitution_id": constitution_id,
            "calibration_version": "fixture-calibration-v1",
            "calibration_sha256": calibration_sha256,
            "label_ids": ["fixture-label-001"],
            "exposure_manifest_sha256": "6" * 64,
            "approval_status": "PROPOSED",
            "immutable_release": True,
            "limitations": ["TEST FIXTURE ONLY; no accuracy certification exists."],
            "warnings": ["Synthetic mechanics fixture; not live calibration evidence."],
        }
        validate_record("calibration-release.v1", record)
        return record

    def _bundle(self, **overrides: object) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "constitution_release": self.constitution,
            "calibration_release": self.calibration,
            "runner_provenance": self.runner,
            "aggregator_version": "fixture-aggregator-v1",
            "aggregator_sha256": "7" * 64,
            "source_hashes": self.source_hashes,
            "created_at": CREATED_AT,
            "effective_at": CREATED_AT,
        }
        kwargs.update(overrides)
        return build_judge_release_bundle(**kwargs)  # type: ignore[arg-type]


    def _source_fixture(
        self, root: Path
    ) -> tuple[dict[str, str], dict[str, Path], dict[str, bytes]]:
        payloads = {
            "fixture-source-a": b"fixture source A\n",
            "fixture-source-b": b"fixture source B\n",
        }
        bindings: dict[str, Path] = {}
        expected: dict[str, str] = {}
        for source_name, payload in payloads.items():
            path = root / f"{source_name}.bin"
            path.write_bytes(payload)
            bindings[source_name] = path
            expected[source_name] = hashlib.sha256(payload).hexdigest()
        return expected, bindings, payloads

    def _approved_pointer_bundle(self, source_hashes: dict[str, str]) -> dict[str, Any]:
        constitution = copy.deepcopy(self.constitution)
        constitution["approval_status"] = "APPROVED"
        constitution["approved_by"] = "fixture-owner-only"
        calibration = copy.deepcopy(self.calibration)
        calibration["approval_status"] = "APPROVED"
        return build_judge_release_bundle(
            constitution_release=constitution,
            calibration_release=calibration,
            runner_provenance=self.runner,
            aggregator_version="fixture-aggregator-v1",
            aggregator_sha256="7" * 64,
            source_hashes=source_hashes,
            created_at=CREATED_AT,
            effective_at=CREATED_AT,
            certification_report_sha256="8" * 64,
            certification_status="PROVISIONAL_CERTIFIED",
            activation_status="INACTIVE",
            approved_by="fixture-owner-only",
            limitations=["Synthetic pointer mechanics only; not a real approval or certification."],
        )

    def _active_event(self, bundle: dict[str, Any]) -> dict[str, str]:
        return {
            "release_identity_sha256": bundle["release_identity_sha256"],
            "event_type": "ACTIVATION_STATUS_SET",
            "value": "ACTIVE",
            "occurred_at": "2026-09-08T07:00:00Z",
            "actor": "fixture-explicit-activation",
        }

    def assert_release_error(self, code: str, func: Callable[[], Any]) -> None:
        with self.assertRaises(JudgeReleaseError) as caught:
            func()
        self.assertEqual(caught.exception.code, code)

    def test_bundle_uses_shared_schema_and_traces_all_frozen_bindings(self) -> None:
        bundle = self._bundle()
        record = bundle["release_record"]
        validate_record("judge-release.v1", record)
        self.assertEqual(bundle["record_schema"], "judge-release.v1")
        self.assertEqual(record["constitution_id"], self.constitution["constitution_id"])
        self.assertEqual(bundle["constitution_release"]["constitution_version"], self.constitution["constitution_version"])
        self.assertEqual(bundle["calibration_release"]["calibration_version"], "fixture-calibration-v1")
        self.assertEqual(bundle["runner_provenance"]["model_version"], "fixture-model-v1")
        self.assertEqual(bundle["runner_provenance"]["runtime_version"], "fixture-runtime-v1")
        self.assertEqual(record["aggregator_version"], "fixture-aggregator-v1")
        self.assertEqual(record["certification_report_sha256"], "unknown")
        self.assertEqual(record["certification_status"], "DRAFT")
        self.assertEqual(record["activation_status"], "INACTIVE")
        self.assertEqual(record["source_compatibility"], "CURRENT")
        self.assertTrue(record["frozen_bundle"])
        self.assertNotIn("approved_by", record)

    def test_sealed_bytes_and_identity_are_deterministic_and_input_is_copied(self) -> None:
        bundle = self._bundle()
        before = seal_bundle_bytes(bundle)
        digest = sealed_bundle_sha256(bundle)
        self.assertEqual(before, seal_bundle_bytes(self._bundle()))
        self.assertEqual(digest, sealed_bundle_sha256(self._bundle()))

        self.constitution["limitations"].append("caller mutation after seal")
        self.calibration["limitations"].append("caller mutation after seal")
        self.runner["model_version"] = "caller-mutated-model"
        self.assertEqual(before, seal_bundle_bytes(bundle))

    def test_missing_constitution_binding_is_rejected(self) -> None:
        bundle = self._bundle()
        bundle.pop("constitution_release")
        self.assert_release_error("missing_bundle_field", lambda: validate_frozen_bundle(bundle))

    def test_missing_calibration_binding_is_rejected(self) -> None:
        bundle = self._bundle()
        bundle.pop("calibration_release")
        self.assert_release_error("missing_bundle_field", lambda: validate_frozen_bundle(bundle))

    def test_missing_runner_and_aggregator_provenance_are_rejected(self) -> None:
        missing_runner = self._bundle()
        missing_runner.pop("runner_provenance")
        self.assert_release_error(
            "missing_bundle_field", lambda: validate_frozen_bundle(missing_runner)
        )

        missing_aggregator = self._bundle()
        missing_aggregator["release_record"].pop("aggregator_version")
        self.assert_release_error(
            "shared_schema_invalid", lambda: validate_frozen_bundle(missing_aggregator)
        )

    def test_malformed_source_hash_is_rejected(self) -> None:
        bundle = self._bundle()
        bundle["release_record"]["source_hashes"]["scorecard-v3.xlsx"] = "not-a-hash"
        self.assert_release_error("malformed_hash", lambda: validate_frozen_bundle(bundle))

    def test_release_id_and_release_hash_mismatches_are_rejected(self) -> None:
        bad_hash = self._bundle()
        bad_hash["release_identity_sha256"] = "8" * 64
        self.assert_release_error("release_hash_mismatch", lambda: validate_frozen_bundle(bad_hash))

        bad_id = self._bundle()
        bad_id["release_record"]["judge_release_id"] = "judge_release_id__" + ("9" * 64)
        self.assert_release_error("release_id_mismatch", lambda: validate_frozen_bundle(bad_id))

    def test_mutable_frozen_flag_false_is_rejected_by_shared_schema(self) -> None:
        bundle = self._bundle()
        bundle["release_record"]["frozen_bundle"] = False
        self.assert_release_error(
            "shared_schema_invalid", lambda: validate_frozen_bundle(bundle)
        )

    def test_certification_state_does_not_auto_activate_release(self) -> None:
        bundle = self._bundle(certification_status="PROVISIONAL")
        state = project_release_state(bundle)
        self.assertEqual(state["certification"], "PROVISIONAL")
        self.assertEqual(state["activation"], "INACTIVE")

    def test_source_compatibility_event_does_not_rewrite_release_bytes(self) -> None:
        bundle = self._bundle()
        frozen_before = seal_bundle_bytes(bundle)
        event = {
            "release_identity_sha256": bundle["release_identity_sha256"],
            "event_type": "SOURCE_COMPATIBILITY_SET",
            "value": "OUTDATED",
            "occurred_at": "2026-09-08T06:30:00Z",
            "actor": "fixture-drift-detector",
        }
        state = project_release_state(bundle, [event])
        self.assertEqual(state["source_compatibility"], "OUTDATED")
        self.assertEqual(bundle["release_record"]["source_compatibility"], "CURRENT")
        self.assertEqual(frozen_before, seal_bundle_bytes(bundle))

    def test_compiled_company_news_proposal_is_not_auto_approved_active_or_certified(self) -> None:
        self.assertEqual(self.compiled["status"], "COMPILED_PROPOSAL_NOT_ACTIVE")
        self.assertEqual(self.constitution["approval_status"], "PROPOSED")
        bundle = self._bundle()
        record = bundle["release_record"]
        self.assertEqual(record["certification_status"], "DRAFT")
        self.assertEqual(record["activation_status"], "INACTIVE")
        self.assertNotIn("approved_by", record)

        self.assert_release_error(
            "constitution_not_approved",
            lambda: self._bundle(activation_status="ACTIVE", approved_by="fixture-owner"),
        )
        self.assert_release_error(
            "constitution_not_approved",
            lambda: self._bundle(
                certification_status="CERTIFIED",
                certification_report_sha256="a" * 64,
                approved_by="fixture-owner",
            ),
        )

    def test_missing_approval_is_not_fabricated(self) -> None:
        bundle = self._bundle()
        self.assertNotIn("approved_by", bundle["release_record"])
        self.assert_release_error(
            "approval_required", lambda: self._bundle(activation_status="ACTIVE")
        )

    def test_unresolved_owner_decisions_persist_as_release_limitations(self) -> None:
        limitations = self._bundle()["release_record"]["limitations"]
        self.assertTrue(any("A5 So What" in item for item in limitations))
        self.assertTrue(any("B7" in item for item in limitations))
        self.assertTrue(any("low-to-mid-60s" in item for item in limitations))
        self.assertTrue(any("No Judge activation" in item for item in limitations))

    def test_source_hash_snapshot_is_copied_and_tampering_breaks_identity(self) -> None:
        source_hashes = dict(self.source_hashes)
        bundle = self._bundle(source_hashes=source_hashes)
        original = seal_bundle_bytes(bundle)
        source_hashes["scorecard-v3.xlsx"] = "b" * 64
        self.assertEqual(original, seal_bundle_bytes(bundle))

        tampered = copy.deepcopy(bundle)
        tampered["release_record"]["source_hashes"]["scorecard-v3.xlsx"] = "b" * 64
        self.assert_release_error(
            "release_hash_mismatch", lambda: validate_frozen_bundle(tampered)
        )


    def test_unchanged_sources_remain_current_without_fake_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            expected, bindings, payloads = self._source_fixture(Path(tmp))
            bundle = self._bundle(source_hashes=expected)
            sealed_before = seal_bundle_bytes(bundle)
            result = detect_and_record_source_drift(
                bundle,
                bindings,
                event_log_path=Path(tmp) / "state.jsonl",
                occurred_at="2026-09-08T07:10:00Z",
                actor="fixture-drift-detector",
            )
            self.assertEqual(result["source_compatibility"], "CURRENT")
            self.assertEqual(result["projected_source_compatibility"], "CURRENT")
            self.assertFalse(result["event_appended"])
            self.assertFalse((Path(tmp) / "state.jsonl").exists())
            self.assertEqual(sealed_before, seal_bundle_bytes(bundle))
            for name, path in bindings.items():
                self.assertEqual(path.read_bytes(), payloads[name])

    def test_changed_source_appends_outdated_event_without_mutating_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            expected, bindings, _ = self._source_fixture(Path(tmp))
            bundle = self._bundle(source_hashes=expected)
            sealed_before = seal_bundle_bytes(bundle)
            bindings["fixture-source-a"].write_bytes(b"drifted source bytes\n")
            drifted_before = bindings["fixture-source-a"].read_bytes()
            log = Path(tmp) / "state.jsonl"
            result = detect_and_record_source_drift(
                bundle,
                bindings,
                event_log_path=log,
                occurred_at="2026-09-08T07:11:00Z",
                actor="fixture-drift-detector",
            )
            events = read_records(log)
            self.assertEqual(result["source_compatibility"], "OUTDATED")
            self.assertEqual(result["projected_source_compatibility"], "OUTDATED")
            self.assertTrue(result["event_appended"])
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["event_type"], "SOURCE_COMPATIBILITY_SET")
            self.assertEqual(events[0]["value"], "OUTDATED")
            self.assertEqual(project_release_state(bundle, events)["source_compatibility"], "OUTDATED")
            self.assertEqual(sealed_before, seal_bundle_bytes(bundle))
            self.assertEqual(bindings["fixture-source-a"].read_bytes(), drifted_before)

    def test_missing_unreadable_and_incomplete_bindings_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected, bindings, _ = self._source_fixture(root)
            bundle = self._bundle(source_hashes=expected)

            bindings["fixture-source-a"].unlink()
            missing = detect_and_record_source_drift(
                bundle,
                bindings,
                event_log_path=root / "missing-state.jsonl",
                occurred_at="2026-09-08T07:11:30Z",
                actor="fixture-drift-detector",
            )
            self.assertEqual(missing["source_compatibility"], "OUTDATED")
            self.assertEqual(missing["projected_source_compatibility"], "OUTDATED")
            self.assertTrue(missing["event_appended"])
            self.assertIn("SOURCE_MISSING", {row["status"] for row in missing["checks"]})

            _, unreadable_bindings, _ = self._source_fixture(root)
            unreadable_bindings["fixture-source-a"] = root
            unreadable = verify_release_source_bindings(bundle, unreadable_bindings)
            self.assertEqual(unreadable["source_compatibility"], "OUTDATED")
            self.assertIn("SOURCE_UNREADABLE", {row["status"] for row in unreadable["checks"]})

            incomplete = dict(unreadable_bindings)
            incomplete.pop("fixture-source-b")
            incomplete_result = verify_release_source_bindings(bundle, incomplete)
            self.assertEqual(incomplete_result["source_compatibility"], "OUTDATED")
            self.assertIn("BINDING_MISSING", {row["status"] for row in incomplete_result["checks"]})

    def test_repeated_drift_detection_never_restores_current_automatically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected, bindings, payloads = self._source_fixture(root)
            bundle = self._bundle(source_hashes=expected)
            log = root / "state.jsonl"
            bindings["fixture-source-a"].write_bytes(b"drift\n")
            first = detect_and_record_source_drift(
                bundle,
                bindings,
                event_log_path=log,
                occurred_at="2026-09-08T07:12:00Z",
                actor="fixture-drift-detector",
            )
            bindings["fixture-source-a"].write_bytes(payloads["fixture-source-a"])
            second = detect_and_record_source_drift(
                bundle,
                bindings,
                event_log_path=log,
                occurred_at="2026-09-08T07:13:00Z",
                actor="fixture-drift-detector",
            )
            self.assertTrue(first["event_appended"])
            self.assertEqual(second["source_compatibility"], "CURRENT")
            self.assertEqual(second["projected_source_compatibility"], "OUTDATED")
            self.assertFalse(second["event_appended"])
            self.assertEqual(len(read_records(log)), 1)

    def test_new_producer_season_guard_rejects_live_or_projected_outdated_release(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected, bindings, payloads = self._source_fixture(root)
            bundle = self._bundle(source_hashes=expected)
            bindings["fixture-source-a"].write_bytes(b"drift\n")
            self.assert_release_error(
                "producer_season_source_outdated",
                lambda: validate_new_producer_season_release(bundle, bindings),
            )

            log = root / "state.jsonl"
            detect_and_record_source_drift(
                bundle,
                bindings,
                event_log_path=log,
                occurred_at="2026-09-08T07:14:00Z",
                actor="fixture-drift-detector",
            )
            bindings["fixture-source-a"].write_bytes(payloads["fixture-source-a"])
            self.assert_release_error(
                "producer_season_source_outdated",
                lambda: validate_new_producer_season_release(bundle, bindings, read_records(log)),
            )

    def test_active_pointer_accepts_only_preverified_synthetic_release(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected, bindings, payloads = self._source_fixture(root)
            bundle = self._approved_pointer_bundle(expected)
            activation_event = self._active_event(bundle)
            pointer_log = root / "active-pointer.jsonl"
            sealed_before = seal_bundle_bytes(bundle)
            approved_before = bundle["release_record"]["approved_by"]
            certification_before = bundle["release_record"]["certification_status"]
            event = assign_active_release_pointer(
                pointer_log,
                bundle,
                bindings,
                [activation_event],
                occurred_at="2026-09-08T07:15:00Z",
                actor="fixture-pointer-operator",
            )
            persisted = read_records(pointer_log)
            self.assertEqual(persisted, [event])
            self.assertEqual(project_active_release_pointer(persisted), event)
            self.assertEqual(event["sealed_bundle_sha256"], sealed_bundle_sha256(bundle))
            self.assertEqual(sealed_before, seal_bundle_bytes(bundle))
            self.assertEqual(bundle["release_record"]["approved_by"], approved_before)
            self.assertEqual(bundle["release_record"]["certification_status"], certification_before)
            for name, path in bindings.items():
                self.assertEqual(path.read_bytes(), payloads[name])

    def test_outdated_or_tampered_release_cannot_become_active_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected, bindings, _ = self._source_fixture(root)
            bundle = self._approved_pointer_bundle(expected)
            activation_event = self._active_event(bundle)
            bindings["fixture-source-a"].write_bytes(b"drift\n")
            pointer_log = root / "active-pointer.jsonl"
            self.assert_release_error(
                "active_pointer_source_outdated",
                lambda: assign_active_release_pointer(
                    pointer_log,
                    bundle,
                    bindings,
                    [activation_event],
                    occurred_at="2026-09-08T07:16:00Z",
                    actor="fixture-pointer-operator",
                ),
            )
            self.assertFalse(pointer_log.exists())

            bindings["fixture-source-a"].write_bytes(b"fixture source A\n")
            tampered = copy.deepcopy(bundle)
            tampered["release_record"]["source_hashes"]["fixture-source-a"] = "0" * 64
            self.assert_release_error(
                "release_hash_mismatch",
                lambda: assign_active_release_pointer(
                    pointer_log,
                    tampered,
                    bindings,
                    [activation_event],
                    occurred_at="2026-09-08T07:17:00Z",
                    actor="fixture-pointer-operator",
                ),
            )
            self.assertFalse(pointer_log.exists())

    def test_current_proposal_does_not_auto_activate_or_satisfy_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected, bindings, _ = self._source_fixture(root)
            bundle = self._bundle(source_hashes=expected)
            pointer_log = root / "active-pointer.jsonl"
            self.assertEqual(project_release_state(bundle)["activation"], "INACTIVE")
            self.assertNotIn("approved_by", bundle["release_record"])
            self.assertEqual(bundle["release_record"]["certification_status"], "DRAFT")
            self.assert_release_error(
                "active_pointer_release_inactive",
                lambda: assign_active_release_pointer(
                    pointer_log,
                    bundle,
                    bindings,
                    [],
                    occurred_at="2026-09-08T07:18:00Z",
                    actor="fixture-pointer-operator",
                ),
            )
            self.assert_release_error(
                "active_pointer_release_not_certified",
                lambda: assign_active_release_pointer(
                    pointer_log,
                    bundle,
                    bindings,
                    [self._active_event(bundle)],
                    occurred_at="2026-09-08T07:19:00Z",
                    actor="fixture-pointer-operator",
                ),
            )
            self.assertFalse(pointer_log.exists())


if __name__ == "__main__":
    unittest.main()
