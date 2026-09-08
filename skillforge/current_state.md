# Skill Forge — Current State

**Document ID:** `SF-CURRENT-STATE`  
**Version:** `0.5.7`  
**อัปเดต:** 2026-09-09  
**Depends on:** `SF-PLAN@0.5.2`

## Core checkpoint

- Completed Phase: Phase 0 — COMPLETE; Phase 1 — COMPLETE (`SF-P1-T01`–`SF-P1-T06`)
- Active Phase: Phase 3 provider-independent slice COMPLETE เฉพาะ `SF-P3-T01/T02`; Phase 2 provider-bound ingestion ยังไม่เริ่มและ Phase 3 full gate ยังไม่ COMPLETE
- Status: WAITING_PROVIDER — P3-T01/T02 12/12 each; full suite 224/224; CLI/routing PASS
- Invariant registry: 92 active IDs = `PASS 14 / PARTIAL 41 / NOT_IMPLEMENTED 37`
- Next Task: SF-P2-T00
- Next Task File: [P2-T00 provider contract consumer](plan/phase-02.md#sf-p2-t00)
- Core stop reached: ห้ามเริ่ม ledger/receipts/watcher/Capsule binding หรือ S06 normalized adapter จน Runner/Teremetry successor contract + provider-owned golden fixtures ผ่าน Provider Gate

อ่าน [Worker resume](plan.md#worker-resume) → Next Task File พร้อม Read/Input/Gate; Phase 0/1 ไม่ต้องทำใหม่

## Judge checkpoint

- Source import/hash: COMPLETE เฉพาะ immutable snapshot ของ SF-J1-T01; manifest recheck ล่าสุด 11/11 hashes match
- `SF-J1-T00`, `SF-J1-T02`, `SF-J1-T03`, `SF-J1-T04`: COMPLETE
- Gate J1: COMPLETE ระดับ deterministic mechanics — T02 totals/IDs/gates valid, T03 sealed release immutable, T04 source-drift + verified active-pointer mechanics ผ่าน; ไม่มี real Judge activation/certification ถูกสร้าง
- T04 targeted 22/22 PASS; compiler regression 20/20 PASS; changed/missing/unreadable/incomplete source fail closed เป็น `OUTDATED`, new Producer Season ถูก block และ sealed bytes/hash ไม่เปลี่ยน
- `SF-J3-T00`: COMPLETE — capability/source map targeted 15/15 PASS; article scope source-backed, image/package gaps explicit, no invented visual weights, no activation/certification
- `SF-J5-T01`: COMPLETE — Boss feedback runtime defaults omitted scope to `case_specific`, locks independent verdict/abstention before AI reveal, preserves `ai_proposed` provenance until explicit owner confirmation, and appends immutable case versions
- `SF-J5-T05`: COMPLETE — `sf-j5-t05.v1` exact-source verifier, append-only label/verification histories และ perturbation manifest; fixture coverage `real=0/synthetic=5`; targeted 63/63 PASS; no live/certification claim
- `SF-J5-T02`: COMPLETE — deterministic calibration corpus with `story_family`/exposure guards, hidden isolation and append-only invalidation; deps+T02 52/52 PASS; `NOT_CERTIFIED`
- `SF-J5-T07`: COMPLETE — Judge-owned CAS + immutable receipts/sealed manifests; targeted 10/10, dependency+T07 47/47, full 191/191 PASS; retention/source-loss guards pass; fixture-only / `NOT_CERTIFIED`
- `SF-J5-T00`: COMPLETE (proposed policy) — `41db7ba7...16da33c7`; 12/12, deps 47/47; unapproved/inactive / `NOT_CERTIFIED`
- `SF-J5-T06`: deterministic mechanics COMPLETE — stratified random/risk queues, frozen seed/strata/inclusion probabilities, selected/completed/pending/skipped ledger, unavailable-safe rate/workload, drift/renewal evidence and CLI; targeted 21/21, deps+T06 85/85, full 224/224 PASS; no real human audit and no live renewal evidence
- Next Judge Task: SF-J5-T06
- Next Judge Task File: [J5-T06 audit/renewal](plan/judge-05.md#sf-j5-t06) — `BLOCKED_OWNER_HUMAN_POLICY` for actual audit/renewal; do not advance to T03 until this gate passes
- Evidence: [T00](reports/judge-certification-policy.md), [T07](reports/judge-j5-t07-judge-owned-evidence-vault.md), [T02](reports/judge-j5-t02-calibration-corpus.md), [T05](judges/verification/verifier.py), T06 [audit](judges/audit/core.py) + [metrics](judges/metrics/audit.py) + [tests](tests/test_judge_human_audit.py)
- Source: `judges/source/company-news-v1/` immutable 11/11; manifest `f512597e...ac3d412`; native S06 `b1156af8...91eae3`; current Company News proposal ยัง `COMPILED_PROPOSAL_NOT_ACTIVE`
- Pending: A5/B7/standing source-policy approvals, T00 `APPROVED_FROZEN` numeric policy + owner approval reference, actual T06 human audit/reviewer budget, real certification evidence และ Judge activation; synthetic fixtures = mechanics only

## Evidence ownership revision — 2026-09-07

- Skillforge/Judge evidence ที่ receipt สำเร็จต้องอยู่ใน retention domain ของตัวเอง; source หายก่อน receipt = missing/`EVIDENCE_LOST` ตามจริง ห้าม reconstruct จาก final artifact
- T07 Judge vault mechanics COMPLETE; ยังไม่มี active certificate/Judge Release และ T06 actual human audit ยัง pending

## Dependencies และ owner decisions

- `SF-P2-T00` ยัง `WAITING_PROVIDER`: polling Runner/Teremetry successor ยังไม่มี versioned contract + provider-owned fixtures; ห้ามเดา wire fields และใช้ legacy sequential ได้เฉพาะ compatibility ตาม [exchange contract](../teremetry/docs/skillforge-export-contract.md)
- หลัง ledger + CAS/receipts พร้อม ให้ทำ `SF-P3-T06` passive capture watcher; watcher ไม่แก้ `pipeline/run.py`, ไม่ต้องให้ Production/Station 10 รอ และไม่เปิด Learning/Arena เอง
- SF-C0-T01 เริ่มเมื่อ Core identifiers/schema พร้อมตาม contract; read-only UI และ write actions มี gate แยก
- Mapping/certification/match-policy approvals block เฉพาะ live use ที่เกี่ยวข้อง; proposal/mock tests ไม่ใช่ approval หรือ accuracy certification
- T06 actual audit unblock ต้องมี: owner-approved T00 policy/version สถานะ `APPROVED_FROZEN` + approval reference; frozen in-scope population frame/immutable judgments; authorized human reviewer input; owner-approved audit profile/cases/run cycle/human-review budget และ acceptance ตาม frozen quota/missingness/risk/drift rules. Human audit mechanics ไม่ต้องใช้ model; model evaluation ยังเป็น approval/budget แยก
- Model execution/Arena/Replay จริงต้องมีคำสั่งและ budget; Activate Judge/Champion, Promote/Rollback ต้องเป็นคำสั่งแยก
- `pipeline/run.py` ยังไม่มี path approval; แก้ได้เฉพาะ SF-P11-T03 หลัง prerequisite และ explicit approval
- Offline recommendation กับ production activation แยก checkpoint; ห้ามปิด full Phase จาก early slice

## Runner/Teremetry polling execution runway — 2026-09-08

- Canonical route: [SF-PLAN §11 Runner/Teremetry wait gate](plan.md#runner-teremetry-wait-gate); session อื่นต้องเดินตาม Task dependency และหยุดเฉพาะ lane ที่ติด provider
- Core before wait: `SF-P1-T04 → SF-P1-T05 → SF-P1-T06 → SF-P3-T01/P3-T02` COMPLETE; ตอนนี้ `SF-P2-T00 = WAITING_PROVIDER` และห้ามข้ามไป full receipt/ledger/watcher/Capsule binding หรือ S06 normalized adapter
- Judge before wait: `J1-T02→J1-T04 → J3-T00 → J5-T01/T05/T02/T07/T00` COMPLETE in recorded scopes; `J5-T06` deterministic mechanics COMPLETE, actual audit = `BLOCKED_OWNER_HUMAN_POLICY`; T03 ยังไม่ READY
- Provider Gate ต้องมี successor versioned contract + provider-owned golden fixtures สำหรับ runner session/batch/job/stage attempt, durable event/gap/restart, 09 join identity, QC/completion, timing และ execution mode; legacy sequential fixture ใช้ได้เฉพาะ compatibility ไม่ใช่ polling acceptance
- หลัง gate: `P2-T00 → P2 ledger/eligibility → P3 receipts/watcher/Capsule → P5 S06 adapter → P4 curation → P6/P7/P8/P9/P12` ตาม plan; policy/model/activation approvals ยังเป็น gate แยก
- Provider wait evidence: [plan](reports/runner-teremetry-wait-gate-plan-revision-2026-09-08.md), [handoff](reports/runner-teremetry-polling-contract-handoff-2026-09-08.md), [impact](reports/runner-teremetry-polling-impact-2026-09-08.md)

## Evidence pointers

- Core foundation: [Phase 1 T06 closeout](reports/phase-1-t06-invariant-evidence-registry.md); Phase 0/T01–T05 reports remain historical evidence under `reports/`
- P3 provider-independent leaves: [CAS](reports/phase-3-t01-content-addressed-object-store.md) 12/12 PASS; [artifact safety](reports/phase-3-t02-artifact-safety-filter.md) 12/12 PASS
- Judge J1 mechanics: [reconciliation](reports/judge-source-reconciliation.md), [compiler](reports/judge-j1-t02-constitution-compiler.md), [release/drift](reports/judge-j1-t04-source-drift-detector.md); J3 [capability map](reports/judge-coverage-map.md) 15/15 PASS
- J5-T05 evidence: [tests](tests/test_label_verification.py) + [manifest](tests/fixtures/judge_verification/perturbation_manifest.v1.json) — targeted 63/63 PASS; diagnostics 0; fixture mechanics only
- J5-T02: [runtime](judges/calibration/corpus.py), [tests](tests/test_calibration_corpus.py), [report](reports/judge-j5-t02-calibration-corpus.md) — deps+T02 52/52; diagnostics 0; `NOT_CERTIFIED`
- J5-T07: [vault](judges/vault/store.py), [datasets](judges/datasets/manifest.py), [tests](tests/test_judge_evidence_vault.py), [report](reports/judge-j5-t07-judge-owned-evidence-vault.md) — 10/10; deps+T07 47/47; full 191/191; diagnostics 0; `NOT_CERTIFIED`
- J5-T00: [report](reports/judge-certification-policy.md) — 12/12; deps 47/47; T00 closeout full 203/203; diagnostics 0; hash `41db7ba7...16da33c7`; unapproved / `NOT_CERTIFIED`
- J5-T06: [audit](judges/audit/core.py), [metrics](judges/metrics/audit.py), [tests](tests/test_judge_human_audit.py) — targeted 21/21; deps+T06 85/85; full 224/224; diagnostics 0; mechanics only, no real human audit/renewal evidence
- Company News source snapshot 11/11 hashes match; native S06 hash `b1156af8...91eae3`; protected Production/pipeline/Teremetry/Judge-source paths unchanged
- `python -m skillforge docs check` ยัง NOT_IMPLEMENTED; ใช้ routing + manual Document Contract review; Teremetry 953/953 เป็น provider-side evidence

## Document handoff

- Canonical docs: `SF-DESIGN@0.5.0`, `SF-JUDGE-DESIGN@0.4.0`, `SF-PLAN@0.5.2`, `SF-CURRENT-STATE@0.5.7`; Judge 5 task part `SF-PLAN-JUDGE-05@0.7.0`
- J5-T00: COMPLETE proposal; 12/12; deps 47/47; historical full 203/203; hash `41db7ba7...16da33c7`; unapproved / `NOT_CERTIFIED`; T05 `real=0/synthetic=5`
- Phase 1/P3 slice/Gate J1/J3/J5 through T06 deterministic mechanics complete in recorded scopes; actual T06 human audit/renewal, Company News certification/activation และ model evaluation ยังไม่เกิด
- `python -m skillforge docs check` ยัง NOT_IMPLEMENTED (exit 2/unrecognized); standalone routing PASS; T06 manual Document Contract review = canonical ownership/rule refs/dependency/current pointer/broken links/stale active docs PASS, generated docs unaffected/NOT_IMPLEMENTED
- Next Core = `SF-P2-T00 = WAITING_PROVIDER`; ไม่มี Core leaf ที่อนุญาตให้ข้าม Provider Gate
- Next Judge = `SF-J5-T06`; mechanics COMPLETE; actual audit = `BLOCKED_OWNER_HUMAN_POLICY`; T03 ยังไม่ READY
- Runtime: CAS/artifact safety/Judge map/feedback/verifier/corpus/Judge vault/proposed certification policy/T06 audit+metrics mechanics; no real human audit, capture watcher, active certified Judge, Arena or Production integration
- Generated summaries ยัง NOT_IMPLEMENTED; source snapshots/sealed reports ไม่แก้ย้อนหลัง และ protected Production WIP ไม่ถูก cleanup/revert
