from __future__ import annotations

import unittest

from skillforge.control_center.query_contract import (
    QueryCardinality,
    QueryContractError,
    QueryName,
    QuerySourceKind,
    QueryState,
    all_query_specs,
    make_query_result,
    query_spec,
)
from skillforge.identifiers import IDENTIFIER_FAMILIES
from skillforge.schemas.validator import SCHEMA_NAMES


class ControlCenterQueryContractTests(unittest.TestCase):
    def test_contract_has_exact_required_queries(self) -> None:
        self.assertEqual(
            {spec.name.value for spec in all_query_specs()},
            {"status", "packs", "judges", "champions", "seasons", "boss_queue", "audit"},
        )
        self.assertEqual(len(all_query_specs()), 7)

    def test_specs_are_read_only_and_control_center_owns_no_domain_state(self) -> None:
        for spec in all_query_specs():
            with self.subTest(query=spec.name.value):
                self.assertTrue(spec.read_only)
                self.assertFalse((spec.canonical_source or "").startswith("skillforge/control_center/"))

    def test_phase1_schema_and_identifier_bindings_are_real(self) -> None:
        for spec in all_query_specs():
            if spec.item_schema is not None:
                with self.subTest(query=spec.name.value, schema=spec.item_schema):
                    self.assertIn(spec.item_schema, SCHEMA_NAMES)
            if spec.identifier_family is not None:
                with self.subTest(query=spec.name.value, family=spec.identifier_family):
                    self.assertIn(spec.identifier_family, IDENTIFIER_FAMILIES)

    def test_declared_canonical_sources_match_design_boundary(self) -> None:
        self.assertEqual(query_spec(QueryName.STATUS).canonical_source, "skillforge/current_state.md")
        self.assertEqual(query_spec(QueryName.PACKS).canonical_source, "skillforge/registry/arena-registry.jsonl")
        self.assertEqual(query_spec(QueryName.JUDGES).canonical_source, "skillforge/registry/judge-registry.jsonl")
        self.assertEqual(query_spec(QueryName.CHAMPIONS).canonical_source, "skillforge/registry/champion-registry.jsonl")
        self.assertEqual(query_spec(QueryName.SEASONS).canonical_source, "skillforge/seasons")

    def test_missing_domain_store_is_not_invented_for_boss_queue_or_audit(self) -> None:
        boss = query_spec(QueryName.BOSS_QUEUE)
        audit = query_spec(QueryName.AUDIT)
        self.assertIsNone(boss.canonical_source)
        self.assertIsNone(audit.canonical_source)
        self.assertEqual(boss.source_kind, QuerySourceKind.DOMAIN_API)
        self.assertEqual(audit.source_kind, QuerySourceKind.DOMAIN_API)
        self.assertEqual(boss.domain_owner, "skillforge.judges.feedback.BossFeedbackInbox")
        self.assertEqual(audit.domain_owner, "skillforge.judges.audit")

    def test_unavailable_is_not_empty_success(self) -> None:
        result = make_query_result(
            QueryName.PACKS,
            QueryState.UNAVAILABLE,
            limitations=("canonical arena registry is not available",),
        )
        self.assertIsNone(result.data)
        self.assertFalse(result.source_complete)
        with self.assertRaises(QueryContractError):
            make_query_result(
                QueryName.PACKS,
                QueryState.UNAVAILABLE,
                data=(),
            )

    def test_not_implemented_cannot_carry_empty_collection(self) -> None:
        with self.assertRaises(QueryContractError):
            make_query_result(
                QueryName.AUDIT,
                QueryState.NOT_IMPLEMENTED,
                data=(),
            )

    def test_empty_requires_complete_canonical_list_source(self) -> None:
        result = make_query_result(
            QueryName.PACKS,
            QueryState.EMPTY,
            source_ref="skillforge/registry/arena-registry.jsonl",
            source_complete=True,
            data=(),
        )
        self.assertEqual(result.state, QueryState.EMPTY)
        with self.assertRaises(QueryContractError):
            make_query_result(QueryName.PACKS, QueryState.EMPTY, data=())

    def test_available_list_cannot_smuggle_empty_success(self) -> None:
        with self.assertRaises(QueryContractError):
            make_query_result(
                QueryName.JUDGES,
                QueryState.AVAILABLE,
                source_ref="skillforge/registry/judge-registry.jsonl",
                source_complete=True,
                data=[],
            )

    def test_partial_requires_limitations_and_incomplete_coverage(self) -> None:
        result = make_query_result(
            QueryName.AUDIT,
            QueryState.PARTIAL,
            source_ref="skillforge.judges.audit.summary",
            data={"human_audit_status": "PENDING_NO_HUMAN_FINDINGS"},
            limitations=("live human-audit evidence is unavailable",),
        )
        self.assertFalse(result.source_complete)
        with self.assertRaises(QueryContractError):
            make_query_result(
                QueryName.AUDIT,
                QueryState.PARTIAL,
                source_ref="skillforge.judges.audit.summary",
                data={"human_audit_status": "PENDING_NO_HUMAN_FINDINGS"},
            )

    def test_status_is_singleton_and_empty_status_is_rejected(self) -> None:
        self.assertEqual(query_spec(QueryName.STATUS).cardinality, QueryCardinality.SINGLE)
        with self.assertRaises(QueryContractError):
            make_query_result(
                QueryName.STATUS,
                QueryState.EMPTY,
                source_ref="skillforge/current_state.md",
                source_complete=True,
                data=(),
            )

    def test_available_status_binds_to_current_state(self) -> None:
        result = make_query_result(
            QueryName.STATUS,
            QueryState.AVAILABLE,
            source_ref="skillforge/current_state.md",
            source_complete=True,
            data={"next_task": "SF-P2-T00"},
        )
        self.assertEqual(result.state, QueryState.AVAILABLE)
        with self.assertRaises(QueryContractError):
            make_query_result(
                QueryName.STATUS,
                QueryState.AVAILABLE,
                source_ref="skillforge/control_center/status.json",
                source_complete=True,
                data={"next_task": "fake"},
            )

    def test_unknown_query_fails_closed(self) -> None:
        with self.assertRaises(QueryContractError):
            query_spec("made_up")


if __name__ == "__main__":
    unittest.main()
