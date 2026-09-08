# Skill Forge — Design Specification

**Depends on:** `TM-SF-EXPORT-CONTRACT@0.1.0`  
**Document ID:** `SF-DESIGN`  
**Version:** `0.5.0`  
**สถานะ:** Design revised; owned-capture / independent-retention architecture approved  
**วันที่:** 2026-09-07  
**เจ้าของการตัดสินใจ:** คุณTop  
**ขอบเขต:** โมดูลเรียนรู้และวิวัฒนาการ Skill ของสถานี 01–09 ใน `wcb-factory-news`  
**ตำแหน่งโมดูลเป้าหมาย:** `skillforge/`  
**คู่มือมนุษย์:** `skillforge/README.md`  
**ระบบกรรมการ:** `skillforge/judges/design_spec.md`  
**Control Center:** `skillforge/control_center/design_spec.md`  
**สัญญาเอกสาร:** `skillforge/docs/document_contract.md`  
**แผนการพัฒนา:** `skillforge/plan.md`  

---

## 1. บทสรุปการออกแบบ

`Skill Forge` เป็นระบบ **offline self-improvement (การพัฒนาตัวเองแบบย้อนหลัง)** สำหรับโรงงานข่าว 01–09 โดยให้ Production ใช้ Skill รุ่นที่นิ่งและผ่านการรับรองแล้ว ส่วนการวิเคราะห์ข้อผิดพลาด การสร้าง Skill รุ่นทดลอง การแข่งขัน และการเสนอ Champion รุ่นใหม่ จะเกิดขึ้นเฉพาะเมื่อคุณTopสั่งรันโมดูลนี้

ระบบไม่ฝึกหรือแก้ model weights แต่ทำให้ AI เรียนรู้ตัวเองในระดับ **Skill, workflow instruction, examples, verification order และ operational memory** ผ่านวงจรต่อไปนี้:

```text
งานจริงหลายรอบ
  → เก็บหลักฐานแบบ read-only
  → สร้าง Evidence Capsule และ Arena Pack
  → วิเคราะห์รูปแบบข้อผิดพลาดเมื่อคุณTopสั่ง
  → สร้าง Skill Challengers หลายรุ่น
  → ให้ Gladiators แข่งขันบนงานย้อนหลังชุดเดียวกัน
  → ให้ Local Judge ตรวจความพร้อมส่งต่อ และ High Council ตรวจคุณภาพ Final
  → ใช้ Attribution Tribunal สืบต้นเหตุและ QC escape
  → ผู้ท้าชิงต้องชนะ Champion ปัจจุบันและไม่ทำความสามารถเดิมถอย
  → เสนอ Production Candidate
  → คุณTopสั่ง Promote แยกต่างหาก
  → ใช้กับงานจริงรุ่นถัดไปและประเมินซ้ำใน Season ถัดไป
```

แกนสำคัญของระบบคือ:

1. Production ไม่เรียนรู้หรือแก้ Skill แบบ real-time
2. การสร้าง Arena Pack ทำได้แบบ deterministic (ตัดสินด้วยกฎและโค้ด) โดยไม่เรียกโมเดล
3. การแข่งขันและการสร้าง Skill ใหม่เกิดเฉพาะเมื่อคุณTopสั่ง
4. Champion ใหม่ไม่จำเป็นต้องเกิดทุก Season
5. รุ่นใหม่ขึ้นใช้ได้ต่อเมื่อมีหลักฐานว่าดีกว่ารุ่นเดิม และ rollback ได้เสมอ
6. Quality เป็นข้อบังคับ ส่วน Cost และ Time ใช้ตัดสินเมื่อ Quality ผ่านแล้ว
7. `teremetry` ทำหน้าที่สังเกตและวัด ส่วน `skillforge` ทำหน้าที่เรียนรู้ ทดลอง และจัดการ Skill version
8. Local Station Chambers, High Council และ Attribution Tribunal เป็น Judge Council คนละหน้าที่และคนละอำนาจ
9. Core Engine และ CLI เป็นแหล่งปฏิบัติการ ส่วน Control Center เป็น UX/UI เดียวที่เรียก validated actions เท่านั้น
10. เอกสารใช้หลัก One Fact, One Home พร้อม version/dependency checks เพื่อป้องกันข้อมูลแยกทาง

---

## 2. ปัญหาที่ระบบนี้ต้องแก้

โรงงาน 01–09 สามารถสะสมงานจริงได้จำนวนมาก แต่การนำประสบการณ์เหล่านั้นกลับมาปรับปรุง Skill มีปัญหาหลักดังนี้:

- หากแก้ Skill ทันทีหลังพบคำวิจารณ์หนึ่งครั้ง ระบบจะไวเกินไปและสร้างกฎเฉพาะเหตุการณ์
- หากปล่อยสะสมงานนับหมื่นแล้วค่อยกลับไปอ่าน Production ทั้งหมด Learning Module จะใช้เวลาและบริบทมหาศาล
- Output ที่ผ่านทั้งหมดไม่ได้แปลว่าไม่มี rework หรือ defect ที่ถูกจับภายหลัง
- Session log มีประโยชน์ต่อการวิเคราะห์กระบวนการ แต่ไม่ควรถูกเชื่อเป็น ground truth ด้านคุณภาพ
- การให้ AI เขียน Skill ใหม่เพียงหนึ่งรุ่นแล้วนำขึ้นใช้ทันทีไม่มีการแข่งขัน ไม่มี counterfactual และเสี่ยงถอยหลัง
- การใช้คะแนนเฉลี่ยเพียงตัวเดียวอาจทำให้รุ่นที่มี critical defect แต่ราคาถูกหรือเร็วกว่าได้รับเลือก
- ถ้า Candidate เห็นข้อสอบและคำตอบทั้งหมด จะจำโจทย์เก่าแทนการเรียนรู้หลักทั่วไป
- ถ้าแก้ Producer และ QC พร้อมกัน จะไม่รู้ว่า Producer ดีขึ้นหรือ QC ใจอ่อนลง
- หากเก็บสำเนา Input/Output/Log เต็มทุกงานในทุก Arena พื้นที่ทดลองจะโตเป็น Production Database ชุดที่ 2

`Skill Forge` จึงต้องแยกการเก็บหลักฐาน การสร้างสนาม การเรียนรู้ การแข่งขัน และการเปิดใช้จริงออกจากกันอย่างชัดเจน

---

## 3. เป้าหมาย

### 3.1 เป้าหมายหลัก

1. ทำให้แต่ละสถานีเรียนรู้จาก Output, QC, Revision, downstream feedback และคำวิจารณ์ของคุณTop
2. ลดข้อผิดพลาดซ้ำ ลด rework และลด defect ที่หลุดไปสถานีถัดไป
3. คัด Skill รุ่นใหม่ด้วยหลักฐานจากงานจริง ไม่ใช่ความเห็นของ Agent ที่แก้ Skill เอง
4. รักษาหรือยกระดับ Quality โดยไม่ปล่อยให้ Cost, Time และ Skill size โตโดยไม่มีเพดาน
5. แยกพื้นที่ทดลองออกจาก Production และไม่ใช้ Production DB เป็นฐานทดลองโดยตรง
6. รองรับงานสะสมตั้งแต่หลักสิบถึงหลักแสนโดยไม่ต้องอ่านประวัติทั้งหมดใหม่ทุก Season
7. ตรวจสอบย้อนหลังได้ว่า Skill รุ่นใดสร้างงานใด ถูกตัดสินด้วย Rubric รุ่นใด และเหตุใดจึงถูก Promote
8. Rollback ไป Champion รุ่นก่อนหน้าได้ทันที

### 3.2 เป้าหมายรอง

- มีระบบเหรียญและ Gladiator ที่เข้าใจง่ายและสร้างแรงกดดันเชิงการแข่งขัน
- เก็บ Hall of Failure เพื่อกันการลืมข้อผิดพลาดเก่า
- เก็บ Hall of Fame เพื่อรักษาความสามารถที่เคยทำได้ดี
- ให้ Arena หลายยุคสะท้อน distribution shift ของงานจริง
- รองรับการขยายจาก Station 06 Pilot ไปยังสถานีอื่นโดยใช้ adapter รายสถานี

---

## 4. สิ่งที่ไม่ใช่เป้าหมาย

1. ไม่ฝึก fine-tune หรือแก้ model weights
2. ไม่สร้างระบบเรียนรู้แบบ real-time
3. ไม่แก้ permanent Skill หรือ business rule อัตโนมัติหลังจบงานแต่ละชิ้น
4. ไม่ให้ Candidate แก้ Rubric, pass threshold, owner policy หรือ QC rule เพื่อให้ตัวเองผ่านง่ายขึ้น
5. ไม่ให้ `teremetry` เป็นผู้แก้ Skill
6. ไม่เก็บ private chain-of-thought เป็นหลักฐาน
7. ไม่ใช้ Session Log เป็นผู้ตัดสินความถูกต้องแทน Output และ QC evidence
8. ไม่บังคับว่าทุก Season ต้องมี Champion ใหม่
9. ไม่คัดลอกไฟล์ Production ทั้งหมดเข้า Arena แบบไม่มีเพดาน
10. ไม่แก้โรงงาน 01–09 โดยตรง หากใช้ root integration point ได้

