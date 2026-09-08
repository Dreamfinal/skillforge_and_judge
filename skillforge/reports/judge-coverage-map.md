# SF-J3-T00 — Judge Publication Capability Coverage Map

**Task:** `SF-J3-T00 — Map publication capability to authoritative source`  
**Result:** COMPLETE — deterministic coverage-map scope only  
**Date:** 2026-09-08  
**Primary map:** `skillforge/judges/config/capability-map.json`

## Scope and authority boundary

This task maps High Council publication capabilities to existing authoritative sources without creating a Judge Release, certification, new business rule, numerical policy, visual weight, cap, veto, or activation scope.

The authority split remains:

- Company News scorecard v3 → High Council **article** publication rubric/source score-cap authority.
- Native Station 06 QC → Local Chamber **Fitness for Handoff** authority for translation fidelity, locale/news quality, package fidelity, `90/100`, and critical-fail semantics.
- Image/visual and cross-modal/package publication scoring → no approved Company News authority in the reviewed source set; explicit gap only.

## Authoritative sources and hashes

| Source | SHA-256 | Use in this task |
|---|---|---|
| `skillforge/judges/source/company-news-v1/source_manifest.json` | `f512597e5d0ff0c9682d37cf12472fef7c8a2d163d1e0d50e6e83db23ac3d412` | immutable source manifest; 11/11 files verified |
| `skillforge/judges/source/company-news-v1/original/News_Writing_Scorecard_AI_Ready_v3.xlsx` | `6494aceff31bad51139eb6cb724980fa7e03bc27167ad190e97feb2325c8d005` | article Story Profile, A1-A6, B1-B9, G1-G7, grade/X-Factor source |
| `skillforge/judges/source/company-news-v1/calibration_notes.md` | `d510ec5a058e178b67f875be080fce2d4fbd61e1bf10b0afac24feb96ff06af0` | calibration evidence; pending items are not promoted to policy |
| `skillforge/judges/source/company-news-v1/scoring_workflow.md` | `bf606f1accb426faca98062e09e86cdb25e1bea806ace9e0b19f4b2170958250` | historical workflow evidence; standing numeric guidance remains pending |
| `skillforge/judges/mappings/company-news-v1/source_map.json` | `0bef887791d8086b95ca2f18dee49ab5a15bc606c34105746fe291ea87f9db75` | semantic/source reconciliation proposal |
| `skillforge/judges/mappings/company-news-v1/label_provenance.json` | `5325439bad9ab818eaf63d1ae30f85752af98056897f74f846bb51d97c1555bb` | label provenance and calibration eligibility boundary |
| `skillforge/judges/constitutions/company-news-v1/compiled.json` | `253d520ca1b2411afc74bf056542ecca4ddb0f39d921b10844876e3e124c9fca` | deterministic compiled proposal; status remains `COMPILED_PROPOSAL_NOT_ACTIVE` |
| `06-translator/docs/agent-tool/03 Editor QC/มาตราฐานการตรวจงานแปล.md` | `b1156af8e406064fb08f60e11c6a2bff690159185900f73515b8a9e3f691eae3` | native S06 Local Fitness-for-Handoff authority only |

Direct XLSX read confirmed the source sheets `AI Instructions`, `Scoring Spec`, `Gatekeepers & Scale`, `Required Output`, and `Story Profile`; capability mapping uses the original scorecard rows/cells rather than treating compiled output as a replacement authority.

## Article capability coverage

The deterministic map binds all 15 source criteria to their v3 semantic names, scorecard cells, and max scores:

- Journalism: `A1` Added Value & Verification; `A2` Evidence Sufficiency & Traceability; `A3` Source Independence, Fairness & Conflict; `A4` Quantitative & Causal Discipline; `A5` Why / How / Mechanism; `A6` Significance & Public Value.
- Writing: `B1` Headline, Lead & Reader Pull; `B2` Clarity & Complexity Handling; `B3` Precision, Attribution & Tone; `B4` Concision; `B5` Flow, Scope & Thesis Coherence; `B6` Rhythm & Readability; `B7` Concrete Detail & Human Consequence; `B8` Genre-Fit Structure & Timing; `B9` Appropriate Closure.
- Story Profile is source-backed from `Story Profile!A2:B9` and carries the source-declared story types.
- Gatekeepers `G1-G7` remain score-cap rules from `Gatekeepers & Scale!A2:D8`. They are not compiled as hard fails or universal publication vetoes.

`SOURCE_BACKED` in the map means source coverage only. It does **not** mean PASS, active Judge status, or accuracy certification.

## Genre and locale coverage

The source Story Profile declares story types, while specific criteria contain genre-conditioned notes. In particular:

- `B7` remains genre-conditioned; the calibration prose is not promoted into a universal human-scene requirement.
- `B8` and `B9` retain source genre-aware interpretation rather than one universal structure/ending rule.
- The scorecard does not declare certified locales. Every article capability therefore records locale coverage as `PENDING` with no supported-locale list inferred from absence of failure or from calibration examples.

## Native Station 06 boundary

Native S06 remains authoritative for Local Fitness for Handoff:

- three-pass fidelity/news-quality/publish-package review,
- translation/source fidelity and target-locale naturalness,
- minimum `90/100`,
- no `critical fail`,
- final passing verdict `APPROVED_FINAL`.

