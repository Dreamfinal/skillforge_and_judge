from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Mapping

from .pairwise import _verify_consistency_lock, _verify_pairwise_view, _verify_publication_view
from .runtime import HighCouncilContractError, _canonical_hash, _nonempty, _require_hash

_ALLOWED_COVERAGE = {
    "SOURCE_BACKED",
    "SOURCE_BACKED_GENRE_CONDITIONED",
    "SOURCE_BACKED_LOCAL_ONLY",
    "PENDING",
    "OUT_OF_SCOPE",
    "UNSUPPORTED",
}
_DECISIVE_COMPANY_COVERAGE = {"SOURCE_BACKED", "SOURCE_BACKED_GENRE_CONDITIONED"}
_REQUIRED_PACKAGE_CAPABILITIES = (
    "HC-IMAGE-QUALITY",
    "HC-VISUAL-THESIS-ALIGNMENT",
    "HC-ALT-CAPTION-COMPATIBILITY",
    "HC-PACKAGE-INTEGRATION",
)


def load_capability_map(path: str | Path) -> dict[str, Any]:
    try:
        capability_map = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HighCouncilContractError(f"capability map cannot be loaded: {path}") from exc
    if not isinstance(capability_map, dict):
        raise HighCouncilContractError("capability map root must be an object")
    return _validate_capability_map(capability_map)


def _validate_capability_map(capability_map: Mapping[str, Any]) -> dict[str, Any]:
    if capability_map.get("schema_version") != "skillforge.judge-capability-map.v1":
        raise HighCouncilContractError("unsupported capability map schema")
    if capability_map.get("family") != "high-council/company-news":
        raise HighCouncilContractError("capability map has wrong family")
    domains = capability_map.get("coverage_domains")
    if not isinstance(domains, Mapping):
        raise HighCouncilContractError("capability map missing coverage domains")
    article = domains.get("article_rubric")
    if not isinstance(article, Mapping) or article.get("coverage_status") != "SOURCE_BACKED":
        raise HighCouncilContractError("Company News article rubric must remain source-backed")

    rows = capability_map.get("non_article_capabilities")
    if not isinstance(rows, list):
        raise HighCouncilContractError("capability map missing non-article capabilities")
    by_id: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise HighCouncilContractError("non-article capability must be an object")
        capability_id = _nonempty("capability_id", row.get("capability_id"))
        if capability_id in by_id:
            raise HighCouncilContractError(f"duplicate capability_id: {capability_id}")
        status = row.get("coverage_status")
        if status not in _ALLOWED_COVERAGE:
            raise HighCouncilContractError(f"unsupported coverage status for {capability_id}: {status}")
        by_id[capability_id] = copy.deepcopy(dict(row))
    missing = [capability_id for capability_id in _REQUIRED_PACKAGE_CAPABILITIES if capability_id not in by_id]
    if missing:
        raise HighCouncilContractError("capability map missing required publication capabilities: " + ", ".join(missing))

    negative = capability_map.get("negative_semantics")
    if not isinstance(negative, Mapping):
        raise HighCouncilContractError("capability map missing negative semantics")
    for name in (
        "out_of_scope_is_pass",
        "missing_source_means_zero_score",
        "missing_source_means_supported",
        "article_rubric_certifies_image",
        "native_package_rule_becomes_company_weight",
        "company_news_overrides_s06_hard_gates",
    ):
        if negative.get(name) is not False:
            raise HighCouncilContractError(f"unsafe capability-map semantic enabled: {name}")

    full_claim = capability_map.get("full_publication_claim")
    if not isinstance(full_claim, Mapping) or not isinstance(full_claim.get("supported"), bool):
        raise HighCouncilContractError("capability map missing full publication claim boundary")
    unresolved = [
        capability_id
        for capability_id in _REQUIRED_PACKAGE_CAPABILITIES
        if by_id[capability_id]["coverage_status"] not in _DECISIVE_COMPANY_COVERAGE
    ]
    if full_claim.get("supported") is True and unresolved:
        raise HighCouncilContractError("full publication claim cannot be supported with unresolved required capabilities")

    local = capability_map.get("local_s06_boundary")
    if not isinstance(local, Mapping):
        raise HighCouncilContractError("capability map missing Local S06 authority boundary")
    if local.get("company_news_override_allowed") is not False or local.get("high_council_replacement") is not False:
        raise HighCouncilContractError("High Council cannot replace or override Local S06 authority")
    return copy.deepcopy(dict(capability_map))


