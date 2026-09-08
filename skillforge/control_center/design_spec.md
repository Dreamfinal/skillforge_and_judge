# Skill Forge Control Center — Design Specification

**Depends on:** `SF-DESIGN@0.5.0`, `SF-JUDGE-DESIGN@0.4.0`  
**Document ID:** `SF-CONTROL-CENTER-DESIGN`  
**Status:** Draft for phased implementation  
**Version:** `0.2.1`  
**Updated:** 2026-09-07  
**Parent design:** `../design_spec.md`  
**Implementation plan:** `../plan.md` — Control Center Workstream  

---

## 1. Purpose

Control Center เป็น UX/UI เดียวสำหรับดูและควบคุม Skill Forge โดยรวม Judge Council และ Gladiator Arena ไว้ในระบบเดียว ไม่สร้างแอปกรรมการกับแอปผู้เข้าแข่งขันที่มี registry คนละชุด

ตำแหน่งเป้าหมายของ GUI คือส่วนหนึ่งของ Rex Desktop Bridge แต่ business logic, schemas, manifests, registries และ audit trail อยู่ภายใน `skillforge/**`

```text
Rex Desktop Bridge UI
        ↓
Skill Forge command/service boundary
        ↓
Validated domain operations
        ↓
Versioned manifests, releases and audit events
```

UI ไม่ใช่ source of truth และห้ามแก้ไฟล์โดยตรงโดยข้าม core engine

---

## 2. Design Principles

1. Core Engine และ CLI มาก่อน GUI
2. UI เริ่มจาก read-only ก่อนเปิด write actions
3. Judge Council และ Gladiator Arena ใช้ backend/registry/audit เดียวกัน
4. ทุก action ที่เปลี่ยนสถานะต้อง validate และเขียน audit event
5. Expensive Arena action ต้องแสดง estimate และขอคำสั่งยืนยัน
6. Promote, Rollback, Judge activation และ GC เป็น explicit actions แยก
7. Boss View ต้องง่ายและ blind; Operator View แสดงรายละเอียด; Developer View แสดง diagnostics
8. UI ล่มแล้ว CLI ยังใช้งานระบบได้
9. ไม่มี background learning หรือ auto-promotion จาก UI
10. UI ไม่เปิดให้แก้ permanent Station Skill หรือ QC rules โดยตรง

---

## 3. User Roles

### 3.1 Boss / Editor-in-Chief

ต้องการ:

- Blind A/B review
- คะแนนและเหตุผลที่อ่านง่าย
- จุดแข็ง จุดอ่อน และ publication blockers
- ยืนยันว่าชอบ A/B/สูสี/ไม่ผ่านทั้งคู่
- แก้ attribution เมื่อระบบชี้ผิด
- ระบุ feedback scope
- อนุมัติ Constitution, Judge Release หรือ Champion สำคัญ

ไม่ควรต้องเห็น hash, JSON schema, process logs หรือ internal Candidate ID ก่อนตัดสิน

### 3.2 Operator — คุณTop

ต้องการ:

- Current phase/task
- Capture due และ Arena Packs
- Active/previous Judges และ Champions
- Season builder และ budget
- Match progress, coins, rating และ quality evidence
- Boss review queue
- Promotion/Rollback
- stale documents, warnings และ audit

### 3.3 Developer / Agent

ต้องการ:

- schema validation
- source hashes
- failing fixtures/tests
- missing evidence
- release integrity
- no-production-write audit
- dependency/stale-document report
- reproducible command และ artifact paths

---

## 4. Main Workspaces

```text
Skill Forge Control Center
├── Overview
├── Evidence & Arena Packs
├── Judge Council
├── Gladiator Arena
├── Seasons & Matches
├── Boss Review
├── Promotion & Rollback
└── Audit, Documents & Current State
```

### 4.1 Overview

แสดงอย่างน้อย:

- Active Phase / Next Task
- subsystem health
- current Champion ต่อสถานี/role
- active Local Judge และ High Council Releases
- Arena Packs พร้อมใช้
- Capture due
- open Boss reviews
- last Season result
- critical warnings และ stale contracts

### 4.2 Evidence & Arena Packs

- capture session / trusted boundary / missed-window / evidence-loss status
- Capsule/Pack lifecycle
- case composition และ coverage
- fail/borderline/clean/exceptional balance
- disk estimate และ object deduplication
- annotation freshness
- seal/verify status

### 4.3 Judge Council

- Local Judges 01–09
- High Council
- Judge health
- calibration inbox
- Constitution/Calibration/Runner versions
- active/previous/outdated releases
- attribution reports
- Judge Arena เมื่อพร้อม

