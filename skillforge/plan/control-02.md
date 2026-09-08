## SF-C2 — Read-only Control Center MVP

**Document ID:** `SF-PLAN-CONTROL-02`  
**Version:** `0.4.1`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / C2

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ C1 read models/CLI parity และ C0 query boundary; อ่าน control_center/design_spec.md sections 4–8, 10, 12; frontend เริ่มเมื่อ backend read contract พร้อม
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


เป้าหมาย frontend อยู่ใน Rex Desktop Bridge และเริ่มเพียง 4 หน้า:

1. Overview
2. Season
3. Boss Review queue (ยังไม่ submit)
4. Promotion evidence (ยังไม่ execute)

<a id="sf-c2-t01"></a>
### SF-C2-T01 — Rex frontend adapter contract
<a id="sf-c2-t02"></a>
### SF-C2-T02 — Overview and health views

**Read/Input:** control_center/design_spec.md section 4.6.1; J5 read models เมื่อพร้อม
**Acceptance:** real/synthetic coverage, verified error vs proxy score, pending random/risk audits, human workload และ scope/expiry แยก; backend ยังไม่มีให้แสดง unavailable ไม่สร้างผลเอง
<a id="sf-c2-t03"></a>
### SF-C2-T03 — Judge/Champion/Pack/Season drill-down
<a id="sf-c2-t04"></a>
### SF-C2-T04 — stale document and protected-path warnings

**Gate C2:** GUI ล่มแล้ว CLI ทำงานต่อได้ และ frontend ไม่ import domain storage โดยตรง