---

## 5. หลักการออกแบบที่ห้ามละเมิด

### P1 — Stable Production, Experimental Learning

Production ใช้เฉพาะ Certified Champion หรือ Champion ที่ได้รับอนุมัติแล้ว ไม่มี Candidate หรือการแข่งขันปะปนใน Production Run

### P2 — Manual Learning

การวิเคราะห์เชิงลึก การสร้าง Challengers การ Replay การแข่งขัน และการ Promote จะเกิดเฉพาะเมื่อคุณTopสั่งรันคำสั่งที่เกี่ยวข้อง

### P3 — Capture Is Not Learning

การนับรอบ สร้าง hash, index, Evidence Capsule และ Arena Pack ด้วย deterministic code ไม่ถือเป็นการเรียนรู้ เพราะไม่สร้าง Agent ไม่แก้ Skill และไม่เปลี่ยนผลตัดสิน

### P4 — Evidence Over Self-Report

ลำดับความน่าเชื่อถือของหลักฐานคือ:

```text
Owner-confirmed evidence / deterministic gate
  > downstream defect พร้อมหลักฐาน
  > local QC verdict พร้อม rubric/evidence
  > before/after revision diff
  > observable runtime log
  > Agent self-report
```

### P5 — Quality Before Cost and Time

Critical defect, business-rule violation และ hard gate failure ห้ามถูกชดเชยด้วยต้นทุนต่ำหรือความเร็วสูง

### P6 — Incumbent Must Defend the Title

ผู้ชนะในกลุ่ม Challengers ยังไม่ใช่ Champion จนกว่าจะชนะ Champion ปัจจุบันบน hidden championship set

### P7 — No Forced Promotion

ผลของ Season สามารถเป็น `NO_PROMOTION` ได้ หากไม่มี Candidate ที่พิสูจน์ว่าดีกว่ารุ่นปัจจุบัน

### P8 — Immutable Evidence, Versioned Labels

Artifact snapshot และ hash ห้ามแก้ย้อนหลัง ส่วน QC/owner/downstream annotation สามารถเพิ่มเป็น version ใหม่แบบ append-only

### P9 — Separate Producer and QC Evolution

Season ที่ปรับ Producer ต้อง freeze QC ส่วน Season ที่ปรับ QC ต้อง freeze Producer และใช้ adjudicated dataset ที่ไม่มาจาก QC ตัวนั้นเอง

### P10 — Candidate Is an Overlay

Candidate เปลี่ยน Skill ผ่าน versioned overlay ขนาดจำกัด ไม่ rewrite permanent Skill ทั้งไฟล์โดยไม่มีเหตุผล

### P11 — Fresh Gladiator Context

Gladiator เป็น fresh Agent instance ที่ประกอบจาก base model เดียวกันและ Candidate overlay เท่านั้น ไม่ใช่ Thread ถาวรที่สะสม hidden memory

### P12 — Same Match Conditions

ผู้แข่งขันใน Match เดียวกันต้องใช้ Input, model, reasoning mode, tools, timeout และ budget เดียวกัน ต่างกันเฉพาะ Candidate Skill/Overlay ที่กำลังทดสอบ

### P13 — Reproducible Arena

ทุก Season ต้อง freeze dataset hash, artifact hashes, rubric hash, judge version, runtime profile และ random seed ก่อนเริ่มการแข่งขัน

### P14 — Rollback Is Mandatory

การ Promote ทุกครั้งต้องเก็บ previous champion, overlay hash, activation time และคำสั่ง rollback ที่ตรวจสอบได้

### P15 — Federated Judge Council

Local Station Chambers ตรวจ Fitness for Handoff, High Council ตรวจ Fitness for Publication และ Attribution Tribunal สืบต้นเหตุ แต่ละชั้นมี Constitution และ Release ของตัวเอง รายละเอียด authoritative อยู่ที่ `judges/design_spec.md`

### P16 — Hard Gates Cannot Be Averaged Away

คะแนน High Council, ความชอบด้านสำนวน หรือ Cost/Time ห้ามลบล้าง local hard gate ด้านข้อเท็จจริง ความปลอดภัย provenance หรือ handoff contract

### P17 — Blind Final Review Before Attribution

High Council ต้องล็อกคะแนนและ verdict ของ Final Publication ก่อนเห็น Candidate identity, local scores, revision history หรือ lineage แล้วจึงเปิดหลักฐานเพื่อทำ attribution

### P18 — Control Center Is Not the Source of Truth

Control Center เป็น UX/UI เดียวสำหรับ Judge Council และ Gladiator Arena แต่ทุก action ต้องผ่าน Core Engine/CLI, versioned registries และ audit trail รายละเอียดอยู่ที่ `control_center/design_spec.md`

### P19 — Documentation Is a Checked Contract

ใช้หลัก One Fact, One Home, Document/Rule IDs, versioned dependencies และ stale detection ตาม `docs/document_contract.md` Task ที่มีเอกสาร active ล้าสมัยปิดไม่ได้

### P20 — Capture Owns Its Evidence

เมื่อ Skillforge รับหลักฐานสำเร็จ bytes ที่เลือกต้องอยู่ใน retention domain ของ Skillforge เองและใช้งานย้อนหลังได้โดยไม่พึ่ง Production path เดิม. Production/Station 10 ไม่ต้องรู้ ไม่ต้องรอ และไม่มีสิทธิ์ลบสำเนาใน `skillforge/**`.

### P21 — Capture Boundary, Not Historical Reconstruction

Passive capture อาจเปิดค้างได้โดยไม่ถือเป็น Learning. ความครบที่รับรองเริ่มจาก capture activation/session ของ Skillforge; pre-activation/missed-window data เป็น best-effort หรือ `EVIDENCE_LOST` ตามจริง ห้ามใช้ final output สร้าง revision/runtime/QC history ที่ไม่เคยถูกเก็บ.

---

## 6. คำศัพท์ของระบบ

| คำ | ความหมาย |
|---|---|
| Production Run Group | รอบผลิตจริงหนึ่งรอบที่ปิดสถานะแล้ว อาจมีหลาย attempts/revisions |
| Attempt | การทำงานครั้งหนึ่งภายใน Run Group เช่น fail รอบแรกและแก้รอบสอง |
| Work Unit | หน่วยงานเชิงความหมายของสถานีนั้น ไม่ใช่จำนวนไฟล์ |
| Evidence Capsule | Snapshot หลักฐานของช่วง Production แบบ immutable และแยกจาก Production |
| Capture Session | ช่วงที่ passive capture ของ Skillforge ทำงานและมี receipt/cursor ของตัวเอง |
| Trusted Capture Boundary | จุดเริ่มที่ Skillforge รับรองความครบของการเก็บตาม policy; ก่อนจุดนี้เป็น best-effort |
| Arena Pack | ชุดเคสตัวแทนที่คัดจาก Capsule พร้อมใช้สร้างสนามแข่งขัน |
| Arena Foundry | ส่วนสร้าง Capsule และ Arena Pack จากงานจริง |
| Season | การรันวงจรเรียนรู้และการแข่งขันหนึ่งครั้งเมื่อคุณTopสั่ง |
| Candidate | Skill Overlay รุ่นทดลองพร้อมสมมติฐานการปรับปรุง |
| Gladiator | Fresh Agent instance ที่ใช้ Candidate หนึ่งรุ่นลงแข่ง |
| Incumbent Champion | Skill รุ่นที่ใช้งานจริงอยู่ก่อนเปิด Season |
| Arena Champion | ผู้ชนะในกลุ่ม Challengers แต่ยังไม่ชนะ Incumbent |
| Production Candidate | Candidate ที่ชนะ Incumbent และผ่าน Promotion Gate |
| Certified Champion | Production Candidate ที่ได้รับอนุมัติ เปิดใช้จริง และมีหลักฐานจากงานใหม่ยืนยัน |
| Hall of Failure | เคสข้อผิดพลาดสำคัญที่ Skill รุ่นใหม่ห้ามทำซ้ำ |
| Hall of Fame | เคสคุณภาพสูงที่ Skill รุ่นใหม่ต้องรักษาความสามารถไว้ |
| Golden Vault | Hidden cases สำหรับ Title Match ที่ Candidate Designer มองไม่เห็น |
| Regression Vault | เคสที่รุ่นเดิมทำได้ดี ใช้ป้องกันความสามารถถอยหลัง |
| Coin | ชีวิตและงบอยู่รอดของ Gladiator ไม่ใช่คะแนน Quality โดยตรง |
| Rating | ค่าความแข็งแรงเชิงหลักฐานของ Candidate พร้อม uncertainty |
| Annotation | คำตัดสินหรือ feedback ที่ผูกกับ Artifact โดยไม่แก้ Artifact เดิม |
| Skill Lineage | สายสืบทอดว่า Candidate เกิดจาก Champion/Runner-up รุ่นใดและเปลี่ยนอะไร |

---

## 7. ขอบเขตระบบและองค์ประกอบหลัก

