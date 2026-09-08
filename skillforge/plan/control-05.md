## SF-C5 — Release Operations UX

**Document ID:** `SF-PLAN-CONTROL-05`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / C5

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 23–24, 28, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ Phase 10 release/rollback + Phase 13 GC command/state machines และ C0/C1 contracts; อ่าน control_center/design_spec.md sections 4–5, 8–9, 12; activation proof/approval ใช้ตาม action จริง
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-c5-t01"></a>
### SF-C5-T01 — Judge release compare/activate/rollback
<a id="sf-c5-t02"></a>
### SF-C5-T02 — Champion promote/keep/hold/reject/rollback
<a id="sf-c5-t03"></a>
### SF-C5-T03 — GC dry-run/execute confirmation
<a id="sf-c5-t04"></a>
### SF-C5-T04 — Transaction failure and recovery display

**Gate C5:** irreversible actions มี dry-run/explicit confirmation และ registry คงเดิมเมื่อ transaction fail

---
