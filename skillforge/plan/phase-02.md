# Phase 2 — Run Identity & Capture Ledger

**Document ID:** `SF-PLAN-PHASE-02`  
**Version:** `0.6.0`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 2

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 9–10, 13, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- Phase 1: ใช้ identifiers/schema/JSONL APIs และ tests ที่เกี่ยวข้อง; SF-P2-T00 ต้องอ่าน ../teremetry/docs/skillforge-export-contract.md เวอร์ชัน successor ที่ provider ประกาศพร้อม provider-owned schema/golden fixture manifest; architecture target หรือ legacy fixture อย่างเดียวไม่พอปิด polling acceptance
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

ระบุว่า Production รอบใดปิดแล้ว รอบใดเป็น retry และเมื่อใดถึงกำหนดสร้าง Capsule

## Tasks

<a id="sf-p2-t00"></a>
### SF-P2-T00 — Implement validated Teremetry export ingestion

**Status:** WAITING_PROVIDER — successor polling contract/fixtures ยังไม่ถูกยืนยัน
**Dependency:** Phase 1 + Runner/Teremetry successor versioned contract + provider-owned schema/golden fixture freeze; legacy sequential contract/fixtures ใช้ได้เฉพาะ backward-compatibility evidence ห้ามใช้ปิด polling acceptance
**Read/Input:** TM-SF-EXPORT-CONTRACT เวอร์ชัน provider ที่ยืนยันแล้ว + provider fixture manifest; contract 0.1.0 ปัจจุบันยังเป็น design-only และห้ามเดา wire fields ของ polling architecture ก่อนมี versioned successor; actual producer CLI ยังรอได้
**Writable files:** skillforge/capture/ingestion.py, schemas/**, tests/test_export_ingestion.py, tests/fixtures/export_consumer/**
**Deliverables:** Consumer-owned fixtures พร้อม provider hash/version; ingest ledger, unbound quarantine, supersedes/as-of handling; event dedup/gap handling เมื่อ provider contract รับรอง durable event semantics; ไม่ import teremetry package
**Acceptance/tests:** valid/invalid version/hash; legacy sequential compatibility; future polling fixture หลัง provider contract freeze; repeated export/event ไม่เพิ่ม attempt/unit ซ้ำ; missing/out-of-order/partial evidence แสดง gap/pending ตามจริง; runner session/batch/job/stage attempt ไม่ถูก conflated; closure fail/drop/WIP, revisions vs attempts, unbound IDs, source race/missing, family aliases; provider-declared 09 join identity ต้องกันข้าม job/market/locale/revision; full exporter→capsule gate หลัง provider successor end-to-end export/golden fixture release และ SF-P3-T03
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-p2-t01"></a>
### SF-P2-T01 — Define Closed Run Group resolver

**Dependency:** SF-P2-T00. Consume normalized closure/attempt/disposition semantics from validated export; provider เป็นผู้กำหนด scope ว่า closure นั้นผูก runner session, batch, job หรือ stage attempt ใด
Skillforge resolver ตัดสิน capture eligibility จาก closure evidence ไม่ parse station-native QC/run IDs เป็นอีก authority และห้ามตีความ terminal job หนึ่งงานว่า runner session/batch ทั้งก้อนปิดแล้ว
Direct pipeline/station reads เป็น inventory/diagnostic/raw receipt เท่านั้นและคง UNBOUND จน export ยืนยัน; การมี output file อย่างเดียวไม่เท่ากับ QC ผ่านหรือ closure สมบูรณ์
**Acceptance:** 09 blocked twice + complete once ของงานเดียวเป็น 1 logical run group ตาม provider binding; terminal fail/drop มี closure evidence รับได้; WIP/unknown/pending QC ไม่ปิด; unit revision ไม่สร้าง stage attempt เพิ่ม; concurrent jobs ใน session/batch เดียวปิดอิสระได้โดยไม่ลากสถานะกัน
Writable: skillforge/capture/ledger.py และ tests/** เท่านั้น

<a id="sf-p2-t02"></a>
### SF-P2-T02 — Build capture ledger

`capture-ledger.jsonl` ต้องเก็บ:

- station / closed run group
- discovered_at และ first_seen_at
- capture_session_id + trusted boundary status
- capture status / capsule assignment
- retry/error/gap/evidence-loss state
- source snapshot hash / receipt id

**Acceptance:** รันซ้ำไม่สร้างรายการซ้ำและ resume จาก partial state ได้; existing runs ก่อน capture activation ไม่ถูกเลื่อนเป็น trusted history อัตโนมัติ และ missed windows แสดง gap/loss ตามจริง

<a id="sf-p2-t03"></a>
### SF-P2-T03 — Implement hybrid eligibility policy

Trigger ค่าเริ่มต้น:

- 10 Closed Run Groups
- หรือ work-unit limit
- หรือ 30 วัน
- หรือ producer/QC/rubric version change
- หรือ force capture
- หรือ owner-confirmed critical incident

**Acceptance:** tests ครบทุก trigger และกรณียังไม่ถึงกำหนด

<a id="sf-p2-t04"></a>
### SF-P2-T04 — Add capture status CLI

คำสั่ง:

```powershell
python -m skillforge capture status
python -m skillforge capture status --station 6
```

แสดง:

- capture session / trusted boundary
- pending closed runs / pending work units
- current version window / next trigger
- missed-window / evidence-loss warnings

**Acceptance:** read-only และไม่สร้าง Capsule; pre-activation data ไม่แสดงเป็น trusted capture

## Gate Phase 2

- Resolver ไม่อ่าน WIP/pending QC เป็น closed run และไม่ใช้ output existence เป็น PASS
- Retry ไม่เพิ่ม run count ผิด; concurrent jobs/session/batch ไม่ถูกนับหรือปิดข้ามกัน
- Ledger idempotent; duplicate/reordered provider evidence ไม่สร้าง logical work ซ้ำ และ missing event/evidence คง gap ตามจริง
- Legacy sequential compatibility ต้องคงอยู่; polling compatibility gate เปิดเมื่อ versioned provider contract/fixtures พร้อม
- ไม่มี LLM invocation path

---
