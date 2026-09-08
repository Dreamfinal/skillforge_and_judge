# SF-P1-T06 — Invariant Evidence Registry

**Task:** `SF-P1-T06 — Build invariant evidence registry`  
**Date:** 2026-09-08  
**Result:** `ACCEPTANCE PASS`  
**Scope:** deterministic local mapping/validation only; no model, Arena, Replay, Production run, activation, Promote, Rollback, or Git operation.

## Mapping schema and semantics

Created `skillforge/docs/invariant_evidence_registry.json` with one deterministically sorted entry per active Test/Rule ID.

Each entry contains:

- `id`
- `status`: `PASS`, `PARTIAL`, or `NOT_IMPLEMENTED`
- `evidence_paths`: sorted unique repo-relative validator/test paths
- `note`: bounded statement of what the cited automation proves and what remains open

Status semantics are fail-closed:

- `PASS` — existing automated validator/test behavior closes the stated obligation at the current contract scope.
- `PARTIAL` — real automation covers only a subset; remaining required behavior/gate is explicit in the note.
- `NOT_IMPLEMENTED` — no obligation-specific automation is accepted; `evidence_paths` is empty.

Evidence paths must be normalized repo-relative Python validator/test paths, contain no wildcard/backslash/traversal ambiguity, and exist on disk. A report, fixture, glob, absolute path, or missing path cannot satisfy implemented evidence.

## Active ID coverage

`skillforge/docs/rule_registry.json` expands deterministically to **92 active IDs**. The registry covers all 92 and also parses the explicit/ranged declarations in `skillforge/docs/invariants.md` to verify they remain a subset of the active rule registry.

Status distribution:

- `PASS`: **9**
- `PARTIAL`: **43**
- `NOT_IMPLEMENTED`: **40**

Conservative PASS examples include:

- `INV-ARENA-003` — season schema rejects no-incumbent Title Match.
- `INV-JUDGE-001` / `SF-JUDGE-016` — semantic criterion mismatch and `ai_proposed` ground-truth rejection.
- `INV-JUDGE-007` / `SF-JUDGE-024` — standards admission/authority/conflict guards.
- `SF-JUDGE-007` / `SF-JUDGE-009` — attribution schema separates origin/expected catcher and producer defect/QC escape.
- `SF-DOC-001` / `SF-DOC-004` — canonical ownership/dependency stale checks in the routing validator.

Future runtime obligations remain `PARTIAL`/`NOT_IMPLEMENTED`; schema presence alone is not treated as live accuracy, publication certification, Arena, promotion, capture, vault, or provider acceptance evidence.

## Negative validation

`skillforge/tests/test_invariant_evidence_registry.py` rejects:

- missing active ID;
- duplicate ID;
- unknown/stale ID;
- malformed status;
- `PASS` without automation;
- implemented evidence pointing to a missing path;
- `NOT_IMPLEMENTED` carrying an evidence path;
- absolute/backslash/traversal/glob/non-automation evidence paths;
- malformed, cross-family, reversed, non-three-digit, wildcard, and ambiguous active ranges.

Range expansion such as `SF-JUDGE-001..SF-JUDGE-030` is deterministic and fail closed; active subsets are not hardcoded in the validator.

## Important evidence paths

Accepted automation currently includes scoped paths such as:

- `skillforge/schemas/validator.py`
- `skillforge/tests/test_schemas.py`
- `skillforge/identifiers.py`
- `skillforge/tests/test_identifiers.py`
- `skillforge/tests/test_runner_compatibility_requirements.py`
- `skillforge/judges/constitution_compiler.py`
- `skillforge/tests/test_judge_constitution_compiler.py`
- `skillforge/docs/check_plan_routing.py`

Pre-wave T03 evidence also supports selected Judge Release `PARTIAL` mappings through `skillforge/judges/judge_release.py` and `skillforge/tests/test_judge_release.py`; those paths are explicitly identity-bound in registry metadata to the bootstrap hashes below.