```text
┌──────────────────────────────────────────────────────────────┐
│ Production Plane                                             │
│ Station 01–09 + pipeline/run.py                              │
│ ใช้เฉพาะ Active Champion                                    │
└──────────────────────────┬───────────────────────────────────┘
                           │ read-only evidence
                           ▼
┌──────────────────────────────────────────────────────────────┐
│ Observation Plane — teremetry                                │
│ อ่าน artefact, QC, runtime evidence และสร้าง observation     │
└──────────────────────────┬───────────────────────────────────┘
                           │ structured observations
                           ▼
┌──────────────────────────────────────────────────────────────┐
│ Arena Foundry — skillforge capture                           │
│ eligibility → capsule → curated arena pack → vaults          │
│ deterministic, zero-LLM, non-blocking                        │
└──────────────────────────┬───────────────────────────────────┘
                           │ sealed arena packs
                           ▼
┌──────────────────────────────────────────────────────────────┐
│ Evolution Plane — Skill Forge                                │
│ analyze → candidates → gladiators → judges → title match     │
│ ทำงานเฉพาะเมื่อคุณTopสั่ง                                   │
└──────────────────────────┬───────────────────────────────────┘
                           │ approved production candidate
                           ▼
┌──────────────────────────────────────────────────────────────┐
│ Champion Registry + Root Actuation Port                      │
│ versioned overlay → pipeline prompt composition              │
│ manual promote, immediate rollback                           │
└──────────────────────────────────────────────────────────────┘
```

### 7.1 Production Plane

- โรงงาน 01–09 ทำงานตามเดิม
- ไม่ import Candidate, Judge หรือ Tournament code
- ใช้เฉพาะ Active Champion ที่ registry ระบุ
- Capture ล้มต้องไม่ทำให้ Production Run ล้ม

### 7.2 Observation Plane — `teremetry`

- เป็น sensor แบบ read-only
- แปลง artefact/QC/runtime เป็น structured observation
- ไม่สร้าง Candidate
- ไม่ตัดสิน Promote
- ไม่แก้ Skill หรือโรงงาน

### 7.3 Arena Foundry — `skillforge capture`

- ติดตาม Closed Run Groups
- สร้าง Evidence Capsule
- คัด Arena Pack แบบสมดุล
- เก็บ artifact ใน content-addressed object store
- ไม่เรียก LLM
- ไม่ทำ semantic feedback classification ที่มีค่าใช้จ่าย

### 7.4 Evolution Plane

- ทำงานเฉพาะเมื่อสั่ง `analyze` หรือ `arena`
- วิเคราะห์ defect patterns
- สร้าง Candidate hypotheses
- รัน Replay และ Tournament
- สร้าง Promotion Recommendation
- ไม่เปิดใช้ Candidate เอง

### 7.5 Champion Registry และ Actuation Port

- เก็บ Active/Previous Champion รายสถานีและราย role
- Production อ่าน overlay ผ่าน root `pipeline/run.py` เพียงจุดเดียว
- ไม่เขียน overlay เข้า permanent Skill ภายในสถานี
- ไม่มี overlay ต้องทำงานเหมือนระบบเดิมทุกประการ

---

## 8. หน่วยงานรายสถานี

Quality และ Arena ต้องอิง Work Unit ไม่ใช่จำนวนไฟล์

| สถานี | Work Unit เริ่มต้น |
|---|---|
| 01 Source Scout | source candidate / registry row |
| 02 Raw Data Harvester | candidate-link decision หรือ harvested story packet ตาม adapter |
| 03 Stakeholder & Verification | verified story packet |
| 04 Brief Factory | brief variant / job package |
| 05 News Factory | article package |
| 06 Translator | translated article package |
| 07 Image Prompt Factory | prompt package |
| 08 Image Generation | image package |
| 09 Content Fusion | final content package decision |

Adapter ของแต่ละสถานีเป็นผู้รับผิดชอบการระบุ Work Unit, Input, Output, QC evidence, Attempt และ lineage ที่ถูกต้อง

---

## 9. Identity และ Lineage

### 9.1 Key บังคับ

ห้ามใช้เพียง `run_id + station_id` เพราะหนึ่งสถานีอาจมีหลาย attempts ภายใต้ run เดียวกัน

Key ขั้นต่ำคือ:

```text
pipeline_run_id
+ station_id
+ stage_attempt_id
+ unit_id
```

### 9.2 Version identity

ทุก Work Unit ต้องผูกกับ:

- producer skill version/hash
- producer overlay version/hash
- QC skill version/hash
- rubric version/hash
- model/runtime profile
- pipeline profile
- source artifact hashes

หาก version ใดหาไม่ได้ ให้ระบุ `unknown` และลด evidence confidence ห้ามเดา

### 9.3 Detection กับ Origin

Defect ต้องแยก:

```text
detected_at_station
origin_station
origin_role
origin_confidence
```

Station 09 ที่จับปัญหาจาก Station 05 ได้สำเร็จต้องได้รับเครดิตด้าน QC effectiveness ไม่ถูกนับว่า Station 09 สร้าง defect นั้น

---

## 10. Trigger การสร้าง Evidence Capsule

ค่าเริ่มต้นคือปิด Capsule เมื่อเกิดเงื่อนไขใดก่อน:

1. ครบ 10 Closed Production Run Groups
2. ครบเพดาน Work Units ของสถานีนั้น เช่น 500 หรือ 1,000
3. ครบระยะเวลาสูงสุด เช่น 30 วัน
4. Producer Skill หรือ Active Overlay เปลี่ยน
5. QC Skill หรือ Rubric version เปลี่ยน
6. คุณTopสั่ง `capture --force`
7. มี owner-confirmed critical incident ที่ต้องเก็บทันที

เลข 10 เป็นค่าเริ่มต้น ไม่ใช่ trigger เดียว เพราะขนาดของแต่ละรอบต่างกันมาก

### 10.1 Closed Run Group

Run Group ถือว่าปิดเมื่อ:

- มี final status ที่ยอมรับได้ เช่น complete, final-fail, dropped หรือ owner-closed
- ไม่มี attempt ที่กำลังเขียน artefact
- QC/decision ที่จำเป็นต่อสถานีนั้นปิดแล้ว หรือระบุชัดว่า unavailable

Retry และ Revision ภายในงานเดียวกันต้องอยู่ใน Run Group เดียวกันเพื่อเก็บเส้นทาง:

```text
Input → first output → fail → revision → final outcome
```

### 10.2 Capture execution policy

แยก per-job evidence receipt ออกจากการปิด Capsule: hybrid thresholds ใน section 10 ใช้ปิดชุด ไม่ใช่เริ่มเก็บ bytes ครั้งแรก. Skillforge เก็บ immutable receipts ของ payload ที่เลือกเมื่อหลักฐานพร้อม; metadata/hash ทุกงานและ revision สำคัญต้องมี coverage ledger.

Capture อาจเก็บ raw unbound receipt ก่อน Teremetry export พร้อม แต่ห้ามเดา identity หรือส่งเข้า Arena จน bind ตาม `../teremetry/docs/skillforge-export-contract.md`. เมื่อ receipt สำเร็จ bytes ที่เลือกต้องอยู่ใน `skillforge/**` และ lifecycle หลังจากนั้นเป็นของ Skillforge เอง ไม่พึ่งว่า Production หรือ Teremetry จะเก็บต้นฉบับไว้ตลอด.

Skillforge capture มี trusted capture boundary/session ของตัวเอง. Existing Production ที่มีอยู่ก่อน activation ไม่ถูก auto-promote เป็น trusted capture; legacy/manual intake เป็น best-effort และต้องแยก coverage/loss status. งานที่หายไปก่อน receipt แสดง `EVIDENCE_LOST` และไม่ reconstruct จาก final output.

Passive deterministic capture watcher ทำงานได้เมื่อ Phase 3 task อนุมัติ: รันเป็น process แยก, ไม่เรียก LLM, ไม่แก้ Skill/verdict, ไม่แก้/import `pipeline/run.py`, เขียนเฉพาะ `skillforge/**`, และ Production run ต้องไม่ fail เพราะ watcher/capture ล้ม. Restart/retry ใช้ idempotent receipt/cursor; ช่วงที่ watcher ไม่ได้สังเกตเป็น explicit gap ไม่ใช่ historical completeness.

Skillforge **ไม่สร้าง producer-retention handshake และไม่ตั้งกฎให้ Station 10 รอหรือเลื่อน cleanup**. ความครบของ capture เป็นความรับผิดชอบของ Skillforge เอง; source หายก่อน receipt = loss, source หายหลัง receipt = ไม่กระทบสำเนาที่ Skillforge เป็นเจ้าของ. Retention/garbage collection ของ object/Capsule เป็น policy ภายใน Skillforge เท่านั้น.

Learning, Candidate generation, Judge evaluation, Arena และ Promote ยังคง manual/authorized ตาม budget; การเปิด passive capture ไม่เท่ากับเปิดระบบเรียนรู้อัตโนมัติ.

---

## 11. Evidence Capsule

Evidence Capsule เป็น snapshot ประวัติจริง ไม่ใช่สนามแข่งขันโดยตรง

### 11.1 คุณสมบัติ

- immutable หลัง seal
- แยกจาก Production path
- ใช้ SHA-256 ตรวจความสมบูรณ์
- เก็บ census metadata ของทุก Work Unit ในช่วงนั้น
- เก็บ payload เต็มเฉพาะเคสที่ policy กำหนด
- รองรับ annotation รุ่นใหม่แบบ append-only
- ไม่ใช้ SQLite เป็น source of truth

