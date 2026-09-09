from __future__ import annotations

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
    return {"schema_version": "control-center-query.v1", "query": query, "data": data}


class RexDrillDownTests(unittest.TestCase):
    def test_runtime_gap_and_empty_states_are_preserved_read_only(self) -> None:
        before = _snapshot()
        view = rex_views.query_rex_drill_down(PROJECT_ROOT)
        self.assertEqual(before, _snapshot())
        self.assertEqual(view["mode"], "read_only")
        self.assertEqual(view["source_of_truth"], "skillforge.control_center.query_api")

        self.assertEqual(view["judges"]["backend_state"], "unavailable")
        self.assertEqual(view["champions"]["backend_state"], "unavailable")
        self.assertEqual(view["arena_packs"]["backend_state"], "unavailable")
        self.assertEqual(view["seasons"]["backend_state"], "empty")
        self.assertEqual(view["judges"]["items"]["state"], "unavailable")
        self.assertEqual(view["champions"]["items"]["state"], "unavailable")
        self.assertEqual(view["arena_packs"]["items"]["state"], "unavailable")
        self.assertEqual(view["seasons"]["items"], [])

        encoded = json.dumps(view, sort_keys=True)
        self.assertNotIn("hidden_label", encoded)
        self.assertNotIn("ai_recommendation", encoded)
        self.assertNotIn("ai_rationale", encoded)
        self.assertNotIn("promotion_outcome", encoded)

    def test_available_projection_whitelists_c1_fields_without_frontend_scoring(self) -> None:
        judges = _payload(
            "judges",
            {
                "query": "judges",
                "state": "available",
                "source_ref": "skillforge/registry/judge-registry.jsonl",
                "source_complete": True,
                "warnings": [],
                "limitations": [],
                "items": [
                    {
                        "judge_release_id": "JUDGE-001",
                        "constitution_id": "CONST-001",
                        "calibration_release_id": "CAL-001",
                        "runner_version": "runner-v1",
                        "aggregator_version": "agg-v1",
                        "certification_status": "NOT_CERTIFIED",
                        "activation_status": "INACTIVE",
                        "source_compatibility": "CURRENT",
                        "effective_at": "2026-09-10T00:00:00Z",
                        "status": "READY",
                        "warnings": [],
                        "limitations": ["fixture projection only"],
                        "raw_score": 99,
                        "ai_recommendation": "activate",
                    }
                ],
            },
        )
        champions = _payload(
            "champions",
            {
                "query": "champions",
                "state": "partial",
                "source_ref": "skillforge/registry/champion-registry.jsonl",
                "source_complete": False,
                "warnings": ["registry partial"],
                "limitations": [],
                "items": [
                    {
                        "champion_id": "CHAMP-001",
                        "candidate_id": "CAND-001",
                        "station_id": "06",
                        "role": "translator",
                        "overlay_sha256": "a" * 64,
                        "lifecycle_state": "ARENA_CHAMPION",
                        "previous_champion_id": "CHAMP-000",
                        "manual_activation_required": True,
                        "rollback_supported": True,
                        "permanent_skill_rewrite": False,
                        "status": "INACTIVE",
                        "warnings": [],
                        "limitations": [],
                        "coins": 7,
                        "promotion_outcome": "PRODUCTION_CANDIDATE",
                    }
                ],
            },
        )
        packs = _payload(
            "packs",
            {
                "query": "packs",
                "state": "available",
                "source_ref": "skillforge/registry/arena-registry.jsonl",
                "source_complete": True,
                "warnings": [],
                "limitations": [],
                "items": [
                    {
                        "arena_pack_id": "PACK-001",
                        "station_id": "06",
                        "status": "SEALED",
                        "sealed": True,
                        "balanced_categories": {"failure": 1, "clean": 2},
                        "dataset_sha256": "b" * 64,
                        "split_manifest_sha256": "c" * 64,
                        "created_at": "2026-09-10T00:00:00Z",
                        "capsule_count": 2,
                        "case_count": 3,
                        "warnings": [],
                        "limitations": [],
                        "hidden_labels": ["must-not-render"],
                    }
                ],
            },
        )
        seasons = _payload(
            "seasons",
            {
                "query": "seasons",
                "state": "available",
                "source_ref": "skillforge/seasons",
                "source_complete": True,
                "warnings": [],
                "limitations": [],
                "items": [
                    {
                        "season_id": "SEASON-001",
                        "station_id": "06",
                        "role": "translator",
                        "incumbent_champion_id": "CHAMP-000",
                        "candidate_ids": ["CAND-001"],
                        "arena_pack_ids": ["PACK-001"],
                        "judge_release_ids": ["JUDGE-001"],
                        "runtime_profile_sha256": "d" * 64,
                        "dataset_sha256": "e" * 64,
                        "random_seed": 7,
                        "status": "PLANNED",
                        "incumbent_in_title_match": True,
                        "producer_and_judge_coevolve": False,
                        "warnings": [],
                        "limitations": [],
                        "hidden_labels_exposed": False,
                        "ai_rationale": "must-not-render",
                    }
                ],
            },
        )
        view = rex_views.project_rex_drill_down(judges, champions, packs, seasons)
        judge = view["judges"]["items"][0]
        champion = view["champions"]["items"][0]
        pack = view["arena_packs"]["items"][0]
        season = view["seasons"]["items"][0]

        self.assertEqual(view["champions"]["backend_state"], "partial")
        self.assertEqual(judge["certification_status"], "NOT_CERTIFIED")
        self.assertEqual(judge["version"]["state"], "unavailable")
        self.assertEqual(champion["lifecycle_state"], "ARENA_CHAMPION")
        self.assertTrue(champion["manual_activation_required"])
        self.assertEqual(pack["balanced_categories"], {"failure": 1, "clean": 2})
        self.assertEqual(pack["capsule_count"], 2)
        self.assertEqual(pack["case_count"], 3)
        self.assertEqual(season["judge_release_ids"], ["JUDGE-001"])
        self.assertTrue(season["incumbent_in_title_match"])
        self.assertFalse(season["producer_and_judge_coevolve"])

        encoded = json.dumps(view, sort_keys=True)
        self.assertNotIn("hidden_label", encoded)
        self.assertNotIn("ai_recommendation", encoded)
        self.assertNotIn("ai_rationale", encoded)
        self.assertNotIn("raw_score", encoded)
        self.assertNotIn("coins", encoded)
        self.assertNotIn("promotion_outcome", encoded)

    def test_runtime_uses_c2_adapter_only_and_malformed_payload_fails_closed(self) -> None:
        responses = {
            "judges": _payload("judges", {"query": "judges", "state": "empty", "items": []}),
            "champions": _payload(
                "champions", {"query": "champions", "state": "empty", "items": []}
            ),
            "packs": _payload("packs", {"query": "packs", "state": "empty", "items": []}),
            "seasons": _payload(
                "seasons", {"query": "seasons", "state": "empty", "items": []}
            ),
        }
        with patch.object(
            rex_views,
            "query_rex_frontend",
            side_effect=lambda root, query: responses[str(query)],
        ) as adapter:
            view = rex_views.query_rex_drill_down(PROJECT_ROOT)
        self.assertEqual(view["seasons"]["backend_state"], "empty")
        self.assertEqual(
            [call.args[1] for call in adapter.call_args_list],
            ["judges", "champions", "packs", "seasons"],
        )

        with self.assertRaises(rex_views.RexOverviewHealthViewError):
            rex_views.project_rex_drill_down(
                _payload("champions", {}),
                responses["champions"],
                responses["packs"],
                responses["seasons"],
            )

        package_source = (
            PROJECT_ROOT / "skillforge/control_center/adapters/__init__.py"
        ).read_text(encoding="utf-8")
        self.assertIn("query_rex_drill_down", package_source)
        self.assertIn("project_rex_drill_down", package_source)


if __name__ == "__main__":
    unittest.main()