## Concurrent W2 evidence intentionally not consumed

W2 owns `SF-J1-T04 — Source drift detector` concurrently.

Bootstrap snapshot before W1 evidence scan:

- `skillforge/judges/judge_release.py` SHA-256 `ff01c3812f19b8a5a2e1c375028fd3bd94345e984a33aae890d472d10870ddb4`
- `skillforge/tests/test_judge_release.py` SHA-256 `84dd2839a1143df36dbdbcb94f9e307dfdc23e3f872b144a6fb6a0b963fccabd`
- `skillforge/reports/judge-j1-t04-source-drift-detector.md` was absent at bootstrap.

Later in this task the two W2-owned hashes changed and the T04 report appeared. W1 did not reconcile or read that new T04 report and did not use the in-flight drift tests to promote `SF-JUDGE-012` to `PASS`. The registry keeps source-drift evidence at `PARTIAL` based only on verified pre-wave T03 mechanics.

The full regression suite necessarily observed the current shared working tree after W2 changes; that result is reported only as concurrent regression health, not as evidence used to raise registry status.

## Tests and exit codes

- `python -m unittest skillforge.tests.test_invariant_evidence_registry -v` → **PASS 11/11**, exit 0.
- Serena diagnostics for `skillforge/tests/test_invariant_evidence_registry.py` → no diagnostics after type narrowing fixes.
- `python -m unittest discover -s skillforge/tests -v` → **PASS 100/100**, exit 0 in the concurrent working tree.
- `python -m skillforge --help` → **PASS**, exit 0.
- `python -B skillforge/docs/check_plan_routing.py` → **PASS**, 173 task definitions / 32 plan parts / 43 active Markdown / 0 errors, exit 0.

The pre-dispatch Conductor baseline was 81/81; the later 100/100 count includes W1 T06 tests plus concurrent W2 T04 additions and is not used to infer T04 acceptance here.

## Protected-path audit

Bootstrap `git status --short` recorded extensive pre-existing Skillforge/Judge WIP plus pre-existing root `wcb-news-uat.rdp`. No Production, Teremetry, or Station path was attributed to W1.

W1 writes are restricted to:

- `skillforge/docs/invariant_evidence_registry.json`
- `skillforge/tests/test_invariant_evidence_registry.py`
- `skillforge/reports/phase-1-t06-invariant-evidence-registry.md`

No W2-owned file, `pipeline/**`, `teremetry/**`, Station 01–09, root file, canonical state, plan, rule registry, invariant document, README, or document registry was edited by W1.

## Limitations

- `PARTIAL` does not mean the future runtime gate is ready; it means only the cited subset is automated.
- Provider/polling acceptance remains pending and semantic-only compatibility tests cannot close `SF-DATA-008` / `INV-DATA-008`.
- Schema mechanics do not substitute for live Judge accuracy/certification, role isolation, Arena, tournament, promotion, rollback, vault retention, or Production mutation audits.
- Concurrent W2 T04 results require Conductor reconciliation after both workers return.
- `python -m skillforge docs check` remains outside this task and is still not implemented per current checkpoint; the standalone routing validator is the available document sanity gate.

## Phase 1 Gate assessment

`SF-P1-T06` acceptance is satisfied: active ID coverage is complete, status/evidence semantics are fail-closed, required negative validations pass, and Phase 1 runtime/routing gate commands exit 0 in the current working tree.

This worker does **not** mark Phase 1 canonically COMPLETE and does not update `skillforge/current_state.md`. Canonical Phase 1 closeout and shared-state reconciliation remain Conductor responsibilities.

## Next dependency assessment

From W1 evidence only, the T06 deliverable no longer blocks the Phase 1 gate. If the Conductor accepts the integrated Phase 1 gate after reconciling concurrent W2 state, canonical routing may expose `SF-P3-T01` / `SF-P3-T02` as the provider-independent leaves already defined in `skillforge/plan.md §11.1`.

W1 did not start either downstream task.
