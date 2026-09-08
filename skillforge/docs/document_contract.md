# Skill Forge — Document Contract

**Depends on:** `SF-DESIGN@0.5.0`  
**Document ID:** `SF-DOC-CONTRACT`  
**Status:** Active design contract  
**Version:** `0.1.4`  
**Updated:** 2026-09-07  
**Owner:** Skill Forge architecture  

เอกสารนี้กำหนดวิธีดูแล Design, Plan, Judge rules, Control Center และ Current State ไม่ให้ข้อมูลซ้ำหรือล้าสมัยเมื่อมีการเปลี่ยนระหว่างพัฒนา

---

## 1. หลักสูงสุด: One Fact, One Home

กฎ ข้อเท็จจริง หรือคำตัดสินหนึ่งเรื่องต้องมีเอกสารเจ้าของเนื้อหาเต็มเพียงแห่งเดียว เอกสารอื่นอ้างด้วย Document ID, Rule ID หรือ path ห้ามคัดลอกย่อหน้ากฎไปวางซ้ำ

ตัวอย่าง:

```text
SF-JUDGE-004 — Producer และ Judge ห้ามวิวัฒนาการพร้อมกัน
Owner: skillforge/judges/design_spec.md
```

`skillforge/design_spec.md`, `plan.md` และ `README.md` อ้าง `SF-JUDGE-004` ได้ แต่ห้ามสร้างถ้อยคำอีกฉบับที่อาจแยกทางในภายหลัง

---

## 2. ประเภทเอกสาร

### 2.1 Canonical

เป็นแหล่งความจริงปัจจุบัน แก้ด้วยมือได้ตามเจ้าของเรื่อง:

| เอกสาร | เป็นเจ้าของเรื่อง |
|---|---|
| `skillforge/design_spec.md` | สถาปัตยกรรมรวมและ invariants ของ Skill Forge |
| `skillforge/judges/design_spec.md` | โครงอำนาจและการทำงานของ Judge Council |
| `skillforge/control_center/design_spec.md` | UX, action boundary และ Control Center architecture |
| `skillforge/plan.md` | สารบัญและลำดับงานของ SF-PLAN |
| `skillforge/plan/phase-*.md`, `judge-*.md`, `control-*.md`, `docs-*.md` | Task, local dependency, Read/Input และ Gate ของ part นั้น |
| `skillforge/plan/reference.md` | เกณฑ์ร่วม, ownership, templates และความเสี่ยงของแผน |
| `skillforge/current_state.md` | verified current snapshot และจุด resume |
| `skillforge/judges/constitutions/**` | เกณฑ์ตรวจและ hard gates ที่มีเวอร์ชัน |
| `skillforge/judges/calibration/**` | ตัวอย่างและคำตัดสินสำหรับสอบเทียบ |
| `skillforge/docs/document_contract.md` | กติกาเอกสารและ stale detection |
| `teremetry/docs/skillforge-export-contract.md` | Wire contract/identity authority ระหว่าง Teremetry กับ Skillforge; provider-owned |

### 2.2 Generated

สร้างจาก canonical data ห้ามแก้มือ เช่น Judge Matrix, Active Release Summary, Criteria Summary และ Control Center read models ทุกไฟล์ต้องมีหัวว่า `GENERATED — DO NOT EDIT`

### 2.3 Historical / Release

เก็บหลักฐานของอดีต ห้ามแก้ย้อนหลัง เช่น Judge Release, Season Manifest, Champion Package, Calibration Release และ Phase Exit Report เมื่อถูก seal แล้ว การเปลี่ยนต้องออกเวอร์ชันใหม่

### 2.4 Entry Point

`AGENTS.md` และ `README.md` เป็นสารบัญและคู่มือใช้งาน ไม่ใช่บ้านของกฎเชิงลึก ต้องชี้ไป canonical document แทนการคัดลอก

---

## 3. Document ID และ Rule ID

Canonical document ทุกฉบับต้องมี Document ID และ Version ส่วน invariant สำคัญต้องมี Rule ID ถาวร

กลุ่ม ID เริ่มต้น:

```text
SF-CORE-*       สถาปัตยกรรมรวม
SF-DATA-*       Evidence, Capsule, Arena Pack
SF-JUDGE-*      Judge Council
SF-ARENA-*      Candidate และการแข่งขัน
SF-CHAMPION-*   Promotion และ rollback
SF-CTRL-*       Control Center
SF-DOC-*        Documentation governance
```

กฎที่เลิกใช้ต้องไม่ลบ ID แต่เปลี่ยนสถานะเป็น `superseded` และระบุ `replaced_by`

---

## 4. Version และ Dependency Review

ใช้ Semantic Versioning ในระดับเอกสาร:

- `PATCH` — แก้ถ้อยคำโดยไม่เปลี่ยนพฤติกรรม
- `MINOR` — เพิ่มความสามารถหรือกฎที่ backward-compatible
- `MAJOR` — เปลี่ยนอำนาจ ความหมาย หรือ contract ที่ทำให้แผน/ข้อมูลเดิมต้อง migrate

เอกสารลูกต้องประกาศว่าได้ทบทวนกับเอกสารแม่รุ่นใด เมื่อเอกสารแม่เปลี่ยน เอกสารลูกมีสถานะ `STALE` จนกว่าจะ:

1. แก้ให้รองรับการเปลี่ยน; หรือ
2. บันทึกว่า reviewed และไม่ต้องแก้ พร้อมอัปเดต dependency version

อย่างน้อยต้องมี dependency ต่อไปนี้:

```text
skillforge/plan.md
  implements skillforge/design_spec.md
  implements skillforge/judges/design_spec.md
  implements skillforge/control_center/design_spec.md

skillforge/current_state.md
  references active task + exact file/anchor จาก SF-PLAN part
```

---

## 5. Change Impact Protocol

ทุกการเปลี่ยนเอกสารเดินตามลำดับ:

```text
1. จำแนกประเภทการเปลี่ยน
2. หา canonical owner
3. ระบุ Rule IDs และเอกสารที่พึ่งข้อมูลนั้น
4. แก้ canonical owner
5. bump version
6. rebuild generated docs
7. review เอกสารที่ stale
8. รัน docs check
9. อัปเดต current_state.md
10. ปิด Task
```

ห้ามแก้ทุกเอกสารตามความรู้สึก และห้ามอัปเดต historical release ให้ดูเหมือนใช้กฎปัจจุบัน

---

## 6. Source Registry แทนการคัดลอก QC Rules

Local Judge ต้องอ้าง source files ของสถานีผ่าน registry และเก็บ hash ใน Judge Release ห้ามคัดลอกกฎทั้งชุดมาเป็นสำเนาแก้มืออีกบ้านหนึ่ง

เมื่อ source hash เปลี่ยน:

```text
Active Local Judge Release → OUTDATED
Producer Season ใหม่ของสถานีนั้น → BLOCKED
จนกว่าจะ compile, review และ activate Judge Release ใหม่
```

Skill Forge อ่านกฎของโรงงานได้ แต่ห้ามแก้โรงงานเดิม

---

## 7. Docs Build และ Docs Check เป้าหมาย

CLI เป้าหมาย:

```powershell
python -m skillforge docs impact --git-diff
python -m skillforge docs build
python -m skillforge docs check
```

`docs check` ต้องตรวจอย่างน้อย:

- Document ID และ Rule ID ไม่ซ้ำ
- canonical owner หนึ่งเรื่องมีเพียงหนึ่งบ้าน
- dependency versions ไม่ stale
- link และ referenced Task/Phase มีอยู่จริง
- `current_state.md` ชี้ Task ที่มีอยู่และ dependency พร้อม
- generated docs ตรง source hash และไม่ถูกแก้มือ
- Judge Release อ้าง source/constitution/calibration ที่ valid
- Active pointer ไม่ชี้ release ที่ retired/outdated
- README และ AGENTS เป็น entry point ไม่กลายเป็นสำเนากฎขนาดใหญ่

ก่อนมีเครื่องมือนี้ Agent ต้องใช้ checklist เดียวกันแบบ manual และบันทึกผลใน `current_state.md`

---

## 8. กฎปิด Task