def _verify_article_aggregation(
    aggregation: Mapping[str, Any],
    publication_view: Mapping[str, Any],
) -> dict[str, Any]:
    if not isinstance(aggregation, Mapping):
        raise HighCouncilContractError("article aggregation must be an object")
    if aggregation.get("schema_version") != "skillforge.high-council-aggregation.v1":
        raise HighCouncilContractError("unsupported article aggregation schema")
    supplied_hash = _require_hash("report_sha256", aggregation.get("report_sha256"))
    unsigned = dict(aggregation)
    unsigned.pop("report_sha256", None)
    if _canonical_hash(unsigned) != supplied_hash:
        raise HighCouncilContractError("article aggregation hash mismatch")
    status = aggregation.get("aggregation_status")
    if status not in {"OK", "INSUFFICIENT_EVIDENCE", "JUDGE_ERROR"}:
        raise HighCouncilContractError(f"unsupported article aggregation status: {status}")
    for name in ("case_id", "anonymous_output_id", "output_hash", "judge_release_hash"):
        if aggregation.get(name) != publication_view.get(name):
            raise HighCouncilContractError(f"article aggregation/view {name} binding mismatch")
    if status == "OK":
        if not isinstance(aggregation.get("publication_blocked"), bool):
            raise HighCouncilContractError("OK article aggregation missing publication_blocked")
        if not isinstance(aggregation.get("hard_failures"), list) or not isinstance(aggregation.get("blockers"), list):
            raise HighCouncilContractError("OK article aggregation has malformed blockers")
    else:
        if aggregation.get("raw_score") is not None or aggregation.get("final_score") is not None:
            raise HighCouncilContractError("operational/insufficient aggregation cannot carry scores")
        if aggregation.get("candidate_penalty_allowed") is not False:
            raise HighCouncilContractError("operational/insufficient aggregation cannot penalize a Candidate")
    return copy.deepcopy(dict(aggregation))


