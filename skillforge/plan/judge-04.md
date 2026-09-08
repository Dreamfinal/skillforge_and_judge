## SF-J4 — Attribution Tribunal

**Document ID:** `SF-PLAN-JUDGE-04`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / J4

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 9, 14, 21–22, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ normalized lineage/capsule refs และ locked blind judgments จาก J2/J3; อ่าน judges/design_spec.md sections 7–9, 12, 15, 20; unlock lineage หลัง score lock เท่านั้น
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-j4-t01"></a>
### SF-J4-T01 — Lineage resolver

เชื่อม Raw → Fact Sheet → Brief → Article → Translation → Prompt → Image → Final Package

<a id="sf-j4-t02"></a>
### SF-J4-T02 — Defect origin comparator

หาสถานี/บทบาทแรกที่ defect ปรากฏจาก artifact diff และ evidence

<a id="sf-j4-t03"></a>
### SF-J4-T03 — Expected-catcher and QC-escape model

สร้าง Producer Defect และ QC Escape เป็นคนละ event

<a id="sf-j4-t04"></a>
### SF-J4-T04 — Confidence and appeal policy

confidence ต่ำใช้ `undetermined`, ไม่หักเหรียญ และส่ง Boss Queue

**Gate J4:** detector/origin/expected catcher แยกกัน และ attribution correction เป็น append-only