### 11.2 โครงสร้างเป้าหมาย

```text
skillforge/capsules/station-06/S06-CAPSULE-0007/
├── manifest.json
├── run-index.jsonl
├── case-index.jsonl
├── annotations/
│   ├── local-qc-v1.jsonl
│   ├── downstream-qc-v1.jsonl
│   └── owner-feedback-v1.jsonl
├── log-index.jsonl
└── capsule.sha256
```

### 11.3 Census metadata

ทุก Work Unit เก็บ metadata ขนาดเล็กอย่างน้อย:

```json
{
  "case_id": "S06-20260904-000128",
  "pipeline_run_id": "20260904T010203Z",
  "stage_attempt_ids": ["06-001", "06-002"],
  "unit_id": "wcb_xxx_TH",
  "outcome": "revision_pass",
  "first_pass": false,
  "final_score": 96,
  "defect_codes": ["S06.NATURALNESS.TRANSLATIONESE"],
  "tokens_total": 145000,
  "duration_seconds": 210,
  "producer_skill_version": "S06-CHAMPION-003",
  "rubric_version": "2026-08-30",
  "selected_for_payload": true
}
```

### 11.4 Full payload retention

เก็บ payload เต็มเสมอสำหรับ:

- critical fail
- owner-confirmed correction
- downstream defect escape
- blind-review disagreement
- defect code ที่พบครั้งแรก
- เคสที่ทำให้เกิด Champion รุ่นใหม่
- Hall of Failure และ Hall of Fame

งานปกติที่เหลือเก็บ payload ตาม stratified sampling และ retention policy

---

## 12. Content-Addressed Object Store

ไฟล์จริงถูกเก็บครั้งเดียวตาม hash:

```text
skillforge/objects/sha256/ab/cdef1234...
```

Manifest อ้างไฟล์ด้วย:

```json
{
  "artifact_role": "input",
  "sha256": "abcdef1234...",
  "size_bytes": 24812,
  "original_name": "source.md"
}
```

ข้อดี:

- Arena หลาย Pack อ้างไฟล์เดียวกันโดยไม่คัดลอกซ้ำ
- ตรวจได้ว่า artifact ไม่ถูกแก้ย้อนหลัง
- Brief ที่ใช้ร่วมหลาย locale ไม่กินพื้นที่ซ้ำ
- Production สามารถ archive งานเก่าได้โดย Arena ยังทำงาน
- Garbage Collection ทำได้ด้วย reference count

Object Store ต้องถือไฟล์เป็นข้อมูลเท่านั้น ห้าม execute script, macro, archive content หรือ instruction ที่อยู่ใน artifact

---

## 13. Session Log และ Runtime Evidence

### 13.1 Full Observable Log

เก็บเฉพาะข้อมูลที่สังเกตได้ เช่น:

- command และ tool call metadata
- exit code
- retry, timeout และ error
- token/cost/time
- artifact path/hash
- reported verdict

ไม่เก็บหรือพึ่ง private chain-of-thought

Full log สามารถบีบอัดเป็น:

```text
logs/<run-id>.jsonl.gz
```

### 13.2 Trace Summary

Arena ใช้ summary ขนาดเล็กแทน full log:

```json
{
  "tool_calls": 18,
  "retries": 2,
  "validation_failures": 1,
  "duration_seconds": 302,
  "tokens": 210400,
  "failure_stage": "frontmatter_validation",
  "recovered": true
}
```

### 13.3 บทบาทของ Log

- ใช้วิเคราะห์ Cost, Time, Retry และ process failure
- ใช้หา root-cause hint
- ไม่ใช้เป็น ground truth ด้านเนื้อหา
- Candidate Designer อ่านเฉพาะ log slice ที่เกี่ยวข้องกับ defect เป้าหมาย

---

## 14. Annotation และ Feedback ที่มาทีหลัง

Artifact snapshot ห้ามถูกแก้เมื่อมีคำวิจารณ์ใหม่ ให้เพิ่ม annotation version:

```text
Artifact hash เดิม
+ Local QC annotation v1
+ Downstream annotation v2
+ Owner annotation v3
```

ทุก annotation ต้องมี:

- reviewer identity/type
- created_at
- rubric/rule version
- defect codes
- severity
- evidence references
- detected_at/origin attribution
- confidence
- supersedes หรือ confirms annotation ใด

เมื่อเปิด Season ระบบ freeze `annotation_snapshot_hash` เพื่อให้การแข่งขัน reproducible

เคสที่ยังไม่มีคำตัดสินน่าเชื่อถือให้สถานะ `PROVISIONAL` และห้ามใช้ใน Championship Holdout

---

## 15. Arena Pack

Arena Pack เป็นเคสตัวแทนที่คัดจาก Capsule เพื่อใช้สร้างสนาม ไม่ใช่สำเนาของ Production ทั้งหมด

### 15.1 โครงสร้างเป้าหมาย

```text
skillforge/arena-packs/station-06/S06-ARENA-0007/
├── manifest.json
├── cases.jsonl
├── learning-view.jsonl
├── match-view.jsonl
├── judge-view.jsonl
└── pack.sha256
```

### 15.2 Selection policy

เก็บ 100% ของ:

- critical fail
- owner-confirmed correction
- downstream escape
- blind-review disagreement
- new defect class

จากนั้นสุ่มแบบแบ่งชั้นสำหรับ:

- ordinary fail
- revision success
- borderline pass
- clean first-pass success
- exceptional success
- cost/time outlier
- rare locale/category

ต้องแบ่งชั้นอย่างน้อยตาม:

- station
- locale
- category
- defect code
- severity
- skill version
- score range
- first-pass/revision/final-fail

### 15.3 ห้ามเลือกเฉพาะงาน Fail

Arena Pack ต้องมี 4 กลุ่ม:

1. Failure Cases — สอนว่าห้ามพลาดอะไร
2. Borderline Cases — ทดสอบดุลพินิจใกล้เส้น
3. Clean Successes — กันความสามารถเดิมถอย
4. Exceptional Successes — รักษาจุดเด่นที่พิสูจน์แล้ว

หากมีแต่งาน Fail Candidate จะเรียนรู้ให้ระวังเกินไป ใช้ Token สูง ปฏิเสธงานง่าย หรือทำภาษากับ workflow แข็งเกินจำเป็น

### 15.4 Pack lifecycle

```text
COLLECTING
→ CAPTURED
→ CURATED
→ OPEN_FOR_ANNOTATION
→ SEALED
→ ELIGIBLE_FOR_TOURNAMENT
→ USED_IN_SEASON
→ HOT / WARM / COLD ARCHIVE
```

---

## 16. การประกอบ Tournament Arena

Season ไม่ควรใช้ Pack ล่าสุด Pack เดียว แต่ประกอบจากหลายยุคเพื่อกันลืมของเก่าและทันงานใหม่

สัดส่วนเริ่มต้นที่แนะนำ:

```text
40% Arena Packs ล่าสุด
25% Hall of Failure
20% Clean Success / Regression Vault
10% Rare locale/category
5% Cost/Time outliers
```

สัดส่วนเป็น config รายสถานี ไม่ใช่ค่าตายตัว

### 16.1 Dataset views

#### Learning View

Candidate Designer เห็น:

- defect pattern summary
- selected before/after examples
- allowed lessons
- distribution summary

#### Match View

Gladiator เห็นเพียง:

- Input
- task contract
- Base Skill + Candidate Overlay
- runtime/tool contract

Gladiator ห้ามเห็น historical answer, QC verdict หรือ Golden Output

#### Judge View

ใช้ role-specific input contracts ตาม `judges/design_spec.md` section 20.3 ไม่มี shared Judge View ที่เปิด historical annotations ให้ทุก role
Blind Local/Publication review เห็นเฉพาะ evidence ที่อนุญาต; historical decisions เปิดเฉพาะ attribution/calibration หลัง lock ตามบทบาท

### 16.2 Dataset split

1. `Learning Set` — ใช้สร้าง Candidate
2. `Validation Set` — ใช้คัด Candidate ระหว่าง Season
3. `Golden Vault` — Hidden set สำหรับ Title Match
4. `Regression Vault` — เคสเดิมที่ Champion ทำได้ดี
5. `Hall of Failure` — Critical defects ที่ห้ามกลับมา
6. `Hall of Fame` — ตัวอย่างความสามารถเด่นที่ต้องรักษา

Candidate Designer ห้ามเห็น Golden Vault และกรรมการต้องปิดชื่อ Candidate ตอนตรวจ

---

### 16.3 Family split และ exposure ledger — SF-DATA-007

