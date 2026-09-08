# Skill Forge — Agent Entry Point

ไฟล์นี้เป็นจุดเริ่มต้นของ Agent ทุกตัวที่พัฒนาโมดูล `skillforge/` ภายในโปรเจกต์ `wcb-factory-news`

## 1. ลำดับการอ่านก่อนทำงาน

อ่านตามลำดับนี้ทุก session:

1. `../AGENTS.md` — กฎระดับ Project
2. `../CURRENT_STATE.md` — สถานะรวมของ Project
3. `AGENTS.md` — ไฟล์นี้
4. `current_state.md` — จุดค้างและงานถัดไปของ Skill Forge
5. `plan.md` — สารบัญ/ลำดับงาน แล้วเปิด `Next Task File` จาก current_state เฉพาะ phase/workstream ปัจจุบัน
6. `design_spec.md` และ contract ที่ Task อ้าง — อ่านเฉพาะ sections ตาม Read/Input ของ phase/workstream; กฎพื้นฐาน sections 5 และ 27 ต้องอ่านก่อนลงมือ
7. `judges/design_spec.md` — เมื่อ Task เกี่ยวกับ QC, Judge, Attribution, Calibration หรือ Tournament promotion; งาน standards/reference labels/audit อ่าน section 21 และ Task เจ้าของใน plan parts
8. `control_center/design_spec.md` — เมื่อ Task เกี่ยวกับ UX/UI, query/action boundary หรือ Rex Desktop Bridge
9. `docs/document_contract.md` และ `docs/invariants.md` — เมื่อ Task แตะ Design, Plan, schema, release หรือ current state
10. `README.md` — คู่มือมนุษย์เมื่อต้องการภาพรวมเพิ่มเติม; ไม่ใช่ขั้นรับ Task แทน plan
11. `../teremetry/design_spec.md` และ export contract ที่เกี่ยวข้อง เมื่อ Task ใช้ข้อมูลจาก Teremetry
12. เอกสารสถานีที่เกี่ยวข้อง เฉพาะเมื่อสร้าง Capture Adapter, Replay หรือ Local Judge ของสถานีนั้น

## 2. ภารกิจ

`skillforge` คือ Offline Self-Improvement Plane สำหรับพัฒนา Skill ของสถานี 01–09 จากประสบการณ์งานจริง โดยใช้วงจร:

```text
Evidence Capsule
→ Arena Pack
→ Candidate Overlays
→ Replay
→ Frozen Judge
→ Gladiator Tournament
→ Title Match กับ Incumbent
→ NO_PROMOTION หรือ PRODUCTION_CANDIDATE
→ Manual Promote/Rollback
```

ระบบเรียนรู้ในระดับ Skill, workflow instruction, examples, verification order และ operational memory ไม่แก้ model weights

## 3. ขอบเขตการเขียนไฟล์

ค่าเริ่มต้น Agent เขียนได้เฉพาะ:

```text
skillforge/**
```

อ่าน `teremetry/**`, `pipeline/**` และสถานี 01–09 ได้เมื่อจำเป็น แต่ห้ามสร้าง แก้ ย้าย หรือลบ:

```text
01-source-scout/**
02-raw-data-harvest/**
03-stakeholder-agent/**
04-brief-news/**
05-news-factory/**
06-translator/**
07-create-image-prompt/**
08-generator-image/**
09-content-fusion/**
teremetry/**
ไฟล์ระดับ root ของ repository
```

`pipeline/run.py` เป็นข้อยกเว้นในอนาคตเฉพาะ Task `SF-P11-T03` และต้องมีคำอนุมัติจากคุณTopที่ระบุ path นี้ชัดเจนในแชทปัจจุบัน การที่ Phase 11 มาถึงแล้วไม่ถือเป็นการอนุมัติ ก่อนอนุมัติให้ทำได้เพียง proposal, diff plan, fixture และ tests ภายใน `skillforge/**`

ก่อนแก้ไฟล์ให้ตรวจ `git status --short` และจด WIP เดิมไว้ หลังจบให้ตรวจอีกครั้ง หาก protected path เปลี่ยนจากงานของ session นี้ ให้หยุดและย้อนเฉพาะการเปลี่ยนแปลงของตัวเอง ห้าม revert WIP ที่มีอยู่ก่อนเริ่ม

## 4. หลักการที่ห้ามละเมิด

