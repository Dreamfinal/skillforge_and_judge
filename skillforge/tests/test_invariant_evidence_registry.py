from __future__ import annotations

import copy
import json
import re
import unittest
from pathlib import Path, PurePosixPath


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SKILLFORGE_ROOT = PROJECT_ROOT / "skillforge"
REGISTRY_PATH = SKILLFORGE_ROOT / "docs" / "invariant_evidence_registry.json"
RULE_REGISTRY_PATH = SKILLFORGE_ROOT / "docs" / "rule_registry.json"
INVARIANTS_PATH = SKILLFORGE_ROOT / "docs" / "invariants.md"

ALLOWED_STATUSES = {"PASS", "PARTIAL", "NOT_IMPLEMENTED"}
ID_FAMILY = r"(?:SF-(?:JUDGE|CTRL|DOC|DATA|ARENA)|INV-(?:CORE|DATA|ARENA|CHAMPION|JUDGE))"
ID_PATTERN = re.compile(rf"^{ID_FAMILY}-\d{{3}}$")
RANGE_PATTERN = re.compile(
    rf"^(?P<prefix>{ID_FAMILY}-)(?P<start>\d{{3}})\.\.(?P=prefix)(?P<end>\d{{3}})$"
)
FULL_RANGE_IN_TEXT = re.compile(
    rf"(?P<start>{ID_FAMILY}-\d{{3}})`?\s*(?:–|\.\.)\s*`?(?P<end>{ID_FAMILY}-\d{{3}})"
)
SHORT_RANGE_IN_TEXT = re.compile(
    rf"(?P<prefix>{ID_FAMILY})-(?P<start>\d{{3}})–(?P<end>\d{{3}})"
)
FULL_ID_IN_TEXT = re.compile(rf"{ID_FAMILY}-\d{{3}}")

AUTOMATION_VALIDATORS = {
    "skillforge/docs/check_plan_routing.py",
    "skillforge/identifiers.py",
    "skillforge/judges/constitution_compiler.py",
    "skillforge/judges/judge_release.py",
    "skillforge/schemas/validator.py",
}


class RegistryValidationError(ValueError):
    pass


def expand_active_range(value: str) -> list[str]:
    if not isinstance(value, str):
        raise RegistryValidationError("active range must be a string")
    match = RANGE_PATTERN.fullmatch(value)
    if match is None:
        raise RegistryValidationError(f"malformed active range: {value!r}")
    start = int(match.group("start"))
    end = int(match.group("end"))
    if start > end:
        raise RegistryValidationError(f"reversed active range: {value!r}")
    prefix = match.group("prefix")
    return [f"{prefix}{number:03d}" for number in range(start, end + 1)]


def active_ids_from_rule_registry(document: dict) -> list[str]:
    if document.get("schema_version") != "skillforge-rule-registry.v1":
        raise RegistryValidationError("unsupported rule registry schema")
    rules = document.get("rules")
    if not isinstance(rules, list):
        raise RegistryValidationError("rule registry rules must be a list")
    ids: list[str] = []
    seen: set[str] = set()
    for row in rules:
        if not isinstance(row, dict):
            raise RegistryValidationError("rule registry row must be an object")
        if row.get("status") != "active":
            continue
        range_value = row.get("range")
        if not isinstance(range_value, str):
            raise RegistryValidationError("active rule row must contain a string range")
        for rule_id in expand_active_range(range_value):
            if rule_id in seen:
                raise RegistryValidationError(f"duplicate active ID: {rule_id}")
            seen.add(rule_id)
            ids.append(rule_id)
    return sorted(ids)


def declared_ids_from_invariants(text: str) -> set[str]:
    declared = set(FULL_ID_IN_TEXT.findall(text))
    for match in FULL_RANGE_IN_TEXT.finditer(text):
        start = match.group("start")
        end = match.group("end")
        start_prefix, start_number = start.rsplit("-", 1)
        end_prefix, end_number = end.rsplit("-", 1)
        if start_prefix != end_prefix:
            raise RegistryValidationError(f"cross-family invariant range: {start}..{end}")
        declared.update(
            expand_active_range(f"{start_prefix}-{start_number}..{end_prefix}-{end_number}")
        )
    for match in SHORT_RANGE_IN_TEXT.finditer(text):
        prefix = match.group("prefix")
        declared.update(
            expand_active_range(
                f"{prefix}-{match.group('start')}..{prefix}-{match.group('end')}"
            )
        )
    return declared