จัดกลุ่ม source story, shared upstream evidence, variants, EN/TH และ revisions เป็น story_family ก่อนแบ่ง Learning/Validation/Golden
ใช้ explicit lineage + exact content hash และ near-duplicate review; unresolved family ห้ามอยู่ Golden ห้ามใช้ filename resemblance เป็น authority
Hall/Regression เป็น case tags ที่ overlap ได้ แต่ split membership และ denominator ต้องนับ family/case ไม่ซ้ำ; Hall examples ที่ Designer เห็นแล้วห้ามกลับไปเป็น hidden Golden
Learning/Validation family ห้ามซ้อน Golden; freeze split manifest ก่อน candidate generation รวม annotation_snapshot_hash
เก็บ exposure ledger ข้าม Season ว่าใครเห็น case/label/output/feedback ใด; Golden ที่เปิดรายละเอียดแล้ว retired จาก hidden role และใช้เป็น regression ได้
กำหนด reuse budget/refresh policy ก่อน Season; การเปิด Title Match ซ้ำบน holdout เดิมเพื่อเลือกผู้ชนะต้องนับ exposure และห้ามปรับ candidate/policy แล้วลอง Golden เดิมใหม่
ข้อมูล UAT ขนาดเล็กใช้ mechanics-only run ได้ โดยสถานะ recommendation เป็น INSUFFICIENT_EVIDENCE ไม่ใช่ PRODUCTION_CANDIDATE

---

## 17. การสร้าง Skill Candidates

### 17.1 ประชากรเริ่มต้น

ค่าเริ่มต้นคือ:

| ID | บทบาท |
|---|---|
| G0 | Incumbent Champion — baseline |
| G1 | Conservative Repair — แก้ defect ซ้ำโดยเปลี่ยนน้อยที่สุด |
| G2 | Verification First — เปลี่ยนลำดับให้ตรวจจุดเสี่ยงก่อน |
| G3 | Example Driven — เพิ่ม good/bad examples ที่พิสูจน์แล้ว |
| G4 | Minimalist / Wildcard — ลดกฎซ้ำหรือทดลองสมมติฐานใหม่ |

สามารถใช้ 3–5 Challengers ตาม budget แต่ Incumbent ต้องอยู่ใน benchmark เสมอ

### 17.2 Candidate hypothesis

Candidate ทุกตัวต้องประกาศ:

- defect/problem ที่ตั้งใจแก้
- evidence ที่ทำให้เชื่อว่าเป็น pattern
- proposed mechanism
- exact skill diff
- expected quality effect
- expected cost/time effect
- risk และ regression cases ที่ต้องเฝ้า

ตัวอย่าง:

```text
Problem:
ฐานเปรียบเทียบของตัวเลขคลุมเครือใน 3 จาก 12 งาน

Hypothesis:
หากบังคับแยก measured item, reporting period และ comparison base
ก่อนเขียน headline จะลด defect นี้โดยไม่ลดความเป็นธรรมชาติ

Mutation:
เพิ่ม preflight 4 บรรทัด
ย้าย comparison check ก่อน drafting
เพิ่ม bad example 1 ตัวอย่าง
```

### 17.3 Mutation budget

ค่าเริ่มต้น:

- เปลี่ยนไม่เกิน 1–2 สมมติฐานหลักต่อ Candidate
- เปลี่ยนไม่เกิน 10–20% ของ Base Skill
- เพิ่ม Overlay ไม่เกิน 20–30 บรรทัดหรือ token budget ที่ config กำหนด
- ทุกบรรทัดใหม่ต้องผูกกับ evidence หรือ hypothesis
- ห้ามแก้ owner policy, hard gate, rubric, threshold หรือ business rule
- ห้าม Candidate เข้าถึง Golden Vault

### 17.4 Skill distillation

ทุก 3–5 Seasons ให้มี Minimalist Candidate สำหรับ:

- รวมกฎซ้ำ
- ตัด instruction ที่ไม่มีผล
- แยก rule กับ example
- ตรวจ conflict
- ลด context size

การย่อ Skill ต้องแข่งขันและผ่าน Regression Vault เช่น Candidate อื่น ห้ามแก้เงียบ ๆ

---

## 18. Gladiator Runtime

Gladiator หนึ่งตัวประกอบด้วย:

```text
Base model
+ Frozen Base Skill
+ Candidate Overlay
+ Fresh context
+ Match Input
+ Frozen tool/runtime contract
```

สิ่งที่ไม่คงอยู่ข้าม Match:

- chat memory
- hidden state
- prior output ของคู่แข่ง
- judge feedback ระหว่างการแข่งขัน

สิ่งที่คงอยู่:

- Candidate package
- lineage
- hypothesis
- match results
- coins/rating

Gladiator ห้ามให้คะแนนตัวเอง ห้ามเลือกโจทย์เอง และห้ามแก้ Candidate ระหว่าง Match

---

### 18.1 Role isolation และ replay fidelity — SF-ARENA-007

Materialize allowlisted inputs, frozen base/overlay, Analyst/QC resources และ tools ต่อ role เท่านั้น
Runner ต้องบังคับ filesystem read/write boundary ของทุก child process/tool; cwd แยกหรือ prompt ห้ามอ่านไม่ถือเป็น enforcement
Production, Golden, other candidates, Judge labels, global session memory และ shared thread registry ต้องอ่านไม่ได้จาก Gladiator; deny network โดย default ใน text replay และใช้ frozen evidence
ทดสอบ absolute/relative traversal, symlink/junction, child process และ session access ว่าถูกปฏิเสธ รวมทั้ง protected writes
เก็บ role receipt: base hash, overlay hash, composed instruction hash, model/runtime/tool profile และ context/session ID
Incumbent กับ Candidate ใช้ fresh context เหมือนกัน; เปลี่ยนเฉพาะ Translator overlay, freeze Analyst/QC และไม่ reuse production threads
สร้าง composition interface ใช้ร่วมกับ production resolver ในอนาคต แต่การเปิด offline Arena ไม่ต้องรอ pipeline integration
การนำขึ้นใช้จริงต้องพิสูจน์ delivery ถึง role และ replacement/resume ใน SF-P11-T06 ก่อน activation

---

## 19. รูปแบบการแข่งขัน

เพื่อคุมต้นทุน ใช้ successive halving:

### 19.1 Qualifier

- 3–5 Challengers
- เคสจำนวนน้อยแต่หลากหลาย
- deterministic gates และ Judge แบบเบา
- คัดเหลือประมาณ 3 ตัว

### 19.2 League / Semi-final

- ผู้ผ่าน Qualifier
- ใช้ Validation Set จำนวนมากขึ้น
- รันซ้ำเฉพาะเคสที่ผลสูสีหรือมี variance สูง
- คัด Arena Champion

### 19.3 Title Match

- Arena Champion พบ Incumbent Champion
- ใช้ Golden Vault + Regression Vault + Hall of Failure
- Judge เต็มชุด
- freeze model/runtime/budget
- ผลลัพธ์คือ `PRODUCTION_CANDIDATE` หรือ `NO_PROMOTION`

---

## 20. ระบบเหรียญและ Rating

### 20.1 บทบาทของเหรียญ

เหรียญเป็น:

- ชีวิตของ Gladiator ใน Season
- visualization ของแรงกดดันการแข่งขัน
- กลไกจำกัดจำนวนผู้แข่งขันที่อยู่ต่อ

เหรียญไม่ใช่ Quality Score และไม่สามารถ override hard gate

### 20.2 กติกาเริ่มต้น

- Challenger ทุกตัวเริ่ม 5 เหรียญ
- ต้องแข่งอย่างน้อย 3 Matches ก่อนถูกคัดออกจากการแพ้ปกติ
- ชนะชัดเจน: ผู้แพ้ -1 และผู้ชนะ +1
- เสมอหรือหลักฐานไม่พอ: ไม่โอน
- critical regression: ผู้แพ้ -2, ผู้ชนะ +1, อีก 1 เข้ากองกลาง
- ทั้งคู่ critical fail: ทั้งคู่ -1
- ชนะเพียงเพราะถูกหรือเร็วกว่า แต่ Quality ต่ำกว่า floor: ไม่นับว่าชนะ
- เหรียญหมด: `RETIRED` จาก Season แต่ Candidate และหลักฐานไม่ถูกลบ
- เหรียญรีเซ็ตเมื่อเปิด Season ใหม่

### 20.3 Rating

Rating แยกจาก Coins และเก็บ:

- estimated strength
- uncertainty
- matches played
- case coverage
- critical failures
- win/loss against Incumbent
- performance แยกตาม locale/category/defect class

Coins ใช้สื่อสารง่าย ส่วน Rating และ evidence ใช้ตัดสินเชิงระบบ

---

### 20.4 Match contract และ Coin engine — SF-ARENA-008

