# SF-J1-T04 — Source Drift Detector Closeout

**Task:** `SF-J1-T04 — Source drift detector`  
**Date:** 2026-09-08  
**Result:** `COMPLETE`  
**Runtime status:** deterministic offline mechanics only; no Judge/model evaluation, calibration run, Arena, Replay, Candidate Generation, Tournament, real activation, promotion, or rollback.

## Files changed

- `skillforge/judges/judge_release.py`
- `skillforge/tests/test_judge_release.py`
- `skillforge/reports/judge-j1-t04-source-drift-detector.md`

No canonical state/plan, schema, source snapshot, W1 evidence-registry file, Station, pipeline, Teremetry, or root file was edited by W2.

## Detector contract

T04 extends the T03 release/state authority in `judge_release.py`; the sealed `judge-release.v1` bundle remains immutable and authoritative for frozen release bytes.

`verify_release_source_bindings()` validates the sealed bundle first, then checks every frozen `source_hashes` entry against an explicit source-name → file binding. Expected source bindings fail closed to `OUTDATED` when a binding is missing/invalid, the source is missing/unreadable, or SHA-256 mismatches. Unknown/missing evidence is never interpreted as `CURRENT`.

When all expected bytes match, detection returns `CURRENT` without creating a drift event. Extra bindings are ignored because they are not part of the frozen release snapshot.

## OUTDATED event mechanics

`detect_and_record_source_drift()` uses the existing append-only JSONL helper to persist an external `SOURCE_COMPATIBILITY_SET = OUTDATED` state event. Persisted events carry deterministic `event_id` plus release identity, timestamp, and actor; T03 state projection now accepts the optional event ID without changing the prior event contract.

The detector never emits `CURRENT`, never edits frozen `source_hashes`, never auto-compiles a replacement release, and never activates one. If the projected release is already `OUTDATED`, repeated detection adds no new event and cannot restore `CURRENT` automatically even if the source bytes later match again.

A changed/missing source therefore produces an append-only external state transition while `seal_bundle_bytes()` and `sealed_bundle_sha256()` remain unchanged.

## Producer Season blocking

`validate_new_producer_season_release()` rechecks live source bindings and projects external state before allowing a new Producer Season. It rejects when either live verification or projected source compatibility is `OUTDATED`.

This guard does not mutate or hot-swap a running Season. T04 intentionally implements no critical invalidation/pause policy for an already-running Season; that remains subject to explicit ruling as required by the Judge design.

## Active-pointer mechanics

`assign_active_release_pointer()` validates the sealed bundle before writing any pointer event. It also requires live source verification `CURRENT`, projected source compatibility `CURRENT`, projected activation already `ACTIVE`, frozen certification already `PROVISIONAL_CERTIFIED` or `CERTIFIED`, explicit Judge Release approval provenance, and approved Constitution/Calibration envelopes.

The pointer writer does **not** create activation, approval, certification, certificate scope, or policy. It appends only `ACTIVE_RELEASE_POINTER_SET` to a separate pointer log with release identity, Judge Release ID, and sealed-bundle SHA-256.

`project_active_release_pointer()` validates append-only pointer-event identity and projects the latest pointer event. Pointer state therefore remains outside sealed release bytes.

The positive pointer test is an explicitly synthetic mechanics fixture with fixture-only approval/certification fields supplied before pointer assignment. It is not real Judge approval, certification, activation, or evidence of Judge accuracy.

The current Company News Constitution remains `COMPILED_PROPOSAL_NOT_ACTIVE`; its normal T03 bundle stays `DRAFT / INACTIVE` with no `approved_by`. Pointer assignment rejects it while inactive, and also rejects an injected ACTIVE projection because the frozen release is not certified. No real active registry/release data was created.

## Required negative behavior

Tests prove:

