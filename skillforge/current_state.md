# Skill Forge — Current State

**Document ID:** `SF-CURRENT-STATE`  
**Version:** `0.5.20`  
**อัปเดต:** 2026-09-10  
**Depends on:** `SF-PLAN@0.5.2`

## Core checkpoint

- Completed Phase: Phase 0 — COMPLETE; Phase 1 — COMPLETE (`SF-P1-T01`–`SF-P1-T06`)
- Active Phase: Phase 3 provider-independent slice COMPLETE เฉพาะ `SF-P3-T01/T02`; Phase 2 provider-bound ingestion ยังไม่เริ่มและ Phase 3 full gate ยังไม่ COMPLETE
- Status: WAITING_PROVIDER — Gate C2 COMPLETE; C3-T01 6/6, deps 103/103, full 339/339 PASS; diagnostics 0; model/Judge runs 0
- Invariant registry: 92 active IDs = `PASS 14 / PARTIAL 43 / NOT_IMPLEMENTED 35`
- Next Task: SF-C3-T02
- Next Task File: [C3-T02 A/B/Draw/Both fail/Attribution wrong actions](plan/control-03.md#sf-c3-t02) — NOT READY; feedback transaction absent
- Core stop reached: ห้ามเริ่ม ledger/receipts/watcher/Capsule binding หรือ S06 normalized adapter จน Runner/Teremetry successor contract + provider-owned golden fixtures ผ่าน Provider Gate

อ่าน [Worker resume](plan.md#worker-resume) → Next Task File พร้อม Read/Input/Gate; Phase 0/1 ไม่ต้องทำใหม่

## Judge checkpoint

- Source import/hash: COMPLETE เฉพาะ immutable snapshot ของ SF-J1-T01; manifest recheck ล่าสุด 11/11 hashes match
- `SF-J1-T00`, `SF-J1-T02`, `SF-J1-T03`, `SF-J1-T04`: COMPLETE
- Gate J1: COMPLETE ระดับ deterministic mechanics — T02 totals/IDs/gates valid, T03 sealed release immutable, T04 source-drift + verified active-pointer mechanics ผ่าน; ไม่มี real Judge activation/certification ถูกสร้าง
- T04 targeted 22/22 PASS; compiler regression 20/20 PASS; changed/missing/unreadable/incomplete source fail closed เป็น `OUTDATED`, new Producer Season ถูก block และ sealed bytes/hash ไม่เปลี่ยน
- `SF-J3-T00`–`SF-J3-T03`: COMPLETE — capability/source map, Company News constitution, blind Pass A/panel aggregation และ sealed pairwise locks; T03 targeted 13/13, deps 83/83; no live Judge/certification
- `SF-J3-T04`: COMPLETE — deterministic publication-package review; source-backed article scoring only, image/package gaps fail closed; targeted 18/18, J1/J3 deps 101/101, full 268/268 PASS; diagnostics 0; model/Judge runs 0, cost 0; protected Production/pipeline/Teremetry writes 0
- Gate J3: COMPLETE ระดับ deterministic mechanics; full-publication claim ยัง unsupported เพราะ required image/cross-modal authority gaps คงอยู่
- `SF-J5-T01`: COMPLETE — case-specific default, blind human-first lock, `ai_proposed` provenance preserved, append-only case versions
- `SF-J5-T05`: COMPLETE — `sf-j5-t05.v1` exact-source verifier, append-only label/verification histories และ perturbation manifest; fixture coverage `real=0/synthetic=5`; targeted 63/63 PASS; no live/certification claim
- `SF-J5-T02`: COMPLETE — deterministic calibration corpus with `story_family`/exposure guards, hidden isolation and append-only invalidation; deps+T02 52/52 PASS; `NOT_CERTIFIED`
- `SF-J5-T07`: COMPLETE — Judge-owned CAS + immutable receipts/sealed manifests; targeted 10/10, dependency+T07 47/47, full 191/191 PASS; retention/source-loss guards pass; fixture-only / `NOT_CERTIFIED`
- `SF-J5-T00`: COMPLETE (proposed policy) — `41db7ba7...16da33c7`; 12/12, deps 47/47; unapproved/inactive / `NOT_CERTIFIED`
- `SF-J5-T06`: deterministic mechanics COMPLETE — audit queues/seed/ledger/metrics/renewal CLI; 21/21, deps 85/85, historical full 224/224; no real human audit/renewal evidence
- Next Judge Task: NONE_READY
- Next Judge Task File: [J4-T01 lineage resolver](plan/judge-04.md#sf-j4-t01) — NOT READY; requires normalized lineage/capsule refs plus locked J2/J3 judgments; J2 runner path still awaits P7/replay/Core provider prerequisites
- Blocked parallel Judge lane: SF-J5-T06 actual audit/renewal = `BLOCKED_OWNER_HUMAN_POLICY`; J5-T03/T04 remain NOT READY
- Evidence: [T00](reports/judge-certification-policy.md), [T07](reports/judge-j5-t07-judge-owned-evidence-vault.md), [T02](reports/judge-j5-t02-calibration-corpus.md), [T05](judges/verification/verifier.py), T06 [audit](judges/audit/core.py) + [metrics](judges/metrics/audit.py) + [tests](tests/test_judge_human_audit.py)
- Source: `judges/source/company-news-v1/` immutable 11/11; manifest `f512597e...ac3d412`; native S06 `b1156af8...91eae3`; current Company News proposal ยัง `COMPILED_PROPOSAL_NOT_ACTIVE`
- Pending: A5/B7/standing source-policy approvals, T00 `APPROVED_FROZEN` numeric policy + owner approval reference, actual T06 human audit/reviewer budget, real certification evidence และ Judge activation; synthetic fixtures = mechanics only

## Evidence ownership revision — 2026-09-07

- Receipt สำเร็จต้อง retain ใน owner domain; source หายก่อน receipt = missing/`EVIDENCE_LOST`; no reconstruction
- T07 Judge vault mechanics COMPLETE; ยังไม่มี active certificate/Judge Release และ T06 actual human audit ยัง pending

## Dependencies และ owner decisions

- `SF-P2-T00 = WAITING_PROVIDER`: ต้องรอ successor versioned contract + provider-owned fixtures; legacy sequential ใช้ได้เฉพาะ compatibility ตาม [exchange contract](../teremetry/docs/skillforge-export-contract.md)
- หลัง ledger + CAS/receipts พร้อม → `SF-P3-T06` passive watcher; no pipeline write, no Production wait, no auto Learning/Arena
- Control: C0-T01/T02 + C1-T01/T02/T03 + C2-T01–T04 + C3-T01 COMPLETE; C3-T01 [presentation](control_center/adapters/rex_boss_review.py) + [tests](tests/test_control_center_blind_ab.py) 6/6, deps 103/103, full 339/339, diagnostics 0; no writes/live audit/model runs; C0-T03 NOT READY; C3-T02 blocked on feedback transaction
- Mapping/certification/match-policy approvals block เฉพาะ live use ที่เกี่ยวข้อง; proposal/mock tests ไม่ใช่ approval หรือ accuracy certification
- T06 unblock ต้องมี owner-approved `APPROVED_FROZEN` T00 + approval ref, frozen population/judgments, authorized reviewer และ owner-approved scope/run/seed/budget/quota/missingness/risk/drift/renewal acceptance; model evaluation เป็น approval/budget แยก
- Model execution/Arena/Replay จริงต้องมีคำสั่งและ budget; Activate Judge/Champion, Promote/Rollback ต้องเป็นคำสั่งแยก
- `pipeline/run.py` ยังไม่มี path approval; แก้ได้เฉพาะ SF-P11-T03 หลัง prerequisite และ explicit approval
- Offline recommendation กับ production activation แยก checkpoint; ห้ามปิด full Phase จาก early slice

## Runner/Teremetry polling execution runway — 2026-09-08

- Route: [Runner/Teremetry wait gate](plan.md#runner-teremetry-wait-gate); หยุดเฉพาะ lane ที่ติด provider
- Core pre-wait COMPLETE through `P3-T01/T02`; `P2-T00 = WAITING_PROVIDER`; no receipt/ledger/watcher/Capsule/S06 adapter bypass
- Judge before wait: `J1-T02→J1-T04 → J3-T00/T01/T02/T03/T04` COMPLETE in deterministic scopes; no Judge successor is READY; J4-T01 awaits lineage/J2 prerequisites, T06 = `BLOCKED_OWNER_HUMAN_POLICY`, J5-T03/T04 NOT READY
- Provider Gate ต้องมี successor contract + provider-owned golden fixtures ครอบ identity/events/restart/09 join/QC/timing/execution mode; legacy sequential = compatibility only
- หลัง gate: `P2-T00 → P2 ledger/eligibility → P3 receipts/watcher/Capsule → P5 S06 adapter → P4 curation → P6/P7/P8/P9/P12` ตาม plan; policy/model/activation approvals ยังเป็น gate แยก
- Provider wait evidence: [plan](reports/runner-teremetry-wait-gate-plan-revision-2026-09-08.md), [handoff](reports/runner-teremetry-polling-contract-handoff-2026-09-08.md), [impact](reports/runner-teremetry-polling-impact-2026-09-08.md)

## Evidence pointers

- Core foundation: [Phase 1 T06 closeout](reports/phase-1-t06-invariant-evidence-registry.md); Phase 0/T01–T05 reports remain historical evidence under `reports/`
- P3 provider-independent leaves: [CAS](reports/phase-3-t01-content-addressed-object-store.md) 12/12 PASS; [artifact safety](reports/phase-3-t02-artifact-safety-filter.md) 12/12 PASS
- Judge J1: [reconciliation](reports/judge-source-reconciliation.md), [compiler](reports/judge-j1-t02-constitution-compiler.md), [release/drift](reports/judge-j1-t04-source-drift-detector.md); J3: [map](reports/judge-coverage-map.md), [runtime](judges/high_council/runtime.py), [pairwise](judges/high_council/pairwise.py), T04 [package review](judges/high_council/package_review.py)+[tests](tests/test_judge_high_council_package_review.py) 18/18; deps 101/101; full 268/268; diagnostics 0
- J5-T05 evidence: [tests](tests/test_label_verification.py) + [manifest](tests/fixtures/judge_verification/perturbation_manifest.v1.json) — targeted 63/63 PASS; diagnostics 0; fixture mechanics only
- J5-T02: [runtime](judges/calibration/corpus.py), [tests](tests/test_calibration_corpus.py), [report](reports/judge-j5-t02-calibration-corpus.md) — deps+T02 52/52; diagnostics 0; `NOT_CERTIFIED`
- J5-T07: [vault](judges/vault/store.py), [datasets](judges/datasets/manifest.py), [tests](tests/test_judge_evidence_vault.py), [report](reports/judge-j5-t07-judge-owned-evidence-vault.md) — 10/10; deps+T07 47/47; full 191/191; diagnostics 0; `NOT_CERTIFIED`
- J5-T00: [report](reports/judge-certification-policy.md) — 12/12; deps 47/47; T00 closeout full 203/203; diagnostics 0; hash `41db7ba7...16da33c7`; unapproved / `NOT_CERTIFIED`
- J5-T06: [audit](judges/audit/core.py), [metrics](judges/metrics/audit.py), [tests](tests/test_judge_human_audit.py) — targeted 21/21; deps+T06 85/85; full 224/224; diagnostics 0; mechanics only, no real human audit/renewal evidence
- Company News source snapshot 11/11 hashes match; native S06 hash `b1156af8...91eae3`; protected Production/pipeline/Teremetry/Judge-source paths unchanged
- `python -m skillforge docs check` ยัง NOT_IMPLEMENTED; ใช้ routing + manual Document Contract review; Teremetry 953/953 เป็น provider-side evidence

## Document handoff

- Canonical docs: `SF-DESIGN@0.5.0`, `SF-JUDGE-DESIGN@0.4.0`, `SF-PLAN@0.5.2`, `SF-CURRENT-STATE@0.5.20`; Judge 3 task part `SF-PLAN-JUDGE-03@0.4.0`; Judge 5 task part `SF-PLAN-JUDGE-05@0.7.0`
- Phase 1/P3 slice/Gate J1 plus J3 through T04 and J5 through T06 deterministic mechanics complete in recorded scopes; actual T06 human audit/renewal, Company News certification/activation และ model evaluation ยังไม่เกิด
- Docs: standalone routing PASS; `python -m skillforge docs check` และ generated docs ยัง NOT_IMPLEMENTED; manual Document Contract closeout ใช้ตาม task
- Next Core = `SF-P2-T00 = WAITING_PROVIDER`; ไม่มี Core leaf ที่อนุญาตให้ข้าม Provider Gate
- Next Judge = NONE_READY; first blocked successor `SF-J4-T01` needs lineage/capsule + J2/J3 locked evidence; `SF-J5-T06` remains `BLOCKED_OWNER_HUMAN_POLICY` and J5-T03/T04 remain NOT READY
- Runtime: CAS/artifact safety/Judge map/Company News blind High Council views+panel aggregation/feedback/verifier/corpus/Judge vault/proposed certification policy/T06 audit+metrics mechanics; no real human audit, capture watcher, active certified Judge, Arena or Production integration
- Generated summaries ยัง NOT_IMPLEMENTED; source snapshots/sealed reports ไม่แก้ย้อนหลัง และ protected Production WIP ไม่ถูก cleanup/revert