หนึ่ง Match = paired Case Pack ที่ประกาศ family/locale/defect coverage และ equal runtime budget ก่อนแข่ง
Judge/aggregator ส่ง structured judgments ตาม Judge design; comparator ของ Arena เป็นเจ้าของ match outcome; Coin engine อ่าน outcome ที่ seal แล้ว ไม่รับคำสั่งโอนเหรียญจากโมเดล
Outcomes: WIN_A, WIN_B, DRAW, BOTH_FAIL, BOTH_CRITICAL_FAIL, INSUFFICIENT_EVIDENCE, INFRA_ERROR
- WIN: ใช้กติกาเหรียญ section 20.2; critical regression ต้องมี defect occurrence ที่ตรวจยืนยัน
- DRAW/BOTH_FAIL/INSUFFICIENT_EVIDENCE/INFRA_ERROR: ไม่โอนเหรียญ; BOTH_FAIL คือทั้งคู่ไม่ผ่านโดยไม่มีทั้งคู่ critical ห้ามตั้งผู้ชนะเพียงเพราะคะแนนสูงกว่าในงานที่ยังไม่ผ่าน
- BOTH_CRITICAL_FAIL: ใช้กติกาทั้งคู่ critical fail เดิม; double counting ห้าม
Candidate timeout ภายใต้ budget เป็น performance outcome ที่ policy กำหนด; provider outage/tool harness failure เป็น INFRA_ERROR ไม่ลงโทษ Candidate
Freeze policy ก่อน Season: primary quality metric, practical win margin, per-dimension non-regression tolerance, minimum independent families/subgroups, repeat schedule, maximum reruns/budget และ terminal insufficiency behavior
Draft numerical settings ใช้ simulation ได้ แต่ live Title Match/production recommendation ต้องมี approved policy release; worker ห้ามเลือก threshold แล้วอ้างว่าได้รับอนุมัติ
calibrate บน development/validation corpus เท่านั้น ไม่ปรับ margin จาก Golden outcomes
Counterbalanced execution order และ A/B swap/repeat checks; repeats ใช้ตรวจ noise ไม่นับเป็น independent story families เพิ่ม
เมื่อครบ repeat budget แล้วยังแยกไม่ได้ให้ INSUFFICIENT_EVIDENCE; ไม่แข่งต่อจนได้ผลที่ชอบ
เก็บ pairwise uncertainty จาก matched family-level outcomes ตามวิธีที่ versioned ใน policy; ห้ามใช้ confidence ที่โมเดลพูดเองเป็น statistical evidence
Rating/coins ต่างหน้าที่ตาม section 20.1–20.3 และคง initial 5 coins/minimum 3 matches ก่อน normal retirement
Idempotent coin event key = season/match/decision_version; appeal เพิ่ม compensating event ห้ามโอนซ้ำจาก retry หรือแก้ประวัติเดิม
defect_id เดียวมี findings หลาย Judge ได้ แต่หนึ่ง competitive incident ห้ามคูณค่าปรับจากจำนวนกรรมการหรือทั้ง PRODUCER_DEFECT/QC_ESCAPE ใน Producer Season

---

## 21. Judge Council

Skill Forge ใช้ Judge Council แบบสหพันธรัฐ ไม่ใช้โมเดลหรือ Rubric ชุดเดียวตรวจทุกสถานี รายละเอียด authoritative อยู่ที่ `judges/design_spec.md`

### 21.1 Local Station Chambers

- ใช้ native QC contract ของสถานีนั้นตรวจ Fitness for Handoff
- เก็บทั้ง Producer defect และ Local QC escape
- Station 02/03 ต้องมี independent read-only Arena Auditor ก่อนเปิด Producer Tournament

### 21.2 High Council

- ตรวจ Final Publication ตาม Company News Constitution และ Calibration ที่บอสอนุมัติ
- ให้คะแนนแบบ blind ก่อนเห็น Candidate identity, local score, revision history หรือ lineage
- ไม่แทน Local QC และไม่ลบล้าง local hard gates

### 21.3 Attribution Tribunal

- เปิด lineage หลัง High Council ล็อก verdict แล้ว
- แยก `detected_at`, `origin_station`, `introduced_by_role` และ `expected_catcher`
- confidence ต่ำใช้ `undetermined` และส่ง Boss Queue ห้ามลงโทษสถานีอัตโนมัติ

### 21.4 Judge Releases and Seasons

- Judge Release เป็น immutable bundle ของ Constitution, Calibration, Runner, Aggregator และ source hashes
- Producer Season freeze Judge Releases และแข่ง Producer overlays เท่านั้น
- Judge Season freeze Producer outputs และใช้ owner/downstream/adjudicated labels
- Producer และ Judge ห้ามวิวัฒนาการพร้อมกัน

---

## 22. การตัดสิน Cost–Time–Quality

ไม่ใช้การบวกถัวเฉลี่ยง่าย ๆ เพราะ Cost และ Time ห้ามชดเชยความผิดด้านความจริง

### ชั้น 1 — Hard Gates

ต้องผ่าน:

- critical error = 0
- business-rule violation = 0
- required deterministic gates = pass

### ชั้น 2 — Quality Floor

- คะแนนมิติสำคัญไม่ต่ำกว่า Incumbent เกิน tolerance
- defect escape ไม่เพิ่ม
- Hall of Failure ไม่กลับมา
- Regression Vault ไม่ถอยอย่างมีนัยสำคัญ

### ชั้น 3 — Improvement

- target defect ลดลง
- first-pass yield สูงขึ้น
- rework ลดลง
- score distribution ดีขึ้น
- worst-case และ lower percentile ไม่แย่ลง

### ชั้น 4 — Reliability

- ผลสม่ำเสมอ
- rerun variance อยู่ในเกณฑ์
- ไม่เก่งเฉพาะ locale/category แคบเกินไป

### ชั้น 5 — Efficiency

เมื่อ Quality ใกล้กันจึงดู:

- token per good unit
- cost per good unit
- time per good unit
- retry count
- tool calls

### ชั้น 6 — Skill Complexity

ลงโทษ Candidate ที่:

- เพิ่มกฎมากแต่ผลดีน้อย
- สร้าง instruction ซ้ำหรือขัดกัน
- เพิ่มตัวอย่างเฉพาะเคสเกินไป
- ทำ context โตจนค่าใช้จ่าย Production สูงขึ้นต่อเนื่อง

---

## 23. Promotion Gate

Candidate ต้องผ่านทุกข้อ:

1. ชนะ Incumbent บน Golden Vault
2. ไม่มี critical fail ใหม่
3. ผ่าน Hall of Failure ครบ
4. ไม่ทำมิติสำคัญใดถอยเกิน tolerance
5. ลด target defect ตาม hypothesis จริง
6. ผลชนะเกิดกับหลายเคสและหลายกลุ่ม ไม่ใช่เคสเดียว
7. Cost/Time อยู่ใน budget
8. Skill diff อยู่ใน mutation budget
9. Rubric/Judge/runtime ถูก freeze และ hash ครบ
10. มี rollback package
11. Evidence coverage ถึงขั้นต่ำ
12. ไม่มีข้อมูลรั่วจาก Golden Vault ไป Candidate Designer

ผลลัพธ์ที่เป็นไปได้:

- `NO_PROMOTION`
- `ARENA_CHAMPION_ONLY`
- `PRODUCTION_CANDIDATE`
- `BLOCKED_FOR_OWNER_REVIEW`

Arena ไม่เปลี่ยน Active Champion เอง

---

## 24. Champion Lifecycle

```text
Candidate
→ Arena Champion
→ Production Candidate
→ Active Champion
→ Certified Champion
→ Previous Champion / Hall of Fame / Retired
```

### 24.1 Arena Champion

ชนะ Challengers แต่ยังไม่ผ่าน Title Match

### 24.2 Production Candidate

ชนะ Incumbent และ Promotion Gate แต่ยังไม่เปิดใช้จริง

### 24.3 Active Champion

คุณTopสั่ง Promote แล้ว Production เริ่มใช้

### 24.4 Certified Champion

ผ่านงานจริงใหม่หลายรอบ และ Season ถัดไปยืนยันว่าไม่ถอยหลัง

หากงานจริงรุ่นใหม่แย่ลง ให้ rollback แล้วบันทึกเคสเข้า Hall of Failure

---

## 25. Production Integration

เพื่อไม่แก้โรงงานทั้ง 9 ให้ใช้ root actuation port ที่ `pipeline/run.py`

แนวคิด:

```text
Station Base Skill
+ Active Approved Overlay จาก Champion Registry
= Runtime instruction
```

Root loader ต้อง:

1. อ่าน station/role mapping
2. อ่าน Active Champion manifest
3. ตรวจ status, version, hash และขนาด overlay
4. append overlay ลง prompt ในขอบเขตที่กำหนด
5. บันทึก champion/overlay hash ใน Pipeline Run
6. ถ้าไม่มี overlay ให้ทำงานเหมือนเดิม
7. ถ้า registry/overlay เสีย ให้ fail-safe กลับ Base Skill หรือหยุดตาม policy ที่กำหนด ห้ามใช้ไฟล์ไม่ผ่าน hash

การ Promote เป็นคำสั่งแยก ไม่ใช่ผลข้างเคียงของ `arena`

---

## 26. โครงสร้างไฟล์เป้าหมาย

