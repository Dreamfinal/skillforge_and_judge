## SF-D2 — Human and Executive Documentation

**Document ID:** `SF-PLAN-DOCS-02`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / D2

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 29, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ D1 build/check และ canonical registry/release data; อ่าน docs/document_contract.md sections 1–5, 7–9; generated summaries ไม่แทน current_state checkpoint
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-d2-t01"></a>
### SF-D2-T01 — Generate Active Judge/Champion summaries
<a id="sf-d2-t02"></a>
### SF-D2-T02 — Keep human guide and subsystem quick guides navigable
<a id="sf-d2-t03"></a>
### SF-D2-T03 — Add release/phase exit report templates

**Gate D2:** บอสตอบได้จาก generated/current documents ว่าใช้เกณฑ์รุ่นใดและระบบทำถึงไหน โดยไม่ค้นหลายไฟล์ด้วยมือ

---
