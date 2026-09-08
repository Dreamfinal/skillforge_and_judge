# SF-J1-T03 — Judge Release Schema / Bundle Closeout

**Task:** `SF-J1-T03 — Define Judge Release schema`  
**Date:** 2026-09-08  
**Result:** `COMPLETE`  
**Runtime status:** deterministic contract/tests only; no model, calibration run, certification, activation, Arena, Replay, Tournament, Promote, or Rollback.

## Files changed

- `skillforge/judges/judge_release.py`
- `skillforge/tests/test_judge_release.py`
- `skillforge/reports/judge-j1-t03-release-schema.md`

No shared Phase 1 schema, source snapshot, compiler, current state, plan, Station, pipeline, Teremetry, or W1-owned file was edited by this worker.

## Judge Release bundle / state model

The implementation consumes the existing `skillforge/schemas/judge-release.v1.json` through the shared validator; it does not copy or redefine its field authority.

The frozen bundle contains:

- the validated `judge-release.v1` release record;
- the full validated `constitution-release.v1` binding, preserving Constitution ID/version/hash/status/approval/limitations;
- the full validated `calibration-release.v1` binding, preserving calibration release ID/version/hash/status/approval/limitations;
- frozen runner provenance containing runner artifact, model, and runtime versions/hashes;
- aggregator version/hash, immutable source-hash snapshot, certification report hash/status, `effective_at`, optional explicit approval, and the three release-state snapshots.

The shared record's `runner_sha256` is the canonical SHA-256 of the frozen runner provenance manifest, so model/runtime provenance is transitively sealed without inventing extra fields in the shared schema.

State axes remain independent:

1. certification: `DRAFT / PROVISIONAL / PROVISIONAL_CERTIFIED / CERTIFIED`;
2. activation: `INACTIVE / ACTIVE / PREVIOUS / RETIRED`;
3. source compatibility: `CURRENT / OUTDATED`.

`activation_status` and `source_compatibility` in frozen record bytes are treated as seal-time snapshots. Later activation/source-compatibility changes are external state events projected over the release; they do not rewrite frozen bytes. Certification remains frozen into the release and cannot be changed by those events.

## Immutable / hash evidence

`release_identity_sha256` is computed from canonical JSON of the release record excluding `judge_release_id`, plus the frozen Constitution release, Calibration release, and runner provenance. `judge_release_id` is then generated deterministically from that release hash.

Validation recomputes both values and rejects either a release-hash mismatch or a release-ID mismatch. Canonical sealed bytes are deterministic, caller-owned input structures are deep-copied at seal time, and source-hash tampering after seal changes identity and fails validation.

No active pointer was implemented in T03. The external state projection is contract/mechanics only for T04/Gate J1; it performs no source-drift detection and no real activation.

## Safety / negative tests

Final targeted tests prove:

- missing Constitution binding → reject;
- missing Calibration binding → reject;
- missing Runner provenance or Aggregator field → reject;
- malformed source hash → reject;
- inconsistent release identity hash or Judge Release ID → reject;
- `frozen_bundle=false` → rejected by shared `judge-release.v1` schema;
- certification `PROVISIONAL` remains independently `INACTIVE`;
- external `OUTDATED` state projection leaves sealed release bytes and seal-time snapshot unchanged;
- current Company News compiled proposal remains `COMPILED_PROPOSAL_NOT_ACTIVE`, with Constitution release `PROPOSED`, Judge certification `DRAFT`, activation `INACTIVE`, and no fabricated `approved_by`;
- explicit ACTIVE/CERTIFIED requests against the current proposed Constitution are rejected;
- missing approval is never synthesized;
- A5 `So What`, B7, standing low-to-mid-60s policy, native S06 boundary, and no-activation/no-certification limitations propagate into the Judge Release record;
- synthetic calibration mechanics are labeled fixture-only and are not accuracy/certification evidence.

No numerical certification threshold was added.

## Source integrity

Post-task deterministic verification of `skillforge/judges/source/company-news-v1/source_manifest.json` passed all `11/11` entries. Manifest SHA-256 remains:

`f512597e5d0ff0c9682d37cf12472fef7c8a2d163d1e0d50e6e83db23ac3d412`

The Constitution compiler regression also reverified native S06 SHA-256:

`b1156af8e406064fb08f60e11c6a2bff690159185900f73515b8a9e3f691eae3`

No source snapshot or native S06 file was mutated.

## Tests

- Initial targeted run: `python -m unittest skillforge.tests.test_judge_release -v` → FAIL, 14 fixture setup errors because the synthetic calibration fixture used an empty `label_ids`; no implementation/source mutation caused the failure.
- Second targeted run after fixing the fixture → 13 PASS / 1 FAIL because shared validation reported malformed nested source hash before the Judge-specific stable error code; validation order was made fail-closed/deterministic without changing the shared schema.
- Final targeted Judge Release suite → PASS, **14/14**, exit 0.
- `python -m unittest skillforge.tests.test_judge_constitution_compiler -v` → PASS, **20/20**, exit 0.
- `python -m unittest skillforge.tests.test_schemas -v` → PASS, **10/10**, exit 0.
- `python -m unittest discover -s skillforge/tests -v` → PASS, **79/79**, exit 0.
- Serena diagnostics for `skillforge/judges/judge_release.py` and `skillforge/tests/test_judge_release.py` → no diagnostics.

## Shared-schema assessment

No blocking change to `skillforge/schemas/judge-release.v1.json` is required for T03. The generic record intentionally lacks separate Constitution/Calibration version fields and separate model/runtime fields; the sealed bundle closes that traceability at the bundle layer by embedding validated constituent release envelopes plus runner/model/runtime provenance, while keeping `judge-release.v1` as the record authority.

A non-blocking semantic constraint remains for future versions: `judge-release.v1` requires activation/source-compatibility snapshot fields even though live transitions are external per Judge design. T03 resolves this without schema mutation by treating those fields strictly as seal-time snapshots and projecting later registry events externally.

## Protected-path audit

Bootstrap `git status --short` already contained extensive pre-existing WIP, including untracked `skillforge/schemas/`, `skillforge/judges/constitution_compiler.py`, and `skillforge/judges/constitutions/`. This worker did not edit/revert/format them.

Final protected Production/source audit returned no status entries for `skillforge/judges/source/**`, `pipeline/**`, `teremetry/**`, or Stations 01–09. Task-owned status contains only the three files listed at the top of this report.

No commit, push, merge, rebase, or branch operation was performed.

## Pending owner decisions / limitations

Unchanged and still excluded/pending:

- A5 `So What` calibration migration to v3 semantics;
- any B7 universal calibration override;
- standing low-to-mid-60s numerical/policy guidance;
- real Calibration release, certification policy/result, model/runtime proof, approval actor, and live Judge budget;
- any Judge activation/active-pointer decision.

## Model / token budget

No Judge/model/calibration evaluation call was made and no model token budget was consumed. All evidence is deterministic local contract/test/hash evidence.

## Next dependency assessment

`SF-J1-T04 — Source drift detector`: **READY** from the J1 dependency perspective.

T03 now provides immutable source-hash snapshots and external source-compatibility state projection for T04 to consume. T04 must implement actual drift detection and append-only `OUTDATED` behavior without rewriting release bytes; this worker did not start it.

**Gate J1 remains pending:** T04 source-drift acceptance, verified active-pointer behavior, and the remaining Gate J1 checks that require those mechanics. T03 completion alone does not mark Gate J1 complete.
