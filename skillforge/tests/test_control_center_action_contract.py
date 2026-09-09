from __future__ import annotations

import unittest

from skillforge.control_center.action_contract import (
    ActionCapability,
    ActionContractError,
    ActionName,
    ActionSpec,
    action_spec,
    all_action_specs,
    validate_action_record,
)
from skillforge.identifiers import make_control_action_id
from skillforge.schemas.validator import SCHEMA_NAMES


class ControlCenterActionContractTests(unittest.TestCase):
    def _record(
        self,
        action: ActionName,
        *,
        result_status: str = "REJECTED",
        status: str | None = None,
        dry_run: bool = False,
        confirmed: bool = False,
    ) -> dict[str, object]:
        spec = action_spec(action)
        request_sha256 = "a" * 64
        return {
            "schema_version": "control-action.v1",
            "created_at": "2026-09-09T13:30:00Z",
            "source_id": "skillforge-core-fixture",
            "source_version": "fixture-v1",
            "source_sha256": "b" * 64,
            "status": status or spec.capability.value,
            "control_action_id": make_control_action_id(
                action=action.value,
                actor="fixture-actor",
                expected_version="version-0001",
                request_sha256=request_sha256,
            ),
            "action": action.value,
            "actor": "fixture-actor",
            "authority": "fixture-authority",
            "expected_version": "version-0001",
            "request_sha256": request_sha256,
            "result_status": result_status,
            "audit_event_id": "audit:fixture-0001",
            "dry_run": dry_run,
            "confirmed": confirmed,
            "auto_promote": False,
            "warnings": [],
            "limitations": list(spec.limitations),
        }

    def test_contract_has_exact_required_actions(self) -> None:
        self.assertEqual(
            {spec.name.value for spec in all_action_specs()},
            {
                "capture.run",
                "season.plan",
                "season.start",
                "season.stop",
                "boss_review.submit",
                "approve",
                "champion.promote",
                "champion.rollback",
                "gc",
            },
        )
        self.assertEqual(len(all_action_specs()), 9)

    def test_phase1_control_action_schema_is_real(self) -> None:
        self.assertIn("control-action.v1", SCHEMA_NAMES)
        record = self._record(ActionName.CAPTURE)
        spec = validate_action_record(record)
        self.assertEqual(spec.name, ActionName.CAPTURE)
        self.assertTrue(str(record["control_action_id"]).startswith("control_action_id__"))

    def test_contract_is_non_executing_until_core_commands_exist(self) -> None:
        self.assertFalse(any(spec.capability is ActionCapability.AVAILABLE for spec in all_action_specs()))
        for spec in all_action_specs():
            with self.subTest(action=spec.name.value):
                self.assertTrue(spec.audit_required)
                self.assertFalse(spec.auto_promote)
                self.assertTrue(spec.limitations)

    def test_control_center_never_owns_action_state(self) -> None:
        for spec in all_action_specs():
            for ref in (spec.domain_owner, spec.domain_backend):
                with self.subTest(action=spec.name.value, ref=ref):
                    self.assertFalse((ref or "").startswith("skillforge.control_center"))
                    self.assertFalse((ref or "").startswith("skillforge/control_center/"))
        with self.assertRaises(ActionContractError):
            ActionSpec(
                ActionName.CAPTURE,
                "skillforge.control_center.fake",
                None,
                ActionCapability.NOT_IMPLEMENTED,
                limitations=("fixture",),
            )

    def test_feedback_binds_real_domain_backend_but_not_fake_control_executor(self) -> None:
        feedback = action_spec(ActionName.FEEDBACK)
        self.assertEqual(feedback.domain_owner, "skillforge.judges.feedback")
        self.assertEqual(
            feedback.domain_backend,
            "skillforge.judges.feedback.BossFeedbackInbox.submit",
        )
        self.assertEqual(feedback.capability, ActionCapability.NOT_IMPLEMENTED)

    def test_generic_approve_fails_closed_without_canonical_owner(self) -> None:
        approve = action_spec(ActionName.APPROVE)
        self.assertEqual(approve.capability, ActionCapability.UNAVAILABLE)
        self.assertIsNone(approve.domain_owner)
        self.assertIsNone(approve.domain_backend)
        self.assertIn("domain-specific", approve.limitations[0])

    def test_planned_mutation_backends_are_not_fabricated(self) -> None:
        for action in (
            ActionName.CAPTURE,
            ActionName.SEASON_PLAN,
            ActionName.SEASON_START,
            ActionName.SEASON_STOP,
            ActionName.PROMOTE,
            ActionName.ROLLBACK,
            ActionName.GC,
        ):
            with self.subTest(action=action.value):
                self.assertIsNone(action_spec(action).domain_backend)

    def test_unimplemented_actions_cannot_report_success(self) -> None:
        for action in ActionName:
            for result_status in ("VALIDATED", "COMMITTED", "ROLLED_BACK"):
                with self.subTest(action=action.value, result=result_status):
                    with self.assertRaises(ActionContractError):
                        validate_action_record(self._record(action, result_status=result_status))

    def test_non_executable_status_and_limitations_are_explicit(self) -> None:
        with self.assertRaises(ActionContractError):
            validate_action_record(self._record(ActionName.CAPTURE, status="AVAILABLE"))
        record = self._record(ActionName.CAPTURE)
        record["limitations"] = []
        with self.assertRaises(ActionContractError):
            validate_action_record(record)

    def test_expected_version_must_be_exact_not_wildcard_or_latest(self) -> None:
        for stale in ("*", "any", "latest", "unknown", "LATEST"):
            record = self._record(ActionName.FEEDBACK)
            record["expected_version"] = stale
            with self.subTest(expected_version=stale):
                with self.assertRaises(ActionContractError):
                    validate_action_record(record)

    def test_request_hash_cannot_be_unknown(self) -> None:
        record = self._record(ActionName.FEEDBACK)
        record["request_sha256"] = "unknown"
        with self.assertRaises(ActionContractError):
            validate_action_record(record)

    def test_actor_authority_and_audit_binding_are_required(self) -> None:
        for field in ("actor", "authority", "audit_event_id"):
            record = self._record(ActionName.FEEDBACK)
            record[field] = ""
            with self.subTest(field=field):
                with self.assertRaises(ActionContractError):
                    validate_action_record(record)

    def test_arbitrary_file_edit_cannot_enter_control_action_schema(self) -> None:
        record = self._record(ActionName.FEEDBACK)
        record["file_path"] = "05-news-factory/AGENTS.md"
        with self.assertRaises(ActionContractError):
            validate_action_record(record)

    def test_auto_promote_is_always_false(self) -> None:
        record = self._record(ActionName.PROMOTE)
        record["auto_promote"] = True
        with self.assertRaises(ActionContractError):
            validate_action_record(record)

    def test_dry_run_semantics_follow_canonical_commands_only(self) -> None:
        for action in (ActionName.PROMOTE, ActionName.ROLLBACK, ActionName.GC):
            with self.subTest(action=action.value):
                record = self._record(action, dry_run=True)
                self.assertEqual(validate_action_record(record).name, action)
        with self.assertRaises(ActionContractError):
            validate_action_record(self._record(ActionName.CAPTURE, dry_run=True))

    def test_confirmation_metadata_is_explicit_for_high_risk_actions(self) -> None:
        for action in (
            ActionName.SEASON_START,
            ActionName.APPROVE,
            ActionName.PROMOTE,
            ActionName.ROLLBACK,
            ActionName.GC,
        ):
            with self.subTest(action=action.value):
                self.assertTrue(action_spec(action).confirmation_required)
        self.assertTrue(action_spec(ActionName.SEASON_START).estimate_required)

    def test_unknown_action_fails_closed(self) -> None:
        with self.assertRaises(ActionContractError):
            action_spec("made_up")
        record = self._record(ActionName.FEEDBACK)
        record["action"] = "made_up"
        with self.assertRaises(ActionContractError):
            validate_action_record(record)


if __name__ == "__main__":
    unittest.main()
