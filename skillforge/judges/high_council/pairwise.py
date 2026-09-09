from __future__ import annotations

import copy
from typing import Any, Mapping, Sequence

from .runtime import (
    HighCouncilContractError,
    _canonical_hash,
    _nonempty,
    _reject_forbidden_view_metadata,
    _require_hash,
)

_PAIRWISE_OK_PREFERENCES = {"A", "B", "DRAW"}
_PAIRWISE_PREFERENCES = _PAIRWISE_OK_PREFERENCES | {"INCONCLUSIVE"}
_PAIRWISE_EXECUTION_STATUSES = {"OK", "INSUFFICIENT_EVIDENCE", "JUDGE_ERROR"}
_CONFLICT_ACTIONS = {"INCONCLUSIVE", "REPEAT", "ESCALATE"}
_SLOTS = ("A", "B")


def _require_exact_keys(name: str, value: Mapping[str, Any], expected: set[str]) -> None:
    actual = set(value)
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing or extra:
        raise HighCouncilContractError(f"{name} keys mismatch missing={missing} extra={extra}")


def _contains_identity_value(value: Any, identities: Sequence[str]) -> bool:
    if isinstance(value, Mapping):
        return any(_contains_identity_value(child, identities) for child in value.values())
    if isinstance(value, list):
        return any(_contains_identity_value(child, identities) for child in value)
    if isinstance(value, str):
        lowered = value.casefold()
        return any(identity.casefold() in lowered for identity in identities)
    return False


