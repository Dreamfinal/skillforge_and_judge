## SF-C0 — Domain Query and Action Contracts

**Document ID:** `SF-PLAN-CONTROL-00`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / C0

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 26–27, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ Phase 1 identifiers/schema/registries; อ่าน control_center/design_spec.md sections 2–5, 8–9, 12 และ docs/document_contract.md เมื่อแก้ contract
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-c0-t01"></a>
### SF-C0-T01 — Read query contract

กำหนด query สำหรับ status, packs, Judges, Champions, Seasons, Boss Queue และ audit

<a id="sf-c0-t02"></a>
### SF-C0-T02 — Validated action contract

กำหนด capture, season plan/start/stop, feedback, approve, promote, rollback และ GC โดยไม่มี arbitrary file edit

<a id="sf-c0-t03"></a>
### SF-C0-T03 — Audit and optimistic concurrency

ทุก mutation ต้องมี actor, expected version, input hash, result และ atomic rollback

**Gate C0:** CLI ใช้ contract เดียวกับ UI และ stale request เปลี่ยน state ไม่ได้
