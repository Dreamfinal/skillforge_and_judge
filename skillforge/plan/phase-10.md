# Phase 10 — Champion Registry & Promotion

**Document ID:** `SF-PLAN-PHASE-10`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 10

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 23–25, 27, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ Phase 9 tournament/recommendation evidence และ scoped Judge releases; implement/test registry guards ใน isolated fixtures ได้; live activation ต้อง Phase 11 SF-P11-T06 proof พร้อม explicit owner approval ไม่สร้าง dependency วนให้ build/test
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

จัดการ version, lineage, manual promotion และ rollback โดยไม่แก้ permanent Station Skill

## Tasks

<a id="sf-p10-t01"></a>
### SF-P10-T01 — Champion package schema

เก็บ:

- base skill hash
- overlay hash/content ref
- candidate/season lineage
- target defect
- validation evidence
- cost/time delta
- status
- previous champion

<a id="sf-p10-t02"></a>
### SF-P10-T02 — Champion registry

รองรับสถานะ:

- Candidate
- Arena Champion
- Production Candidate
- Active Champion
- Certified Champion
- Previous
- Retired

<a id="sf-p10-t03"></a>
### SF-P10-T03 — Promotion validator

ตรวจ Promotion Gate ทั้งหมดก่อนสร้าง proposal

<a id="sf-p10-t04"></a>
### SF-P10-T04 — Manual promote command

**Activation guard:** SF-P11-T06 proof + approved candidate/policy/certificate + explicit promote command; implement/test guards ก่อน integration ได้ แต่ live activation ยังห้าม

```powershell
python -m skillforge promote --station 6 --season <id> --candidate <id> --dry-run
python -m skillforge promote --station 6 --season <id> --candidate <id>
```

คำสั่ง execute ต้อง:

- เปลี่ยน active pointer atomically
- เก็บ previous pointer
- เขียน audit event
- ไม่แก้ Base Skill

<a id="sf-p10-t05"></a>
### SF-P10-T05 — Rollback command

```powershell
python -m skillforge rollback --station 6 --to previous --dry-run
python -m skillforge rollback --station 6 --to previous
```

<a id="sf-p10-t06"></a>
### SF-P10-T06 — Certification workflow

Active Champion จะเป็น Certified หลัง Season ถัดไปประเมิน Production out-of-sample แล้วผ่าน policy

## Gate Phase 10

- `arena` ไม่เปลี่ยน registry
- Promote ไม่มี rollback target ต้อง fail
- Hash mismatch ต้อง block
- Rollback ทำงานโดยไม่ลบ Candidate ใหม่

---