def _coverage_rows(capability_map: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = {row["capability_id"]: row for row in capability_map["non_article_capabilities"]}
    output: list[dict[str, Any]] = []
    for capability_id in _REQUIRED_PACKAGE_CAPABILITIES:
        source = rows[capability_id]
        status = source["coverage_status"]
        output.append(
            {
                "capability_id": capability_id,
                "modality": source.get("modality"),
                "coverage_status": status,
                "authoritative_source": copy.deepcopy(source.get("authoritative_source")),
                "decisive_scoring_allowed": status in _DECISIVE_COMPANY_COVERAGE
                and source.get("authoritative_source") is not None,
                "full_publication_required": source.get("full_publication_required") is True,
                "limitations": source.get("limitations"),
            }
        )
    return output


def _observed_components(final_package: Mapping[str, Any]) -> dict[str, Any]:
    publishing = final_package.get("publishing")
    publishing_fields = sorted(str(key) for key in publishing) if isinstance(publishing, Mapping) else []
    return {
        "article_present": isinstance(final_package.get("article"), Mapping),
        "image_present": final_package.get("image") is not None,
        "publishing_present": isinstance(publishing, Mapping),
        "publishing_fields_observed": publishing_fields,
        "observation_is_quality_verdict": False,
    }


def review_publication_package(
    *,
    publication_view: Mapping[str, Any],
    article_aggregation: Mapping[str, Any],
    capability_map: Mapping[str, Any],
    pairwise_view: Mapping[str, Any] | None = None,
    pairwise_consistency_lock: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble a blind, fail-closed Final Publication review without inventing modality authority."""
    view = _verify_publication_view(publication_view)
    capabilities = _validate_capability_map(capability_map)
    aggregation = _verify_article_aggregation(article_aggregation, view)
    coverage = _coverage_rows(capabilities)
    unresolved = [row["capability_id"] for row in coverage if not row["decisive_scoring_allowed"]]

    if (pairwise_view is None) != (pairwise_consistency_lock is None):
        raise HighCouncilContractError("pairwise view and consistency lock must be supplied together")
    pairwise_evidence: dict[str, Any] | None = None
    if pairwise_view is not None and pairwise_consistency_lock is not None:
        pair_view = _verify_pairwise_view(pairwise_view)
        consistency = _verify_consistency_lock(pairwise_consistency_lock)
        if pair_view["case_id"] != view["case_id"] or pair_view["judge_release_hash"] != view["judge_release_hash"]:
            raise HighCouncilContractError("pairwise evidence does not bind to publication case/release")
        if consistency["pairwise_view_hash"] != pair_view["pairwise_view_hash"]:
            raise HighCouncilContractError("pairwise consistency/view hash binding mismatch")
        matching_slots = [
            slot
            for slot, row in pair_view["slots"].items()
            if row["source_view_hash"] == view["view_hash"] and row["output_hash"] == view["output_hash"]
        ]
        if len(matching_slots) != 1:
            raise HighCouncilContractError("publication view is not uniquely bound into pairwise evidence")
        pairwise_evidence = {
            "anonymous_slot": matching_slots[0],
            "pair_id": pair_view["pair_id"],
            "pairwise_view_hash": pair_view["pairwise_view_hash"],
            "consistency_lock_sha256": consistency["consistency_lock_sha256"],
            "consistency_status": consistency["consistency_status"],
            "final_preference": consistency["final_preference"],
            "required_action": consistency["required_action"],
            "identity_revealed": False,
        }

    aggregation_status = aggregation["aggregation_status"]
    article_blocked = bool(aggregation.get("publication_blocked")) if aggregation_status == "OK" else False
    if aggregation_status == "JUDGE_ERROR":
        article_status = "JUDGE_ERROR"
        full_publication_status = "INCONCLUSIVE_OPERATIONAL_ERROR"
    elif aggregation_status == "INSUFFICIENT_EVIDENCE":
        article_status = "INSUFFICIENT_EVIDENCE"
        full_publication_status = "INCONCLUSIVE_INSUFFICIENT_EVIDENCE"
    elif article_blocked:
        article_status = "BLOCKED_BY_SOURCE_BACKED_ARTICLE_RULE"
        full_publication_status = "BLOCKED_BY_SOURCE_BACKED_ARTICLE_RULE"
    else:
        article_status = "SOURCE_BACKED_ARTICLE_REVIEW_COMPLETE"
        if capabilities["full_publication_claim"]["supported"] is not True or unresolved:
            full_publication_status = "INCONCLUSIVE_REQUIRED_CAPABILITY_GAPS"
        else:
            full_publication_status = "REVIEW_COMPLETE_NOT_CERTIFICATION"

    local = capabilities["local_s06_boundary"]
    report = {
        "schema_version": "skillforge.high-council-publication-package-review.v1",
        "task_id": "SF-J3-T04",
        "case_id": view["case_id"],
        "anonymous_output_id": view["anonymous_output_id"],
        "output_hash": view["output_hash"],
        "publication_view_hash": view["view_hash"],
        "judge_release_hash": view["judge_release_hash"],
        "capability_map_sha256": _canonical_hash(capabilities),
        "blind_result_locked": True,
        "article_review": {
            "status": article_status,
            "aggregation_status": aggregation_status,
            "aggregation_report_sha256": aggregation["report_sha256"],
            "raw_score": aggregation.get("raw_score"),
            "final_score": aggregation.get("final_score"),
            "grade": aggregation.get("grade"),
            "hard_failures": copy.deepcopy(aggregation.get("hard_failures", [])),
            "blockers": copy.deepcopy(aggregation.get("blockers", [])),
            "source_backed_scoring_only": True,
        },
        "observed_package_components": _observed_components(view["final_package"]),
        "package_capability_coverage": coverage,
        "required_capability_gaps": unresolved,
        "full_publication_claim_supported_by_authority": capabilities["full_publication_claim"]["supported"] is True,
        "full_publication_status": full_publication_status,
        "local_authority_boundary": {
            "authority_scope": local.get("authority_scope"),
            "company_news_override_allowed": False,
            "high_council_replacement": False,
            "case_local_qc_verdict_exposed_in_pass_a": False,
        },
        "pairwise_evidence": pairwise_evidence,
        "unsupported_modality_score_created": False,
        "unsupported_modality_penalty_allowed": False,
        "candidate_penalty_authorized": False,
        "lineage_opened": False,
        "coin_transfer_allowed": False,
        "promotion_allowed": False,
        "activation_allowed": False,
        "mechanics_only": True,
        "accuracy_certification_claimed": False,
    }
    report["package_review_sha256"] = _canonical_hash(report)
    return report