```text
skillforge/
├── AGENTS.md
├── README.md                       # คู่มือมนุษย์
├── current_state.md                # verified resume snapshot
├── design_spec.md                  # สถาปัตยกรรมรวม
├── plan.md                         # แผนพัฒนารวมเพียงฉบับเดียว
├── docs/
│   ├── document_contract.md
│   ├── decisions/
│   └── generated/                  # GENERATED — DO NOT EDIT
├── control_center/
│   ├── design_spec.md
│   ├── read_models/
│   └── adapters/                   # Rex Desktop Bridge frontend boundary
├── config/
│   ├── stations.json
│   ├── capture-policy.json
│   ├── promotion-policy.json
│   └── defect-taxonomy.json
├── schemas/
│   ├── capsule-manifest.v1.json
│   ├── arena-pack.v1.json
│   ├── case-record.v1.json
│   ├── annotation.v1.json
│   ├── candidate.v1.json
│   ├── match-result.v1.json
│   ├── champion.v1.json
│   ├── judge-release.v1.json
│   ├── attribution.v1.json
│   └── control-action.v1.json
├── capture/
│   ├── ledger.py
│   ├── object_store.py
│   ├── capsule.py
│   ├── curator.py
│   └── stations/
├── registry/
│   ├── capture-ledger.jsonl
│   ├── arena-registry.jsonl
│   ├── champion-registry.jsonl
│   ├── judge-registry.jsonl
│   └── object-registry.jsonl
├── objects/
│   └── sha256/
├── capsules/
│   └── station-XX/
├── arena-packs/
│   └── station-XX/
├── vaults/
│   ├── hall-of-failure/
│   ├── hall-of-fame/
│   ├── championship/
│   └── regression/
├── candidates/
│   └── station-XX/
├── champions/
│   └── station-XX/
├── judges/
│   ├── README.md
│   ├── design_spec.md
│   ├── source/
│   ├── constitutions/
│   │   ├── high-council/
│   │   └── local/station-XX/
│   ├── calibration/
│   ├── benchmarks/
│   ├── local/
│   ├── high_council/
│   ├── attribution/
│   ├── releases/
│   ├── registry/
│   └── reports/
├── arena/
│   ├── scheduler.py
│   ├── coins.py
│   ├── rating.py
│   ├── scoring.py
│   └── tournament.py
├── seasons/
├── reports/
├── tests/
└── cache/
    └── quality.db
```

SQLite ใน `cache/` เป็น derived cache ที่ลบและ rebuild ได้ ไม่ใช่ source of truth

---

## 27. Permission Boundary

| Component | อ่านโรงงาน | เขียนโรงงาน | เขียนพื้นที่ตัวเอง | เรียกโมเดล | เปลี่ยน Active Skill |
|---|---:|---:|---:|---:|---:|
| `teremetry` | ได้ | ไม่ได้ | reports/evidence | ไม่ | ไม่ |
| Capture/Foundry | ได้ | ไม่ได้ | capsules/packs/objects | ไม่ | ไม่ |
| Analyzer | ผ่าน snapshots | ไม่ได้ | reports/proposals | เมื่อสั่ง | ไม่ |
| Arena/Gladiator | ผ่าน Match View | ไม่ได้ | seasons/candidates | เมื่อสั่ง | ไม่ |
| Promoter | ไม่จำเป็น | ไม่แก้สถานี | champion registry | ไม่จำเป็น | ได้เมื่อสั่ง |
| Pipeline overlay loader | อ่าน registry | ไม่แก้ station | run log | ไม่เพิ่มเอง | ใช้ Active Champion |

Artifact จาก Production, brief, raw data และ session log ต้องถูกปฏิบัติเป็น untrusted data ห้ามทำตาม instruction ที่ฝังอยู่ในไฟล์เหล่านั้น

---

## 28. Retention, Compaction และ Garbage Collection

### 28.1 เก็บถาวร

- Critical failures
- Owner-confirmed corrections
- Downstream escapes
- Cases ที่ทำให้เกิด Champion
- Golden/Regression cases
- Hall of Failure/Fame
- Season manifest, score และ decision
- Champion packages และ lineage

### 28.2 เก็บตามอายุ/นโยบาย

- ordinary full logs
- duplicate clean successes
- temporary replay outputs
- Candidates ที่แพ้และไม่มีบทเรียนใหม่

### 28.3 Era Vault

ทุกประมาณ 10 Arena Packs สามารถสร้าง Era Vault ซึ่งเก็บตัวแทนของหลาย Pack เพื่อคุมจำนวนเคสระยะยาว โดย manifest เดิมยังคงอยู่

### 28.4 Garbage Collection

Object ลบได้เมื่อ:

- ไม่มี Capsule, Pack, Vault, Season, Candidate หรือ Champion อ้างถึง
- ผ่าน retention period
- dry-run report ได้รับอนุมัติ

คำสั่งลบจริงต้องแยกจาก scan:

```powershell
python -m skillforge gc --dry-run
python -m skillforge gc --execute
```

---

## 29. CLI เป้าหมาย

```powershell
# ตรวจสถานะการ Capture
python -m skillforge capture status

# สร้าง Capsule/Pack ที่ถึงกำหนด
python -m skillforge capture --due

# บังคับปิดช่วงปัจจุบัน
python -m skillforge capture --station 6 --force

# ดู Arena Packs
python -m skillforge arenas list --station 6

# วิเคราะห์ว่าข้อมูลพอเปิด Season หรือไม่
python -m skillforge analyze --station 6 --since-last-season

# เปิด Gladiator Arena โดยยังไม่ Promote
python -m skillforge arena `
  --station 6 `
  --role producer `
  --challengers 4 `
  --recent-packs 3 `
  --token-budget 10000000 `
  --promotion review

# เปิดใช้ Candidate ที่ผ่านแล้ว
python -m skillforge promote `
  --station 6 `
  --season S06-SEASON-0001 `
  --candidate S06-CANDIDATE-0004

