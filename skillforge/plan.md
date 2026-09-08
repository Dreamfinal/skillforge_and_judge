# Skill Forge — Development Plan

**Document ID:** `SF-PLAN`  
**Version:** `0.5.2`  
**Updated:** 2026-09-08  
**Status:** Active implementation plan — indexed parts

แผนนี้เป็นสารบัญและลำดับงาน รายละเอียด Task/Gate อยู่แห่งเดียวในไฟล์ที่ลิงก์ด้านล่าง สถานะจริงและ Next Task อยู่ใน [current_state](current_state.md)

<a id="worker-resume"></a>
## Worker resume

คำสั่งเดิม “Rex โหลดสถานะ Skillforge แล้วทำ Next Task ที่ dependency พร้อม” ใช้ได้ตามเส้นทางนี้:

1. อ่าน root AGENTS/CURRENT_STATE → [AGENTS](AGENTS.md#context-budget) → [current_state](current_state.md)
2. อ่านสารบัญนี้และลำดับงานด้านล่าง เปิด `Next Task File` ที่ state ระบุเพียงไฟล์เดียว; Judge ใช้ `Next Judge Task File` เมื่อรับงาน Judge
3. อ่าน Read/Input ของเฟส, Task ปัจจุบัน และ Gate; อ่าน design/contract เฉพาะ sections ที่ระบุ
4. ตรวจ dependency จาก verified checkpoint และผลส่งมอบจริงก่อน; ไม่โหลดแผน Phase เก่าหรือ reports ทั้งโฟลเดอร์เพื่อไล่ความพร้อม หากหลักฐานไม่พอเปิดเฉพาะ Task/report ที่เกี่ยวข้องแล้วบันทึก blocker ตามจริง
5. ทำตาม [กติกาและเกณฑ์ร่วม](plan/reference.md#shared-rules) เฉพาะหัวข้อที่ใช้; ห้ามข้าม acceptance หรือเพิ่มสิทธิ์จากการอ่าน dependency
6. ปิด Task ด้วยผลตรวจจริง แล้วแทนที่ snapshot ใน current_state: Next Task ID + Next Task File, pending gates, blocker และ evidence pointer; log ราย Task อยู่รายงาน ห้าม append ประวัติสะสมใน state
7. รัน `python -B skillforge/docs/check_plan_routing.py` จาก project root ก่อนปิดทุก Task ที่แก้แผน/สถานะ/ทางรับงาน; ตัวตรวจนี้เป็น documentation check ไม่ใช่ runtime หรือ readiness certification

**อ่านแบบจำกัดขอบเขต:** ห้ามโหลด `plan/*.md` ทุกไฟล์, reference ทั้งฉบับ หรือ phase เก่าทั้งชุดเป็นค่าเริ่มต้น ไฟล์ design ใช้ค้นหัวข้อแล้วอ่านช่วงที่เกี่ยวข้อง การพบ prerequisite ไม่ใช่คำสั่งให้อ่าน prerequisite ย้อนขึ้นไปทุกชั้น

**Architecture revision 2026-09-07:** deterministic capture อาจเปิดค้างได้โดยเก็บเข้า retention domain ของ Skillforge เองและไม่สร้าง dependency ให้ Production/Station 10; implementation อยู่ P2 ledger + P3 receipts/watcher. Judge ใช้ Judge-owned Evidence Vault ตาม Judge section 22 / J5-T07. Learning/Arena/Judge evaluation/activation ยังคง explicit ตามกฎเดิม.

## Task → file

| Task prefix | รายละเอียดและ Gate |
|---|---|
| `SF-P0-*` | [Phase 0 — Contract Freeze](plan/phase-00.md) |
| `SF-P1-*` | [Phase 1 — Module Skeleton & Schemas](plan/phase-01.md) |
| `SF-P2-*` | [Phase 2 — Run Identity & Capture Ledger](plan/phase-02.md) |
| `SF-P3-*` | [Phase 3 — Object Store & Evidence Capsule](plan/phase-03.md) |
| `SF-P4-*` | [Phase 4 — Arena Pack Curator](plan/phase-04.md) |
| `SF-P5-*` | [Phase 5 — Station 06 Capture Adapter](plan/phase-05.md) |
| `SF-P6-*` | [Phase 6 — Replay Sandbox](plan/phase-06.md) |
| `SF-P7-*` | [Phase 7 — Pilot Judge Council & Quality Scoring](plan/phase-07.md) |
| `SF-P8-*` | [Phase 8 — Candidate Generator & Overlay Compiler](plan/phase-08.md) |
| `SF-P9-*` | [Phase 9 — Gladiator Tournament Engine](plan/phase-09.md) |
| `SF-P10-*` | [Phase 10 — Champion Registry & Promotion](plan/phase-10.md) |
| `SF-P11-*` | [Phase 11 — Root Pipeline Integration](plan/phase-11.md) |
| `SF-P12-*` | [Phase 12 — Pilot Season & Calibration](plan/phase-12.md) |
| `SF-P13-*` | [Phase 13 — Retention, Vaults & Operations](plan/phase-13.md) |
| `SF-P14-SXX-*` | [Phase 14 — Multi-Station Expansion](plan/phase-14.md) |
| `SF-J0-*` | [SF-J0 — Judge Contract Freeze](plan/judge-00.md) |
| `SF-J1-*` | [SF-J1 — Constitution and Release Registry](plan/judge-01.md) |
| `SF-J2-*` | [SF-J2 — Local Station Chambers](plan/judge-02.md) |
| `SF-J3-*` | [SF-J3 — High Council Runtime](plan/judge-03.md) |
| `SF-J4-*` | [SF-J4 — Attribution Tribunal](plan/judge-04.md) |
| `SF-J5-*` | [SF-J5 — Calibration and Certification](plan/judge-05.md) |
| `SF-J6-*` | [SF-J6 — Producer Tournament Integration](plan/judge-06.md) |
| `SF-J7-*` | [SF-J7 — Judge Arena (Deferred)](plan/judge-07.md) |
| `SF-C0-*` | [SF-C0 — Domain Query and Action Contracts](plan/control-00.md) |
| `SF-C1-*` | [SF-C1 — Read Models and CLI Parity](plan/control-01.md) |
| `SF-C2-*` | [SF-C2 — Read-only Control Center MVP](plan/control-02.md) |
| `SF-C3-*` | [SF-C3 — Boss Review UX](plan/control-03.md) |
| `SF-C4-*` | [SF-C4 — Arena Operations UX](plan/control-04.md) |
| `SF-C5-*` | [SF-C5 — Release Operations UX](plan/control-05.md) |
| `SF-D0-*` | [SF-D0 — Metadata and Ownership](plan/docs-00.md) |
| `SF-D1-*` | [SF-D1 — Docs Impact, Build and Check](plan/docs-01.md) |
| `SF-D2-*` | [SF-D2 — Human and Executive Documentation](plan/docs-02.md) |

SXX เป็น template สำหรับสถานีที่เลือก ไม่ใช่สถานะงานที่พร้อมแล้ว

## 5. Dependency Graph

```text
P0 COMPLETE → P1 skeleton/schema (ดู Next Task ใน current_state)
Runner/Teremetry successor Provider Gate (§11.2) → SF-P2-T00 ingest → P2 ledger
P1 → P2 capture ledger → P3 CAS/safety/receipts → P3-T06 passive watcher → P3 capsule + P5 real payload adapter → P4 readiness/splits
P4/P5 → P6 enforced replay → P7 Local scoring
J1-T00 source mapping → J1 compiler/release → J2 Local runner
J3-T00 scope → J3 bounded High Council → J4 attribution
J1/P1 → J5-T01/T05 verified labels → J5-T02 corpus → J5-T07 Judge vault → J5-T00 policy → J5-T06 audit → J5-T03 metrics → J5-T04 certification
P7/P8 → P12-T00 one-case mechanics → P9-T00 policy + P9 coins/tournament
P9 + scoped J5/J6 → P12 offline Season/recommendation
P12 → P10 registry/guards → P11 integration + T06 role proof → explicit activate → P12-T08 confirmation
P13 operations / C read-only UI when core ready → full v1 → P14 expansion
```

Source mapping, schemas และ mocked isolation tests ทำได้ก่อน live exporter; real Capsule gate ต้อง validated provider output + consumer integration
SF-P7-T09 เป็น consumer ของ J5 certificate ไม่เป็น prerequisite ของ J5
Phase 12 offline gate ไม่ต้อง P10/P11/UI; P12-T07/T08 tracked เป็น pending production branch แยก
Same ownership rules apply across slices; phase exit บันทึก partial task gates ห้าม mark full complete ล่วงหน้า

---

### 5.1 Cross-phase checkpoint register

| Checkpoint | Required tasks/evidence | Worker may start next |
|---|---|---|
| Provider successor gate | Runner/Teremetry versioned successor contract + provider-owned sequential/polling golden fixtures + SF-P2-T00 consumer checks | P2 ledger/closure + bound receipts/capture; provider-independent CAS/Judge runway ใช้ §11.1 |
| Real capsule | provider successor end-to-end export/fixture release + SF-P3-T03/T05 + SF-P5-T01–T07 | SF-P4 readiness/sampler/seal; no full-phase cycle |
| Replay mechanics | P4 sealed pack + P6 runner/materializer/role receipts | P7 scoring; no production integration required |
| Judge ready | J2/J3 in-scope runner + J5-T05 proof labels/T02 corpus/T07 sealed Judge vault/T00 approved policy/T06 audit/T03 metrics/T04 certificate | P7-T09 certificate integration; live Title Match allowed only in scope |
| Match ready | P8 immutable candidate + P9-T00 approved policy + P9 fixture gates | P12 offline Season with coins |
| Offline recommendation | P12-T01–T06 + J6-T04 valid evidence | P10/P11 integration; P12-T07/T08 remain NOT_STARTED |
| Activation ready | P10 guards + P11-T06 actual role parity + explicit approval | P12-T07 then fresh-production confirmation P12-T08 |

P12 offline checkpoint COMPLETE ไม่เท่ากับ full Phase 12 COMPLETE; current_state ต้องระบุ pending activation branch
P10/P11 build/test gates ใช้ isolated registry/fixtures ได้โดยไม่ live-promote; activation ใช้ real evidence ตาม task ไม่ปิดด้วย mocks

## 11. ลำดับงานและ Runner/Teremetry wait gate

<a id="runner-teremetry-wait-gate"></a>
### 11.1 Provider-independent runway — ทำต่อได้ก่อน polling contract ใหม่

เส้นนี้มีไว้ให้ session อื่นทำงานต่อได้จนถึงจุดที่ต้องใช้ contract จาก Runner/Teremetry จริง ห้ามใช้ legacy sequential fixture ปิด acceptance ของ polling architecture และห้ามเดา wire field/schema เอง

**Core trunk — ทำแบบ serialized ตาม dependency:**

1. `SF-P1-T04` — append-only JSONL helpers
2. `SF-P1-T05` — cache boundary
3. `SF-P1-T06` — invariant evidence registry แล้วปิด Gate Phase 1
4. `SF-P3-T01` — content-addressed object store
5. `SF-P3-T02` — artifact safety filter
6. **STOP Core ที่ `SF-P2-T00`** จน Provider Gate ด้านล่างผ่าน; `SF-P3-T00` full acceptance, capture ledger/watcher, Capsule binding และ Station 06 adapter ห้ามข้าม gate นี้เพราะต้องใช้ canonical provider identity/event semantics

`SF-P3-T01` และ `SF-P3-T02` เป็น leaf ที่ทำขนานกันได้หลัง Phase 1 gate หาก write scope ไม่ชนกัน; shared state/current_state integration ให้ serialize

**Judge groundwork — เดินขนานได้โดยไม่รอ polling contract:**

1. `SF-J1-T02` — compiler-assisted closeout ของ `SF-J1-T00` แล้วทำ Constitution compiler
2. `SF-J1-T03` → `SF-J1-T04` — Judge Release schema และ source-drift detector
3. `SF-J3-T00` — bounded publication capability map
4. `SF-J5-T01` — Boss feedback schema/inbox
5. เมื่อ dependency พร้อม: `SF-J5-T05` → `SF-J5-T02` → `SF-J5-T07` สำหรับ verified-label mechanics, calibration corpus และ Judge-owned vault ด้วย Skillforge-owned fixtures/bytes
6. `SF-J5-T00` ทำได้ในฐานะ proposed policy เมื่อ prerequisites พร้อม แต่ approval/numerical live use เป็น owner-decision gate แยก ไม่ใช่ Runner/Teremetry gate

งาน Judge ที่ต้องอาศัย real replay/case views, Production evidence หรือ live certification ยังเดินตาม dependency ปกติและห้ามใช้ mock ปิด live acceptance

### 11.2 Runner/Teremetry Provider Gate — จุดที่ต้องรอ

`SF-P2-T00` ห้ามเริ่ม full consumer acceptance/closeout จนมี **versioned successor contract + provider-owned golden fixtures** ที่ยืนยันอย่างน้อย:

- runner session / batch / job / stage-attempt relationship กับ canonical identity
- durable event ID, duplicate/replay/order/gap/missing semantics และ restart recovery
- canonical binding สำหรับ Station 09 join ตาม job + market/locale + revision/attempt
- QC/completion semantics ที่แยก output-exists ออกจาก PASS
- elapsed / active / waiting time semantics และ execution mode/test-condition provenance
- sequential compatibility fixture และ polling/concurrent fixture ภายใต้ contract version ที่ประกาศ

Provider Gate ไม่ผ่าน = งาน `SF-P2-T00` และ downstream ที่ต้อง canonical binding เป็น `WAITING_PROVIDER`; งาน provider-independent ใน 11.1 ยังทำต่อได้

### 11.3 หลัง Provider Gate ผ่าน — resume order

1. `SF-P2-T00` validated ingestion + sequential/polling compatibility
2. `SF-P2-T01` → `SF-P2-T02` → `SF-P2-T03/T04` สำหรับ closed-run resolver, ledger, eligibility และ status CLI
3. `SF-P3-T00` receipts/loss ledger → `SF-P3-T06` passive watcher → `SF-P3-T03–T05` Capsule builder/policy/verifier
4. `SF-P5-T01–T07` Station 06 normalized adapter/backfill
5. `SF-P4-T01` → `SF-P4-T00` → sampler/views/seal
6. `SF-P6` replay → `SF-P7` Local scoring/Judge integration → `SF-P8` candidates
7. `SF-P9-T00` approved match policy → tournament/coins → `SF-P12` offline Season/recommendation
8. Recommendation สำเร็จจึงเดิน `SF-P10–P11` activation guards/role propagation; external path approval และ explicit activate ยังคงเป็น gate แยก

C0/C1/read-only UI หรือ fixture-only Judge work ทำขนานได้เมื่อ dependency พร้อม แต่ต้องไม่แซง trunk state หรือเปิด expensive/live action เอง

ใช้ Task dependency ไม่เดินตามเลข Phase อย่างเดียว และอัปเดต current_state ทุก checkpoint; เมื่อถึง `WAITING_PROVIDER` ให้หยุดเฉพาะ lane ที่ติด provider ไม่ตีความว่าโครงการทั้งหมดต้องหยุด

---

## เอกสารร่วม — เปิดตามงาน

[Reference](plan/reference.md#shared-rules) เก็บกติกาเดิม, test strategy, MVP/full gates, ownership, risk register และ handoff/exit templates; ใช้ค้นหัวข้อเฉพาะงาน ข้อกำหนด revision อยู่ [ดัชนีประเด็น](plan/reference.md#revision-requirements)
