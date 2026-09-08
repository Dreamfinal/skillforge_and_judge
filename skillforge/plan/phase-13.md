# Phase 13 — Retention, Vaults & Operations

**Document ID:** `SF-PLAN-PHASE-13`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 13

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 12, 14–15, 28–29, 31–32 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ CAS/capsule/pack/release reference contracts และ manifests จาก Phase 3–12 เฉพาะ object/lifecycle ที่ Task จะจัดการ; GC ตรวจ actual references และ recovery tests; ไม่ไล่อ่านแผนย้อนหลังทุกเฟส
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

ทำให้ระบบอยู่ได้ระยะยาวเมื่อมีงานหลักหมื่นหรือแสนรายการ

## Tasks

<a id="sf-p13-t01"></a>
### SF-P13-T01 — Hall of Failure

Promote เคสเข้า Hall เมื่อ:

- critical fail
- owner-confirmed defect
- downstream escape สำคัญ
- regression ที่ทำให้ rollback

<a id="sf-p13-t02"></a>
### SF-P13-T02 — Hall of Fame

เก็บ:

- exceptional output
- Candidate capability ที่พิสูจน์แล้ว
- cases ที่ Champion ใหม่ต้องรักษา

<a id="sf-p13-t03"></a>
### SF-P13-T03 — Era Vault compaction

ทุก N Arena Packs สร้างตัวแทนระยะยาวโดยรักษา:

- historical distribution
- rare cases
- critical history
- champion lineage

<a id="sf-p13-t04"></a>
### SF-P13-T04 — Reference-counted GC

คำสั่ง:

```powershell
python -m skillforge gc --dry-run
python -m skillforge gc --execute
```

ห้ามลบ object ที่ยังถูกอ้างถึง

<a id="sf-p13-t05"></a>
### SF-P13-T05 — Recovery tools

รองรับ:

- interrupted capture
- corrupted registry line
- missing object
- incomplete season
- failed promotion transaction

<a id="sf-p13-t06"></a>
### SF-P13-T06 — Executive and engineering reports

แยก:

- Executive: Champion, Quality, Cost, Time, rework, escape, confidence
- Engineering: hashes, cases, judges, logs, diffs, warnings

## Gate Phase 13

- Synthetic high-volume test ผ่าน
- GC dry-run explainable
- Restore/rebuild cache ผ่าน
- Vaults รักษา critical cases

---
