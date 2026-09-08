# SF-J1-T00 — Judge Source Reconciliation

**Task:** `SF-J1-T00 — Reconcile source semantics and label provenance`  
**Date:** 2026-09-08  
**Result:** `PARTIAL` — reconciliation/proposal slice complete; compiler rejection remains `NOT_RUN` until `SF-J1-T02` exists after Phase 1 schemas.  
**Authority status:** proposal only; no Judge, calibration, threshold, policy, Broker Review, or release was activated.

## Scope and immutable inputs

- Company News manifest snapshot: `company-news-v1`; manifest SHA-256 `f512597e5d0ff0c9682d37cf12472fef7c8a2d163d1e0d50e6e83db23ac3d412`.
- Scorecard: `original/News_Writing_Scorecard_AI_Ready_v3.xlsx` (`v3`), SHA-256 `6494aceff31bad51139eb6cb724980fa7e03bc27167ad190e97feb2325c8d005`.
- Calibration notes SHA-256 `d510ec5a058e178b67f875be080fce2d4fbd61e1bf10b0afac24feb96ff06af0`.
- Scoring workflow SHA-256 `bf606f1accb426faca98062e09e86cdb25e1bea806ace9e0b19f4b2170958250`.
- Native S06 Editor QC source SHA-256 `b1156af8e406064fb08f60e11c6a2bff690159185900f73515b8a9e3f691eae3`; source is unversioned in-file, so identity is path + current hash, not an invented version number.
- Detailed machine-readable proposal: `judges/mappings/company-news-v1/source_map.json` and `label_provenance.json`.

## Source-cell / criterion version map

All criterion bindings below are for scorecard `v3` + scorecard hash above. The mapping is semantic-name-aware; ID equality alone is insufficient.

| ID | Semantic name | Max | Source cells |
|---|---|---:|---|
| A1 | Added Value & Verification | 10 | `Scoring Spec!B2:P2` |
| A2 | Evidence Sufficiency & Traceability | 12 | `Scoring Spec!B3:P3` |
| A3 | Source Independence, Fairness & Conflict | 8 | `Scoring Spec!B4:P4` |
| A4 | Quantitative & Causal Discipline | 10 | `Scoring Spec!B5:P5` |
| A5 | Why / How / Mechanism | 10 | `Scoring Spec!B6:P6` |
| A6 | Significance & Public Value | 10 | `Scoring Spec!B7:P7` |
| B1 | Headline, Lead & Reader Pull | 6 | `Scoring Spec!B8:P8` |
| B2 | Clarity & Complexity Handling | 6 | `Scoring Spec!B9:P9` |
| B3 | Precision, Attribution & Tone | 5 | `Scoring Spec!B10:P10` |
| B4 | Concision | 4 | `Scoring Spec!B11:P11` |
| B5 | Flow, Scope & Thesis Coherence | 6 | `Scoring Spec!B12:P12` |
| B6 | Rhythm & Readability | 3 | `Scoring Spec!B13:P13` |
| B7 | Concrete Detail & Human Consequence | 4 | `Scoring Spec!B14:P14` |
| B8 | Genre-Fit Structure & Timing | 4 | `Scoring Spec!B15:P15` |
| B9 | Appropriate Closure | 2 | `Scoring Spec!B16:P16` |

The 15 criterion maxima sum to 100. Gatekeepers remain source rules from `Gatekeepers & Scale!A2:D8`; this task did not create or change any cap/threshold. Story type/applicability comes from `Story Profile!A2:B9`, especially `B2`.

## A5 semantic conflict — unresolved and excluded

- `calibration_notes.md` section `Baseline case: thestandard.co/global-youth-unemployment-ai-jobs/ / Specific Calibration` says **A5 So What** should be around Level 3.
- Scorecard v3 `Scoring Spec!B6:E6` binds **A5** to **Why / How / Mechanism**.
- Scorecard v3 `Scoring Spec!B7:E7` binds **A6** to **Significance & Public Value**; its anchors explicitly carry the So-What/public-impact meaning.
- Proposed semantic target is therefore A6, but this is **not activated** because the calibration note does not state the older rubric version/criterion map needed to prove a safe migration.
- Reconciliation state: `unresolved_pending_owner_approval`; `excluded_from_active_calibration=true`.
- Downstream compiler requirement: compare `(family, version/hash, criterion_id, semantic_name, source location)` and reject a same-ID/different-semantics binding rather than falling back to ID only.

## Genre applicability / B7 review

- Scorecard v3 B7 is explicitly genre-sensitive (`Scoring Spec!B14:P14`): Level 3 can be valid without a human scene when the genre does not require one; the note in P14 says short news/fact-check should not be forced into a human-scene form when concrete informational detail does the job.
- Calibration note `wcb_20260805_news6_TH.md / Specific Calibration` says absence of a human scene/case/quote/lived impact should not score above Level 3 for that baseline.
- The second calibration baseline also supports Level 3 from concrete numerical/group/job detail and reserves Level 4 for more vivid/specific understanding.
- Reconciliation: these are case/development examples, not a universal B7 override. B7 calibration use remains `pending_owner_approval_for_calibration_use`; `active_override=false`.
## Label provenance classification