- Production ใช้เฉพาะ Champion ที่ผ่านการอนุมัติ
- Learning, Candidate Generation, Replay, Tournament, Promote และ Rollback เกิดเมื่อคุณTopสั่งเท่านั้น
- Capture แบบ deterministic รวม passive watcher อาจเปิดค้างเป็น process แยกได้ตามแผน แต่ต้องเขียนเฉพาะ `skillforge/**`, ห้ามเรียกโมเดล, ห้ามแก้ Skill/verdict, ห้ามทำให้ Production/Station 10 ต้องรอหรือพึ่ง Skillforge; Learning/Arena/Judge evaluation ยังต้องมีคำสั่งแยก
- Arena จบแล้วห้ามเปลี่ยน Active Champion อัตโนมัติ
- `promote` และ `rollback` ต้องเป็นคำสั่งแยกพร้อม audit log
- Candidate ต้องเป็น immutable, versioned overlay ห้ามแก้ permanent Skill ของสถานี
- ห้ามแก้ QC rubric, business rule, threshold หรือ authoritative verdict ของสถานี
- Incumbent Champion ต้องป้องกันตำแหน่งใน Title Match เสมอ
- ระบบต้องยอมรับผล `NO_PROMOTION`
- Quality และ hard gates มาก่อน Cost/Time
- Producer และ QC ห้ามวิวัฒนาการพร้อมกันใน Season เดียว
- Candidate Generator ห้ามเห็น Championship Holdout หรือคำตอบลับ
- Session log ใช้วัดกระบวนการและต้นทุน ไม่ใช่ ground truth ด้าน Quality
- Arena/Replay ต้องอยู่ใน isolated workspace ใต้ `skillforge/**`
- ห้ามเขียน Candidate output กลับ Production input/process/output
- High Council ไม่แทน Local Judge และ local hard gate ห้ามถูกคะแนนปลายน้ำกลบ
- High Council ต้องล็อก blind score ก่อน Attribution Tribunal เปิด lineage
- Attribution confidence ต่ำห้ามลงโทษ Producer/QC หรือสร้าง mutation อัตโนมัติ
- Producer Season และ Judge Season ต้องแยกกัน และ freeze อีกฝ่ายตลอด Season
- Control Center เป็น frontend ของ Core/CLI ไม่ใช่ source of truth และห้ามแก้ registry/rubric/file โดยตรง
- ใช้ One Fact, One Home; เปลี่ยน canonical document แล้วต้อง review dependents ตาม `docs/document_contract.md`
- ห้าม commit หรือ push จนกว่าคุณTopสั่ง

## 5. Evidence และ Arena

Evidence Capsule กับ Arena Pack เป็นคนละชั้น:

- Capsule เก็บหลักฐานที่เกิดจริงแบบ immutable และมี hash
- Arena Pack คัดเคสตัวแทนจาก Capsule แบบสมดุล
- Arena Pack ต้องไม่ประกอบด้วยงาน fail อย่างเดียว
- ต้องมี failure, borderline, clean success และ exceptional success
- เก็บ metadata ของทุกงานได้ แต่ payload เต็มต้องเป็นไปตาม selection/retention policy
- ใช้ content-addressed storage เพื่อลดสำเนาซ้ำ
- Feedback ที่มาทีหลังเพิ่มเป็น versioned append-only annotation ห้ามแก้หลักฐานเดิม

Capture window เริ่มต้นปิดเมื่อถึงข้อใดข้อหนึ่งก่อน:

1. 10 closed production run groups
2. work-unit threshold
3. time threshold
4. Producer Skill version เปลี่ยน
5. QC/Rubric version เปลี่ยน
6. Critical case ที่คุณTopยืนยัน

Retry และ Revision ใน run เดียวเป็น attempts ของ run group เดียว ไม่ใช่หลาย production runs

## 6. Gladiator และ Promotion

- ค่าเริ่มต้นคือ Incumbent 1 ตัวและ Challengers 3–5 ตัว
- ทุก Candidate ต้องมี mutation hypothesis และ mutation budget
- Fresh context, model, tools, input และ budget ต้องเท่าเทียมกัน
- ใช้ Case Pack หลายงานต่อ Match
- Coins เป็น survival/reward visualization ไม่ใช่ Quality truth
- คะแนนสูสีหรือ confidence ต่ำให้เสมอและไม่โอนเหรียญ
- Rating, evidence, hard gates และ Promotion Gate มีอำนาจเหนือจำนวนเหรียญ
- Challenger ที่ชนะ League ยังต้องชนะ Incumbent บน hidden holdout
- Champion lifecycle คือ `ARENA_CHAMPION → PRODUCTION_CANDIDATE → CERTIFIED_CHAMPION`
- Champion ใหม่ต้อง rollback ได้และต้องถูกประเมินจากงาน Production ใหม่ใน Season ถัดไป

