# Phase 0 — Contract Freeze

**Document ID:** `SF-PLAN-PHASE-00`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 0

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 5–9, 21–27, 33–35 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ไม่มี runtime ก่อนหน้า; อ่าน canonical Design/Judge/Control/Document contracts ครบตาม Gate Phase 0
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

ทำให้ Agent ทุกตัวใช้คำศัพท์และเส้นแบ่งเดียวกันก่อนเริ่มเขียนโค้ด

## Tasks

<a id="sf-p0-t01"></a>
### SF-P0-T01 — Review design contract

**งาน:** ตรวจ `skillforge/design_spec.md` เทียบกับข้อสรุปของคุณTopและกฎ root repo

**ตรวจอย่างน้อย:**

- Manual learning
- deterministic capture
- 10 Closed Run Groups + hybrid thresholds
- Capsule แยกจาก Arena Pack
- Champion–Challenger
- Coins ไม่ใช่ Quality truth
- manual Promote/Rollback
- Station 06 Pilot

**Output:** Review note หรือ approved status ใน `skillforge/current_state.md` เมื่อเริ่มใช้ module state

**Acceptance:** ไม่มีคำสำคัญที่ตีความขัดกัน เช่น Run, Attempt, Arena, Season, Champion

<a id="sf-p0-t02"></a>
### SF-P0-T02 — Decide module naming and canonical paths

**ค่าเริ่มต้นที่แผนนี้ใช้:**

- module: `skillforge`
- package command: `python -m skillforge`
- design: `skillforge/design_spec.md`
- plan: `skillforge/plan.md`

**Acceptance:** ไม่มี module ชื่อ `evolution`, `arena` หรือ `qualityops` ซ้ำหน้าที่กันโดยไม่จำเป็น

<a id="sf-p0-t03"></a>
### SF-P0-T03 — Freeze non-negotiable invariants

สร้างรายการ machine-testable invariants สำหรับใช้ใน Phase ต่อไป เช่น:

- `arena` ห้ามเปลี่ยน active champion
- Capture ห้ามเรียกโมเดล
- Artifact hash mismatch ต้อง fail
- Candidate ห้ามแก้ rubric
- Promote ต้องมี rollback target

**Deliverable:** `skillforge/docs/invariants.md` หรือย้ายเป็น test contract ใน Phase 1

<a id="sf-p0-t04"></a>
### SF-P0-T04 — Freeze Judge Council contract

**งาน:** Review `judges/design_spec.md` และยืนยัน:

- Local Station Chambers / High Council / Attribution Tribunal
- Station 02/03 independent Arena Auditor
- blind publication review ก่อน attribution
- Producer/Judge separate seasons
- Boss authority และ feedback scopes

**Acceptance:** Local hard gates ไม่ถูก High Council score กลบ และ Judge Release lifecycle ชัดเจน

<a id="sf-p0-t05"></a>
### SF-P0-T05 — Freeze Control Center and document contracts

**งาน:** Review `control_center/design_spec.md` และ `docs/document_contract.md`

**ยืนยัน:**

- Core/CLI มาก่อน GUI
- UI เป็น frontend ไม่ใช่ source of truth
- One Fact, One Home
- canonical/generated/historical/entry-point split
- version dependency และ stale-document gate

**Acceptance:** ไม่มี write action ของ UI ที่ข้าม core validation และไม่มีข้อมูล authoritative ถูกประกาศซ้ำหลายบ้าน

## Gate Phase 0

- Design หลัก, Judge Council, Control Center และ Document Contract ได้รับการอ่านครบ
- Canonical naming และ authority ownership ชัดเจน
- Rule IDs และ invariants สำคัญไม่ขัดกัน
- Human guide ชี้ไป canonical documents ถูกต้อง
- ไม่มีการเขียน Production code

---
