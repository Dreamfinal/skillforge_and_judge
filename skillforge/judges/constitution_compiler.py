"""Deterministic Constitution compiler for Judge Council source packages.

This module implements SF-J1-T02. It compiles source-backed Company News
criteria without activating a Judge, resolving owner decisions, or treating
calibration/AI proposals as authority.
"""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Mapping
import xml.etree.ElementTree as ET
import zipfile

from skillforge.identifiers import make_constitution_id
from skillforge.schemas.validator import validate_record

COMPILED_SCHEMA_VERSION = "skillforge.judge-constitution.compiled.v1"
COMPILER_VERSION = "sf-j1-t02.v1"
DEFAULT_SOURCE_MAP = Path("skillforge/judges/mappings/company-news-v1/source_map.json")
DEFAULT_LABEL_PROVENANCE = Path("skillforge/judges/mappings/company-news-v1/label_provenance.json")
DEFAULT_SOURCE_ROOT = Path("skillforge/judges/source/company-news-v1")
CONTRACT_PATH = Path("skillforge/judges/constitutions/constitution-compiled.v1.contract.json")

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_CELL_RE = re.compile(r"^([A-Z]+)([1-9][0-9]*)$")
_SCORE_CAP_RE = re.compile(r"score_cap_([0-9]+)")


class ConstitutionCompileError(ValueError):
    """Fail-closed compiler error with a stable machine-readable code."""

    def __init__(self, code: str, detail: str):
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}")