Company News mappings do not override or replace these rules. Native S06 package/caption rules are not converted into Company High Council score weights.

## Image and package gaps

The map records explicit gaps rather than synthetic coverage:

| Capability | Status | Reason |
|---|---|---|
| Company-level image publication quality | `OUT_OF_SCOPE` | no approved Company News image scoring authority in current source set |
| Article-image visual thesis alignment | `PENDING` | High Council design requires the capability but no approved scoring rule/weight exists |
| Article/alt/caption/visual compatibility | `PENDING` | native S06 caption/package fidelity is Local-only authority, not Company scoring authority |
| Cross-modal final package integration | `PENDING` | no approved Company News package integration score/cap/veto/weight |

No image weight, caption/alt score, visual compatibility weight, package score, or new High Council veto was invented.

Because required publication modalities remain uncovered, `full_publication_claim.supported = false`. Out-of-scope and missing-source states never become PASS, zero score, or implicit support.

## Station 06 Pilot scope

Pilot scope is intentionally bounded to:

`Local S06 Fitness for Handoff → source-backed Company News article publication regression`

This supports **relative Translator regression** semantics only. It does not establish absolute full-publication readiness, image/package coverage, locale certification, or Judge accuracy certification.

Absolute publication readiness and relative candidate regression remain separate:

- an inherited upstream originality/evidence weakness may still limit absolute publication readiness;
- if the Translator had no authority/evidence to change that weakness, it is not automatically a Translator-origin defect or candidate penalty;
- the Translator must not be instructed to invent reporting, sources, originality, or evidence to raise A1/A2 because that would conflict with fidelity authority.

Detector/publication finding also does not imply Translator origin; causal attribution remains a separate Tribunal concern.

## Unresolved owner/policy items preserved

- **A5 “So What” calibration mapping:** still `unresolved_pending_owner_approval` and excluded from active calibration. Scorecard v3 A5 remains `Why / How / Mechanism`; A6 carries the current Significance/Public Value / So What anchor. No automatic remap was activated.
- **B7 universal genre behavior:** still pending; universal override remains inactive.
- **Standing low-to-mid-60s guidance:** still `proposal_only_pending_approval`; no approved numerical policy was created.
- **Image/package authority, weights, caps, vetoes:** remain pending/out-of-scope until an approved source exists.
- **Certification thresholds and activation scope:** remain owner/policy decisions outside this task.

## Acceptance and test evidence

Targeted:

`python -m unittest skillforge.tests.test_judge_capability_map -v` → **PASS 15/15**, exit 0 when run from project root.

The targeted suite verifies:

- all 15 article criteria map exactly to authoritative Company News source rows,
- Story Profile and G1-G7 remain article source rules,
- no invented visual/package weights,
- required coverage gaps block full-publication claim,
- out-of-scope/missing source cannot become PASS/zero/supported,
- native S06 `90/100` + critical-fail + `APPROVED_FINAL` authority remains intact,
- Company News cannot override S06 hard gates,
- inherited originality/evidence is not a Translator mutation request,
- absolute publication readiness and relative Translator regression stay separate,
- A5/B7/standing pending states are preserved,
- locale/genre support is not inferred from absence of failure,
- article rubric does not certify image/package,
- detector is not origin,
- deterministic/mock mechanics are not accuracy certification,
- no Judge Release activation/certification is created.

Pre-wave regression, explicitly excluding W1/W2 in-flight tests:

`python -m unittest skillforge.tests.test_cache_boundary skillforge.tests.test_cli skillforge.tests.test_identifiers skillforge.tests.test_invariant_evidence_registry skillforge.tests.test_jsonl skillforge.tests.test_judge_constitution_compiler skillforge.tests.test_judge_release skillforge.tests.test_runner_compatibility_requirements skillforge.tests.test_schemas -q` → **PASS 100/100**, exit 0.

Additional checks:

- `python -m skillforge --help` → PASS, exit 0.
- `python -B skillforge/docs/check_plan_routing.py` → PASS, `173` tasks / `32` parts / `43` active Markdown / `0` errors.
- Serena diagnostics for `skillforge/tests/test_judge_capability_map.py` → no diagnostics.

## Source integrity and protected-path audit

Closeout source verification:

- Company News source manifest: **11/11 hashes match**.
- Native S06 SHA-256: **PASS** — `b1156af8e406064fb08f60e11c6a2bff690159185900f73515b8a9e3f691eae3`.

Protected-path `git status --short` remained empty for:

- Station `01`–`09`,
- `pipeline/**`,
- `teremetry/**`,
- `skillforge/judges/source/**`.

No source snapshot, source map, label provenance, compiled Constitution, native S06 source, release registry, or existing Judge runtime file was modified.

## Activation / certification / budget

- Active/certified Judge Release created: **none**.
- `skillforge/judges/releases/`: `.gitkeep` only at closeout audit.
- `skillforge/judges/registry/`: `.gitkeep` only at closeout audit.
- Model run: **none**.
- Provider dependency: **none**.
- Budget: **none**.
- Arena/Replay/Tournament: **not run**.
- Next Judge task: **not started**.

## Files owned by this task

- `skillforge/judges/config/capability-map.json`
- `skillforge/tests/test_judge_capability_map.py`
- `skillforge/reports/judge-coverage-map.md`

**STOP — no next Judge task started.**
