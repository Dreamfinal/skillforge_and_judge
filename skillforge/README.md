# Skill Forge — คู่มือสำหรับมนุษย์

**Depends on:** `SF-DESIGN@0.5.0`, `SF-JUDGE-DESIGN@0.4.0`, `SF-CONTROL-CENTER-DESIGN@0.2.1`, `SF-PLAN@0.5.2`, `SF-CURRENT-STATE@0.5.20`  
**Document ID:** `SF-HUMAN-GUIDE`  
**Version:** `0.3.12`  
**Status:** Entry point — current state อยู่ที่ `current_state.md`  
**Updated:** 2026-09-10  

`Skill Forge` คือระบบพัฒนา Skill ของสถานี 01–09 จากประสบการณ์งานจริงแบบย้อนหลัง โดยไม่แก้ Skill ทุกครั้งที่มีคำวิจารณ์ และไม่เรียนรู้แบบ real-time

เอกสารนี้อธิบายว่าโปรเจกต์ทำงานอย่างไร มนุษย์ต้องทำอะไร และควรเปิดไฟล์ไหนเมื่อมีคำถาม

---

## อ่านตรงนี้ก่อน — ใช้ Current State เป็นจุด resume

การสั่ง worker ให้โหลดสถานะและทำ Next Task ใช้ [AGENTS](AGENTS.md) → [current_state](current_state.md) → [Worker resume ใน plan](plan.md#worker-resume) ได้โดยไม่ต้องแนบรายงานแยก; Judge ใช้ state/plan เดียวกัน

Core Phase 1 และ provider-independent P3 CAS/artifact-safety เสร็จแล้ว; Core หยุดที่ **SF-P2-T00 = WAITING_PROVIDER** จน successor Runner/Teremetry contract + provider-owned golden fixtures ผ่าน gate
Judge deterministic groundwork มี implementation หลายส่วนแล้ว แต่สถานะ readiness/blocked lane และ Next Judge Task ให้ยึด `current_state.md` เท่านั้น; ยังไม่มี active/certified real Judge Release
มี Skillforge deterministic runtime/CLI บางส่วนแล้ว แต่ยังไม่มี active/certified real Judge Release, calibration/certification, Arena/Champion activation หรือ Production integration และไม่มีเกณฑ์คะแนนใหม่ถูกเปิดใช้

## 1. Skill Forge ทำอะไร

```text
Production ทำงานตามปกติ
        ↓
Teremetry อ่าน Cost–Time–Quality แบบ read-only
        ↓
Skill Forge สร้าง Evidence Capsule และ Arena Pack
        ↓
คุณTopสั่งเปิด Season
        ↓
สร้าง Skill Challengers และ Gladiators
        ↓
Local Judges + High Council ตัดสิน
        ↓
ผู้ชนะท้าชิง Champion ปัจจุบัน
        ↓
ผลเป็น NO_PROMOTION หรือ PRODUCTION_CANDIDATE
        ↓
คุณTopสั่ง Promote หรือคง Champion เดิม
```

ระบบปรับปรุง:

- Skill instructions
- verification order
- examples
- operational memory
- Candidate overlay

ระบบไม่ฝึก model weights และไม่แก้ permanent Skill ของโรงงานโดยอัตโนมัติ

---

## 2. Skill Forge ต่างจาก Teremetry อย่างไร

| ระบบ | หน้าที่ | เรียกโมเดล | แก้ Skill |
|---|---|---:|---:|
| `teremetry` | วัดและรายงาน Cost–Time–Quality | ไม่ | ไม่ |
| `skillforge capture` | สร้าง Capsule/Pack จากหลักฐานจริง | ไม่ | ไม่ |
| `skillforge arena` | วิเคราะห์ สร้าง Candidate และแข่งขัน | เมื่อคุณTopสั่ง | ยังไม่แก้ Production |
| `skillforge promote` | เปลี่ยน Active Champion pointer | คำสั่งแยก | ใช้ overlay ที่อนุมัติแล้ว |

โรงงาน 01–09 ยังคงทำงานตามกฎเดิม และเป็น read-only สำหรับ Skill Forge

---

## 3. ใครทำหน้าที่อะไร

### คุณTop — Owner / Operator

- เลือกว่าจะเปิด Season เมื่อไร
- กำหนด station, budget และขอบเขต
- ตรวจ Promotion Report
- สั่ง Promote, Hold หรือ Rollback
- ดูแลว่าระบบไม่แตะ Production นอกขอบเขต

### บอส / Editor-in-Chief

- กำหนดมาตรฐานบริษัท
- ให้ blind A/B preference และคอมเมนต์สำคัญ
- อนุมัติ Constitution/Calibration ที่เปลี่ยนกฎบริษัท
- รับรอง Champion หรือ Judge รุ่นสำคัญในช่วงแรก

### Agent / Developer

- เปิด `plan.md` สารบัญ แล้วอ่านเฉพาะ Next Task File จาก `current_state.md`
- รักษา write scope ใต้ `skillforge/**`
- รัน tests และ safety gates
- อัปเดต `current_state.md` ก่อนจบ session

---

## 4. ระบบกรรมการทำงานอย่างไร

Skill Forge มี Judge Council 3 ชั้น:

1. **Local Judge** — QC เฉพาะของแต่ละสถานี ตรวจว่างานพร้อมส่งต่อหรือยัง
2. **High Council** — ตรวจข่าว Final ว่าดีพอเผยแพร่ตามมาตรฐานบริษัทหรือยัง
3. **Attribution Tribunal** — ไล่หลักฐานว่าปัญหาเริ่มจากสถานีใดและ QC ใดควรจับ

รายละเอียดสำหรับมนุษย์: `judges/README.md`  
รายละเอียดสถาปัตยกรรม: `judges/design_spec.md`

หลักสำคัญ:

- High Council ไม่แทน Local QC
- local hard gate ห้ามถูกคะแนน Final กลบ
- Producer และ Judge ไม่วิวัฒนาการพร้อมกัน
- คะแนน Final ถูกให้แบบ blind ก่อนเปิด lineage
- attribution confidence ต่ำห้ามลงโทษสถานีอัตโนมัติ

---

## 5. Arena และ Champion

### Evidence Capsule

Snapshot หลักฐานของงานจริงช่วงหนึ่ง มี hash และแยกจาก Production

แบบเป้าหมาย Skillforge เก็บ receipts/bytes ที่จำเป็นเข้าพื้นที่ของตัวเองทันทีที่ passive capture เห็นหลักฐาน แล้วค่อยรวบรวมปิด Capsule เมื่อถึง 10 runs หรือ trigger อื่น. Capture มี trusted boundary ของตัวเอง: ของก่อนเปิด watcher หรือช่วงที่ watcher ไม่ได้ทำงานเป็น best-effort/gap ไม่ประกาศย้อนหลังว่าครบ. หลัง receipt สำเร็จ ต่อให้ Production/Station 10 ลบต้นฉบับ สำเนาใน Skillforge ยังอยู่ตาม retention policy ของ Skillforge เอง; Production ไม่ต้องรอเรา

### Arena Pack

เคสตัวแทนที่คัดจาก Capsule ต้องมีทั้ง:

- failure
- borderline
- clean success
- exceptional success

เคสข่าวเดียวกันหลายภาษา/หลาย revision ต้องอยู่ family เดียวก่อนแบ่งชุดเรียนรู้กับข้อสอบลับ Golden ที่เปิดเผยแล้วไม่กลับไปเป็นข้อสอบลับ
ข้อมูลหนึ่งเคสอาจอ่านผลย้อนหลังได้แต่ replay ไม่ได้ หรือ replay ได้แต่หลักฐานยังไม่พอตัดสิน promotion; ระบบแสดงความพร้อมแยกกัน

### เหรียญและคำตัดสิน

เหรียญยังเป็นชีวิตของ Gladiator: เริ่ม 5 เหรียญ และอย่างน้อย 3 Matches ก่อน normal retirement ตาม design เดิม
Judge ส่งคะแนน/หลักฐาน → โค้ดรวมคะแนนและ caps → comparator ตัดสิน Match → coin engine บันทึกผล
เสมอ หลักฐานไม่พอ หรือ infrastructure error ไม่โอนเหรียญ; critical failures ใช้กติกาเดิมและไม่นับ defect เดียวซ้ำ
กติกาความสูสี/รันซ้ำต้อง freeze ก่อนแข่ง ไม่ปรับหลังเห็นผล Golden รายละเอียดอยู่ [design section 20.4](design_spec.md)

### Challenger / Gladiator

Challenger คือ Candidate Skill Overlay ส่วน Gladiator คือ fresh Agent runtime ที่ใช้ Candidate นั้นลงแข่ง ไม่มีความจำลับข้าม Match

### Champion

```text
Candidate
→ Arena Champion
→ Production Candidate
→ Active Champion
→ Certified Champion
```

Season สามารถจบด้วย `NO_PROMOTION` ได้ หากไม่มีตัวใดดีกว่า Champion เดิม

---

## 6. ขั้นตอนใช้งานของมนุษย์

คำสั่ง Skillforge ด้านล่างทั้งหมดเป็นเป้าหมายที่ยังไม่ implement ณ revision นี้ ให้ตรวจ `current_state.md` ก่อนใช้

### 6.1 ตรวจสถานะ

```powershell
python -m skillforge status
python -m skillforge capture status
python -m skillforge arenas list --station 6
python -m skillforge judges list
```

### 6.2 สร้างหลักฐานทดลอง

```powershell
python -m skillforge capture --due --dry-run
python -m skillforge capture --due
# planned in SF-P3-T06, not implemented yet:
python -m skillforge capture watch
```

Capture เป็น deterministic และไม่เรียกโมเดล; watcher ที่วางแผนไว้มีหน้าที่เก็บหลักฐานเท่านั้น ไม่เปิด Arena/Judge/learning เอง

### 6.3 ประเมินก่อนเปิด Arena

```powershell
python -m skillforge analyze --station 6 --since-last-season
```

รายงานควรบอก:

- ข้อมูลพอหรือไม่
- defect ที่เกิดซ้ำ
- Arena Packs ที่จะใช้
- จำนวน Candidate ที่แนะนำ
- estimated token/time/cost

### 6.4 เปิด Season

```powershell
python -m skillforge arena --station 6 --challengers 4 --promotion review
```

Arena ห้าม Promote เอง

### 6.5 ให้บอสตรวจเมื่อจำเป็น

บอสเห็น Output A/B แบบ blind แล้วเลือก:

- ชอบ A
- ชอบ B
- สูสี
- ไม่ผ่านทั้งคู่
- ระบบระบุต้นเหตุผิด

คอมเมนต์ค่าเริ่มต้นเป็น “เฉพาะเคสนี้” ไม่เปลี่ยนกฎบริษัททันที

### 6.6 Promote หรือ Rollback

```powershell
python -m skillforge promote --station 6 --season <id> --candidate <id> --dry-run
python -m skillforge promote --station 6 --season <id> --candidate <id>
python -m skillforge rollback --station 6 --to previous --dry-run
python -m skillforge rollback --station 6 --to previous
```

ต้องตรวจ Promotion Gate และ rollback target ก่อนทุกครั้ง

สร้างสนามและแข่ง offline ได้ก่อน integration; ก่อนเปิดใช้ผู้ชนะจริงต้องพิสูจน์ว่า Translator รวมทั้ง task ที่ resume/replacement ได้รับ Skill รุ่นที่อนุมัติ และ Analyst/QC คงรุ่นที่ freeze

---

## 7. Control Center

อนาคต Skill Forge จะมี Control Center หนึ่งชุดใน Rex Desktop Bridge โดยมี workspace:

- Overview
- Evidence & Arena Packs
- Judge Council
- Gladiator Arena
- Seasons & Matches
- Boss Review
- Promotion & Rollback
- Audit & Current State

Control Center เป็น UI เท่านั้น ไม่ใช่ฐานข้อมูลหรือ source of truth ระบบ Core/CLI ต้องทำงานได้ก่อนและทำงานต่อได้แม้ GUI ล่ม

รายละเอียด: `control_center/design_spec.md`

---

## 8. สิ่งที่ระบบไม่ทำเอง

- ไม่แก้ Skill แบบ real-time
- ไม่เปิด Arena ตามเวลาอัตโนมัติ
- ไม่ Promote ผู้ชนะอัตโนมัติ
- ไม่แก้ permanent Skill หรือ QC rules ของโรงงาน
- ไม่ใช้เหรียญแทน Quality score
- ไม่ใช้ Session Log เป็น ground truth ด้านคุณภาพ
- ไม่รันโรงงาน 01–09 เพื่อสร้างข้อสอบเอง
- ไม่ลบ artifact/release ที่ยังถูกอ้างถึง

---

## 9. เมื่อบอสถาม ให้เปิดไฟล์ไหน

| คำถาม | เปิดไฟล์ |
|---|---|
| Skill Forge คืออะไร | `README.md` และ `design_spec.md` |
| ระบบกรรมการทำงานอย่างไร | `judges/README.md` |
| รายละเอียดอำนาจและ attribution | `judges/design_spec.md` |
| เกณฑ์บริษัทต้นฉบับอยู่ไหน | `judges/source/company-news-v1/` |
| Control Center จะมีอะไร | `control_center/design_spec.md` |
| จะพัฒนาอะไรต่อ | `plan.md` |
| ตอนนี้ทำถึงไหน | `current_state.md` |
| เอกสารไม่ให้ล้าสมัยอย่างไร | `docs/document_contract.md` |

---

## 10. เริ่มงานพัฒนาต่อ

อ่านตามลำดับ:

1. `../AGENTS.md`
2. `../CURRENT_STATE.md`
3. `AGENTS.md`
4. `current_state.md`
5. `plan.md` สารบัญ/ลำดับงาน
6. Next Task File ใน current_state พร้อม Read/Input และ Gate
7. design/subsystem/หลักฐานเฉพาะ sections ที่ Task ใช้

ทำ Next Task ที่ `current_state.md` ระบุ ห้ามข้าม Phase Gate และอัปเดตสถานะด้วย verified truth ก่อนจบ session

---

## 11. สถานะปัจจุบัน

Foundation runtime/CLI, CAS/artifact safety, Judge J1 release/source-drift mechanics, J3 capability map และ Boss feedback inbox มี deterministic implementation แล้วตาม current_state; Core provider-bound ingestion ยังรอ Provider Gate และยังไม่มี live Judge evaluation/certification, Arena, Champion activation หรือ Production integration

ให้ยึด `current_state.md` เป็นสถานะล่าสุดเสมอ ไม่ยึดข้อความสถานะใน README นี้แทน


## การรับงานแบบประหยัด context

ใช้คำสั่งเดิมโหลดสถานะแล้วทำ Next Task ได้: `AGENTS → current_state → plan.md → Next Task File`
รายละเอียดแผนอยู่ `plan/phase-*.md` และ `plan/judge-*.md`, `control-*.md`, `docs-*.md`
`current_state` เป็น snapshot สั้น; ประวัติอยู่ reports และเปิดเฉพาะที่ Read/Input ระบุ ตาม [กติกา worker](AGENTS.md#context-budget)

## Judge เรียนรู้ได้โดยไม่ต้องให้คนตรวจทุกชิ้น

ใช้กฎ/ตำราที่อนุมัติ ตัวอย่างพร้อมเฉลย และข้อผิดพลาดที่ตรวจยืนยันได้มาสอน Judge; ข้อสอบอีกชุดใช้วัดการตัดสินงานใหม่
มนุษย์กำหนด policy ตรวจเคสขัดแย้ง และสุ่มตรวจทั้งงานผ่าน/ตก รวมงานที่ AI มั่นใจ เพื่อจับความผิดที่ระบบไม่ร้องขอความช่วยเหลือ
คะแนนสูงขึ้นหรือเหรียญมากขึ้นยังไม่พิสูจน์ว่าข่าวดีขึ้น ต้องดู verified errors/coverage และภาระการตรวจร่วมกัน; ยังไม่มี auto-activate
รายละเอียด [Judge contract](judges/design_spec.md#evidence-led-judge), งาน [Judge 5](plan/judge-05.md), จุดเริ่มเดิมอยู่ current_state; revision นี้เป็น design ยังไม่มีระบบเรียนรู้/สอบกรรมการที่รันได้