def _verify_publication_view(view: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(view, Mapping):
        raise HighCouncilContractError("publication view must be an object")
    if view.get("schema_version") != "skillforge.high-council-pass-a-view.v1":
        raise HighCouncilContractError("unsupported publication view schema")
    if view.get("view_role") != "publication_pass_a":
        raise HighCouncilContractError("pairwise source must be Publication Pass A")
    supplied_hash = _require_hash("view_hash", view.get("view_hash"))
    unsigned = dict(view)
    unsigned.pop("view_hash", None)
    if _canonical_hash(unsigned) != supplied_hash:
        raise HighCouncilContractError("publication view hash mismatch")
    _nonempty("case_id", view.get("case_id"))
    _nonempty("anonymous_output_id", view.get("anonymous_output_id"))
    _require_hash("output_hash", view.get("output_hash"))
    _require_hash("judge_release_hash", view.get("judge_release_hash"))
    _reject_forbidden_view_metadata(view)
    return copy.deepcopy(dict(view))


def _verify_pairwise_view(view: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(view, Mapping):
        raise HighCouncilContractError("pairwise view must be an object")
    expected = {
        "schema_version", "view_role", "pair_id", "case_id", "judge_release_hash",
        "counterbalance_index", "identity_mapping_commitment", "slots", "pairwise_view_hash",
    }
    _require_exact_keys("pairwise view", view, expected)
    if view.get("schema_version") != "skillforge.high-council-pairwise-view.v1":
        raise HighCouncilContractError("unsupported pairwise view schema")
    if view.get("view_role") != "blind_pairwise":
        raise HighCouncilContractError("pairwise view has wrong role")
    _nonempty("pair_id", view.get("pair_id"))
    case_id = _nonempty("case_id", view.get("case_id"))
    release_hash = _require_hash("judge_release_hash", view.get("judge_release_hash"))
    if view.get("counterbalance_index") not in {0, 1}:
        raise HighCouncilContractError("counterbalance_index must be 0 or 1")
    _require_hash("identity_mapping_commitment", view.get("identity_mapping_commitment"))
    slots = view.get("slots")
    if not isinstance(slots, Mapping) or set(slots) != set(_SLOTS):
        raise HighCouncilContractError("pairwise view requires exactly A and B slots")
    anonymous_ids: set[str] = set()
    for slot in _SLOTS:
        row = slots[slot]
        if not isinstance(row, Mapping):
            raise HighCouncilContractError(f"pairwise slot {slot} must be an object")
        _require_exact_keys(
            f"pairwise slot {slot}",
            row,
            {"anonymous_output_id", "output_hash", "source_view_hash", "publication_view"},
        )
        source_view = _verify_publication_view(row["publication_view"])
        anonymous_id = _nonempty("anonymous_output_id", row.get("anonymous_output_id"))
        if anonymous_id in anonymous_ids:
            raise HighCouncilContractError("pairwise slots require distinct anonymous output IDs")
        anonymous_ids.add(anonymous_id)
        if source_view["anonymous_output_id"] != anonymous_id:
            raise HighCouncilContractError(f"pairwise slot {slot} anonymous output binding mismatch")
        if source_view["case_id"] != case_id:
            raise HighCouncilContractError(f"pairwise slot {slot} case binding mismatch")
        if source_view["judge_release_hash"] != release_hash:
            raise HighCouncilContractError(f"pairwise slot {slot} release binding mismatch")
        if source_view["output_hash"] != _require_hash("output_hash", row.get("output_hash")):
            raise HighCouncilContractError(f"pairwise slot {slot} output hash binding mismatch")
        if source_view["view_hash"] != _require_hash("source_view_hash", row.get("source_view_hash")):
            raise HighCouncilContractError(f"pairwise slot {slot} source view binding mismatch")
    supplied_hash = _require_hash("pairwise_view_hash", view.get("pairwise_view_hash"))
    unsigned = dict(view)
    unsigned.pop("pairwise_view_hash", None)
    if _canonical_hash(unsigned) != supplied_hash:
        raise HighCouncilContractError("pairwise view hash mismatch")
    _reject_forbidden_view_metadata(view)
    return copy.deepcopy(dict(view))


def prepare_blind_pairwise_case(
    *,
    pair_id: str,
    case_id: str,
    judge_release_hash: str,
    counterbalance_index: int,
    mapping_seal_nonce: str,
    candidates: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Freeze an anonymous A/B view and a separate sealed identity manifest."""
    _nonempty("pair_id", pair_id)
    _nonempty("case_id", case_id)
    _require_hash("judge_release_hash", judge_release_hash)
    _nonempty("mapping_seal_nonce", mapping_seal_nonce)
    if counterbalance_index not in {0, 1}:
        raise HighCouncilContractError("counterbalance_index must be 0 or 1")
    if not isinstance(candidates, Sequence) or isinstance(candidates, (str, bytes)) or len(candidates) != 2:
        raise HighCouncilContractError("pairwise preparation requires exactly two candidates")

    prepared: list[dict[str, Any]] = []
    identities: list[str] = []
    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, Mapping):
            raise HighCouncilContractError(f"candidate binding {index} must be an object")
        _require_exact_keys(f"candidate binding {index}", candidate, {"candidate_id", "publication_view"})
        candidate_id = _nonempty("candidate_id", candidate.get("candidate_id"))
        view = _verify_publication_view(candidate["publication_view"])
        if view["case_id"] != case_id:
            raise HighCouncilContractError("candidate publication view case mismatch")
        if view["judge_release_hash"] != judge_release_hash:
            raise HighCouncilContractError("candidate publication view release mismatch")
        identities.append(candidate_id)
        prepared.append({"candidate_id": candidate_id, "publication_view": view})
    if len(set(identities)) != 2:
        raise HighCouncilContractError("pairwise candidates must have distinct identities")
    for item in prepared:
        if _contains_identity_value(item["publication_view"], identities):
            raise HighCouncilContractError("candidate identity leaks into blind publication view")

    prepared.sort(key=lambda item: item["candidate_id"])
    if counterbalance_index == 1:
        prepared.reverse()

    mappings: dict[str, dict[str, Any]] = {}
    slots: dict[str, dict[str, Any]] = {}
    for slot, item in zip(_SLOTS, prepared, strict=True):
        source_view = item["publication_view"]
        mappings[slot] = {
            "candidate_id": item["candidate_id"],
            "anonymous_output_id": source_view["anonymous_output_id"],
            "output_hash": source_view["output_hash"],
            "source_view_hash": source_view["view_hash"],
        }
        slots[slot] = {
            "anonymous_output_id": source_view["anonymous_output_id"],
            "output_hash": source_view["output_hash"],
            "source_view_hash": source_view["view_hash"],
            "publication_view": copy.deepcopy(source_view),
        }

    mapping_core = {
        "pair_id": pair_id,
        "case_id": case_id,
        "judge_release_hash": judge_release_hash,
        "counterbalance_index": counterbalance_index,
        "mappings": mappings,
    }
    commitment = _canonical_hash({"mapping_seal_nonce": mapping_seal_nonce, "mapping_core": mapping_core})
    judge_view = {
        "schema_version": "skillforge.high-council-pairwise-view.v1",
        "view_role": "blind_pairwise",
        "pair_id": pair_id,
        "case_id": case_id,
        "judge_release_hash": judge_release_hash,
        "counterbalance_index": counterbalance_index,
        "identity_mapping_commitment": commitment,
        "slots": slots,
    }
    judge_view["pairwise_view_hash"] = _canonical_hash(judge_view)
    _verify_pairwise_view(judge_view)
    if _contains_identity_value(judge_view, identities):
        raise HighCouncilContractError("candidate identity leaks into pairwise Judge view")

    manifest = {
        "schema_version": "skillforge.high-council-pairwise-identity-manifest.v1",
        "sealed": True,
        "mapping_seal_nonce": mapping_seal_nonce,
        "mapping_core": mapping_core,
        "identity_mapping_commitment": commitment,
        "pairwise_view_hash": judge_view["pairwise_view_hash"],
    }
    manifest["manifest_sha256"] = _canonical_hash(manifest)
    _verify_identity_manifest(manifest)
    return judge_view, manifest


def lock_blind_pairwise_result(
    *,
    pairwise_view: Mapping[str, Any],
    result_id: str,
    preference: str,
    execution_status: str,
    rationale: str,
) -> dict[str, Any]:
    view = _verify_pairwise_view(pairwise_view)
    _nonempty("result_id", result_id)
    _nonempty("rationale", rationale)
    if execution_status not in _PAIRWISE_EXECUTION_STATUSES:
        raise HighCouncilContractError(f"unsupported pairwise execution_status: {execution_status}")
    if preference not in _PAIRWISE_PREFERENCES:
        raise HighCouncilContractError(f"unsupported pairwise preference: {preference}")
    if execution_status == "OK" and preference not in _PAIRWISE_OK_PREFERENCES:
        raise HighCouncilContractError("OK pairwise result must be A, B, or DRAW")
    if execution_status != "OK" and preference != "INCONCLUSIVE":
        raise HighCouncilContractError("operational/insufficient pairwise result must be INCONCLUSIVE")
    result = {
        "schema_version": "skillforge.high-council-pairwise-result-lock.v1",
        "result_id": result_id,
        "pair_id": view["pair_id"],
        "case_id": view["case_id"],
        "judge_release_hash": view["judge_release_hash"],
        "pairwise_view_hash": view["pairwise_view_hash"],
        "identity_mapping_commitment": view["identity_mapping_commitment"],
        "preference": preference,
        "execution_status": execution_status,
        "rationale": rationale,
        "locked": True,
        "coin_transfer_allowed": False,
        "promotion_allowed": False,
        "activation_allowed": False,
    }
    result["pairwise_result_sha256"] = _canonical_hash(result)
    return _verify_result_lock(result)


def _verify_result_lock(result: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(result, Mapping):
        raise HighCouncilContractError("pairwise result lock must be an object")
    expected = {
        "schema_version", "result_id", "pair_id", "case_id", "judge_release_hash",
        "pairwise_view_hash", "identity_mapping_commitment", "preference", "execution_status",
        "rationale", "locked", "coin_transfer_allowed", "promotion_allowed",
        "activation_allowed", "pairwise_result_sha256",
    }
    _require_exact_keys("pairwise result lock", result, expected)
    if result.get("schema_version") != "skillforge.high-council-pairwise-result-lock.v1":
        raise HighCouncilContractError("unsupported pairwise result lock schema")
    if result.get("locked") is not True:
        raise HighCouncilContractError("pairwise result is not locked")
    if any(result.get(field) is not False for field in ("coin_transfer_allowed", "promotion_allowed", "activation_allowed")):
        raise HighCouncilContractError("pairwise result cannot authorize competitive or production actions")
    _nonempty("result_id", result.get("result_id"))
    _nonempty("pair_id", result.get("pair_id"))
    _nonempty("case_id", result.get("case_id"))
    _require_hash("judge_release_hash", result.get("judge_release_hash"))
    _require_hash("pairwise_view_hash", result.get("pairwise_view_hash"))
    _require_hash("identity_mapping_commitment", result.get("identity_mapping_commitment"))
    _nonempty("rationale", result.get("rationale"))
    status = result.get("execution_status")
    preference = result.get("preference")
    if status not in _PAIRWISE_EXECUTION_STATUSES or preference not in _PAIRWISE_PREFERENCES:
        raise HighCouncilContractError("pairwise result status/preference is invalid")
    if status == "OK" and preference not in _PAIRWISE_OK_PREFERENCES:
        raise HighCouncilContractError("OK pairwise result must be A, B, or DRAW")
    if status != "OK" and preference != "INCONCLUSIVE":
        raise HighCouncilContractError("non-OK pairwise result must be INCONCLUSIVE")
    supplied_hash = _require_hash("pairwise_result_sha256", result.get("pairwise_result_sha256"))
    unsigned = dict(result)
    unsigned.pop("pairwise_result_sha256", None)
    if _canonical_hash(unsigned) != supplied_hash:
        raise HighCouncilContractError("pairwise result lock hash mismatch")
    return copy.deepcopy(dict(result))


def validate_frozen_pairwise_conflict_policy(policy: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(policy, Mapping):
        raise HighCouncilContractError("pairwise conflict policy must be an object")
    expected = {"schema_version", "policy_id", "score_pairwise_conflict_action", "locked", "policy_sha256"}
    _require_exact_keys("pairwise conflict policy", policy, expected)
    if policy.get("schema_version") != "skillforge.pairwise-conflict-policy.v1":
        raise HighCouncilContractError("unsupported pairwise conflict policy schema")
    _nonempty("policy_id", policy.get("policy_id"))
    if policy.get("locked") is not True:
        raise HighCouncilContractError("pairwise conflict policy must be frozen before review")
    if policy.get("score_pairwise_conflict_action") not in _CONFLICT_ACTIONS:
        raise HighCouncilContractError("unsupported score/pairwise conflict action")
    supplied_hash = _require_hash("policy_sha256", policy.get("policy_sha256"))
    unsigned = dict(policy)
    unsigned.pop("policy_sha256", None)
    if _canonical_hash(unsigned) != supplied_hash:
        raise HighCouncilContractError("pairwise conflict policy hash mismatch")
    return copy.deepcopy(dict(policy))


def lock_score_pairwise_consistency(
    *,
    pairwise_view: Mapping[str, Any],
    pairwise_result_lock: Mapping[str, Any],
    score_preference: str,
    score_lock_hashes: Mapping[str, Any],
    frozen_policy: Mapping[str, Any],
) -> dict[str, Any]:
    view = _verify_pairwise_view(pairwise_view)
    result = _verify_result_lock(pairwise_result_lock)
    policy = validate_frozen_pairwise_conflict_policy(frozen_policy)
    for field in ("pair_id", "case_id", "judge_release_hash", "pairwise_view_hash", "identity_mapping_commitment"):
        if result[field] != view[field]:
            raise HighCouncilContractError(f"pairwise result/view {field} binding mismatch")
    if score_preference not in _PAIRWISE_PREFERENCES:
        raise HighCouncilContractError("score_preference must be A, B, DRAW, or INCONCLUSIVE")
    if not isinstance(score_lock_hashes, Mapping) or set(score_lock_hashes) != set(_SLOTS):
        raise HighCouncilContractError("score_lock_hashes must contain exactly A and B")
    locked_scores = {slot: _require_hash(f"score_lock_hashes[{slot}]", score_lock_hashes[slot]) for slot in _SLOTS}

    if result["execution_status"] != "OK":
        consistency_status = "PAIRWISE_INCONCLUSIVE"
        final_preference = "INCONCLUSIVE"
        required_action = "INCONCLUSIVE"
    elif score_preference == "INCONCLUSIVE":
        consistency_status = "SCORE_INCONCLUSIVE"
        final_preference = "INCONCLUSIVE"
        required_action = "INCONCLUSIVE"
    elif result["preference"] == score_preference:
        consistency_status = "ALIGNED"
        final_preference = result["preference"]
        required_action = "NONE"
    else:
        consistency_status = "CONFLICT"
        final_preference = "INCONCLUSIVE"
        required_action = policy["score_pairwise_conflict_action"]

    lock = {
        "schema_version": "skillforge.high-council-pairwise-consistency-lock.v1",
        "pair_id": view["pair_id"],
        "case_id": view["case_id"],
        "judge_release_hash": view["judge_release_hash"],
        "pairwise_view_hash": view["pairwise_view_hash"],
        "identity_mapping_commitment": view["identity_mapping_commitment"],
        "pairwise_result_sha256": result["pairwise_result_sha256"],
        "score_lock_hashes": locked_scores,
        "score_preference": score_preference,
        "pairwise_preference": result["preference"],
        "consistency_status": consistency_status,
        "final_preference": final_preference,
        "required_action": required_action,
        "frozen_policy_sha256": policy["policy_sha256"],
        "locked": True,
        "coin_transfer_allowed": False,
        "promotion_allowed": False,
        "activation_allowed": False,
    }
    lock["consistency_lock_sha256"] = _canonical_hash(lock)
    return _verify_consistency_lock(lock)


def _verify_consistency_lock(lock: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(lock, Mapping):
        raise HighCouncilContractError("pairwise consistency lock must be an object")
    expected = {
        "schema_version", "pair_id", "case_id", "judge_release_hash", "pairwise_view_hash",
        "identity_mapping_commitment", "pairwise_result_sha256", "score_lock_hashes",
        "score_preference", "pairwise_preference", "consistency_status", "final_preference",
        "required_action", "frozen_policy_sha256", "locked", "coin_transfer_allowed",
        "promotion_allowed", "activation_allowed", "consistency_lock_sha256",
    }
    _require_exact_keys("pairwise consistency lock", lock, expected)
    if lock.get("schema_version") != "skillforge.high-council-pairwise-consistency-lock.v1":
        raise HighCouncilContractError("unsupported pairwise consistency lock schema")
    if lock.get("locked") is not True:
        raise HighCouncilContractError("pairwise consistency result is not locked")
    if any(lock.get(field) is not False for field in ("coin_transfer_allowed", "promotion_allowed", "activation_allowed")):
        raise HighCouncilContractError("pairwise consistency cannot authorize competitive or production actions")
    for name in (
        "judge_release_hash", "pairwise_view_hash", "identity_mapping_commitment",
        "pairwise_result_sha256", "frozen_policy_sha256",
    ):
        _require_hash(name, lock.get(name))
    hashes = lock.get("score_lock_hashes")
    if not isinstance(hashes, Mapping) or set(hashes) != set(_SLOTS):
        raise HighCouncilContractError("consistency lock score hashes are malformed")
    for slot in _SLOTS:
        _require_hash(f"score_lock_hashes[{slot}]", hashes[slot])
    if lock.get("score_preference") not in _PAIRWISE_PREFERENCES:
        raise HighCouncilContractError("consistency lock score preference is invalid")
    if lock.get("pairwise_preference") not in _PAIRWISE_PREFERENCES:
        raise HighCouncilContractError("consistency lock pairwise preference is invalid")
    if lock.get("final_preference") not in _PAIRWISE_PREFERENCES:
        raise HighCouncilContractError("consistency lock final preference is invalid")
    if lock.get("consistency_status") not in {"ALIGNED", "CONFLICT", "PAIRWISE_INCONCLUSIVE", "SCORE_INCONCLUSIVE"}:
        raise HighCouncilContractError("consistency lock status is invalid")
    if lock.get("required_action") not in ({"NONE", "INCONCLUSIVE"} | _CONFLICT_ACTIONS):
        raise HighCouncilContractError("consistency lock action is invalid")
    supplied_hash = _require_hash("consistency_lock_sha256", lock.get("consistency_lock_sha256"))
    unsigned = dict(lock)
    unsigned.pop("consistency_lock_sha256", None)
    if _canonical_hash(unsigned) != supplied_hash:
        raise HighCouncilContractError("pairwise consistency lock hash mismatch")
    return copy.deepcopy(dict(lock))


def _verify_identity_manifest(manifest: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(manifest, Mapping):
        raise HighCouncilContractError("identity manifest must be an object")
    expected = {
        "schema_version", "sealed", "mapping_seal_nonce", "mapping_core",
        "identity_mapping_commitment", "pairwise_view_hash", "manifest_sha256",
    }
    _require_exact_keys("identity manifest", manifest, expected)
    if manifest.get("schema_version") != "skillforge.high-council-pairwise-identity-manifest.v1":
        raise HighCouncilContractError("unsupported identity manifest schema")
    if manifest.get("sealed") is not True:
        raise HighCouncilContractError("identity manifest is not sealed")
    nonce = _nonempty("mapping_seal_nonce", manifest.get("mapping_seal_nonce"))
    core = manifest.get("mapping_core")
    if not isinstance(core, Mapping):
        raise HighCouncilContractError("identity manifest mapping_core must be an object")
    _require_exact_keys(
        "identity manifest mapping_core",
        core,
        {"pair_id", "case_id", "judge_release_hash", "counterbalance_index", "mappings"},
    )
    _nonempty("pair_id", core.get("pair_id"))
    _nonempty("case_id", core.get("case_id"))
    _require_hash("judge_release_hash", core.get("judge_release_hash"))
    if core.get("counterbalance_index") not in {0, 1}:
        raise HighCouncilContractError("identity manifest counterbalance_index must be 0 or 1")
    mappings = core.get("mappings")
    if not isinstance(mappings, Mapping) or set(mappings) != set(_SLOTS):
        raise HighCouncilContractError("identity manifest requires exactly A and B mappings")
    candidate_ids: set[str] = set()
    anonymous_ids: set[str] = set()
    for slot in _SLOTS:
        row = mappings[slot]
        if not isinstance(row, Mapping):
            raise HighCouncilContractError(f"identity mapping {slot} must be an object")
        _require_exact_keys(
            f"identity mapping {slot}",
            row,
            {"candidate_id", "anonymous_output_id", "output_hash", "source_view_hash"},
        )
        candidate_id = _nonempty("candidate_id", row.get("candidate_id"))
        anonymous_id = _nonempty("anonymous_output_id", row.get("anonymous_output_id"))
        if candidate_id in candidate_ids or anonymous_id in anonymous_ids:
            raise HighCouncilContractError("identity manifest contains duplicate candidate/anonymous binding")
        candidate_ids.add(candidate_id)
        anonymous_ids.add(anonymous_id)
        _require_hash("output_hash", row.get("output_hash"))
        _require_hash("source_view_hash", row.get("source_view_hash"))
    commitment = _require_hash("identity_mapping_commitment", manifest.get("identity_mapping_commitment"))
    if _canonical_hash({"mapping_seal_nonce": nonce, "mapping_core": dict(core)}) != commitment:
        raise HighCouncilContractError("identity mapping commitment mismatch")
    _require_hash("pairwise_view_hash", manifest.get("pairwise_view_hash"))
    supplied_hash = _require_hash("manifest_sha256", manifest.get("manifest_sha256"))
    unsigned = dict(manifest)
    unsigned.pop("manifest_sha256", None)
    if _canonical_hash(unsigned) != supplied_hash:
        raise HighCouncilContractError("identity manifest hash mismatch")
    return copy.deepcopy(dict(manifest))


def reveal_pairwise_mapping(
    *,
    sealed_manifest: Mapping[str, Any],
    consistency_lock: Mapping[str, Any],
) -> dict[str, Any]:
    manifest = _verify_identity_manifest(sealed_manifest)
    consistency = _verify_consistency_lock(consistency_lock)
    core = manifest["mapping_core"]
    for manifest_value, lock_value, name in (
        (core["pair_id"], consistency["pair_id"], "pair_id"),
        (core["case_id"], consistency["case_id"], "case_id"),
        (core["judge_release_hash"], consistency["judge_release_hash"], "judge_release_hash"),
        (manifest["pairwise_view_hash"], consistency["pairwise_view_hash"], "pairwise_view_hash"),
        (manifest["identity_mapping_commitment"], consistency["identity_mapping_commitment"], "identity_mapping_commitment"),
    ):
        if manifest_value != lock_value:
            raise HighCouncilContractError(f"identity manifest/locked result {name} mismatch")
    if consistency["required_action"] in {"REPEAT", "ESCALATE"}:
        raise HighCouncilContractError("identity mapping remains sealed while repeat/escalation is required")

    final_preference = consistency["final_preference"]
    mappings = copy.deepcopy(core["mappings"])
    winner_candidate_id = None
    if final_preference in {"A", "B"}:
        winner_candidate_id = mappings[final_preference]["candidate_id"]
    revealed = {
        "schema_version": "skillforge.high-council-pairwise-reveal.v1",
        "pair_id": core["pair_id"],
        "case_id": core["case_id"],
        "judge_release_hash": core["judge_release_hash"],
        "pairwise_view_hash": manifest["pairwise_view_hash"],
        "consistency_lock_sha256": consistency["consistency_lock_sha256"],
        "manifest_sha256": manifest["manifest_sha256"],
        "mapping_revealed": True,
        "resolved_outcome": final_preference,
        "winner_candidate_id": winner_candidate_id,
        "mappings": mappings,
        "coin_transfer_allowed": False,
        "promotion_allowed": False,
        "activation_allowed": False,
    }
    revealed["reveal_sha256"] = _canonical_hash(revealed)
    return revealed
