# SF-J1-T02 — Constitution Schema / Compiler Closeout

**Task:** `SF-J1-T02 — Define Constitution schema/compiler`  
**Date:** 2026-09-08  
**Result:** `COMPLETE`  
**Runtime status:** compiler only; no Judge/model/calibration/Arena activation or live evaluation occurred.

## Result summary

The Company News Constitution compiler is now deterministic, provider-independent, and fail-closed. It reads the immutable `company-news-v1` scorecard directly from XLSX bytes with Python stdlib ZIP/XML parsing, verifies the source manifest and mapped source hashes, and cross-checks criterion ID + semantic name + source cell + max score before emitting a structured non-active Constitution proposal.

The checked-in compiled artifact is `skillforge/judges/constitutions/company-news-v1/compiled.json` with status `COMPILED_PROPOSAL_NOT_ACTIVE`. It contains 15 criteria whose source-backed maxima total 100, Story Profile/applicability metadata, behavioral anchors, scoring order, rounding/evidence instructions, grade/X-Factor scale, G1-G7 source gatekeepers, source provenance, calibration exclusions, and the native S06 authority boundary.

G1-G7 are compiled as source-backed **score-cap gatekeepers**, not invented publication-veto hard fails. The compiler explicitly records that no new Company News hard-fail/publication-veto threshold was inferred from those rows.

## Files

Created for this Task:

- `skillforge/judges/constitution_compiler.py`
- `skillforge/judges/constitutions/constitution-compiled.v1.contract.json`
- `skillforge/judges/constitutions/company-news-v1/compiled.json`
- `skillforge/tests/test_judge_constitution_compiler.py`
- `skillforge/reports/judge-j1-t02-constitution-compiler.md`

No T00 mapping/provenance file, T00 report, canonical `current_state.md`, plan file, source snapshot, Station file, Production/pipeline file, or Teremetry file was edited by this worker.

## Compiler architecture and source contract

`constitution_compiler.py` provides:

- immutable source/manifest SHA-256 verification;
- stdlib XLSX cell extraction without external spreadsheet dependencies;
- semantic-aware criterion binding validation;
- source-backed compilation of criteria, anchors, score maxima, applicability, evidence requirements and source notes;
- source-backed compilation of G1-G7 gatekeeper rule/trigger/impact data;
- Story Profile, grade scale and X-Factor preservation;
- SF-JUDGE-024 authority/admission validation for standards rules;
- explicit exclusion of unresolved calibration conflicts and non-approved policy prose;
- native S06 no-override enforcement;
- compiled-contract validator;
- `constitution-release.v1` Phase 1 envelope builder that emits only `PROPOSED / COMPILED_NOT_ACTIVE` records.

The machine-readable structured contract is `constitution-compiled.v1.contract.json`. Each compiled criterion retains scope, source ID/version/hash, source section/cells, observable checks, behavioral anchors, evidence requirement, conflict/exception note, authority/admission status and explicit example availability.

The v3 scorecard rows provide behavioral level anchors but do not label separate worked/pass/fail/borderline examples. The compiler therefore leaves those four example lists empty with an explicit `no_explicit_worked_pass_fail_borderline_examples_in_scorecard_row` status rather than fabricating examples. Existing calibration example sections are preserved only as advisory source references under the calibration boundary and remain non-authoritative/pending owner approval.

## Required T00 compiler closeout proof

Fixture:

`skillforge/tests/fixtures/judge_sources/company-news-v1/semantic_wrong_id.json`

The fixture has a valid-looking family, rubric v3, matching rubric hash, known A5 ID, and valid `Scoring Spec!B6:E6` location, but claims semantic name `So What` while the immutable v3 source cell says `Why / How / Mechanism`.

Actual compiler result:

`REJECT / criterion_semantic_mismatch`

The targeted test also verifies the error detail contains both the claimed and source semantic names. Unknown IDs separately reject as `unknown_criterion_id`; there is no ID-only fallback.

**T00 closeout assessment:** PASS. The actual compiler rejection that remained `NOT_RUN` in SF-J1-T00 is now proven. This satisfies the remaining compiler acceptance of T00. The Conductor can reconcile T00 as complete while keeping A5/B7/policy owner decisions pending/excluded; this worker did not edit the T00 report or canonical state.

## Negative behavior proved

Targeted tests prove:

| Case | Compiler result |
|---|---|
| semantic-wrong-ID A5 / `So What` | `criterion_semantic_mismatch` |
| unknown criterion ID | `unknown_criterion_id` |
| unresolved conflict silently activated | `unresolved_conflict_activated` |
| pending B7 calibration made universal override | `unapproved_calibration_override` |
| pending low-60s prose made active policy | `unapproved_policy_activation` |
| unapproved reference/book made authoritative/native override | `source_not_authoritative` |
| AI-extracted rule made authority by extraction alone | `ai_extraction_not_authority` |
| criterion weight contradicts XLSX source | `criterion_weight_mismatch` |
| gate effect contradicts source rule | `gate_source_mismatch` |
| required behavioral anchor removed | `missing_required_anchors` |
| required criterion source provenance removed | `missing_source_provenance` |
| `ai_proposed` label made active ground truth | `ai_proposed_ground_truth_forbidden` |
| Company News allowed to override native S06 | `native_hard_gate_override_forbidden` |