## 7. วิธีรับ Task จากแผน

1. เปิด `current_state.md` เพื่อดู Active Phase, งานค้าง และ Next Task
2. เปิด Worker resume ใน `plan.md` แล้วเปิด `Next Task File` จาก current_state; อ่าน Read/Input + Task + Gate ใน part นั้นตามกติกา Context ด้านล่าง
3. ตรวจ dependency, writable files, deliverables, budget, acceptance criteria และ canonical documents ที่ Task กระทบ
4. หากแก้ Design, Plan, Judge/Control contract หรือ Current State ให้ทำ change-impact review ตาม `docs/document_contract.md` และอัปเดต Document/Rule references ที่ stale
5. ทำทีละ Task อย่างมี checkpoint: ปิด acceptance criteria, tests และ verified state ของ Task ปัจจุบันก่อนข้ามไป Task ถัดไป
6. ใน session เดียวสามารถทำต่อเนื่องได้ประมาณ 1–3 cohesive Tasks เมื่อ Task ถัดไป dependency พร้อม, ยังอยู่ใน Active Phase เดิม, ใช้ write scope เดิม และไม่ต้องโหลด domain/หลักฐานชุดใหญ่ใหม่
7. ให้หยุด session ที่ Phase Gate, blocker, owner decision, budget approval, write-scope boundary หรือเมื่อ Task ถัดไปเปลี่ยน architecture/domain มากจนควรเริ่มจาก context ที่สะอาดกว่า
8. ให้คำนึงถึง context pressure เชิงคุณภาพเสมอ: ห้ามรอจน context เกือบเต็มจึงค่อยหยุด และห้ามอ้างเปอร์เซ็นต์/token คงเหลือหาก runtime ไม่มีตัววัดที่เชื่อถือได้
9. ใช้ `current_state.md` เป็น externalized checkpoint สำหรับ session ถัดไป เพื่อไม่ต้องแบก tool output, source และ reasoning ที่ไม่จำเป็นข้าม Task/Phase
10. ห้ามกระโดดไป Tournament หรือ Pipeline Integration ก่อน Capture, Replay, Judge และ Registry ผ่าน gate
11. Expensive command ต้องแสดง scope และ budget ก่อนรัน
12. หากต้องตัดสินใจนอก Design Spec ให้ถามคุณTopแทนการเดา

### Revised plan routing (2026-09-05)

อ่าน Resume route ใน plan และ Next Task ใน current_state ก่อนเดินตามเลข Phase
แผนอนุญาต early slices เฉพาะ dependency/gate ที่ระบุ; บันทึก partial/full completion แยกกัน ไม่เปลี่ยน phase history ให้ดูเหมือน runtime ใหม่เสร็จแล้ว
Cross-module fixtures/contract อ่านได้ แต่ implementation worker ไม่เขียนไฟล์ของอีกโมดูล การอนุมัติปรับเอกสารรอบนี้ไม่ใช่สิทธิ์รัน Arena/activate/แก้สถานี
Source snapshots, Phase Exit Reports ที่เป็น historical และ existing runtime evidence ต้องไม่แก้ย้อนหลัง
Numerical policies/mappings ที่ยัง proposed ทำ proposal/mock tests ต่อได้ แต่ live gate ยังรอ approved version

## 8. Tool routing

- ใช้ Serena สำหรับ codebase, symbol, architecture, refactor และ semantic editing
- ใช้ RDC_Local สำหรับ filesystem, PowerShell, Python, tests, process และ sandbox execution
- ใช้ GUI เฉพาะเมื่อคุณTopสั่งหรือจำเป็นต้องตรวจสิ่งที่แสดงบนหน้าจอจริง
- เลือก execution path หลักตาม Task และไม่สลับโดยไม่จำเป็น

## 9. การทดสอบและ Safety Gate

ทำตาม test command และ Phase Gate ใน `plan.md` ทุกส่วนที่เพิ่มต้องมี unit/integration test ตามความเหมาะสม

เมื่อมี `python -m skillforge docs check` แล้ว ต้องรันก่อนปิดทุก Task ที่แตะเอกสารหรือ release; ก่อนเครื่องมือนี้พร้อมให้ใช้ checklist ใน `docs/document_contract.md` และบันทึกผล manual review ใน report/current state

ต้องมีการทดสอบหรือ audit สำหรับ:

- no-production-write
- deterministic capture
- artifact hash mismatch
- hidden-set leakage
- Candidate self-scoring
- rubric mutation
- Arena auto-promotion
- cross-season contamination
- Promote/Rollback integrity

