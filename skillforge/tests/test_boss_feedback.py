from __future__ import annotations

import ast
import tempfile
import unittest
from pathlib import Path
from typing import Any

from skillforge.identifiers import generate_identifier
import skillforge.judges.feedback.inbox as feedback_inbox_module
from skillforge.judges.feedback import (
    DEFAULT_SCOPE,
    FEEDBACK_SCOPES,
    BlindReviewError,
    BossFeedbackError,
    BossFeedbackInbox,
    BossFeedbackReviewSession,
    FeedbackHistoryError,
)
from skillforge.schemas import SchemaValidationError, validate_record


class BossFeedbackInboxTests(unittest.TestCase):
    def _session(self, tag: str = "case") -> BossFeedbackReviewSession:
        return BossFeedbackReviewSession(
            case_id=generate_identifier("case_id", fixture=tag),
            actor="boss",
            source_id="fixture-source",
            source_version="fixture-v1",
            source_sha256="a" * 64,
        )

    def _locked(self, tag: str = "case") -> BossFeedbackReviewSession:
        session = self._session(tag)
        session.lock_first_pass(
            locked_at="2026-09-08T09:00:00Z",
            verdict="independent-verdict",
        )
        return session

    def _submit_kwargs(self) -> dict[str, Any]:
        return {
            "created_at": "2026-09-08T09:01:00Z",
            "verdict": "final-verdict",
            "feedback_text": "feedback",
            "criterion_refs": ["criterion-A"],
            "evidence_refs": ["evidence-1"],
            "rationale": "traceable rationale",
        }

    def test_ai_recommendation_cannot_be_revealed_before_first_pass_lock(self):
        session = self._session()
        with self.assertRaisesRegex(BlindReviewError, "before first-pass lock"):
            session.reveal_ai_recommendation("AI suggestion")

    def test_first_pass_lock_is_single_and_verdict_abstention_are_exclusive(self):
        session = self._session()
        with self.assertRaisesRegex(BlindReviewError, "mutually exclusive"):
            session.lock_first_pass(
                locked_at="2026-09-08T09:00:00Z", verdict="PASS", abstain=True
            )
        session.lock_first_pass(locked_at="2026-09-08T09:00:00Z", abstain=True)
        with self.assertRaisesRegex(BlindReviewError, "already locked"):
            session.lock_first_pass(locked_at="2026-09-08T09:00:01Z", verdict="PASS")

    def test_omitted_scope_defaults_to_case_specific(self):
        session = self._locked()
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            record = inbox.submit(session, **self._submit_kwargs())
        self.assertEqual(record["scope"], DEFAULT_SCOPE)
        self.assertEqual(record["confirmation_status"], "pending_confirmation")
        self.assertFalse(record["explicit_owner_confirmation"])
        self.assertNotIn("confirmed_by", record)

    def test_all_feedback_scopes_are_supported_and_attribution_requires_target(self):
        self.assertEqual(
            set(FEEDBACK_SCOPES),
            {"case_specific", "calibration_candidate", "policy_candidate", "attribution_correction"},
        )
        session = self._locked("attribution")
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            with self.assertRaisesRegex(BossFeedbackError, "target_attribution_id"):
                inbox.submit(
                    session,
                    scope="attribution_correction",
                    **self._submit_kwargs(),
                )
            record = inbox.submit(
                session,
                scope="attribution_correction",
                target_attribution_id=generate_identifier("attribution_id", fixture="a"),
                **self._submit_kwargs(),
            )
        self.assertEqual(record["scope"], "attribution_correction")

    def test_ai_prefill_stays_pending_without_explicit_owner_confirmation(self):
        session = self._locked("ai-pending")
        session.reveal_ai_recommendation("AI proposes a correction")
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            record = inbox.submit(
                session,
                feedback_origin="ai_proposed",
                **self._submit_kwargs(),
            )
        self.assertEqual(record["feedback_origin"], "ai_proposed")
        self.assertEqual(record["confirmation_status"], "pending_confirmation")
        self.assertFalse(record["explicit_owner_confirmation"])
        self.assertNotIn("confirmed_by", record)

    def test_ai_prefill_can_be_owner_confirmed_only_explicitly(self):
        session = self._locked("ai-confirmed")
        ai_hash = session.reveal_ai_recommendation("AI proposes a correction")
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            record = inbox.submit(
                session,
                feedback_origin="ai_proposed",
                explicit_owner_confirmation=True,
                confirmed_by="boss",
                **self._submit_kwargs(),
            )
        self.assertEqual(record["confirmation_status"], "owner_confirmed")
        self.assertTrue(record["explicit_owner_confirmation"])
        self.assertEqual(record["confirmed_by"], "boss")
        self.assertEqual(record["ai_recommendation_sha256"], ai_hash)

    def test_owner_confirmation_requires_confirmation_actor_criterion_evidence_and_rationale(self):
        session = self._locked("requirements")
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            kwargs = self._submit_kwargs()
            with self.assertRaisesRegex(BossFeedbackError, "confirmed_by"):
                inbox.submit(
                    session,
                    explicit_owner_confirmation=True,
                    **kwargs,
                )
            with self.assertRaisesRegex(BossFeedbackError, "criterion_refs"):
                inbox.submit(
                    session,
                    explicit_owner_confirmation=True,
                    confirmed_by="boss",
                    **{**kwargs, "criterion_refs": []},
                )
            with self.assertRaisesRegex(BossFeedbackError, "evidence_refs"):
                inbox.submit(
                    session,
                    explicit_owner_confirmation=True,
                    confirmed_by="boss",
                    **{**kwargs, "evidence_refs": []},
                )
            with self.assertRaisesRegex(BossFeedbackError, "rationale"):
                inbox.submit(
                    session,
                    explicit_owner_confirmation=True,
                    confirmed_by="boss",
                    **{**kwargs, "rationale": ""},
                )

    def test_abstention_record_is_valid_and_omits_first_pass_verdict(self):
        session = self._session("abstain")
        session.lock_first_pass(locked_at="2026-09-08T09:00:00Z", abstain=True)
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            record = inbox.submit(session, **self._submit_kwargs())
        self.assertTrue(record["first_pass_abstained"])
        self.assertNotIn("first_pass_verdict", record)
        validate_record("boss-feedback.v1", record)

    def test_schema_rejects_forged_owner_confirmation(self):
        session = self._locked("forged-confirmation")
        record = session.build_record(
            feedback_version=1,
            **self._submit_kwargs(),
        )
        forged = dict(record)
        forged["confirmation_status"] = "owner_confirmed"
        with self.assertRaisesRegex(SchemaValidationError, "pending_confirmation"):
            validate_record("boss-feedback.v1", forged)

    def test_schema_rejects_ai_proposal_without_post_lock_ai_reveal(self):
        session = self._locked("forged-ai")
        record = session.build_record(
            feedback_version=1,
            **self._submit_kwargs(),
        )
        forged = dict(record)
        forged["feedback_origin"] = "ai_proposed"
        with self.assertRaisesRegex(SchemaValidationError, "post-lock AI reveal"):
            validate_record("boss-feedback.v1", forged)

    def test_append_only_amendment_preserves_prior_bytes_and_links_previous_version(self):
        session = self._locked("history")
        session.reveal_ai_recommendation("AI proposal")
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "boss-feedback.jsonl"
            inbox = BossFeedbackInbox(path)
            first = inbox.submit(
                session,
                feedback_origin="ai_proposed",
                **self._submit_kwargs(),
            )
            first_bytes = path.read_bytes()
            second = inbox.submit(
                session,
                feedback_origin="ai_proposed",
                explicit_owner_confirmation=True,
                confirmed_by="boss",
                **{**self._submit_kwargs(), "created_at": "2026-09-08T09:02:00Z"},
            )
            final_bytes = path.read_bytes()
            history = inbox.case_history(session.case_id)
        self.assertTrue(final_bytes.startswith(first_bytes))
        self.assertEqual([row["feedback_version"] for row in history], [1, 2])
        self.assertEqual(second["previous_boss_review_id"], first["boss_review_id"])
        self.assertEqual(first["confirmation_status"], "pending_confirmation")
        self.assertEqual(second["confirmation_status"], "owner_confirmed")

    def test_duplicate_case_version_fails_closed(self):
        session = self._locked("duplicate")
        record = session.build_record(
            feedback_version=1,
            **self._submit_kwargs(),
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            inbox.append(record)
            with self.assertRaisesRegex(FeedbackHistoryError, "expected feedback_version 2"):
                inbox.append(record)

    def test_tampered_case_version_identity_fails_closed(self):
        session = self._locked("tampered-id")
        record = session.build_record(
            feedback_version=1,
            **self._submit_kwargs(),
        )
        record["boss_review_id"] = generate_identifier(
            "boss_review_id", case_id=session.case_id, feedback_version=2
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            with self.assertRaisesRegex(FeedbackHistoryError, "next case version"):
                inbox.append(record)

    def test_schema_rejects_unknown_blind_lock_hash(self):
        session = self._locked("unknown-lock")
        record = session.build_record(feedback_version=1, **self._submit_kwargs())
        record["blind_lock_sha256"] = "unknown"
        with self.assertRaisesRegex(SchemaValidationError, "concrete first-pass lock"):
            validate_record("boss-feedback.v1", record)

    def test_policy_candidate_does_not_auto_promote_or_auto_confirm(self):
        session = self._locked("policy")
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            record = inbox.submit(
                session,
                scope="policy_candidate",
                **self._submit_kwargs(),
            )
        self.assertEqual(record["scope"], "policy_candidate")
        self.assertEqual(record["confirmation_status"], "pending_confirmation")
        self.assertNotEqual(record["status"], "active")

    def test_runtime_rejects_ai_proposal_without_reveal(self):
        session = self._locked("ai-no-reveal")
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = BossFeedbackInbox(Path(temp_dir) / "boss-feedback.jsonl")
            with self.assertRaisesRegex(BlindReviewError, "post-lock AI reveal"):
                inbox.submit(
                    session,
                    feedback_origin="ai_proposed",
                    **self._submit_kwargs(),
                )

    def test_feedback_runtime_has_no_model_process_provider_or_production_imports(self):
        source = Path(feedback_inbox_module.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported_roots: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_roots.update(alias.name.split(".", 1)[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_roots.add(node.module.split(".", 1)[0])
        self.assertTrue(
            {"openai", "requests", "subprocess", "teremetry", "pipeline"}.isdisjoint(imported_roots)
        )


if __name__ == "__main__":
    unittest.main()