- `owner_confirmed`: the immutable note explicitly records owner/user judgment. Current observed numeric example: `wcb_20260805_news6_TH.md` user score `63/100`; its case file is manifest-traceable with SHA-256 `34feb488578d6aa81d74b21f5c5ded0fc277c97447af2f9a0dbede918d7e8639`. Owner challenge of A2/A5/B7 in the second baseline is recorded as a feedback event only; it does not prove exact owner-approved levels.
- `adjudicated`: no independently adjudicated labels were observed in the reviewed source slice; count is explicitly `0` rather than inferred.
- `ai_proposed`: assistant first scores, calibrated ranges, and synthesized criterion guidance in the notes. Every such entry is marked `active_ground_truth=false` and may not be used as hidden truth/authority.
- The second baseline URL is not explicitly linked by the reviewed package to an allowed calibration-case filename, so immutable case identity remains a coverage gap.

## Native S06 and Broker Review boundaries

- Native S06 remains the Local Station 06 Fitness-for-Handoff authority. Its existing 90/100 pass threshold and critical-fail semantics were read only and were not copied into, replaced by, or modified through the Company News proposal.
- Company News remains the High Council/Fitness-for-Publication family. Its criteria cannot override native S06 hard gates.
- `scoring_workflow.md` contains a Broker Review routing instruction, but the Broker Review family/package remains inactive for this task. That historical instruction is not authority to override Company News or native S06 and was not activated.
- Standing low-to-mid-60s guidance in `scoring_workflow.md` remains proposal/calibration prose pending approved policy; this task does not convert it into a threshold.

## Negative fixture for SF-J1-T02

`tests/fixtures/judge_sources/company-news-v1/semantic_wrong_id.json` intentionally presents a valid-looking identity: known family, scorecard v3 hash, known A5 ID, and existing `Scoring Spec!B6:E6` source cells. It then claims semantic name `So What`, while the immutable v3 source says `Why / How / Mechanism`.

Expected downstream result: `REJECT / criterion_semantic_mismatch`; fallback to ID-only mapping is forbidden. `compiler_test_status=NOT_RUN` because SF-J1-T02 compiler runtime still depends on Phase 1 schemas.

## Deterministic verification

- `python -B -c <reconciliation static validation>` → PASS, exit `0`: JSON parsed; 15 criteria; score total 100; A5 unresolved/excluded; no calibration/policy activation; all `ai_proposed` labels inactive; fixture expresses semantic mismatch; manifest re-hashed 11/11.
- `python -B skillforge/docs/check_plan_routing.py` → PASS, exit `0`: 172 Task definitions / 32 plan parts / 43 active Markdown / 0 errors.
- An earlier exploratory manifest one-liner had a shell quoting syntax error before the successful validation above; it wrote no files and is not acceptance evidence.
- No Judge model run, calibration model run, Arena, Replay, Candidate Generation, Tournament, Title Match, activation, promotion, rollback, or model/token budget was used.
## Acceptance and closeout state

| Acceptance | Result | Evidence |
|---|---|---|
| Unresolved A5 excluded from active calibration | PASS | `source_map.json` conflict status + static validation |
| Mapping/provenance trace to immutable source version/hash/cell/section | PASS | `source_map.json`, `label_provenance.json` |
| Mapping/threshold/policy proposals remain pending; none activated | PASS | top-level activation flags and boundary records |
| Manifest source files unchanged | PASS | SHA-256 recheck `11/11` |
| `skillforge/judges/source/**` unchanged | PASS | final targeted Git status empty |
| Native S06 source unchanged | PASS | targeted Git status empty; SHA-256 still `b1156a...eae3` |
| Identity-valid semantic-wrong-ID fixture exists and explains rejection | PASS | `semantic_wrong_id.json` |
| Actual compiler rejection test | NOT_RUN | compiler is SF-J1-T02 and still waits Phase 1 schemas |
| No model/live Judge run | PASS | deterministic/static commands only |

## Protected-path audit

- Worker writes are confined to the three dispatch-approved writable roots.
- `01`–`09`, `pipeline/**`, and `teremetry/**`: no status entries in final protected-runtime check.
- `skillforge/judges/source/**`: no status entries.
- Native S06 rubric: unchanged hash/status.
- `skillforge/current_state.md` remains pre-existing modified and is still exactly dispatch baseline SHA-256 `fac5b9173c7725b0d67aa7279778317d763994092f4a9fe92f324acb413bfdfa`; this worker did not edit or revert it.

## Blockers / next dependency

- Owner approval is still required before resolving/activating the A5 semantic migration, any B7 calibration override, or standing numeric guidance/policy.
- `SF-J1-T02` must wait for Phase 1 schemas, then consume this proposal/negative fixture and prove compiler rejection of the semantic-wrong-ID case.
- Because that compiler acceptance is not runnable in this slice, `SF-J1-T00` closes as `PARTIAL`, not `COMPLETE`.
