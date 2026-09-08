## SF-J0 — Judge Contract Freeze

**Document ID:** `SF-PLAN-JUDGE-00`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / J0

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 21, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- อ่าน judges/design_spec.md sections 3–9, 19; Phase 0 contracts และ station evidence map ที่เกี่ยวข้อง
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-j0-t01"></a>
### SF-J0-T01 — Approve authority hierarchy

ล็อก Local Station Chambers, High Council, Attribution Tribunal และ Boss Authority พร้อม Rule IDs `SF-JUDGE-*`

<a id="sf-j0-t02"></a>
### SF-J0-T02 — Complete Station Judge Matrix

ยืนยัน Work Unit, native QC sources, hard gates, score source, downstream appeal และ independence class ของสถานี 01–09

<a id="sf-j0-t03"></a>
### SF-J0-T03 — Freeze two-pass final review

กำหนด Blind Publication Review ก่อนเปิด lineage และห้ามย้อนคะแนนเพราะเห็นประวัติ

**Gate J0:** Design review complete, authority ไม่ซ้ำซ้อน และ High Council ไม่แทน Local QC