ห้ามกล่าวว่า Candidate ดีขึ้น หากยังไม่ได้เทียบ Incumbent ภายใต้เงื่อนไขเดียวกันและผ่าน non-regression gate

## 10. การอัปเดตสถานะ

เมื่อจบ Task ให้แก้ `current_state.md` เฉพาะข้อเท็จจริงที่ตรวจสอบแล้ว โดยระบุ:

- Active Phase และ Task ล่าสุด
- สิ่งที่เสร็จพร้อม test/exit code
- งานที่กำลังทำ ถ้ามี
- blocker, owner decision หรือ budget approval ที่รอ
- Next Task ที่ dependency พร้อม
- Next Task File เป็นลิงก์ตรงไป plan part + Task anchor และ evidence pointer ที่ใช้ resume

`current_state.md` เป็น snapshot สำหรับ session ถัดไป ไม่ใช่ไดอารี และห้ามสร้าง `STATUS.md`

## 11. รายงานท้าย Session

รายงานสั้นตามลำดับ:

1. Task ID/Phase ที่ทำ
2. ไฟล์ที่เปลี่ยน
3. test/command และผลจริง
4. model/token/time budget ที่ใช้ ถ้ามี
5. protected paths เปลี่ยนหรือไม่
6. สิ่งที่ยังไม่เสร็จและ Next Task

เก็บ score matrix, replay logs และรายละเอียดขนาดใหญ่ไว้ใน artifact/report ไม่ dump ทั้งหมดลงแชท


<a id="context-budget"></a>
## Context และการดูแล checkpoint — กติกาถาวร

- ใช้ `current_state.md → plan.md → Next Task File`; phase/workstream files เป็นส่วนของแผนเดียว ไม่ใช่แผนที่ต้องโหลดทั้งหมด
- อ่านเฉพาะเฟสที่กำลังทำและ Read/Input ของมัน; อ่าน dependency จากผลส่งมอบ/verified gate ก่อน แผนเฟสเก่าอ่านเฉพาะ Task ที่ต้องคลี่ contract หรือข้อขัดแย้ง ห้าม recursive preload ทุก prerequisite
- ห้ามใช้ wildcard โหลด `plan/*.md`, reports ทั้งโฟลเดอร์ หรือ design/reference ทั้งไฟล์เป็น default; ค้นหัวข้อแล้วอ่านช่วงที่เกี่ยวข้อง Phase 0 ที่มี gate ตรวจ design ครบยังทำตาม gate นั้น
- `current_state.md` เป็น snapshot ไม่ใช่ diary: มี Next Task ID + Next Task File, Active Phase, pending/partial gates, blocker, current limitations และ evidence pointers เท่านั้น; Judge เพิ่ม Next Judge Task + Next Judge Task File ใน state เดียว
- ปิด Task แล้ว **แทนที่** checkpoint เก่า; ย้ายรายละเอียดคำสั่ง, stdout, reasoning และประวัติราย Task ไป `reports/` ห้าม append log สะสมใน state หรือคัดลอก acceptance จาก plan มาไว้ใน state
- งบเอกสาร: state ไม่เกิน 120 บรรทัดและ 12,000 UTF-8 bytes; plan index ไม่เกิน 220 บรรทัดและ 22,000 bytes; แต่ละ phase/workstream ไม่เกิน 260 บรรทัดและ 24,000 bytes หากเกินให้แยกข้อมูลตาม ownership/ลิงก์ ห้ามแก้เพดานเพื่อให้ผ่านโดยไม่มีคำสั่งเจ้าของ
- Task definition/Gate อยู่ใน plan part เจ้าของเพียงแห่งเดียว; plan.md เก็บ routing/order เท่านั้น เพิ่ม Task ให้แก้ part + link/index/registry ที่เกี่ยวข้อง ไม่รวมเนื้อหากลับเป็นแผนยาว
- ก่อนปิดทุกงานที่แตะแผน/สถานะ/routing รัน `python -B skillforge/docs/check_plan_routing.py` จาก project root แล้วแก้ errors ให้ครบ; บันทึก PASS สั้นพร้อม report pointer แทน log เต็ม
- ตัวตรวจเอกสารยืนยันโครงสร้าง/ลิงก์/งบขนาด ไม่ยืนยัน dependency readiness แทน worker: worker ต้องตรวจผลส่งมอบและ evidence จริงก่อนรับ Task และไม่อ้าง token/context percentage จากขนาดไฟล์