- unchanged source → `CURRENT`, no fake drift event;
- changed bytes/hash → `OUTDATED` + persisted drift event;
- missing source → fail closed + persisted `OUTDATED` event;
- unreadable source and incomplete binding → fail closed;
- drift event leaves sealed bundle bytes/hash unchanged;
- new Producer Season guard rejects live or projected `OUTDATED`;
- malformed/tampered release cannot become active pointer;
- unverified/current proposal cannot silently become active pointer;
- repeated drift detection never auto-restores `CURRENT`;
- detector/pointer operations do not modify bound source bytes;
- pointer mechanics preserve pre-existing approval/certification fields and fabricate none.

## Source / hash audit

Pre- and post-task Company News manifest verification: **11/11 entries match**. Manifest SHA-256 stayed:

`f512597e5d0ff0c9682d37cf12472fef7c8a2d163d1e0d50e6e83db23ac3d412`

Native Station 06 Editor QC SHA-256 stayed:

`b1156af8e406064fb08f60e11c6a2bff690159185900f73515b8a9e3f691eae3`

T00 Company News `source_map.json` SHA-256 stayed:

`0bef887791d8086b95ca2f18dee49ab5a15bc606c34105746fe291ea87f9db75`

No Company News source snapshot or native S06 file was mutated.

## Tests

- First targeted T04 run: 20/22 passed; 2 setup errors came from the synthetic calibration fixture adding unsupported `approved_by` to `calibration-release.v1`. The fixture was corrected to the existing schema; no production/source/schema change was made.
- Final `python -m unittest skillforge.tests.test_judge_release -v` → PASS, **22/22**, exit 0.
- `python -m unittest skillforge.tests.test_judge_constitution_compiler -v` → PASS, **20/20**, exit 0.
- First full regression during concurrent W1 work → 89 tests with 1 W1 setup error because `invariant_evidence_registry.json` had not yet been materialized; W2 tests passed and W2 did not edit W1 files.
- Required single rerun after W1 registry appeared: `python -m unittest discover -s skillforge/tests -v` → PASS, **100/100**, exit 0.
- `python -m skillforge --help` → PASS, exit 0.
- Serena diagnostics for `skillforge/judges/judge_release.py` and `skillforge/tests/test_judge_release.py` → no diagnostics.

## Protected-path audit

Pre/post targeted status for `skillforge/judges/source/**`, native S06/Station trees, `pipeline/**`, `teremetry/**`, and Stations 01–09 shows no W2 mutation. Root WIP present before this worker was not touched or cleaned up.

W1 concurrently owns the invariant-evidence registry/test/report and W2 did not edit any of them.

## Pending owner decisions / known limitations

Unchanged and not resolved by T04:

- A5 `So What` semantic migration;
- B7 universal calibration treatment;
- standing numerical guidance;
- real calibration/certification policy and numerical acceptance values;
- real Judge approval/activation and model/runtime live proof;
- certificate scope/allowed-actions evaluation that belongs to later certification work;
- critical running-Season invalidation/pause policy, which requires explicit ruling.

No numeric threshold, QC rubric, authoritative verdict, business rule, or source snapshot was changed.

## Gate J1 assessment

T04 acceptance is complete at deterministic mechanics level: source drift is detected fail-closed, external OUTDATED events are append-only, sealed release immutability is preserved, new Producer Seasons are blocked on drift, and active-pointer assignment/projection validates a pre-certified/pre-approved synthetic release without activating anything itself.

**This worker does not mark Gate J1 COMPLETE.** Gate J1 is ready for Conductor verification of T04 acceptance, pointer mechanics, shared integration regression, source hashes, and canonical state. Real Company News activation/certification remains absent and pending owner-controlled later gates.

## Next dependency assessment

Per the current provider-independent Judge runway, `SF-J3-T00` may be assessed by the Conductor after Gate J1 verification. This worker did not start J3, J5, or any other task.

## Model / budget

No Judge/model/calibration call was made; no model token budget was consumed. All work was deterministic local code/test/hash mechanics.
