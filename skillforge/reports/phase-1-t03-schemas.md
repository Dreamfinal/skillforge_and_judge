# SF-P1-T03 — Schema contracts closeout

**Task:** `SF-P1-T03 — Define schemas`  
**Result:** COMPLETE  
**Date:** 2026-09-08

## Scope completed

Implemented 22 versioned `v1` contracts under `skillforge/schemas/`:

- 16 Phase 1 core contracts: case record, annotation, capsule manifest, arena pack, candidate, match result, season manifest, champion, Judge/Constitution/Calibration releases, attribution, Boss feedback, control action, capture policy, and promotion policy.
- 6 evidence-led Judge contracts required by SF-JUDGE-024–028: reference label, verification provenance, perturbation provenance, exposure record, audit selection, and audit result.

Every contract requires `schema_version`, identity fields, `created_at`, source/version/hash fields, and `status`. Optional `warnings` / `limitations` are available without inventing missing evidence.

`skillforge/schemas/validator.py` is stdlib-only and validates required fields, types, enums/constants, ID/hash/date patterns, unknown fields, and cross-field safety/provenance rules.

## Contract safeguards

- Candidate schema forbids permanent Skill writes and Candidate self-scoring.
- Match result schema keeps Judge evidence separate from Coin transfer authority.
- Season manifest requires Incumbent Title Match participation, freezes Producer/Judge co-evolution, and forbids hidden-label exposure.
- Champion and promotion policy require explicit/manual activation semantics, rollback support, hard-gate precedence, and normal `NO_PROMOTION` support.
- Capture policy forbids model calls and Production-retention handshake and fixes its write scope to `skillforge/**`.
- Judge Release keeps certification, activation, and source-compatibility axes separate and records frozen Constitution/Calibration/Runner/Aggregator/source hashes.
- Attribution keeps detector/origin/expected catcher and producer-defect/QC-escape fields separate and allows `undetermined` confidence/origin.
- Boss feedback scope is explicit; `case_specific` is represented without converting feedback into policy.

## Evidence-led Judge provenance

`reference-label.v1` keeps `label_origin`, `verification_status`, `verification_method`, `benchmark_eligibility`, and optional `approved_by` independent.

An `ai_proposed` label may carry an approval actor while remaining development-only; approval does not silently rewrite provenance or grant certification eligibility. A `deterministic_verified` label can be certification-eligible when deterministic proof is verified without requiring an owner approval field.

Certification-eligible labels reject unverified/model-only proof. Perturbation records require byte-level changed/unchanged consistency, exposure records prevent exposed material from remaining hidden certification material, and audit records enforce blind first-pass locking before AI suggestion visibility.

## Fixtures and tests

- Aggregate fixtures: 24 valid records and 34 invalid records covering all 22 schemas.
- Includes separate valid `ai_proposed` and `deterministic_verified` reference-label fixtures plus invalid model-only/certification cases.
- `python -m unittest skillforge.tests.test_schemas -v` from project root → PASS, 10/10 tests, exit 0.
- `python -m unittest discover -s skillforge/tests -v` → PASS, 21/21 tests, exit 0.
- `python -m skillforge --help` → PASS, exit 0.
- `python -B skillforge/docs/check_plan_routing.py` → PASS, 172 Task definitions / 32 plan parts / 43 active Markdown / 0 errors, exit 0.

One earlier targeted unittest invocation was issued outside the project working directory and failed import with `ModuleNotFoundError: skillforge`; it was not used as gate evidence. The same command from the canonical project root passed 10/10. An initial docs-routing check also failed after an unnecessary local `SF-CURRENT-STATE` version bump; only that self-introduced bump was reverted, and the final routing check passed with 0 errors.

## Safety and boundary evidence

- No external Python package was installed; validator uses only the standard library.
- No model, Arena, Replay, Candidate Generation, Judge evaluation, calibration, Tournament, Title Match, Promote, Rollback, or activation run occurred.
- No Production, Station 01–09, `pipeline/**`, or `teremetry/**` path has a Git status entry after this Task.
- Pre-existing working-tree WIP from T01/T02/Judge reconciliation was not reverted or cleaned up.
- No Git commit/push/merge/rebase/branch action occurred.

## Judge sequencing review after schema gate

The Phase 1 schema dependency named by `SF-J1-T02` is now satisfied by this Task. Existing reconciliation evidence already provides the T00 source map/provenance proposal and semantic-wrong-ID negative fixture, while T00 remains PARTIAL only because actual compiler rejection was `NOT_RUN`.

Therefore the next executable Judge implementation is `SF-J1-T02`, with the first acceptance proof consuming the existing semantic-wrong-ID fixture. When that rejection proof passes, `SF-J1-T00` can be closed COMPLETE; unresolved A5/B7 mapping/policy entries remain excluded or pending owner approval and do not become active by compiler execution.

This Task did not implement or run the Judge compiler.

## Files added/changed by SF-P1-T03

- `skillforge/schemas/*.v1.json` — 22 schema contracts
- `skillforge/schemas/__init__.py`
- `skillforge/schemas/validator.py`
- `skillforge/tests/fixtures/schemas/valid-schema-records.json`
- `skillforge/tests/fixtures/schemas/invalid-schema-records.json`
- `skillforge/tests/test_schemas.py`
- `skillforge/reports/phase-1-t03-schemas.md`
- `skillforge/current_state.md` — checkpoint update only

## Next tasks (not started here)

- Core: `SF-P1-T04 — Build append-only JSONL helpers`.
- Judge: `SF-J1-T02 — Define Constitution schema/compiler`, beginning with the compiler proof required to close `SF-J1-T00`.