def _repo_root(repo_root: str | Path | None = None) -> Path:
    if repo_root is not None:
        return Path(repo_root).resolve()
    return Path(__file__).resolve().parents[2]


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConstitutionCompileError("source_read_error", f"{path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ConstitutionCompileError("source_shape_error", f"{path} must contain a JSON object")
    return value


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise ConstitutionCompileError("source_read_error", f"{path}: {exc}") from exc
    return digest.hexdigest()


def _canonical_sha256(record: Mapping[str, Any]) -> str:
    payload = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _verify_expected_hash(path: Path, expected: str, source_id: str) -> str:
    if not _SHA256_RE.fullmatch(expected):
        raise ConstitutionCompileError("invalid_source_hash", f"{source_id} has invalid expected SHA-256")
    actual = _sha256_file(path)
    if actual != expected:
        raise ConstitutionCompileError(
            "source_hash_mismatch",
            f"{source_id} expected {expected} but found {actual}",
        )
    return actual


def _resolve_repo_path(repo: Path, relative_path: str) -> Path:
    candidate = (repo / Path(relative_path)).resolve()
    try:
        candidate.relative_to(repo)
    except ValueError as exc:
        raise ConstitutionCompileError("source_path_escape", relative_path) from exc
    return candidate


def verify_source_manifest(
    *, repo_root: str | Path | None = None, source_root: str | Path | None = None
) -> dict[str, Any]:
    """Verify every immutable company-news-v1 manifest entry by SHA-256."""

    repo = _repo_root(repo_root)
    root = (repo / (Path(source_root) if source_root is not None else DEFAULT_SOURCE_ROOT)).resolve()
    manifest_path = root / "source_manifest.json"
    manifest = _load_json(manifest_path)
    verified: dict[str, str] = {}
    files = manifest.get("files")
    if not isinstance(files, list):
        raise ConstitutionCompileError("source_manifest_invalid", "files must be an array")
    for item in files:
        if not isinstance(item, Mapping):
            raise ConstitutionCompileError("source_manifest_invalid", "file entry must be an object")
        rel = item.get("path")
        expected = item.get("sha256")
        if not isinstance(rel, str) or not isinstance(expected, str):
            raise ConstitutionCompileError("source_manifest_invalid", "file path/hash missing")
        candidate = (root / rel).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise ConstitutionCompileError("source_path_escape", rel) from exc
        verified[rel] = _verify_expected_hash(candidate, expected, rel)
    return {
        "manifest_sha256": _sha256_file(manifest_path),
        "verified_file_count": len(verified),
        "files": verified,
    }


def _xlsx_sheet_cells(path: Path) -> dict[str, dict[str, str | None]]:
    """Read XLSX cell values with the stdlib only; formulas are not evaluated."""

    main_ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    package_ns = {"p": "http://schemas.openxmlformats.org/package/2006/relationships"}
    relationship_attr = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise ConstitutionCompileError("scorecard_xlsx_invalid", f"{path}: {exc}") from exc
    with archive:
        try:
            workbook = ET.fromstring(archive.read("xl/workbook.xml"))
            rels_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        except (KeyError, ET.ParseError) as exc:
            raise ConstitutionCompileError("scorecard_xlsx_invalid", f"workbook metadata: {exc}") from exc
        relationships = {
            rel.attrib["Id"]: rel.attrib["Target"].lstrip("/")
            for rel in rels_root.findall("p:Relationship", package_ns)
        }
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in archive.namelist():
            try:
                shared_root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
                shared_strings = [
                    "".join(text.text or "" for text in node.findall(".//m:t", main_ns))
                    for node in shared_root.findall("m:si", main_ns)
                ]
            except ET.ParseError as exc:
                raise ConstitutionCompileError("scorecard_xlsx_invalid", f"shared strings: {exc}") from exc
        result: dict[str, dict[str, str | None]] = {}
        for sheet in workbook.findall("m:sheets/m:sheet", main_ns):
            name = sheet.attrib.get("name")
            rel_id = sheet.attrib.get(relationship_attr)
            target = relationships.get(rel_id or "")
            if not name or not target:
                raise ConstitutionCompileError("scorecard_xlsx_invalid", "sheet relationship missing")
            try:
                root = ET.fromstring(archive.read(target))
            except (KeyError, ET.ParseError) as exc:
                raise ConstitutionCompileError("scorecard_xlsx_invalid", f"sheet {name}: {exc}") from exc
            cells: dict[str, str | None] = {}
            for cell in root.findall(".//m:c", main_ns):
                ref = cell.attrib.get("r")
                if not ref:
                    continue
                cell_type = cell.attrib.get("t")
                value = cell.find("m:v", main_ns)
                if cell_type == "inlineStr":
                    cell_value = "".join(
                        text.text or "" for text in cell.findall(".//m:is/m:t", main_ns)
                    )
                elif value is None:
                    cell_value = None
                elif cell_type == "s":
                    try:
                        cell_value = shared_strings[int(value.text or "")]
                    except (ValueError, IndexError) as exc:
                        raise ConstitutionCompileError(
                            "scorecard_xlsx_invalid", f"bad shared string at {name}!{ref}"
                        ) from exc
                else:
                    cell_value = value.text
                cells[ref] = cell_value
            result[name] = cells
        return result


def _column_number(column: str) -> int:
    value = 0
    for char in column:
        value = value * 26 + ord(char) - ord("A") + 1
    return value


def _parse_cell(cell: str) -> tuple[int, int]:
    match = _CELL_RE.fullmatch(cell)
    if not match:
        raise ConstitutionCompileError("invalid_source_cell", cell)
    return _column_number(match.group(1)), int(match.group(2))


def _parse_source_range(value: str, default_sheet: str | None = None) -> tuple[str, str, str]:
    if "!" in value:
        sheet, cell_range = value.split("!", 1)
    elif default_sheet:
        sheet, cell_range = default_sheet, value
    else:
        raise ConstitutionCompileError("invalid_source_cell", value)
    if ":" in cell_range:
        start, end = cell_range.split(":", 1)
    else:
        start = end = cell_range
    _parse_cell(start)
    _parse_cell(end)
    return sheet, start, end


def _range_within(inner: tuple[str, str, str], outer: tuple[str, str, str]) -> bool:
    if inner[0] != outer[0]:
        return False
    inner_start_col, inner_start_row = _parse_cell(inner[1])
    inner_end_col, inner_end_row = _parse_cell(inner[2])
    outer_start_col, outer_start_row = _parse_cell(outer[1])
    outer_end_col, outer_end_row = _parse_cell(outer[2])
    return (
        outer_start_col <= inner_start_col <= inner_end_col <= outer_end_col
        and outer_start_row <= inner_start_row <= inner_end_row <= outer_end_row
    )


def _criterion_by_id(source_map: Mapping[str, Any], criterion_id: str) -> Mapping[str, Any]:
    criteria = source_map.get("criterion_map")
    if not isinstance(criteria, list):
        raise ConstitutionCompileError("source_map_invalid", "criterion_map missing")
    for criterion in criteria:
        if isinstance(criterion, Mapping) and criterion.get("criterion_id") == criterion_id:
            return criterion
    raise ConstitutionCompileError("unknown_criterion_id", criterion_id)


def _validate_source_policy(source_map: Mapping[str, Any], label_provenance: Mapping[str, Any]) -> None:
    conflicts = source_map.get("semantic_conflicts", [])
    if not isinstance(conflicts, list):
        raise ConstitutionCompileError("source_map_invalid", "semantic_conflicts must be an array")
    for conflict in conflicts:
        if not isinstance(conflict, Mapping):
            raise ConstitutionCompileError("source_map_invalid", "semantic conflict must be an object")
        status = str(conflict.get("resolution_status", ""))
        if status.startswith("unresolved") and conflict.get("excluded_from_active_calibration") is not True:
            raise ConstitutionCompileError(
                "unresolved_conflict_activated", str(conflict.get("conflict_id", "unknown"))
            )
    genre = source_map.get("genre_applicability", {})
    if isinstance(genre, Mapping):
        review_status = str(genre.get("review_status", ""))
        if genre.get("active_override") is True and "pending" in review_status:
            raise ConstitutionCompileError("unapproved_calibration_override", "genre/B7 override")
    workflow = source_map.get("workflow_semantics", {})
    if isinstance(workflow, Mapping):
        status = str(workflow.get("standing_low_60s_guidance_status", ""))
        if status not in {"proposal_only_pending_approval", "excluded", "not_applicable"}:
            raise ConstitutionCompileError("unapproved_policy_activation", status)
    native = source_map.get("native_s06_boundary", {})
    if not isinstance(native, Mapping) or native.get("override_allowed") is not False:
        raise ConstitutionCompileError("native_hard_gate_override_forbidden", "native S06 boundary")
    entries = label_provenance.get("entries", [])
    if not isinstance(entries, list):
        raise ConstitutionCompileError("label_provenance_invalid", "entries must be an array")
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        if entry.get("label_origin") == "ai_proposed" and entry.get("active_ground_truth") is not False:
            raise ConstitutionCompileError(
                "ai_proposed_ground_truth_forbidden", str(entry.get("label_id", "unknown"))
            )


def validate_standards_rule(rule: Mapping[str, Any]) -> None:
    """Validate SF-JUDGE-024 authority/admission boundaries for a standards rule."""

    required = {
        "scope",
        "source_id",
        "source_version",
        "source_sha256",
        "source_section",
        "observable_checks",
        "worked_examples",
        "pass_examples",
        "fail_examples",
        "borderline_examples",
        "evidence_requirement",
        "conflict_exception_rule",
        "authority_status",
        "admission_status",
    }
    missing = sorted(required - set(rule))
    if missing:
        raise ConstitutionCompileError("missing_source_provenance", ",".join(missing))
    if not isinstance(rule.get("observable_checks"), list) or not rule.get("observable_checks"):
        raise ConstitutionCompileError("missing_observable_checks", str(rule.get("source_id")))
    origin = rule.get("origin")
    authority = str(rule.get("authority_status"))
    admission = str(rule.get("admission_status"))
    authoritative = authority in {"authoritative", "veto", "weight_override", "hard_gate_override"}
    if origin == "ai_extracted" and authoritative and admission != "approved":
        raise ConstitutionCompileError("ai_extraction_not_authority", str(rule.get("source_id")))
    if admission != "approved" and authoritative:
        raise ConstitutionCompileError("source_not_authoritative", str(rule.get("source_id")))
    if rule.get("overrides_native_hard_gate") is True:
        raise ConstitutionCompileError("native_hard_gate_override_forbidden", str(rule.get("source_id")))
    conflict_status = str(rule.get("conflict_status", ""))
    if conflict_status.startswith("unresolved") and rule.get("decisive_scoring") is True:
        raise ConstitutionCompileError("unresolved_conflict_activated", str(rule.get("source_id")))


def _load_inputs(
    repo: Path,
    source_map: Mapping[str, Any] | None,
    label_provenance: Mapping[str, Any] | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    loaded_map = deepcopy(dict(source_map)) if source_map is not None else _load_json(repo / DEFAULT_SOURCE_MAP)
    loaded_labels = (
        deepcopy(dict(label_provenance))
        if label_provenance is not None
        else _load_json(repo / DEFAULT_LABEL_PROVENANCE)
    )
    _validate_source_policy(loaded_map, loaded_labels)
    return loaded_map, loaded_labels


def _source_context(repo: Path, source_map: Mapping[str, Any]) -> dict[str, Any]:
    sources = source_map.get("sources")
    if not isinstance(sources, Mapping):
        raise ConstitutionCompileError("source_map_invalid", "sources missing")
    required = ("manifest", "scorecard_v3", "calibration_notes", "scoring_workflow", "native_s06")
    resolved: dict[str, Any] = {}
    for source_id in required:
        source = sources.get(source_id)
        if not isinstance(source, Mapping):
            raise ConstitutionCompileError("source_map_invalid", f"source {source_id} missing")
        rel = source.get("path")
        expected = source.get("sha256")
        if not isinstance(rel, str) or not isinstance(expected, str):
            raise ConstitutionCompileError("source_map_invalid", f"source {source_id} path/hash missing")
        path = _resolve_repo_path(repo, rel)
        actual = _verify_expected_hash(path, expected, source_id)
        resolved[source_id] = {**dict(source), "path_obj": path, "actual_sha256": actual}
    manifest_result = verify_source_manifest(repo_root=repo)
    manifest_expected = str(resolved["manifest"]["sha256"])
    if manifest_result["manifest_sha256"] != manifest_expected:
        raise ConstitutionCompileError(
            "source_hash_mismatch",
            "source_manifest.json does not match source_map manifest hash",
        )
    return {"sources": resolved, "manifest": manifest_result}


def validate_criterion_binding(
    binding: Mapping[str, Any],
    *,
    repo_root: str | Path | None = None,
    source_map: Mapping[str, Any] | None = None,
) -> None:
    """Reject an identity-valid criterion binding when its semantics do not match source."""

    repo = _repo_root(repo_root)
    loaded_map, labels = _load_inputs(repo, source_map, None)
    _validate_source_policy(loaded_map, labels)
    context = _source_context(repo, loaded_map)
    score_source = context["sources"]["scorecard_v3"]
    cells = _xlsx_sheet_cells(score_source["path_obj"])
    identity = binding.get("identity")
    if not isinstance(identity, Mapping):
        raise ConstitutionCompileError("criterion_binding_invalid", "identity missing")
    if identity.get("judge_family") != loaded_map.get("judge_family"):
        raise ConstitutionCompileError("unsupported_judge_family", str(identity.get("judge_family")))
    if identity.get("rubric_version") != score_source.get("version"):
        raise ConstitutionCompileError("unsupported_rubric_version", str(identity.get("rubric_version")))
    if identity.get("rubric_sha256") != score_source.get("sha256"):
        raise ConstitutionCompileError("rubric_hash_mismatch", str(identity.get("rubric_sha256")))
    criterion_id = identity.get("criterion_id")
    if not isinstance(criterion_id, str):
        raise ConstitutionCompileError("criterion_binding_invalid", "criterion_id missing")
    criterion = _criterion_by_id(loaded_map, criterion_id)
    source_sheet = identity.get("source_sheet")
    source_cells = identity.get("source_cells")
    if not isinstance(source_sheet, str) or not isinstance(source_cells, str):
        raise ConstitutionCompileError("criterion_binding_invalid", "source sheet/cells missing")
    actual_range = _parse_source_range(source_cells, source_sheet)
    expected_range = _parse_source_range(str(criterion.get("source_cells")))
    if not _range_within(actual_range, expected_range):
        raise ConstitutionCompileError("criterion_source_binding_mismatch", f"{criterion_id} {source_cells}")
    sheet_cells = cells.get(source_sheet)
    if sheet_cells is None or actual_range[1] not in sheet_cells or actual_range[2] not in sheet_cells:
        raise ConstitutionCompileError("criterion_source_binding_mismatch", f"missing {source_sheet}!{source_cells}")
    _, row = _parse_cell(expected_range[1])
    actual_id = sheet_cells.get(f"B{row}")
    actual_semantic = sheet_cells.get(f"C{row}")
    if actual_id != criterion_id:
        raise ConstitutionCompileError("criterion_source_binding_mismatch", f"{criterion_id} != {actual_id}")
    mapped_semantic = criterion.get("semantic_name")
    claimed_semantic = binding.get("claimed_semantic_name")
    if claimed_semantic is None:
        claimed_semantic = binding.get("semantic_name")
    if actual_semantic != mapped_semantic or claimed_semantic != actual_semantic:
        raise ConstitutionCompileError(
            "criterion_semantic_mismatch",
            f"{criterion_id}: claimed={claimed_semantic!r}, source={actual_semantic!r}",
        )


def _compile_criterion(
    criterion: Mapping[str, Any],
    score_cells: Mapping[str, Mapping[str, str | None]],
    score_source: Mapping[str, Any],
    evidence_rule: str,
    source_map_status: str,
    b7_id: str | None,
) -> dict[str, Any]:
    criterion_id = str(criterion.get("criterion_id", ""))
    semantic_name = str(criterion.get("semantic_name", ""))
    raw_max_score = criterion.get("max_score")
    if not isinstance(raw_max_score, (int, float, str)):
        raise ConstitutionCompileError("criterion_weight_invalid", criterion_id)
    try:
        max_score = float(raw_max_score)
    except ValueError as exc:
        raise ConstitutionCompileError("criterion_weight_invalid", criterion_id) from exc
    source_cells = str(criterion.get("source_cells", ""))
    sheet, start, _ = _parse_source_range(source_cells)
    _, row = _parse_cell(start)
    cells = score_cells.get(sheet)
    if cells is None:
        raise ConstitutionCompileError("criterion_source_binding_mismatch", f"unknown sheet {sheet}")
    actual_id = cells.get(f"B{row}")
    actual_semantic = cells.get(f"C{row}")
    actual_max_raw = cells.get(f"D{row}")
    try:
        actual_max = float(actual_max_raw) if actual_max_raw is not None else None
    except ValueError as exc:
        raise ConstitutionCompileError("criterion_weight_invalid", f"{criterion_id} source max") from exc
    if actual_id != criterion_id:
        raise ConstitutionCompileError("criterion_source_binding_mismatch", f"{criterion_id} != {actual_id}")
    if actual_semantic != semantic_name:
        raise ConstitutionCompileError(
            "criterion_semantic_mismatch", f"{criterion_id}: map={semantic_name!r}, source={actual_semantic!r}"
        )
    if actual_max != max_score:
        raise ConstitutionCompileError(
            "criterion_weight_mismatch", f"{criterion_id}: map={max_score}, source={actual_max}"
        )
    evaluation_focus = cells.get(f"E{row}")
    anchors = {
        "5": cells.get(f"F{row}"),
        "4": cells.get(f"G{row}"),
        "3": cells.get(f"H{row}"),
        "2": cells.get(f"I{row}"),
        "1": cells.get(f"J{row}"),
        "0": cells.get(f"K{row}"),
    }
    if not evaluation_focus:
        raise ConstitutionCompileError("missing_observable_checks", criterion_id)
    if any(not value for value in anchors.values()):
        raise ConstitutionCompileError("missing_required_anchors", criterion_id)
    criterion_note = cells.get(f"P{row}")
    return {
        "criterion_id": criterion_id,
        "semantic_name": semantic_name,
        "scope": "high-council/company-news_fitness_for_publication",
        "section": cells.get(f"A{row}"),
        "max_score": int(max_score) if max_score.is_integer() else max_score,
        "observable_checks": [evaluation_focus],
        "behavioral_anchors": anchors,
        "applicability": {
            "story_profile_required": True,
            "genre_conditioned_by_source_map": criterion_id == b7_id,
            "source_note": criterion_note,
        },
        "examples": {
            "worked": [],
            "pass": [],
            "fail": [],
            "borderline": [],
            "source_status": "no_explicit_worked_pass_fail_borderline_examples_in_scorecard_row",
        },
        "evidence_requirement": evidence_rule,
        "conflict_exception_rule": criterion_note,
        "authority_status": "source_consistent_compilation_proposal",
        "admission_status": source_map_status,
        "source_provenance": {
            "source_id": "scorecard_v3",
            "source_version": score_source.get("version"),
            "source_sha256": score_source.get("sha256"),
            "source_section": sheet,
            "source_cells": source_cells,
            "semantic_cell": f"{sheet}!C{row}",
            "max_score_cell": f"{sheet}!D{row}",
            "observable_check_cell": f"{sheet}!E{row}",
            "anchor_cells": f"{sheet}!F{row}:K{row}",
        },
    }


def _validate_gate_effect(effect: str, impact: str, gate_id: str) -> None:
    caps = _SCORE_CAP_RE.findall(effect)
    if not caps or any(cap not in impact for cap in caps):
        raise ConstitutionCompileError("gate_source_mismatch", f"{gate_id}: {effect!r} vs {impact!r}")
    if "_or_G2_" in effect and "G2" not in impact:
        raise ConstitutionCompileError("gate_source_mismatch", f"{gate_id}: missing G2 linkage")


def _compile_gatekeeper(
    gate: Mapping[str, Any],
    score_cells: Mapping[str, Mapping[str, str | None]],
    score_source: Mapping[str, Any],
    source_map_status: str,
) -> dict[str, Any]:
    gate_id = str(gate.get("gate_id", ""))
    source_cells = str(gate.get("source_cells", ""))
    sheet, start, _ = _parse_source_range(source_cells)
    _, row = _parse_cell(start)
    cells = score_cells.get(sheet)
    if cells is None:
        raise ConstitutionCompileError("gate_source_mismatch", f"unknown sheet {sheet}")
    actual_id = cells.get(f"A{row}")
    rule = cells.get(f"B{row}")
    trigger = cells.get(f"C{row}")
    impact = cells.get(f"D{row}")
    if actual_id != gate_id or not rule or not trigger or not impact:
        raise ConstitutionCompileError("gate_source_mismatch", gate_id)
    effect = str(gate.get("effect", ""))
    _validate_gate_effect(effect, impact, gate_id)
    return {
        "gate_id": gate_id,
        "rule": rule,
        "trigger": trigger,
        "impact": impact,
        "effect_code": effect,
        "gate_class": "score_cap_gatekeeper",
        "hard_fail": False,
        "publication_veto": False,
        "authority_status": "source_rule_not_new_policy",
        "admission_status": source_map_status,
        "source_provenance": {
            "source_id": "scorecard_v3",
            "source_version": score_source.get("version"),
            "source_sha256": score_source.get("sha256"),
            "source_section": sheet,
            "source_cells": source_cells,
        },
    }


def _compile_story_profile(cells: Mapping[str, Mapping[str, str | None]], score_source: Mapping[str, Any]) -> dict[str, Any]:
    profile = cells.get("Story Profile")
    if profile is None:
        raise ConstitutionCompileError("genre_applicability_missing", "Story Profile sheet")
    fields: list[dict[str, str]] = []
    for row in range(2, 10):
        name = profile.get(f"A{row}")
        description = profile.get(f"B{row}")
        if not name or not description:
            raise ConstitutionCompileError("genre_applicability_missing", f"Story Profile row {row}")
        fields.append({"name": name, "description": description, "source_cell": f"Story Profile!A{row}:B{row}"})
    return {
        "story_profile_required": True,
        "fields": fields,
        "source_provenance": {
            "source_id": "scorecard_v3",
            "source_version": score_source.get("version"),
            "source_sha256": score_source.get("sha256"),
            "source_section": "Story Profile",
            "source_cells": "Story Profile!A2:B9",
        },
    }


def _compile_grade_and_xfactor(cells: Mapping[str, Mapping[str, str | None]], score_source: Mapping[str, Any]) -> dict[str, Any]:
    gate_sheet = cells.get("Gatekeepers & Scale")
    if gate_sheet is None:
        raise ConstitutionCompileError("scoring_contract_missing", "Gatekeepers & Scale sheet")
    grades: list[dict[str, str]] = []
    for row in range(11, 17):
        score = gate_sheet.get(f"A{row}")
        level = gate_sheet.get(f"B{row}")
        meaning = gate_sheet.get(f"C{row}")
        if not score or not level or not meaning:
            raise ConstitutionCompileError("scoring_contract_missing", f"grade row {row}")
        grades.append({"score": score, "grade": level, "meaning": meaning, "source_cells": f"Gatekeepers & Scale!A{row}:C{row}"})
    x_factor: list[dict[str, str]] = []
    for row in range(19, 22):
        code = gate_sheet.get(f"A{row}")
        meaning = gate_sheet.get(f"B{row}")
        rule = gate_sheet.get(f"C{row}")
        if not code or not meaning or not rule:
            raise ConstitutionCompileError("scoring_contract_missing", f"X-Factor row {row}")
        x_factor.append({"id": code, "meaning": meaning, "rule": rule, "source_cells": f"Gatekeepers & Scale!A{row}:C{row}"})
    return {
        "grade_scale": grades,
        "x_factor": x_factor,
        "source_provenance": {
            "source_id": "scorecard_v3",
            "source_version": score_source.get("version"),
            "source_sha256": score_source.get("sha256"),
            "source_section": "Gatekeepers & Scale",
            "grade_cells": "Gatekeepers & Scale!A10:C16",
            "x_factor_cells": "Gatekeepers & Scale!A18:C21",
        },
    }


def _verify_workflow_order(workflow_text: str, scoring_order: list[str]) -> None:
    cursor = -1
    lower = workflow_text.lower()
    aliases = {"report": "report:"}
    for step in scoring_order:
        needle = aliases.get(step, step).lower()
        position = lower.find(needle, cursor + 1)
        if position < 0:
            raise ConstitutionCompileError("scoring_order_mismatch", step)
        cursor = position


def compile_company_news_constitution(
    *,
    repo_root: str | Path | None = None,
    source_map: Mapping[str, Any] | None = None,
    label_provenance: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compile the Company News source package into a non-active Constitution contract."""

    repo = _repo_root(repo_root)
    loaded_map, loaded_labels = _load_inputs(repo, source_map, label_provenance)
    source_map_sha256 = (
        _canonical_sha256(loaded_map) if source_map is not None else _sha256_file(repo / DEFAULT_SOURCE_MAP)
    )
    label_provenance_sha256 = (
        _canonical_sha256(loaded_labels)
        if label_provenance is not None
        else _sha256_file(repo / DEFAULT_LABEL_PROVENANCE)
    )
    context = _source_context(repo, loaded_map)
    sources = context["sources"]
    score_source = sources["scorecard_v3"]
    cells = _xlsx_sheet_cells(score_source["path_obj"])
    ai = cells.get("AI Instructions")
    if ai is None:
        raise ConstitutionCompileError("scoring_contract_missing", "AI Instructions sheet")
    evidence_rule = ai.get("B7")
    rounding_rule = ai.get("B6")
    if not evidence_rule:
        raise ConstitutionCompileError("missing_evidence_requirement", "AI Instructions!B7")
    if not rounding_rule:
        raise ConstitutionCompileError("scoring_contract_missing", "AI Instructions!B6")
    workflow_text = sources["scoring_workflow"]["path_obj"].read_text(encoding="utf-8")
    workflow = loaded_map.get("workflow_semantics")
    if not isinstance(workflow, Mapping) or not isinstance(workflow.get("scoring_order"), list):
        raise ConstitutionCompileError("source_map_invalid", "workflow scoring_order missing")
    scoring_order = [str(item) for item in workflow["scoring_order"]]
    _verify_workflow_order(workflow_text, scoring_order)
    genre_map = loaded_map.get("genre_applicability")
    b7_id: str | None = None
    if isinstance(genre_map, Mapping):
        b7_source = genre_map.get("b7_source")
        if isinstance(b7_source, Mapping):
            b7_id = str(b7_source.get("criterion_id"))
    criteria_raw = loaded_map.get("criterion_map")
    gates_raw = loaded_map.get("gatekeeper_map")
    if not isinstance(criteria_raw, list) or not isinstance(gates_raw, list):
        raise ConstitutionCompileError("source_map_invalid", "criteria/gatekeepers missing")
    source_map_status = str(loaded_map.get("status", "unknown"))
    criteria = [
        _compile_criterion(item, cells, score_source, evidence_rule, source_map_status, b7_id)
        for item in criteria_raw
        if isinstance(item, Mapping)
    ]
    gatekeepers = [
        _compile_gatekeeper(item, cells, score_source, source_map_status)
        for item in gates_raw
        if isinstance(item, Mapping)
    ]
    total = sum(float(item["max_score"]) for item in criteria)
    if len(criteria) != 15 or total != 100:
        raise ConstitutionCompileError("criterion_total_mismatch", f"count={len(criteria)} total={total}")
    semantic_conflicts = deepcopy(loaded_map.get("semantic_conflicts", []))
    native_boundary = deepcopy(loaded_map.get("native_s06_boundary", {}))
    native_boundary["source_sha256"] = sources["native_s06"]["sha256"]
    native_boundary["source_path"] = sources["native_s06"]["path"]
    result: dict[str, Any] = {
        "schema_version": COMPILED_SCHEMA_VERSION,
        "compiler_version": COMPILER_VERSION,
        "family": loaded_map.get("judge_family"),
        "constitution_version": "company-news-v1-scorecard-v3",
        "source_snapshot": "company-news-v1",
        "status": "COMPILED_PROPOSAL_NOT_ACTIVE",
        "active": False,
        "fitness_scope": "publication",
        "criteria_order": [item["criterion_id"] for item in criteria],
        "scoring": {
            "order": scoring_order,
            "raw_level_range": [0, 5],
            "rounding_rule": rounding_rule,
            "raw_total_max": 100,
            "gate_application": "strictest_source_cap_after_raw_total_no_double_punish",
            **_compile_grade_and_xfactor(cells, score_source),
        },
        "genre_applicability": _compile_story_profile(cells, score_source),
        "standards_source_map": {
            "scope": "high-council/company-news_fitness_for_publication",
            "source_map_status": source_map_status,
            "criteria": criteria,
            "gatekeepers": gatekeepers,
            "hard_gate_policy": {
                "source_backed_publication_veto_compiled": False,
                "reason": "G1-G7 are score-cap gatekeepers; no new hard-fail threshold is inferred.",
            },
        },
        "calibration_boundary": {
            "active": False,
            "semantic_conflicts": semantic_conflicts,
            "genre_override_active": bool(genre_map.get("active_override")) if isinstance(genre_map, Mapping) else False,
            "genre_review_status": genre_map.get("review_status") if isinstance(genre_map, Mapping) else None,
            "advisory_example_sources": deepcopy(genre_map.get("calibration_source_sections", [])) if isinstance(genre_map, Mapping) else [],
            "advisory_example_authority": "non_authoritative_pending_owner_approval",
            "standing_guidance_status": workflow.get("standing_low_60s_guidance_status"),
            "label_provenance_sha256": label_provenance_sha256,
            "ai_proposed_ground_truth_allowed": False,
        },
        "native_s06_boundary": native_boundary,
        "provenance": {
            "source_manifest_sha256": context["manifest"]["manifest_sha256"],
            "source_manifest_verified_files": context["manifest"]["verified_file_count"],
            "scorecard_version": score_source.get("version"),
            "scorecard_sha256": score_source.get("sha256"),
            "scoring_workflow_sha256": sources["scoring_workflow"]["sha256"],
            "calibration_notes_sha256": sources["calibration_notes"]["sha256"],
            "native_s06_sha256": sources["native_s06"]["sha256"],
            "source_map_sha256": source_map_sha256,
        },
        "limitations": [
            "A5 So What calibration mapping remains unresolved_pending_owner_approval and excluded.",
            "B7 calibration prose is not a universal override.",
            "Standing low-to-mid-60s guidance remains proposal-only pending approval.",
            "Company News cannot override native Station 06 Fitness-for-Handoff hard gates.",
            "No Judge activation or accuracy certification is implied by compilation.",
        ],
    }
    validate_compiled_constitution(result)
    return result


def validate_compiled_constitution(record: Mapping[str, Any]) -> None:
    """Validate the structured Constitution contract and fail closed on missing authority evidence."""

    required_top = {
        "schema_version",
        "compiler_version",
        "family",
        "constitution_version",
        "source_snapshot",
        "status",
        "active",
        "fitness_scope",
        "criteria_order",
        "scoring",
        "genre_applicability",
        "standards_source_map",
        "calibration_boundary",
        "native_s06_boundary",
        "provenance",
        "limitations",
    }
    missing_top = sorted(required_top - set(record))
    if missing_top:
        raise ConstitutionCompileError("compiled_schema_missing", ",".join(missing_top))
    if record.get("schema_version") != COMPILED_SCHEMA_VERSION:
        raise ConstitutionCompileError("compiled_schema_version_mismatch", str(record.get("schema_version")))
    if record.get("active") is not False:
        raise ConstitutionCompileError("unapproved_constitution_activation", str(record.get("active")))
    standards = record.get("standards_source_map")
    if not isinstance(standards, Mapping):
        raise ConstitutionCompileError("compiled_schema_missing", "standards_source_map")
    criteria = standards.get("criteria")
    gates = standards.get("gatekeepers")
    if not isinstance(criteria, list) or len(criteria) != 15:
        raise ConstitutionCompileError("criterion_total_mismatch", f"count={len(criteria) if isinstance(criteria, list) else 'invalid'}")
    ids: list[str] = []
    total = 0.0
    for criterion in criteria:
        if not isinstance(criterion, Mapping):
            raise ConstitutionCompileError("compiled_schema_missing", "criterion object")
        criterion_id = str(criterion.get("criterion_id", ""))
        ids.append(criterion_id)
        raw_max_score = criterion.get("max_score")
        if not isinstance(raw_max_score, (int, float, str)):
            raise ConstitutionCompileError("criterion_weight_invalid", criterion_id)
        try:
            total += float(raw_max_score)
        except ValueError as exc:
            raise ConstitutionCompileError("criterion_weight_invalid", criterion_id) from exc
        anchors = criterion.get("behavioral_anchors")
        if not isinstance(anchors, Mapping) or set(anchors) != {"0", "1", "2", "3", "4", "5"} or any(
            not anchors.get(level) for level in ("0", "1", "2", "3", "4", "5")
        ):
            raise ConstitutionCompileError("missing_required_anchors", criterion_id)
        provenance = criterion.get("source_provenance")
        required_provenance = {
            "source_id",
            "source_version",
            "source_sha256",
            "source_section",
            "source_cells",
            "semantic_cell",
            "max_score_cell",
            "observable_check_cell",
            "anchor_cells",
        }
        if not isinstance(provenance, Mapping) or required_provenance - set(provenance):
            raise ConstitutionCompileError("missing_source_provenance", criterion_id)
        if not criterion.get("scope"):
            raise ConstitutionCompileError("compiled_schema_missing", f"{criterion_id}.scope")
        if not criterion.get("observable_checks") or not criterion.get("evidence_requirement"):
            raise ConstitutionCompileError("missing_observable_checks", criterion_id)
        examples = criterion.get("examples")
        required_example_keys = {"worked", "pass", "fail", "borderline", "source_status"}
        if not isinstance(examples, Mapping) or required_example_keys - set(examples):
            raise ConstitutionCompileError("compiled_schema_missing", f"{criterion_id}.examples")
    if len(set(ids)) != 15 or total != 100:
        raise ConstitutionCompileError("criterion_total_mismatch", f"unique={len(set(ids))} total={total}")
    if record.get("criteria_order") != ids:
        raise ConstitutionCompileError("scoring_order_mismatch", "criteria_order")
    if not isinstance(gates, list) or len(gates) != 7:
        raise ConstitutionCompileError("gate_source_mismatch", "expected G1-G7")
    for gate in gates:
        if not isinstance(gate, Mapping) or gate.get("hard_fail") is not False or gate.get("publication_veto") is not False:
            raise ConstitutionCompileError("invented_hard_gate", str(gate.get("gate_id") if isinstance(gate, Mapping) else gate))
        provenance = gate.get("source_provenance")
        if not isinstance(provenance, Mapping) or not provenance.get("source_sha256") or not provenance.get("source_cells"):
            raise ConstitutionCompileError("missing_source_provenance", str(gate.get("gate_id")))
    hard_policy = standards.get("hard_gate_policy")
    if not isinstance(hard_policy, Mapping) or hard_policy.get("source_backed_publication_veto_compiled") is not False:
        raise ConstitutionCompileError("invented_hard_gate", "publication veto")
    conflicts = record.get("calibration_boundary", {}).get("semantic_conflicts", []) if isinstance(record.get("calibration_boundary"), Mapping) else []
    for conflict in conflicts:
        if isinstance(conflict, Mapping) and str(conflict.get("resolution_status", "")).startswith("unresolved"):
            if conflict.get("excluded_from_active_calibration") is not True:
                raise ConstitutionCompileError("unresolved_conflict_activated", str(conflict.get("conflict_id")))
    native = record.get("native_s06_boundary")
    if not isinstance(native, Mapping) or native.get("override_allowed") is not False:
        raise ConstitutionCompileError("native_hard_gate_override_forbidden", "compiled native boundary")


def build_constitution_release_record(
    compiled: Mapping[str, Any], *, created_at: str
) -> dict[str, Any]:
    """Build a PROPOSED Phase-1 constitution-release envelope; never activates it."""

    validate_compiled_constitution(compiled)
    constitution_sha256 = _canonical_sha256(compiled)
    family = str(compiled["family"])
    constitution_version = str(compiled["constitution_version"])
    constitution_id = make_constitution_id(
        family=family,
        constitution_version=constitution_version,
        constitution_sha256=constitution_sha256,
    )
    provenance = compiled["provenance"]
    limitations = list(compiled.get("limitations", []))
    record = {
        "schema_version": "constitution-release.v1",
        "created_at": created_at,
        "source_id": str(compiled["source_snapshot"]),
        "source_version": str(compiled["source_snapshot"]),
        "source_sha256": str(provenance["source_manifest_sha256"]),
        "status": "COMPILED_NOT_ACTIVE",
        "constitution_id": constitution_id,
        "family": family,
        "constitution_version": constitution_version,
        "constitution_sha256": constitution_sha256,
        "source_map_sha256": str(provenance["source_map_sha256"]),
        "approval_status": "PROPOSED",
        "immutable_release": True,
        "limitations": limitations,
        "warnings": ["Compiler output is source-consistent only; owner approval/activation is separate."],
    }
    validate_record("constitution-release.v1", record)
    return record


def write_compiled_constitution(path: str | Path, *, repo_root: str | Path | None = None) -> dict[str, Any]:
    """Compile and write canonical-formatted JSON to a caller-selected path."""

    compiled = compile_company_news_constitution(repo_root=repo_root)
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(compiled, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return compiled