## Company News source consistency

Positive compilation verifies:

- 15 criteria: A1-A6 + B1-B9;
- source-backed maxima total exactly 100;
- each criterion resolves to scorecard `v3`, SHA-256 `6494aceff31bad51139eb6cb724980fa7e03bc27167ad190e97feb2325c8d005`, and its source row/cells;
- each criterion has all six source behavioral anchors (Levels 5..0);
- Story Profile fields are compiled from `Story Profile!A2:B9`;
- scoring order remains `Story Profile → A1-A6 → B1-B9 → G1-G7 → report`;
- source evidence/rounding instructions remain sourced from the workbook instructions;
- grade scale and X-Factor remain separate from raw score/gate handling;
- G1-G7 remain score-cap source rules and do not become invented critical hard fails;
- unresolved A5 calibration conflict remains excluded from active calibration;
- B7 calibration prose remains genre-conditioned/advisory with `active_override=false`;
- standing low-to-mid-60s guidance remains proposal-only pending approval;
- AI-proposed labels remain non-ground-truth;
- Company News remains Fitness-for-Publication and cannot override native Station 06 Fitness-for-Handoff gates.

## Source integrity

Final deterministic hash verification:

- `source_manifest.json`: `f512597e5d0ff0c9682d37cf12472fef7c8a2d163d1e0d50e6e83db23ac3d412`
- scorecard v3 XLSX: `6494aceff31bad51139eb6cb724980fa7e03bc27167ad190e97feb2325c8d005`
- `calibration_notes.md`: `d510ec5a058e178b67f875be080fce2d4fbd61e1bf10b0afac24feb96ff06af0`
- `scoring_workflow.md`: `bf606f1accb426faca98062e09e86cdb25e1bea806ace9e0b19f4b2170958250`
- native S06 Editor QC rubric: `b1156af8e406064fb08f60e11c6a2bff690159185900f73515b8a9e3f691eae3`
- T00 `source_map.json`: `0bef887791d8086b95ca2f18dee49ab5a15bc606c34105746fe291ea87f9db75`
- T00 `label_provenance.json`: `5325439bad9ab818eaf63d1ae30f85752af98056897f74f846bb51d97c1555bb`
- compiled Constitution artifact: `253d520ca1b2411afc74bf056542ecca4ddb0f39d921b10844876e3e124c9fca`

Compiler manifest verification passed all `11/11` immutable source entries.

## Tests

- `python -m unittest skillforge.tests.test_judge_constitution_compiler -v` → PASS, 20/20, exit 0.
- `python -m unittest skillforge.tests.test_schemas -v` → PASS, 10/10, exit 0.
- `python -m unittest discover -s skillforge/tests -v` → PASS, 56/56, exit 0.
- Direct compile smoke → `COMPILED_PROPOSAL_NOT_ACTIVE`, 15 criteria, 100 total, 11 manifest files verified.

The Phase 1 release-envelope test calls the existing stdlib schema validator against `constitution-release.v1`; output is `approval_status=PROPOSED`, `status=COMPILED_NOT_ACTIVE`, `immutable_release=true`, with no `approved_by` field.

## Protected-path audit

Final targeted `git status --short` for `skillforge/judges/source/**`, the native S06 rubric/Station trees, `pipeline/**`, and `teremetry/**` returned no entries. The immutable source snapshot and native S06 source therefore remain unchanged by this worker, and their expected hashes still match.

`skillforge/current_state.md` remains a pre-existing modified file in the shared working tree and was not edited/reverted. W1-owned `skillforge/jsonl.py`, `skillforge/tests/test_jsonl.py`, and W1 report WIP were not edited by this worker; the full regression nevertheless passed their tests.

No commit, push, merge, rebase, branch creation, Arena, Replay, Candidate Generation, Tournament, Judge model call, calibration model call, live Judge evaluation, activation, promotion, or rollback was performed.

## Model / token budget

No model/Judge evaluation token budget was used. All acceptance evidence is deterministic local compiler/test/hash evidence.

## Pending owner decisions

These remain pending and excluded exactly as before:

- A5 `So What` calibration version-to-v3 semantic migration;
- any B7 calibration override beyond source-backed genre applicability;
- standing low-to-mid-60s numerical/policy guidance;
- any future admission/authority decision for additional books/references;
- Judge activation/certification policy and live model budget.

Compilation does not resolve or activate any of them.

## Next dependency assessment

`SF-J1-T03 — Define Judge Release schema`: **READY** from the J1 lane dependency perspective.

Reasons:

1. Phase 1 Constitution release schema/validator dependency is available and regression-tested.
2. SF-J1-T02 compiler/structured Constitution contract is complete.
3. The remaining SF-J1-T00 compiler proof now passes.
4. Source hashes, authority boundaries, and unresolved exclusions are represented deterministically without activation.

T03 must still preserve the unresolved owner decisions as pending/excluded and must not treat this compiled proposal as an active/certified Judge. This worker did not start T03.