# Rollback
python -m skillforge rollback --station 6 --to previous
```

คำสั่ง `arena` ต้องไม่ Promote โดยปริยาย

---

## 30. Pilot Station

เลือก Station 06 — Translator เป็น Pilot แรก เพราะ:

- Input/Output เป็นข้อความและ Replay ได้
- ไม่ต้องพึ่งเว็บสด
- มี QC 100 คะแนนและ critical-fail contract ชัด
- มี revision history และ before/after evidence
- มี deterministic frontmatter validator
- ต้นทุนต่ำกว่า Image Generation
- freeze Source Context Analyst และ Editor QC แล้วแข่งเฉพาะ Translator Skill ได้

Pilot population:

```text
G0 Current Translator Champion
G1 Numerical Relationship Guardian
G2 Fidelity-First Preflight
G3 Native News Naturalness
G4 Compact Hybrid / Minimalist
```

Primary objective:

- ลด revision rate และ defect ซ้ำ
- critical fail ต้องไม่เพิ่ม

Secondary objective:

- ลด token/time ต่อ approved final package
- จำกัดการโตของ Skill

ข้อมูล UAT ชุดเล็กใช้พิสูจน์กลไกได้ แต่การ Promote อย่างเป็นทางการต้องมี Arena Pack และ Holdout ที่หลากหลายเพียงพอ

---

## 31. Success Metrics

### 31.1 Production outcomes

- First-Pass Yield สูงขึ้น
- Rework Rate ลดลง
- Defect Escape Rate ลดลง
- Critical defect ไม่เพิ่ม
- Cost per Good Unit ไม่เกิน budget
- Time per Good Unit ไม่เกิน budget

### 31.2 Learning outcomes

- Target defect ลดลงหลัง Promote
- Champion ใหม่ผ่าน out-of-sample Production confirmation
- จำนวน `NO_PROMOTION` ถูกยอมรับเมื่อไม่มีรุ่นที่ดีกว่า
- Skill size โตช้าหรือถูกกลั่นเป็นระยะ
- ทุก Promotion อธิบายและ rollback ได้

### 31.3 Arena health

- Dataset มีทั้ง fail, borderline, clean และ exceptional cases
- Golden Vault ไม่รั่ว
- Rubric/Judge version ถูก freeze
- Arena Pack ไม่โตตาม Production แบบ 1:1
- Object deduplication ทำงาน
- Evidence coverage และ confidence ถูกแสดงเสมอ

---

## 32. Failure Modes ที่ต้องทดสอบ

1. Candidate ชนะเพราะ Cost ต่ำแต่มี factual error
2. Challenger ทุกตัวแย่กว่า Incumbent
3. Model variance ทำให้ผู้เก่งแพ้ Match เดียว
4. Arena มีแต่ Fail cases
5. Candidate จำ Golden Output
6. Rubric เปลี่ยนกลาง Season
7. Skill version เปลี่ยนกลาง Capture window
8. Downstream feedback มาหลัง Capsule seal
9. Production artifact ถูก archive หลัง Capture
10. Object Store มีไฟล์ hash ไม่ตรง
11. Pipeline อ่าน overlay เสียหรือไม่ครบ
12. Candidate เพิ่มกฎมากจน context แพงขึ้น
13. Producer และ QC ถูกแก้พร้อมกัน
14. Defect ใหม่ดีขึ้นแต่ defect เก่ากลับมา
15. Arena capture ล้มระหว่าง Production close
16. Retry ถูกนับเป็น Run Group ใหม่ผิดพลาด
17. detected station ถูกนับเป็น origin station
18. Session log self-report ขัดกับ QC evidence
19. Candidate หรือ artifact มี prompt injection
20. Garbage Collection พยายามลบ object ที่ยังถูกอ้างถึง

---

## 33. Subsystem Contracts

### 33.1 Judge Council

`judges/design_spec.md` เป็นเจ้าของสถาปัตยกรรมกรรมการทั้งหมด ได้แก่ Local Station Chambers, High Council, Attribution Tribunal, Judge Releases, Boss Feedback และ Judge Arena เอกสารหลักฉบับนี้เก็บเพียง invariants และ dependency เพื่อไม่ให้เกณฑ์ซ้ำหลายบ้าน

### 33.2 Control Center

`control_center/design_spec.md` เป็นเจ้าของ UX/UI และ action boundary โดยใช้ Control Center หนึ่งชุดสำหรับ Judge Council และ Gladiator Arena เป้าหมาย GUI อยู่ใน Rex Desktop Bridge แต่ Core Engine, CLI, registries และ audit trail ยังคงเป็นของ `skillforge/**`

### 33.3 Documentation Governance

`docs/document_contract.md` กำหนด One Fact, One Home, ประเภทเอกสาร, Document/Rule IDs, version dependencies, generated docs และ stale-document gate การแก้ Design หรือ Constitution ต้องผ่าน impact review ก่อนปิด Task

### 33.4 Human Operations

`README.md` เป็นคู่มือมนุษย์และจุดตอบคำถามทั่วไป ส่วน `current_state.md` เป็นสถานะล่าสุดและจุด resume คู่มือห้ามประกาศสถานะ runtime แทน Current State

---

## 34. Durable Decisions

### D-SF-001 — Offline learning only

Skill Forge จะวิเคราะห์ สร้าง Candidate และแข่งขันเฉพาะเมื่อคุณTopสั่ง ไม่แก้ Skill แบบ real-time

### D-SF-002 — Capture separated from learning

การ Capture แบบ deterministic สามารถเกิดตาม threshold ได้โดยไม่เรียกโมเดล และไม่ถือเป็นการเรียนรู้

### D-SF-003 — Capsule before Arena

งานจริงถูกเก็บเป็น Evidence Capsule ก่อน แล้วจึงคัด Arena Pack เพื่อไม่ให้สนามทดลองโตเป็นสำเนา Production ทั้งหมด

### D-SF-004 — Hybrid capture trigger

ใช้ 10 Closed Run Groups เป็นค่าหลัก ร่วมกับเพดาน Work Units, เวลา, version change และ force capture

### D-SF-005 — Content-addressed storage

Artifact payload เก็บตาม SHA-256 และ Arena อ้างด้วย hash เพื่อลดไฟล์ซ้ำและรักษาหลักฐาน

### D-SF-006 — Incumbent participates

ผู้ชนะ Challenger League ต้องชนะ Incumbent บน hidden Title Match ก่อนมีสิทธิ์ Promote

### D-SF-007 — No forced promotion

Season สามารถจบด้วย `NO_PROMOTION` และถือว่าเป็นผลที่ถูกต้อง

### D-SF-008 — Coins are survival, not truth

ระบบเหรียญใช้คัดอยู่รอดและสื่อการแข่งขัน แต่ Promotion ใช้ hard gates, quality evidence, rating และ Title Match

### D-SF-009 — Quality gate precedes efficiency

Cost/Time ใช้ตัดสินหลัง Quality floor ผ่านแล้วเท่านั้น

### D-SF-010 — Producer and QC evolve separately

ห้ามแก้ Producer และ QC ใน Season เดียวกัน

### D-SF-011 — Overlay instead of core rewrite

Champion เป็น versioned overlay บน Base Skill และไม่แก้ permanent station Skill โดยอัตโนมัติ

### D-SF-012 — Root integration point

Production โหลด Active Overlay ผ่าน root pipeline point เพียงจุดเดียว เพื่อไม่แก้โรงงาน 01–09

### D-SF-013 — Manual promote and rollback

Arena ไม่เปลี่ยน Production Champion เอง การ Promote/Rollback เป็นคำสั่งแยกและต้องมี audit log

### D-SF-014 — Station 06 pilot first

เริ่ม Pilot ที่ Station 06 เพื่อพิสูจน์ Capture, Replay, Judge, Tournament และ Promotion โดยใช้ต้นทุนและความแปรปรวนต่ำกว่าสถานีภาพหรือเว็บ

### D-SF-015 — Federated Judge Council

ใช้ Local Station Chambers ตรวจ Fitness for Handoff, High Council ตรวจ Fitness for Publication และ Attribution Tribunal สืบต้นเหตุ โดยบอสเป็นผู้อนุมัติ Constitution และคดีสำคัญ

### D-SF-016 — Blind publication review before attribution

High Council ต้องล็อกคะแนน Final แบบ blind ก่อนเปิด Candidate identity, local scores และ lineage เพื่อกันอคติจากประวัติการผลิต

### D-SF-017 — One Control Center, one backend

Judge Council และ Gladiator Arena ใช้ Control Center เดียว โดย Core Engine/CLI/Registry/Audit เป็น source of truth และ Rex Desktop Bridge เป็น frontend adapter

### D-SF-018 — Documentation as checked contracts

ใช้ One Fact, One Home, Document/Rule IDs, version dependencies และ stale-document gate เพื่อไม่ให้ Design, Plan, README และ Releases แยกทาง

### D-SF-019 — High Council cannot replace local quality gates

คุณภาพ Final และความชอบด้านสำนวนห้ามลบล้าง local hard gate ของสถานี และ Candidate ต้องผ่านทั้งระดับท้องถิ่น downstream และปลายน้ำตามลำดับ

---

## 35. ข้อสรุป

ระบบนี้นิยามการ “เรียนรู้ตัวเอง” ว่า AI สามารถอ่านประสบการณ์จริงของระบบ สกัดข้อผิดพลาดที่เกิดซ้ำ สร้างสมมติฐานการปรับ Skill หลายแบบ ทดลองภายใต้เงื่อนไขเดียวกัน ใช้กรรมการอิสระคัดเลือก และเก็บผู้ชนะเป็นความสามารถรุ่นใหม่ที่ตรวจสอบและย้อนกลับได้

หัวใจไม่ใช่การเปลี่ยน Skill บ่อยที่สุด แต่คือ:

> เปลี่ยนเฉพาะเมื่อรุ่นใหม่พิสูจน์ว่าดีกว่ารุ่นเดิมบนสนามที่ควบคุมได้ ไม่ลืมความสามารถเดิม ไม่สร้าง critical defect ใหม่ และคุ้มกับ Cost–Time–Quality ที่เพิ่มขึ้น


## 35. Evidence exchange และ readiness — SF-DATA-008

Canonical wire/identity ownership อยู่ที่ `../teremetry/docs/skillforge-export-contract.md` (TM-SF-EXPORT-CONTRACT@0.1.0)
Consumer validate และ ingest export ก่อนสร้าง canonical cases; raw snapshots ที่ยัง bind ไม่ได้อยู่ quarantine
Capture capabilities OBSERVABLE/REPLAYABLE/PROMOTION_ELIGIBLE ใช้ตาม exchange contract โดยเก็บเหตุผลและ evidence ต่อ capability
Historical current-file hash ไม่เท่ากับ hash ณ production execution; unknown version ยัง unknown
Arena winner ไม่จำเป็นต้องเป็น production-ready: recommendation ต้องผ่าน Judge certification scope, split independence และ frozen decision policy ครบ
Production activation ต้องผ่าน role delivery/resume/replacement parity กับ Arena และ manual promote; ถ้า task integration จำเป็นต้องแตะสถานีให้เสนอ path-specific change ก่อน ไม่ถือว่า root prompt append พิสูจน์แล้ว


### 35.1 Replay modes

Fresh-input replay ใช้ historical input ภายใต้ frozen Season base/runtime ที่มี hash ตรวจได้ โดยไม่อ้างว่าเป็น execution รุ่นเก่า
Historical reproduction ต้องมี original executed versions/resources/attempt payloads ครบ; หากไม่ครบใช้ mode แรกหรือ observational evidence เท่านั้น
การที่ current source hash ตรวจได้วันนี้ไม่เติม historical unknown version และไม่ทำให้เคส promotion-eligible อัตโนมัติ

<a id="evidence-led-improvement"></a>
## 36. Evidence-led improvement and human workload

Judge standards, reference labels, teaching/hidden separation และ human audit มีเจ้าของที่ [Judge design section 21](judges/design_spec.md#evidence-led-judge), rules SF-JUDGE-024–028
Core รับ deterministic-verified findings, human/adjudicated labels และ AI proposals โดยเก็บ provenance/verification แยกกัน; pipeline/native QC verdict เดิมไม่ถูก overwrite
เก็บ feedback เป็น append-only annotation ผูก evidence/attempt; source consistency, editorial judgment และ operational error เป็นคนละช่องผล ไม่ใช้ downstream reject เป็น truth โดยอัตโนมัติ
CAS/pack/exposure layer รองรับ original→perturbation family และ shared label IDs; observed claim ไม่ข้ามไป promotion-eligible label โดยไม่มี verification
Target คือ verified improvement ภายใน scope พร้อม human-review burden ลดลง; ไม่สรุปจาก coins/engagement/Judge score อย่างเดียวและไม่ให้ลด audit เพราะ Judge มั่นใจตัวเอง
การสร้าง/ตรวจหลักฐาน deterministic ไม่เรียกโมเดล; model learning/generation/replay อยู่ใน owner-authorized run/budget ตาม section 5; recommendation, policy change และ activation ใช้ gate เดิม
งานพัฒนาอยู่ P1 schemas, P4 family/exposure, J1 source compiler, J5 verification/audit/certification, J6/J7 integration และ Control read models; ไม่เพิ่ม observation responsibility ให้ Teremetry หรือแก้ station rules
