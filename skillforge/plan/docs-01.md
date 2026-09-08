## SF-D1 — Docs Impact, Build and Check

**Document ID:** `SF-PLAN-DOCS-01`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / D1

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ Phase 1 schemas/helpers และ D0 Document/Rule registry; อ่าน docs/document_contract.md ครบ; discover SF-PLAN และ canonical plan parts ที่ลงทะเบียน ห้ามสมมุติว่า Task definitions อยู่ใน plan.md ไฟล์เดียว
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-d1-t01"></a>
### SF-D1-T01 — `docs impact --git-diff`
<a id="sf-d1-t02"></a>
### SF-D1-T02 — `docs build` generated summaries
<a id="sf-d1-t03"></a>
### SF-D1-T03 — `docs check` IDs, versions, links, tasks, releases และ stale dependencies

**Gate D1:** Task ที่มี stale active document ปิดไม่ได้