Task ที่แตะ Design, Plan, Constitution, Calibration, Judge Release, Control Center contract หรือ Current State ปิดไม่ได้จนกว่า:

```text
Canonical ownership: PASS
Rule references: PASS
Dependency review: PASS
Current-state pointer: PASS
Generated docs: PASS หรือ NOT_IMPLEMENTED พร้อม manual review
Broken links: 0
Stale active documents: 0
```

ถ้า gate ยังไม่ถูก implement ให้รายงานตรง ๆ ว่าเป็น manual evidence ห้ามกล่าวว่า automated check ผ่าน

---

## 9. สิ่งที่บอสควรเปิดอ่าน

- ภาพรวมและวิธีใช้: `skillforge/README.md`
- ระบบกรรมการ: `skillforge/judges/README.md`
- รายละเอียดกรรมการ: `skillforge/judges/design_spec.md`
- แผนพัฒนา: `skillforge/plan.md`
- สถานะล่าสุด: `skillforge/current_state.md`

เอกสารสรุปที่บอสอ่านควรถูกสร้างจาก registry/release เมื่อระบบพร้อม ไม่ควรอาศัยการแก้ตารางหลายไฟล์ด้วยมือ

---

## 10. Rule IDs ของสัญญานี้

- `SF-DOC-001` — One Fact, One Home
- `SF-DOC-002` — Generated documents ห้ามแก้มือ
- `SF-DOC-003` — Historical releases ห้ามแก้ย้อนหลัง
- `SF-DOC-004` — Parent version change ทำให้ dependents stale
- `SF-DOC-005` — Task ปิดไม่ได้เมื่อ active documents stale
- `SF-DOC-006` — Local QC rules ถูกอ้างด้วย source registry และ hashes ไม่คัดลอกเป็น manual duplicate
- `SF-DOC-007` — README/AGENTS เป็น entry point ไม่ใช่บ้านกฎเชิงลึก


## 11. Reviewed dependency scope — 2026-09-07

Reviewed against SF-DESIGN@0.5.0 / SF-JUDGE-DESIGN@0.4.0 / TM-SF-EXPORT-CONTRACT@0.1.0
Owned-capture/Judge-vault revision ไม่เปลี่ยน source snapshots หรือ sealed Phase reports; schema/CLI ที่ยังไม่มีให้ docs check แยก planned code references จาก broken document links
Implementation reports ต้องระบุ partial/full gate และ pending owner-policy decisions แยกจาก design approval


## 12. Indexed plan และ checkpoint budget

SF-PLAN เป็นแผนเดียวที่มี canonical parts: parent เป็นเจ้าของ routing/order, part เป็นเจ้าของ Task/Gate และ reference เป็นเจ้าของเกณฑ์ร่วม แต่ละ part มี Document ID/Version/depends_on และลงทะเบียนใน document_registry.json ไม่คัดลอก Task definition ไปซ้ำใน index

current_state เป็นบ้านเดียวของ Next Task และ Next Task File (รวม Judge checkpoint); แทนที่ snapshot หลังจบ Task ไม่ append execution diary รายละเอียดเก็บใน reports และ Read/Input ของ phase ชี้เฉพาะผลส่งมอบเก่าที่จำเป็น

อ่านและปฏิบัติตาม AGENTS.md หัวข้อ Context ก่อนรับงาน ตัวตรวจ `python -B skillforge/docs/check_plan_routing.py` ตรวจงบขนาด, routing, Task uniqueness, links และ registry ก่อนปิดงานที่แตะแผน/สถานะ; เป็นเครื่องมือตรวจเอกสาร standalone ไม่ใช่ `python -m skillforge docs check` และไม่รับรอง runtime readiness

การย้ายหัวข้อเป็น PATCH โดยเก็บ Task IDs/dependency/acceptance/Gates เดิม การเปลี่ยน requirement ต้องทบทวน contract ตาม protocol เดิม การเพิ่ม Task ใหม่แก้เฉพาะ part เจ้าของพร้อม registry/index ที่เกี่ยวข้อง ห้ามแก้ size budget เพื่อหลบตัวตรวจโดยไม่มีคำสั่งเจ้าของ
