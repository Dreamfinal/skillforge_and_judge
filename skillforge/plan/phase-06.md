# Phase 6 — Replay Sandbox

**Document ID:** `SF-PLAN-PHASE-06`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 6

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 15–18, 27, 32, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- SF-P6-T00 เริ่มจาก Phase 1 schema + SF-ARENA-007 และ role resources ของ 06-translator; real replay ใช้ sealed Match View จาก Phase 4 และ payload/role mapping จาก Phase 5; อ่านเฉพาะ manifest/API/receipt ไม่เปิด hidden answers ให้ Candidate
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

ให้ Candidate ทำงานบน Input เดิมในพื้นที่ทดลองโดยไม่มีผลต่อ Production

## Tasks

<a id="sf-p6-t00"></a>
### SF-P6-T00 — Define and verify enforceable runner boundary

**Status:** NOT_STARTED
**Dependency:** Phase 1; real replay integration หลัง Phase 5
**Read/Input:** SF-ARENA-007; role resources ของ Station 06 แบบ read-only
**Writable files:** skillforge/replay/**, config/runtime-profiles/**, tests/test_replay_isolation.py
**Deliverables:** Executable runner adapter with read/write/tool/child/session boundaries และ role receipt schema; unsupported enforcement เป็น blocker ไม่ fallback prompt-only
**Acceptance/tests:** adversarial forbidden read/write via absolute/path traversal/junction/child process/global session; resources ของ Analyst/QC frozen; one role changing overlay ไม่เปลี่ยนอีก role
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-p6-t01"></a>
### SF-P6-T01 — Sandbox workspace manager

สร้างพื้นที่แยกต่อ:

- season
- candidate
- match
- case

ห้าม bind write path กลับ Production

<a id="sf-p6-t02"></a>
### SF-P6-T02 — Match materializer

อ่าน Match View และ object refs แล้ว materialize เฉพาะไฟล์ที่ Gladiator ต้องเห็น

**Acceptance:** historical output/QC answer ไม่ถูก materialize

<a id="sf-p6-t03"></a>
### SF-P6-T03 — Frozen runtime profile

กำหนด:

- model
- reasoning effort
- tool policy
- timeout
- token budget
- environment variables

ทุก Candidate ใน Match เดียวกันใช้ profile เดียวกัน

<a id="sf-p6-t04"></a>
### SF-P6-T04 — Execution adapter

รองรับ Station 06 Candidate overlay กับ fresh execution context

**Acceptance:** ไม่มี persisted thread memory ข้าม Match

<a id="sf-p6-t05"></a>
### SF-P6-T05 — Artifact collector

เก็บ Candidate output, observable log, token/time และ exit status ลง Season path

<a id="sf-p6-t06"></a>
### SF-P6-T06 — Replay cleanup

Temporary workspace ลบได้หลัง object/hash/report ถูกเก็บแล้ว แต่คำสั่งลบต้องไม่แตะ Production

## Gate Phase 6

- Test sentinel file ใน Production ไม่เปลี่ยน
- Candidate ไม่เห็น judge files
- Match rerun ด้วย seed/runtime เดิมสร้าง manifest ที่เทียบได้
- Timeout/partial failure ถูกบันทึก ไม่ทำ Season พังทั้งก้อน

---
