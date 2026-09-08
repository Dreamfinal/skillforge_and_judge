# WCB Judge Council — คู่มือสำหรับมนุษย์

**Depends on:** `SF-JUDGE-DESIGN@0.4.0`, `SF-CURRENT-STATE@0.5.7`  
**Document ID:** `SF-JUDGE-HUMAN-GUIDE`  
**Version:** `0.3.4`  
**Status:** Entry point — architecture อยู่ที่ `design_spec.md`  
**Updated:** 2026-09-08  

เอกสารนี้ตอบคำถามสั้น ๆ ว่า “ใครเป็นกรรมการ เกณฑ์มาจากไหน และคะแนนต่ำแล้วรู้ได้อย่างไรว่าเป็นปัญหาของสถานีใด”

รายละเอียดสถาปัตยกรรมอยู่ที่ `design_spec.md`

Worker ใช้ [AGENTS ของ Skillforge](../AGENTS.md) → [Judge checkpoint ใน current_state](../current_state.md) → [Worker resume ใน plan กลาง](../plan.md#worker-resume) แล้วทำ Next Judge Task ที่ dependency พร้อม; Next Judge Task File ชี้ตรงไป plan/judge-*.md; ทุก part อยู่ใต้ SF-PLAN เดียวและใช้ state เดียว

---

## ระบบกรรมการมี 3 ชั้น

```text
1. Local Judge ของสถานี 01–09
   ตรวจว่างานของสถานีนั้นพร้อมส่งต่อหรือยัง

2. High Council
   ตรวจข่าว Final ว่าดีพอเผยแพร่ตามมาตรฐานบริษัทหรือยัง

3. Attribution Tribunal
   ไล่หลักฐานย้อนกลับว่าปัญหาเริ่มที่สถานีใด
   และ QC ใดควรจับได้แต่ปล่อยหลุด
```

บอสหรือ Editor-in-Chief เป็นผู้อนุมัติเกณฑ์และชี้ขาดกรณีสำคัญ โมเดลเป็นผู้ปฏิบัติหน้าที่ตามกฎ ไม่ใช่เจ้าของกฎ

---

## ทำไมใช้ High Council ชุดเดียวไม่ได้

High Council เห็นเฉพาะงานที่รอดมาถึง Final จึงมองไม่เห็น:

- งานดีที่สถานีต้นน้ำปฏิเสธผิด
- rework และต้นทุนหลายรอบก่อนผ่าน
- ความผิดเฉพาะทาง เช่น source classification, freshness, translation fidelity หรือ prompt compliance
- จุดที่ defect เริ่มเกิดจริง หากดู Final อย่างเดียว

Local Judge จึงยังจำเป็น ส่วน High Council ใช้ยกระดับภาพรวมทั้งสายพาน

---

## Local Judge แต่ละสถานี

| Station | กรรมการ/เกตหลัก |
|---|---|
| 01 | Source Checker และกฎตรวจแหล่ง 8 ข้อ |
| 02 | Gate 1–3, reconciliation และ close-round gates |
| 03 | Data Verification 8 ข้อและ output verification |
| 04 | Gandalf deterministic gates + human review |
| 05 | Sek checklist + scorecard + PASS/FAIL/DROP |
| 06 | Editor QC + translation scorecard + critical fails |
| 07 | Brief Auditor + Prompt Gate P0–P22 + Fact Checker |
| 08 | Prompt readiness + Art Director + Linguistic QA |
| 09 | Hermione blind review ×2 + Dumbledore adjudication |

Station 02 และ 03 มี QC ฝังอยู่ใน workflow มากกว่าสถานีอื่น จึงต้องสร้าง read-only Arena Auditor แยกก่อนเปิดการแข่งขันจริง

---

## High Council ใช้อะไรตรวจ

High Council ใช้ Company News Constitution ที่ compile จากเกณฑ์บริษัทและ calibration ที่บอสอนุมัติ ตรวจทั้ง:

- Journalism และหลักฐาน
- Why/How และผลกระทบต่อผู้อ่าน
- Opening, clarity, concision, flow และ ending
- ความสมดุลระหว่างความแม่นยำกับการเล่าเรื่อง
- บทความ ภาพ และ publishing fields ทำงานร่วมกันหรือไม่
- ความพร้อมเผยแพร่ในนามบริษัท

Source package เริ่มต้นอยู่ที่ `source/company-news-v1/` แต่ยังไม่ถือเป็น Active Judge จนกว่าจะ compile, test และรับรองเป็น Judge Release

---

## คะแนนต่ำแล้วระบุสถานีอย่างไร

High Council ให้คะแนนแบบ blind ก่อน จากนั้น Attribution Tribunal จึงเปิด lineage:

```text
Raw Evidence
→ Fact Sheet / Angle
→ Brief
→ Source Article
→ Translation
→ Image Prompt
→ Image
→ Final Package
```

รายงานต้องแยก:

- `introduced_by` — ผู้สร้าง defect
- `expected_catcher` — QC ที่ควรจับ
- `detected_at` — จุดที่พบจริง
- `origin_confidence` — ความมั่นใจพร้อมหลักฐาน

ความมั่นใจต่ำห้ามหักเหรียญหรือแก้ Skill ของสถานีอัตโนมัติ

---

## บอสอัปเดตกรรมการอย่างไร

คอมเมนต์บอสถูกจัดเป็น:

1. เฉพาะเคสนี้
2. ตัวอย่างสำหรับ Calibration
3. ข้อเสนอเปลี่ยนนโยบาย/Constitution
4. แก้การระบุต้นเหตุ

ค่าเริ่มต้นคือ “เฉพาะเคสนี้” การเปลี่ยนกฎเกิดแบบ batch และออก version ใหม่ ไม่แก้กรรมการกลาง Season

---

## Judge Arena มีหรือไม่

มีในระยะต่อไป แต่แยกจาก Producer Arena:

- Producer Season: freeze Judge แล้วแข่ง Skill ผู้ผลิต
- Judge Season: freeze outputs และ verified reference labels ตาม scope แล้วแข่ง Judge Candidates; Boss Labels เป็นหนึ่งแหล่งของ reference evidence

ไม่เปลี่ยน Producer และ Judge พร้อมกัน

เมื่อเคสถูกเลือกเป็นชุดสอน/ชุดสอบ/ข้อสอบลับ Judge จะคัดลอก bytes ที่จำเป็นเข้า **Judge-owned Evidence Vault** ของตัวเองก่อน seal. หลังจากนั้น Judge ไม่ต้องหวังว่า Production หรือ Capsule ต้นทางยังอยู่; ถ้าหลักฐานหายก่อนเข้า vault ให้เคสนั้น missing/ineligible ตามจริง ไม่สร้างย้อนหลังจาก final output. งาน implementation อยู่ `SF-J5-T07`.

---

## อะไรถูกปรับก่อนให้ worker สร้าง Judge

- ตรวจ calibration ว่าตรง rubric version/ความหมาย: พบ A5 So What ใน notes ไม่ตรง A5 ของ scorecard v3 จึงมีงาน SF-J1-T00 ทำ mapping proposal โดยไม่แก้ต้นฉบับ
- แยกคะแนนดิบ เพดานคะแนน hard fail และ publication blocker; โมเดลไม่โอนเหรียญเอง
- แต่ละ Judge เห็นข้อมูลตามหน้าที่; blind reviewer ไม่เห็นคะแนน/คำตัดสินเดิมของเคสก่อน lock
- Judge ต้องสอบผ่านตามภาษา/ประเภทงาน/มิติที่รับรอง ข้อมูลไม่พอหรือ out-of-scope ไม่ถูกนับเป็นผู้แข่งขันแพ้
- แยก defect ที่ Candidate สร้างกับปัญหาที่รับมาจากต้นทาง และไม่นับค่าปรับซ้ำจากหลายกรรมการ
- High Council ของ Pilot เริ่มเฉพาะ article publication regression; ภาพ/package ครบทุกมิติยังต้อง coverage/source/certification เพิ่ม

Source scorecard กับ calibration เป็นวัตถุดิบ ไม่ใช่ใบรับรองความแม่นของ Judge
SF-J5-T00 เสนอเกณฑ์สอบก่อน benchmark และ SF-J5-T04 ออก certificate จากผลจริง; threshold/mapping ที่ยังรออนุมัติห้าม worker เปิดใช้เอง
ดู [Executable Judge Contract](design_spec.md#20-executable-judge-contract) และ [แผนหลัก](../plan.md)

## กรรมการเกี่ยวกับเหรียญอย่างไร

Judge ให้หลักฐานและคะแนนตามเกณฑ์ → aggregator คำนวณ → Arena comparator ตัดสิน → coin engine ปรับเหรียญ
Judge ล่ม/หลักฐานไม่พอไม่ใช่ Candidate แพ้ การอุทธรณ์ที่เปลี่ยนผลเพิ่ม decision/coin correction event ไม่ลบประวัติ
เกณฑ์รับรอง Judge อยู่ที่ Judge contract; กติกา Match/เหรียญอยู่ที่ Skillforge design เพื่อไม่เกิดกฎซ้ำสองบ้าน

## ตอนนี้อยู่สถานะไหน

- สถาปัตยกรรม Judge Council: v0.4.0; Judge-owned Evidence Vault อยู่ใน design และงาน implementation คือ `SF-J5-T07`
- J1 Constitution/release/source-drift deterministic mechanics และ J3 publication capability map เสร็จแล้ว; Company News มี compiled proposal แต่ยังไม่ active/certified
- `SF-J5-T01` Boss feedback schema/inbox เสร็จแล้ว: default case-specific, blind first-pass lock, AI proposal provenance, explicit confirmation และ append-only amendment mechanics
- Next Judge Task: `SF-J5-T05` evidence-backed label verifier/perturbation fixtures; จุด resume กลางอยู่ ../current_state.md
- Calibration mapping และ numerical certification/Match policies ยังต้องเสนอและอนุมัติก่อน live use
- Active/certified real Judge Release: ยังไม่มี
- Local/High Council live evaluation, Attribution Tribunal runtime และ Judge Arena: ยังไม่เปิด

ดูจุดทำงานล่าสุดที่ `../current_state.md` และงานตามลำดับที่ `../plan.md`; อ่านเฉพาะ Next Judge Task File และ Read/Input

## ใครตรวจกรรมการ และลดงานมนุษย์อย่างไร

Judge มีแหล่งสอนจาก rubric/ตำราที่อนุมัติและ worked examples พร้อมเฉลย ส่วน benchmark แยก family และซ่อนเฉลย
Reference labels มาจาก deterministic verification, human/adjudicated evidence หรือ AI proposal ที่ต้องยืนยันก่อนใช้รับรองความแม่น ไม่ต้องให้มนุษย์เขียนเฉลยทุกข้อ
ตัวเลขที่จงใจเปลี่ยนเพื่อสอบต้องมีต้นฉบับยืนยันและมีเคสที่ไม่ผิดด้วย; ผล synthetic ไม่รับรองคุณภาพบทความทุกด้าน และ downstream reject ไม่ถูกเสมอ
มนุษย์ตรวจ policy/ข้อขัดแย้ง พร้อม random audit ของ PASS/FAIL รวม high-confidence cases; first pass ไม่เห็นคำตอบ AI ก่อนค่อยเปิดคำแนะนำในรอบทบทวน
ลดจำนวนตรวจได้ตามหลักฐานและ policy ที่อนุมัติ; ขาดผู้ตรวจแสดง pending ไม่ auto-approve และคะแนน/เหรียญไม่เปิดใช้รุ่นใหม่เอง
อ่าน [contract section 21](design_spec.md#evidence-led-judge) และ [งาน verification/audit/certification](../plan/judge-05.md); Next Judge Task ยังอ่านจาก [state กลาง](../current_state.md) ไม่มี plan/state แยก