def _validate_evidence_path(path_value: object) -> None:
    if not isinstance(path_value, str) or not path_value:
        raise RegistryValidationError("evidence path must be a non-empty string")
    if "\\" in path_value or any(char in path_value for char in "*?[]"):
        raise RegistryValidationError(f"ambiguous evidence path: {path_value!r}")
    pure = PurePosixPath(path_value)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts or pure.parts[0] != "skillforge":
        raise RegistryValidationError(f"evidence path must be normalized repo-relative: {path_value!r}")
    if pure.suffix != ".py":
        raise RegistryValidationError(f"evidence path is not executable automation: {path_value!r}")
    is_test = len(pure.parts) >= 3 and pure.parts[1] == "tests" and pure.name.startswith("test_")
    if not is_test and path_value not in AUTOMATION_VALIDATORS:
        raise RegistryValidationError(f"evidence path is not an approved validator/test path: {path_value!r}")
    if not (PROJECT_ROOT / Path(*pure.parts)).is_file():
        raise RegistryValidationError(f"evidence path does not exist: {path_value!r}")


def validate_registry(document: dict, active_ids: list[str], invariant_ids: set[str]) -> None:
    if document.get("schema_version") != "skillforge-invariant-evidence-registry.v1":
        raise RegistryValidationError("unsupported evidence registry schema")
    entries = document.get("entries")
    if not isinstance(entries, list):
        raise RegistryValidationError("entries must be a list")
    ids: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise RegistryValidationError("entry must be an object")
        rule_id = entry.get("id")
        if not isinstance(rule_id, str) or not ID_PATTERN.fullmatch(rule_id):
            raise RegistryValidationError("entry contains malformed or unknown ID shape")
        ids.append(rule_id)
    if len(ids) != len(set(ids)):
        raise RegistryValidationError("duplicate evidence registry ID")
    if ids != sorted(ids):
        raise RegistryValidationError("registry entries must be deterministically sorted by ID")
    expected = set(active_ids)
    actual = set(ids)
    if actual != expected:
        missing = sorted(expected - actual)
        unknown = sorted(actual - expected)
        raise RegistryValidationError(f"active ID coverage mismatch; missing={missing}, unknown={unknown}")
    if not invariant_ids <= expected:
        raise RegistryValidationError(
            f"invariants declare IDs absent from active rule registry: {sorted(invariant_ids - expected)}"
        )

    counts = {status: 0 for status in sorted(ALLOWED_STATUSES)}
    for entry in entries:
        if set(entry) != {"id", "status", "evidence_paths", "note"}:
            raise RegistryValidationError(f"unexpected entry shape for {entry.get('id')}")
        status = entry["status"]
        if status not in ALLOWED_STATUSES:
            raise RegistryValidationError(f"malformed status for {entry['id']}: {status!r}")
        note = entry["note"]
        if not isinstance(note, str) or not note.strip():
            raise RegistryValidationError(f"missing evidence note for {entry['id']}")
        paths = entry["evidence_paths"]
        if not isinstance(paths, list) or len(paths) != len(set(paths)) or paths != sorted(paths):
            raise RegistryValidationError(f"evidence paths must be a sorted unique list for {entry['id']}")
        if status in {"PASS", "PARTIAL"} and not paths:
            raise RegistryValidationError(f"{status} requires automated evidence for {entry['id']}")
        if status == "NOT_IMPLEMENTED" and paths:
            raise RegistryValidationError(f"NOT_IMPLEMENTED cannot cite automation for {entry['id']}")
        for path_value in paths:
            _validate_evidence_path(path_value)
        counts[status] += 1

    if document.get("status_counts") != counts:
        raise RegistryValidationError("status_counts do not match entries")


class InvariantEvidenceRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_text = REGISTRY_PATH.read_text(encoding="utf-8")
        cls.registry = json.loads(cls.raw_text)
        cls.rule_registry = json.loads(RULE_REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.invariants_text = INVARIANTS_PATH.read_text(encoding="utf-8")
        cls.active_ids = active_ids_from_rule_registry(cls.rule_registry)
        cls.invariant_ids = declared_ids_from_invariants(cls.invariants_text)

    def test_registry_covers_all_active_rule_and_invariant_ids(self) -> None:
        self.assertEqual(len(self.active_ids), 92)
        validate_registry(self.registry, self.active_ids, self.invariant_ids)
        self.assertTrue(self.invariant_ids <= set(self.active_ids))

    def test_registry_is_canonical_deterministic_json(self) -> None:
        rendered = json.dumps(self.registry, ensure_ascii=False, indent=2) + "\n"
        self.assertEqual(self.raw_text, rendered)
        validate_registry(copy.deepcopy(self.registry), self.active_ids, self.invariant_ids)

    def test_missing_active_id_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.registry)
        mutated["entries"].pop()
        with self.assertRaises(RegistryValidationError):
            validate_registry(mutated, self.active_ids, self.invariant_ids)

    def test_duplicate_id_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.registry)
        mutated["entries"].append(copy.deepcopy(mutated["entries"][-1]))
        with self.assertRaises(RegistryValidationError):
            validate_registry(mutated, self.active_ids, self.invariant_ids)

    def test_unknown_or_stale_id_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.registry)
        mutated["entries"][0]["id"] = "INV-CORE-999"
        with self.assertRaises(RegistryValidationError):
            validate_registry(mutated, self.active_ids, self.invariant_ids)

    def test_malformed_status_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.registry)
        mutated["entries"][0]["status"] = "IMPLEMENTED"
        with self.assertRaises(RegistryValidationError):
            validate_registry(mutated, self.active_ids, self.invariant_ids)

    def test_pass_without_automation_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.registry)
        target = next(entry for entry in mutated["entries"] if entry["status"] == "PASS")
        target["evidence_paths"] = []
        with self.assertRaises(RegistryValidationError):
            validate_registry(mutated, self.active_ids, self.invariant_ids)

    def test_nonexistent_implemented_evidence_is_rejected(self) -> None:
        mutated = copy.deepcopy(self.registry)
        target = next(entry for entry in mutated["entries"] if entry["status"] == "PASS")
        target["evidence_paths"] = ["skillforge/tests/test_does_not_exist.py"]
        with self.assertRaises(RegistryValidationError):
            validate_registry(mutated, self.active_ids, self.invariant_ids)

    def test_pending_obligation_cannot_cite_automation(self) -> None:
        mutated = copy.deepcopy(self.registry)
        target = next(entry for entry in mutated["entries"] if entry["status"] == "NOT_IMPLEMENTED")
        target["evidence_paths"] = ["skillforge/tests/test_schemas.py"]
        with self.assertRaises(RegistryValidationError):
            validate_registry(mutated, self.active_ids, self.invariant_ids)

    def test_invalid_or_ambiguous_evidence_paths_are_rejected(self) -> None:
        bad_paths = [
            "C:/repo/skillforge/tests/test_schemas.py",
            "skillforge\\tests\\test_schemas.py",
            "skillforge/tests/../tests/test_schemas.py",
            "skillforge/tests/test_*.py",
            "skillforge/reports/phase-1-t03-schemas.md",
        ]
        for bad_path in bad_paths:
            with self.subTest(path=bad_path):
                mutated = copy.deepcopy(self.registry)
                target = next(entry for entry in mutated["entries"] if entry["status"] == "PASS")
                target["evidence_paths"] = [bad_path]
                with self.assertRaises(RegistryValidationError):
                    validate_registry(mutated, self.active_ids, self.invariant_ids)

    def test_range_expansion_is_deterministic_and_fail_closed(self) -> None:
        expected = ["SF-JUDGE-001", "SF-JUDGE-002", "SF-JUDGE-003"]
        self.assertEqual(expand_active_range("SF-JUDGE-001..SF-JUDGE-003"), expected)
        self.assertEqual(expand_active_range("SF-JUDGE-001..SF-JUDGE-003"), expected)
        malformed = [
            "SF-JUDGE-001..SF-CTRL-003",
            "SF-JUDGE-003..SF-JUDGE-001",
            "SF-JUDGE-1..SF-JUDGE-003",
            "SF-JUDGE-001-SF-JUDGE-003",
            "SF-JUDGE-*",
        ]
        for value in malformed:
            with self.subTest(value=value):
                with self.assertRaises(RegistryValidationError):
                    expand_active_range(value)


if __name__ == "__main__":
    unittest.main()