### 4.4 Gladiator Arena

- Champion board
- Challenger roster
- parent lineage
- mutation hypothesis/diff
- coins/rating/matches
- critical failures
- target defect และ subgroup performance

### 4.5 Seasons & Matches

- Season builder
- selected Arena Packs/splits
- frozen runtime/Judge Releases
- estimated executions/tokens/time/cost
- qualifier/league/title-match progress
- partial result และ budget stop

### 4.6 Boss Review

Blind review แสดง Output A/B โดยไม่เผย Candidate identity พร้อม:

```text
ชอบ A
ชอบ B
สูสี
ไม่ผ่านทั้งคู่
ระบบระบุต้นเหตุผิด
```

Feedback scope:

```text
เฉพาะเคสนี้ (ค่าเริ่มต้น)
ใช้เป็น Calibration candidate
เสนอเป็น Policy candidate
Attribution correction
```

### 4.6.1 Independent audit and assisted review

ใช้ canonical SF-JUDGE-024–028 ใน [Judge design section 21](../judges/design_spec.md#evidence-led-judge)
แสดง random audit กับ risk/escalation queue แยก พร้อม coverage/completed/pending; ผู้ตรวจเห็น output และ admissible evidence ก่อน AI verdict/rationale แล้ว lock verdict/abstention ก่อนเปิด AI suggestion
AI ช่วยเตรียม evidence/form ได้; การยืนยัน/แก้ใน second pass ต้อง explicit และมี provenance ไม่แปลง ai_proposed เป็น owner_confirmed จากการเปิดหน้า
Health view แสดง verified error/uncertainty แยกจาก score/coins/clicks, real/synthetic coverage, certificate scope/expiry, review time และ backlog; lack of evidence แสดง pending/unavailable ไม่ตีเป็น zero errors
Audit selection/verification/rate calculation อยู่ backend J5; CLI ทำงานได้ก่อน GUI และ UI ไม่มีสิทธิ์ลด audit/ขยาย scope/activate release เอง

### 4.7 Promotion & Rollback

แสดง gate checklist:

- local hard gates
- local quality delta
- downstream escape
- High Council
- regression/hall of failure
- reliability
- cost/time
- mutation budget
- Judge/runtime hashes
- rollback target
- owner approval

ปุ่ม `Promote`, `Keep Incumbent`, `Hold`, `Reject`, `Rollback` ต้องเป็นคนละ action

### 4.8 Audit, Documents & Current State

- audit event timeline
- active document/release versions
- stale dependency warnings
- docs-check result
- current state pointer
- protected-path audit
- reproducibility manifest

---

## 5. Backend Boundary

Control Center เรียกเฉพาะ domain commands/API ที่ core engine เปิดให้ ไม่ใช้ arbitrary file editor

กลุ่ม action เป้าหมาย:

```text
capture.status
capture.run
arena_pack.list / verify
judge.list / compare / activate / rollback
calibration.add / classify
season.plan / estimate / start / stop
match.inspect
boss_review.submit
champion.promote / rollback
system.docs_check
system.audit
```

ทุก write action ต้อง:

1. validate request และ authority
2. ตรวจ current version / optimistic concurrency
3. สร้าง temp transaction
4. เขียน manifest/registry/audit อย่าง atomic
5. rebuild generated read models
6. รัน integrity/docs checks
7. commit หรือ rollback ทั้ง transaction

---

## 6. Read-only First Rollout

### Stage A — Core/CLI only

ไม่มี GUI จน schema, commands, registries และ state machines มี tests

### Stage B — Read-only Control Center

ดู Overview, Judges, Champions, Packs, Seasons, Reports และ Warnings ได้ แต่เปลี่ยนสถานะไม่ได้

### Stage C — Boss Review

เปิด blind A/B, feedback และ approval actions ผ่าน audited commands

### Stage D — Arena Operations

เปิด Season Builder, budget approval, start/stop และ match inspection

### Stage E — Release Operations

เปิด Judge activation, Champion Promote/Rollback และ GC โดยมี dry-run/confirmation

### Stage F — Judge Arena

เปิดเมื่อ verified reference labels, independent audit และ scoped Judge benchmark พร้อมตาม SF-JUDGE-025–028; human adjudication ยังจำเป็นต่อขอบเขตที่ deterministic proof ไม่ครอบคลุม

---

## 7. MVP UI

Pilot Station 06 ต้องการเพียง 4 หน้า:

1. `Overview` — phase, champion, judge, packs, warnings
2. `Season` — candidates, budget, frozen judge, progress
3. `Boss Review` — blind A/B และ feedback scope
4. `Promotion` — gate evidence และ explicit decision

Coins/animations/bracket visualization เป็น enhancement หลัง logic ถูกต้อง ไม่ควรบัง hard gate หรือ evidence

---

## 8. State and Data Consistency

- UI อ่าน generated read models หรือ core query API
- active pointers มาจาก registry เดียว
- Judge/Champion/Season ทุกชิ้นแสดง ID + version + status
- action ต้องปฏิเสธ stale screen เมื่อ underlying version เปลี่ยน
- ห้ามแก้คะแนนหรือ artifact ของ Season ที่ seal แล้ว
- feedback ใหม่เป็น append-only annotation
- historical screens แสดง rules/releases ที่ใช้จริงในเวลานั้น ไม่แสดงเฉพาะรุ่นปัจจุบัน

---

### 8.1 Reviewed Judge/Arena presentation contract

Reviewed with SF-DESIGN@0.5.0 and SF-JUDGE-DESIGN@0.4.0.
Read models ต้องแสดง raw/final score, score cap, publication blocker, relative regression, execution error และ match outcome แยกกันตาม canonical Judge contract
แสดง certification scope/coverage และ INSUFFICIENT_EVIDENCE/OUT_OF_SCOPE โดยไม่ทำให้ดูเป็น FAIL ของ Candidate
Coin movement มาจาก sealed comparator events; UI ไม่คำนวณหรือแก้ coin โดยตรง และแสดง compensating appeal events
Receipt/split/Golden exposure warnings มาจาก Core; read-only view ไม่เปิด hidden labels ให้ role ที่ไม่มีสิทธิ์
ข้อกำหนดนี้เป็น design-only; ไม่มี UI/runtime ถูกเปิดใน revision นี้

---

## 9. Safety and Approval

ต้องยืนยันเพิ่มสำหรับ:

- Arena ที่เกิน budget threshold
- Judge/Champion activation
- rollback
- GC execute
- source/constitution migration
- action ที่ต้องแตะ `pipeline/run.py`

Control Center ห้าม:

- เปิด Arena ตาม schedule เอง
- Promote จากผล Match อัตโนมัติ
- เปลี่ยน feedback เป็น policy โดย default
- รัน production factory เพื่อหา test data
- เขียนสถานี 01–09
- แสดง Candidate identity ให้บอสก่อน blind verdict ถูก lock

---

## 10. Rex Desktop Bridge Integration

Frontend adapter ใน Rex Desktop Bridge มีหน้าที่:

- render read models
- ส่ง validated command request
- แสดง progress/log summary
- เปิด artifact/report ที่ระบบอนุญาต
- แสดง confirmation และ owner decision

ห้ามย้าย Skill Forge domain logic ไปไว้ใน UI project และห้ามให้ GUI เป็น registry สำรอง

หาก GUI unavailable:

```text
CLI + manifests + reports ต้องทำงานได้ครบ
```

---

## 11. Human-readable Reports

Control Center ใช้รายงานสองระดับ:

- Executive: outcome, quality, cost, time, confidence, decision needed
- Engineering: IDs, hashes, gates, evidence, diffs, warnings, commands

บอสไม่ควรต้องอ่าน Engineering Report เพื่อทำ A/B preference ส่วน Operator ต้องเข้าถึงหลักฐานเต็มก่อน Promote

---

## 12. Testing

อย่างน้อยต้องมี:

- UI cannot bypass core validation
- stale version blocks mutation
- blind identity is not exposed
- Arena action cannot auto-promote
- Boss feedback defaults to case-specific
- transaction failure leaves registries unchanged
- read-only mode performs no writes
- CLI and UI produce equivalent domain event
- protected production paths unchanged
- audit event exists for every mutation

---

## 13. Rule IDs

- `SF-CTRL-001` — Control Center เป็น UI เดียวสำหรับ Judges และ Gladiators
- `SF-CTRL-002` — UI ไม่ใช่ source of truth
- `SF-CTRL-003` — Core Engine และ CLI มาก่อน GUI
- `SF-CTRL-004` — เปิด read-only ก่อน write actions
- `SF-CTRL-005` — ทุก mutation ผ่าน validated audited domain command
- `SF-CTRL-006` — Boss Review เป็น blind จน verdict ถูก lock
- `SF-CTRL-007` — Feedback ค่าเริ่มต้นเป็น case-specific
- `SF-CTRL-008` — Expensive/irreversible actions ต้อง estimate, dry-run หรือ explicit confirmation
- `SF-CTRL-009` — GUI ล่มแล้ว CLI ต้องทำงานต่อได้
- `SF-CTRL-010` — Rex Desktop Bridge เป็น frontend adapter ไม่ถือ domain logic หรือ registry
