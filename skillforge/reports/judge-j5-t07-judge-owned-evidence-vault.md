# SF-J5-T07 — Judge-owned Evidence Vault

**Status:** COMPLETE — deterministic vault/dataset mechanics; fixture evidence only  
**Date:** 2026-09-08  
**Task:** `SF-J5-T07`

## Scope and authority

Implemented only the canonical T07 paths plus owner-approved closeout paths:

- `skillforge/judges/vault/**`
- `skillforge/judges/datasets/**`
- `skillforge/tests/**`
- `skillforge/reports/judge-j5-t07-judge-owned-evidence-vault.md`
- `skillforge/current_state.md`

No plan, registry, README, Production station, pipeline, Teremetry, or immutable `skillforge/judges/source/**` write was authorized or performed.

## Implementation

- Added Judge-owned SHA-256 content-addressed storage rooted independently from generic Skillforge objects/Capsules.
- Materialization requires the selected source bytes to exist at receipt time and match the caller-supplied expected SHA-256.
- Successful receipts are immutable Judge-retention records with object hash/size, case/role, source provenance, eligibility metadata, and `judge-vault:sha256:<hash>` retention refs.
- Missing source before receipt raises explicit `missing` / `eligible=False`; existing same-hash vault bytes are never used to reconstruct a new source receipt.
- Dataset manifests seal learning, validation, hidden, regression, and certification splits from persisted receipts only.
- Sealed manifests carry corpus snapshot identity, opaque exposure refs, real/synthetic coverage, Judge retention state, immutable seal hash, and `NOT_CERTIFIED` claim.
- Certification-set `case_input` receipts fail closed unless benchmark eligibility is `certification_eligible` and a schema-valid T05 deterministic verification record binds the exact vault bytes and current T05 verifier identity.
- Hidden expected answers are not accepted as inline receipt eligibility metadata; answer bytes can only be retained as a separately selected evidence role.
- Dataset read/verify paths use manifest → persisted receipt → Judge vault object only; source paths are provenance strings and are never reopened after seal.
- Active manifests expose retained hashes and filter cleanup candidates; a corrupt/tampered manifest raises instead of silently unpinning evidence.
- Vault materialization is stdlib deterministic byte/hash/JSON I/O. It contains no model, provider, network, Arena, Replay, Candidate, Tournament, certification-run, promote, rollback, or activation path.

## Acceptance evidence

- Selected bytes materialize under Judge-owned `sha256/<prefix>/<hash>` and identical bytes deduplicate.
- Source deletion after successful receipt + dataset seal leaves dataset verification/read operational from Judge-owned bytes.
- Source missing before receipt stays missing/ineligible even if the same hash is already present from another successful receipt; no new receipt is created.
- Wrong expected hash creates neither trusted object at that address nor receipt.
- Dataset seal requires the persisted immutable receipt, not an in-memory receipt claim.
- Learning, hidden, regression, and certification manifests seal successfully; validation is supported under the same T02 split contract.
- Certification set rejects development-only eligibility, missing T05 proof, and a valid receipt whose proof hash does not bind the exact stored bytes.
- Active Judge manifest pins referenced object hashes against generic cleanup-candidate filtering; manifest tamper fails closed.
- Receipt tamper fails hash verification.
- Executable-looking Python fixture remains inert bytes; hidden answer content is rejected from receipt metadata.

## Tests / commands

- Pre-edit dependency verification: `test_object_store + test_label_verification + test_calibration_corpus` → PASS 37/37.
- T07 targeted: `python -m unittest skillforge.tests.test_judge_evidence_vault -q` → PASS 10/10, exit 0.
- Dependency + T07 regression: `test_object_store + test_label_verification + test_calibration_corpus + test_judge_evidence_vault` → PASS 47/47, exit 0.
- Full Skillforge regression: `python -m unittest discover -s skillforge/tests -v` → PASS 191/191, exit 0.
- `python -m skillforge --help` → PASS, exit 0.
- Final `python -B skillforge/docs/check_plan_routing.py` → PASS 173 tasks / 32 parts / 43 active Markdown / 0 errors, exit 0.
- `python -B skillforge/docs/check_plan_routing.py --self-test` → PASS 9 negative cases, exit 0.
- `python -m skillforge docs check` → NOT_IMPLEMENTED / unrecognized `docs check`, exit 2.
- Serena diagnostics: `judges/vault/store.py` 0, `judges/datasets/manifest.py` 0, `tests/test_judge_evidence_vault.py` 0.

## Safety / boundary audit

Protected-path `git status --short` for Station 01–09, `pipeline/**`, `teremetry/**`, and `skillforge/judges/source/**` was empty after implementation/testing. No production write or source mutation was observed.

Judge retention is separate from generic Skillforge lifecycle: generic cleanup receives only a filter/pin contract and has no delete authority over active Judge manifest refs. T07 implements no Judge-retirement deletion policy.

No model or paid execution was used. No live Judge evaluation, calibration model run, Arena, Replay, Candidate Generation, Tournament, Judge Release activation, certificate activation, Promote, or Rollback occurred.

## Evidence limits

All T07 tests use temporary synthetic/fixture bytes. T05 fixture coverage remains `real=0 / synthetic=5`; this task proves storage/receipt/seal/retention mechanics only. A sealed `certification` dataset still states `NOT_CERTIFIED`; real certification requires eligible real source bytes plus the later approved policy/audit/metrics/certificate gates.

## Document Contract review

- Canonical ownership: PASS — no Design/Plan/registry rule duplicated or modified.
- Rule references/dependency review: PASS against SF-JUDGE-029/030, T02 split contract, and T05 verification provenance.
- Generated docs: NOT_IMPLEMENTED; no generated document was edited.
- Broken routing links: 0 in standalone routing check.
- Current-state pointer: PASS — canonical next Judge task is `SF-J5-T00`; T00 was not started in this session.

## Closeout

T07 is COMPLETE at deterministic mechanics scope. Canonical execution order now points to `SF-J5-T00 — Freeze scoped Judge certification acceptance policy`; numerical/live activation remains a separate owner-approval gate and was not started in this session.
