# SF-PLAN — Shared reference

**Document ID:** `SF-PLAN-REFERENCE`  
**Version:** `0.5.1`  
**Depends on:** `SF-PLAN@0.5.2`

เอกสารอ้างอิงของแผน: อ่านเฉพาะหัวข้อที่ Task ใช้ ห้ามโหลดทั้งไฟล์เป็นค่าเริ่มต้น เลข section เดิมคงไว้เพื่อให้ค้นอ้างอิงได้

<a id="revision-requirements"></a>

**Depends on:** `SF-DESIGN@0.5.0`, `SF-JUDGE-DESIGN@0.4.0`, `SF-CONTROL-CENTER-DESIGN@0.2.1`, `SF-DOC-CONTRACT@0.1.4`, `TM-SF-EXPORT-CONTRACT@0.1.0`  
**สถานะของ revision เดิม:** บันทึกขอบเขตการปรับแผนครั้งก่อน; runtime ล่าสุดดู ../current_state.md
**วันที่:** 2026-09-07  
**เอกสารแม่:** `skillforge/design_spec.md` v0.5.0  
**Judge Council:** `skillforge/judges/design_spec.md` v0.4.0  
**Control Center:** `skillforge/control_center/design_spec.md` v0.2.1  
**Document Contract:** `skillforge/docs/document_contract.md` v0.1.4  
**เป้าหมาย Pilot:** Station 06 — Translator  

---

## Resume / execution route — 2026-09-05 revision

สถานะและ Next Task ให้ใช้ current_state.md เท่านั้น. ไม่มี Judge/consumer/CLI ใหม่ถูก implement ในงานปรับแผน
Task IDs เดิมคงไว้; added tasks ที่ลงท้าย T00 เป็น prerequisite เฉพาะ ไม่สั่งย้อนทำ Phase 0
Execution order ใช้ section 5/11 ใน ../plan.md และ task dependencies; permitted early slices ข้ามเลข Phase ได้เมื่อ gate ของ slice ผ่านและบันทึกใน current_state ไม่ถือว่า full Phase complete
Offline Pilot จบถึง recommendation ก่อน P10/P11 activation; Production role routing เป็น gate ก่อน activation ไม่ใช่ก่อนสร้าง Arena
Coins เป็นส่วนของ Pilot ตามเดิม; ไม่เลื่อนไปเป็น optional visualization เฉย ๆ
Cross-module contract owner: [TM-SF-EXPORT-CONTRACT](../../teremetry/docs/skillforge-export-contract.md). หลัง owner แจ้ง polling architecture ให้ consumer รอ versioned successor contract + provider-owned golden fixtures ที่ประกาศแทนการยึด legacy TM-P14 fixture เป็น polling acceptance; ระหว่างรอทำ provider-independent runway ตาม [plan §11](../plan.md#runner-teremetry-wait-gate) และห้าม fallback สร้าง normalized resolver เอง
Numerical match/certification thresholds และ unresolved source calibration mapping เป็น pending policy decisions: worker สร้าง proposal/simulation/tests ได้ แต่ห้ามเปิด live certification/Title Match โดยตั้งค่าแล้วอ้างอนุมัติเอง

### งานที่ต้องตามให้ครบจาก design revision

ตารางนี้ชี้ Task เจ้าของรายละเอียด ให้ตรวจแถวที่เกี่ยวข้องร่วมกับ acceptance ของ Task ก่อนปิดงาน

| ประเด็น | Task ที่รับผิดชอบ / จุดตรวจ |
|---|---|
| รับ canonical identity/native QC จาก Teremetry โดยไม่สร้าง resolver ซ้ำ | SF-P2-T00 หลัง successor Provider Gate ใน plan §11.2 ผ่าน; legacy fixture ใช้ backward compatibility เท่านั้น; Phase 5 payload adapter ใช้ normalized export |
| เก็บงาน production เป็นสนามและไม่ทำ revision หายระหว่างรอ Capsule | SF-P3-T00 receipts/loss ledger; SF-P11-T00 เสนอ retention handshake แยกภายหลัง; manual capture ต้องบอกสิ่งที่เก็บไม่ทัน |
| Readiness, family splits, near duplicates และ holdout exposure/reuse | SF-P4-T00 → SF-P4-T05/T06; family เดียวไม่ข้ามชุด และ rerun ไม่กลายเป็น independent family |
| Replay แยกสิทธิ์/ข้อมูล/role พร้อม frozen instruction receipts | SF-P6-T00 → SF-P6-T03/T04; SF-P11-T06 พิสูจน์ production role delivery/resume/replacement ก่อน activation โดยไม่ขวาง offline Arena |
| Judge source mapping และ label provenance | SF-J1-T00 → SF-J1-T02; ตรวจ A5 So What เทียบ v3 A5 Why/How และ A6 Significance รวม genre/B7; unresolved mapping ไม่เข้า active calibration และไม่แก้ source ต้นฉบับ |
| Structured JudgmentRecord, deterministic aggregation และ blind views | SF-P7-T03/T04/T08 และ SF-J2-T01 / SF-J3-T03 ตาม Judge design section 20; score cap ไม่ถูกตีเป็น hard veto เอง |
| Judge ประเมินได้แค่ขอบเขตที่มีหลักฐาน | SF-J3-T00 → SF-P7-T00; article rubric ไม่รับรอง image/package; unsupported dimensions แสดง pending |
| Judge certification และ QC effectiveness มีหลักฐานอิสระ | SF-J5-T00/T01/T02/T03/T04 → SF-P7-T09; freeze acceptance ก่อน benchmark, แยก family calibration/heldout และ mock mechanics ไม่ใช่ accuracy |
| แยกจุดพบ defect จากต้นเหตุ/ผู้ควรตรวจพบ พร้อม appeal | SF-J4-T01/T02/T03/T04 และ SF-P7-T06; inherited weakness ไม่ลงโทษ Translator เป็น defect ใหม่โดยไม่มีหลักฐาน |
| Coins ยังเป็นส่วนของ Pilot แต่ตัดสินจาก evidence ภายใต้ policy ที่ freeze | SF-P9-T00 → SF-P9-T03/T05/T07; กำหนด margin, family count, bounded repeats, outcome/error policy และ idempotent/compensating events ก่อน live Season |
| พิสูจน์ offline mechanics แล้วแข่งจริงก่อน production activation | SF-P12-T00 → Phase 12 offline gate; Phase 10/11 activation และ path authorization เป็น branch ถัดไปตาม dependencies |

**Pending decisions อยู่กับ Task เจ้าของ:** source mapping ใน SF-J1-T00, certification thresholds ใน SF-J5-T00, match/reuse policy ใน SF-P9-T00 รอ approved version ก่อน live gate ที่ใช้ค่านั้น; ทำ skeleton/proposal/simulation ที่ dependency พร้อมต่อได้
การอนุมัติปรับเอกสารไม่ใช่ approval ของ numeric policy, model budget, production paths หรือ active release และไม่ทำให้ runtime task COMPLETE

### Pending Runner/Teremetry polling compatibility — 2026-09-08

สถานะ: architecture target ได้รับอนุมัติจาก owner แต่ versioned provider contract/schema ใหม่ยังไม่ยืนยัน ดังนั้น Skillforge/Judge เตรียม consumer boundary และ tests ได้ แต่ห้ามตั้งชื่อ wire fields หรือสร้าง schema ฝั่ง Teremetry แข่งกัน; shared contract owner ยังคงเป็น Teremetry.

| Requirement | Skillforge/Judge owner | Current handling |
|---|---|---|
| runner session/batch/job/stage attempt ไม่ conflated | SF-P2-T00/T01 | harden consumer acceptance; รอ provider contract |
| durable event dedup, missing-event gap, out-of-order partial evidence | SF-P2-T00/T02 + P3 receipts | idempotence/gap foundation มีแล้ว; event contract รอ provider |
| job + market/locale + revision binding และ 09 join | SF-P2-T00 + SF-P4-T00 + SF-P5-T01–T03 | family/attempt protection มีแล้ว; final binding รอ provider authority |
| output exists != QC PASS | SF-P2-T01 + SF-P5-T04 + SF-J3-T02 | explicit acceptance added; native verdict authority unchanged |
| sequential baseline + polling execution mode | SF-P2-T00 + SF-P4-T02 + SF-J5-T03/J6-T04 | keep legacy compatibility; mode-aware comparison required |
| elapsed/active/waiting time under concurrency | SF-J5-T03/J6-T04 | no additive parallel elapsed; provider semantics required |
| pending/failed/missing evidence in Judge selection/scoring | SF-J3-T02 + SF-J5-T03 | explicit status separation; insufficient evidence cannot become PASS |

Consumer compatibility fixture requirements live under `skillforge/tests/fixtures/runner_compatibility/` and are semantic scenario descriptors only until the provider publishes a versioned wire contract. Provider conformance tests must cover both legacy sequential fixtures and the new contract after freeze.

<a id="shared-rules"></a>
## 1. วัตถุประสงค์ของแผน

แผนนี้แปลง Design Specification ให้เป็นงานพัฒนาแบบแบ่ง Phase และ Task เพื่อให้ Agent หลายตัวรับช่วงต่อได้โดยไม่ต้องตีความสถาปัตยกรรมใหม่

กติกาการทำงานร่วมกัน:

1. อ่าน root AGENTS/CURRENT_STATE และ module AGENTS/current_state แล้วใช้ ../plan.md → ไฟล์ Phase ปัจจุบัน; design อ่าน sections ตาม Read/Input
2. Task ด้านกรรมการ, UI หรือเอกสารต้องอ่าน `judges/design_spec.md`, `control_center/design_spec.md` หรือ `docs/document_contract.md` ตามขอบเขต
3. ห้ามหลาย Agent เขียนไฟล์เดียวกันพร้อมกัน
4. ทุก Task ต้องระบุ input, output, dependency และ acceptance criteria
5. ใช้ Python standard library เป็นค่าเริ่มต้น เว้นแต่มีเหตุผลและได้รับอนุมัติให้เพิ่ม dependency
6. ห้ามเรียกโมเดลใน Capture path
7. ห้ามแก้โรงงาน 01–09 ใน Phase Foundation และ Pilot Capture
8. ห้ามแก้ permanent Skill, Rubric หรือ business rule ระหว่างพัฒนา Arena
9. ทุกคำสั่งที่อาจลบหรือ Promote ต้องมี `--dry-run` หรือคำสั่งแยกจาก read-only operation
10. Source of truth ใช้ JSON/JSONL/manifest/hash; SQLite เป็น cache ที่ rebuild ได้เท่านั้น
11. Core Engine และ CLI ต้องเสร็จก่อน Control Center เปิด write actions
12. Producer Season ต้อง freeze Judge Releases และ Judge Season ต้อง freeze Producer outputs
13. ใช้ One Fact, One Home และ dependency review ตาม `docs/document_contract.md`
14. ทุก Phase ต้องจบด้วย test evidence, docs/state review และสรุปไฟล์ที่เปลี่ยน

---

## 2. Definition of Done ระดับระบบ

รายการต่อไปนี้เป็น full-system DoD; offline Pilot gate อยู่ section 6 ไม่ต้องรอ Production integration หรือ GUI:

1. ตรวจพบ Closed Run Groups ของ Station 06 โดยไม่แก้ Production
2. สร้าง Evidence Capsule ที่มี manifest, case census, hashes และ annotations
3. สร้าง Arena Pack แบบ balanced sampling โดยไม่เรียกโมเดล
4. Replay Candidate overlays บน Input เดียวกันใน isolated workspace
5. ใช้ deterministic gates และ frozen Station 06 QC rubric ตัดสิน
6. รัน Qualifier, League และ Title Match พร้อมระบบเหรียญ
7. สร้างผล `NO_PROMOTION` หรือ `PRODUCTION_CANDIDATE` ได้อย่างถูกต้อง
8. Arena command ไม่แก้ Active Champion
9. Promote/Rollback เปลี่ยนเพียง Champion Registry/Active pointer
10. Pipeline สามารถอ่าน Active Overlay ผ่าน root integration point และบันทึก version/hash
11. Candidate ที่มี regression หรือ critical fail ไม่สามารถ Promote ได้
12. ทุกผลย้อนตรวจได้จาก Season manifest และ artifact hashes
13. Station 06 Local Judge Release ถูก freeze และตรวจย้อนถึง native QC sources ได้
14. High Council, Attribution และ Boss Queue มี contract ชัด โดยไม่ใช้คะแนน Final กลบ local hard gate
15. Producer Season และ Judge Season แยกกันและมี tests กันการเปลี่ยนพร้อมกัน
16. คู่มือมนุษย์, Judge quick guide และเอกสาร Design อ้างกันถูกต้อง
17. Document dependency/stale review ผ่านก่อนปิด Phase
18. Control Center read-only MVP แสดง state, Judges, Champions, Packs และ Seasons จาก backend เดียวกันได้ โดย write actions ยังปิดเป็นค่าเริ่มต้น

---

## 3. ภาพรวม Phase

| Phase | ชื่อ | เป้าหมาย | Dependency |
|---|---|---|---|
| 0 | Contract Freeze | ล็อกศัพท์ ขอบเขต และกติกา | ไม่มี |
| 1 | Module Skeleton & Schemas | สร้างโครงโมดูลและสัญญาข้อมูล | Phase 0 |
| 2 | Run Identity & Capture Ledger | ระบุ Run Group, Attempt, Work Unit และ eligibility | Phase 1 |
| 3 | Object Store & Evidence Capsule | เก็บหลักฐานแบบ hash และ immutable capsule | Phase 2 |
| 4 | Arena Pack Curator | คัดเคสสมดุลและ seal Arena Pack | Phase 3 |
| 5 | Station 06 Capture Adapter | bind/copy payload จาก normalized export และ backfill Pilot | Phase 2–3; ไม่รอ Phase 4 seal |
| 6 | Replay Sandbox | รัน Candidate บน Input เดิมโดยไม่แตะ Production | Phase 4 sealed pack + Phase 5; isolation fixtures เริ่มหลัง P1 |
| 7 | Pilot Judge Council & Quality Scoring | สร้าง Station 06 Local Chamber, Judge Release และ scoring hierarchy | Phase 5–6 + Judge J0–J2 |
| 8 | Candidate Generator & Overlay Compiler | สร้าง Skill candidates แบบมีสมมติฐานและเพดาน | Phase 5–7 |
| 9 | Gladiator Tournament Engine | Qualifier, League, Coins, Rating และ Title Match | Phase 7–8 |
| 10 | Champion Registry & Promotion | จัดการ Candidate, Champion, Promote และ Rollback | Phase 9 |
| 11 | Root Pipeline Integration | โหลด Active Overlay โดยไม่แก้สถานี 01–09 | Phase 10 |
| 12 | Offline Pilot & Production Confirmation | mechanics/Season ก่อน integration; confirmation หลัง activation | Offline: P1–9 + J5; activation: P10–11 |
| 13 | Retention, Vaults & Operations | Hall, Era Vault, GC, reporting และ recovery | Phase 3–12 |
| 14 | Multi-Station Expansion | ขยาย adapter และ rubric ไปสถานีอื่น | Pilot ผ่าน |

Workstreams ที่เดินร่วมกับ Phase หลัก:

| Workstream | ขอบเขต | เริ่มได้เมื่อ |
|---|---|---|
| `SF-J0`–`SF-J7` Judge Council | Constitution, Local/High Council, Attribution, Calibration และ Judge Arena | J0 เริ่มใน Phase 0; runtime ตาม dependency |
| `SF-C0`–`SF-C5` Control Center | Core query contract, read-only UI, Boss Review, Arena Operations และ Release Operations | C0 เริ่มหลัง Phase 1 contract; UI หลัง registries/read models |
| `SF-D0`–`SF-D2` Documentation Governance | Document IDs, impact/build/check และ generated summaries | D0 เริ่มทันทีใน Phase 0 |

รายละเอียด Workstream อยู่ใน plan/judge-*.md, control-*.md และ docs-*.md ซึ่งเป็นส่วนประกอบของ SF-PLAN; ใช้ current_state เดียว

---

# Judge Council Workstream — SF-J0 ถึง SF-J7

Workstream นี้เป็นส่วนหนึ่งของ Plan หลักและอ้าง `judges/design_spec.md` เป็น Design owner ห้ามสร้าง `judges/plan.md` แยก

# Control Center Workstream — SF-C0 ถึง SF-C5

อ้าง `control_center/design_spec.md` เป็น Design owner Control Center เป็น UI เดียวสำหรับ Judge Council และ Gladiator Arena แต่ไม่ถือ domain logic หรือ source of truth

# Documentation Governance Workstream — SF-D0 ถึง SF-D2

อ้าง `docs/document_contract.md` เป็น Design owner

## 4. Parallelization Map

เพื่อไม่ให้ Agent ชนไฟล์กัน แบ่ง Track ดังนี้

### Track A — Core Data & Schemas

รับผิดชอบ:

- `skillforge/schemas/`
- ID/JSONL utilities
- registries

เริ่ม Phase 1 และสนับสนุนทุก Phase

### Track B — Capture & Storage

รับผิดชอบ:

- `skillforge/capture/ledger.py`
- `object_store.py`
- `capsule.py`
- capture CLI

Dependency: Track A schemas

### Track C — Curation & Vaults

รับผิดชอบ:

- `curator.py`
- sampling policy
- Arena Pack views
- Hall/Vault/GC

Dependency: Track A+B

### Track D — Station 06 Adapter

รับผิดชอบ:

- `capture/stations/station06.py`
- fixtures จาก Station 06
- native evidence parsing

Dependency: Track A; ทำ contract study ขนานกับ Track B ได้

### Track E — Replay Runtime

รับผิดชอบ:

- sandbox workspace
- match materialization
- execution adapter
- runtime capture

Dependency: Arena Pack schema และ Station 06 adapter

### Track F — Judge Council

รับผิดชอบ:

- Constitution/Calibration/Judge Release schemas
- Local Station Chambers และ Station 02/03 Arena Auditors
- High Council blind review
- Attribution Tribunal และ Boss Queue
- Judge health/certification

Dependency: Track A; source/contract studyทำขนานกับ Capture ได้ ส่วน runtime ต้องพึ่ง Replay/Case views

### Track G — Candidate & Tournament

รับผิดชอบ:

- hypothesis/candidate compiler
- coins/rating
- scheduler/title match

Dependency: Track E+F

### Track H — Champion & Pipeline Integration

รับผิดชอบ:

- champion registry
- promote/rollback
- root overlay resolver
- pipeline integration

Dependency: Tournament output contract

### Track I — Control Center

รับผิดชอบ:

- domain query/action contracts
- generated read models
- Rex Desktop Bridge frontend adapter
- Boss Review UX
- Arena/Release Operations UX

Dependency: Track A registries และแต่ละ write action ต้องรอ core command/state machine ที่เกี่ยวข้อง

### Track J — Documentation Governance

รับผิดชอบ:

- Document/Rule IDs
- dependency and stale detection
- docs impact/build/check
- generated human/executive summaries

Dependency: เริ่ม Phase 0 ได้และสนับสนุนทุก Track

### Track QA — Independent Verification

รับผิดชอบ:

- adversarial fixtures
- regression tests
- contamination checks
- no-production-write audit
- promotion/rollback verification

Track QA ไม่ implement production fixes ในการ review เดียวกัน

---

## 6. Recommended MVP Slice

MVP แรกไม่ต้องสร้างทุกความสามารถพร้อมกัน ให้ทำเส้นบางที่พิสูจน์สถาปัตยกรรม:

```text
Station 06 historical jobs
→ Capture Ledger
→ Content-addressed objects
→ 1 Evidence Capsule
→ 1 Arena Pack
→ Station 06 Local Judge Release (provisional certified)
→ Incumbent + 2 Challengers
→ Frozen Local Judge + blind identities
→ 1 Qualifier + 1 Title Match
→ attribution/escape report
→ Promotion recommendation only
```

MVP ยังไม่ต้องมี:

- auto-capture hook
- multi-generation crossover
- full Elo/TrueSkill
- Era Vault
- GC execute
- QC evolution
- stations อื่น
- automatic promotion

MVP ต้องมี Coins ตาม SF-ARENA-008 ตั้งแต่ Incumbent + 2 Challengers; full Elo/TrueSkill ยัง defer ได้
ก่อน Title Match: approved certification/match policies, in-scope Judge certificate, independent families และ sealed views ต้องผ่าน; ข้อมูลไม่พอให้ mechanics-only/INSUFFICIENT_EVIDENCE
Production role integration ไม่ใช่ prerequisite ของสนาม แต่เป็น activation gate ภายหลัง

## MVP Acceptance

1. Candidate ที่มี critical defect แพ้
2. Candidate ที่แย่กว่าทั้งหมดให้ผล `NO_PROMOTION`
3. Arena ไม่แก้ Active Champion
4. Replay ไม่แตะ Production
5. Local Judge Release/source hashes ถูก freeze และตรวจย้อนกลับได้
6. High Council score ไม่ลบล้าง Local hard gate
7. Attribution แยก Producer defect กับ QC escape
8. ผลการแข่งขันย้อนตรวจจาก hashes/releases ได้
9. Human guide และ current state ระบุสถานะจริง ไม่กล่าวว่าคำสั่งที่ยังไม่ implement ใช้งานได้

---

## 7. Test Strategy

### 7.1 Unit Tests

- schema validation
- ID generation
- hash/dedup
- ledger idempotency
- trigger logic
- sampler quotas
- Judge Release/source-hash validation
- Constitution totals and criterion IDs
- attribution confidence and expected-catcher rules
- document dependency/stale detection
- control action validation and optimistic concurrency
- coin transfer
- promotion rules

### 7.2 Integration Tests

- legacy sequential provider fixture → consumer ingest → capsule
- versioned polling-provider fixture → consumer ingest → capsule เมื่อ contract ใหม่ freeze แล้ว
- duplicate/missing/out-of-order provider events/snapshots → dedup/gap/pending semantics โดยไม่สร้าง logical work ซ้ำ
- concurrent jobs + forked 05→06 / 07→08 + 09 join → identity/market/locale/revision binding ไม่ปนกัน
- pipeline run fixture → capsule
- capsule → arena pack
- arena pack → replay
- replay → Local Judge result
- Local Judge + High Council → attribution/escape report
- Judge result → tournament
- tournament → promotion proposal
- promote → pipeline resolver
- rollback → previous champion
- core query → Control Center read model
- Boss Review action → append-only feedback/audit event
- docs source change → stale detection → generated rebuild

### 7.3 Adversarial Tests

- prompt injection ใน artifact
- corrupted JSONL
- hash mismatch
- missing QC
- output artifact exists แต่ QC pending/failed/missing
- same/similar filenames ข้าม job/market/locale/revision/attempt
- execution mode/test conditions ต่างกันแต่ถูกนำ Cost/Time มาเทียบตรง ๆ
- parallel elapsed ถูกคำนวณด้วยการบวก active durations ตรง ๆ
- conflicting annotations
- rubric/Judge Release version change กลาง Season
- hidden-label/Candidate identity leakage
- Candidate แก้ threshold
- High Council score กลบ local hard gate
- attribution ชี้ detector เป็น origin โดยไม่มีหลักฐาน
- Producer และ Judge evolve พร้อมกัน
- Boss feedback ถูกเลื่อนเป็น policy โดย default
- Control Center ข้าม core validation หรือใช้ stale screen mutation
- document owner ซ้ำหรือ dependent stale
- Cost ต่ำแต่ Quality fail
- Match variance สูง

### 7.4 High-Volume Tests

สร้าง synthetic metadata อย่างน้อย 10,000–100,000 Work Units เพื่อตรวจ:

- memory use
- runtime
- object dedup
- sampling balance
- cache rebuild
- GC dry-run

### 7.5 No-Mutation Audit

ก่อนและหลัง Capture/Arena เปรียบเทียบ hash หรือ Git status ของ:

- `01-*` ถึง `09-*`
- Production outputs
- permanent Skills
- rubrics

ยกเว้น root integration phase ที่แก้เฉพาะไฟล์ที่ได้รับอนุญาต

---

## 8. Phase Exit Report Template

Agent ที่ปิด Phase ต้องรายงาน:

```markdown
# Phase <N> Exit Report

## Scope completed
- ...

## Files changed
- ...

## Tests and exit codes
- command: ...
- exit: ...

## Evidence
- ...

## Known limitations
- ...

## Decisions added or changed
- ...

## Document and release consistency
- docs check / manual stale review: ...
- Judge/Champion releases affected: ...
- generated docs rebuilt: ...

## Protected-path audit
- baseline: ...
- result: ...

## Next unblocked tasks
- ...

## Do not start yet
- งานที่ dependency ยังไม่ครบ
```

---

## 9. Handoff Template สำหรับ Agent คนถัดไป

```markdown
คุณกำลังรับงาน Skill Forge Task: <TASK-ID>

Project root:
C:\Users\Topkisser\Documents\AI_Workspace\Projects\wcb-factory-news

อ่านก่อน:
1. AGENTS.md
2. CURRENT_STATE.md
3. skillforge/AGENTS.md
4. skillforge/current_state.md
5. skillforge/plan.md สารบัญ
6. ไฟล์ Next Task File จาก current_state พร้อม Read/Input; อ่าน design เฉพาะ sections ที่ระบุ
7. skillforge/judges/design_spec.md เมื่อ Task แตะ Judge/Attribution/Calibration
8. skillforge/control_center/design_spec.md เมื่อ Task แตะ UI/Control actions
9. skillforge/docs/document_contract.md เมื่อ Task แตะเอกสาร/Release
10. ไฟล์ authority ของสถานี หาก Task แตะ station adapter หรือ Local Judge

ขอบเขตที่แก้ได้:
- <paths>

ห้ามแก้:
- โรงงานอื่น
- permanent Skill/Rubric/business rule
- <paths>

Dependencies ที่เสร็จแล้ว:
- ...

Input:
- ...

Deliverables:
- ...

Acceptance criteria:
- ...

Tests ที่ต้องรัน:
- ...

เมื่อเสร็จ:
- รายงานไฟล์ที่เปลี่ยน
- รายงาน command + exit code
- ระบุข้อจำกัดและงานถัดไป
- ห้าม commit/push เว้นแต่คุณTopสั่ง
```

---

## 10. Risk Register ระหว่างพัฒนา

| Risk | ผลกระทบ | วิธีป้องกัน |
|---|---|---|
| Adapter ตีความ Work Unit ผิด | Quality และ Cost ต่อชิ้นผิดทั้งหมด | authority review + fixtures + station-specific tests |
| Retry ถูกนับเป็น Run ใหม่ | Arena bias และ trigger เร็วเกิน | Run Group resolver tests |
| Capture ทุก payload | พื้นที่โตมาก | census metadata + sampled payload + CAS |
| Arena มีแต่ Fail | Skill ระวังเกินและถอย | balanced quotas + Regression/Fame |
| Candidate เห็นคำตอบ | overfit | separate views + access tests |
| Judge เปลี่ยนกลาง Season | คะแนนเทียบไม่ได้ | freeze/hash |
| Candidate แก้ Rubric | เล่นเกมคะแนน | overlay compiler forbidden mutations |
| Coins ตัดคนเร็วเกิน | ตัวดีตกรอบเพราะ variance | minimum matches + draw margin + rating uncertainty |
| Production ถูกเขียนจาก Replay | ความเสียหายจริง | isolated workspace + no-mutation audit |
| Skill บวม | cost/context เพิ่มและ instruction ขัดกัน | mutation budget + minimalist seasons |
| Promote ผิดตัว | Production ถอย | manual promote + title match + rollback |
| Owner feedback มาช้า | label เดิมล้าสมัย | append-only annotations + snapshot hash |
| High Council แทน Local QC | hard defect ถูกคะแนนปลายน้ำกลบ | veto hierarchy + Local gates ก่อน Final score |
| Attribution ผิดสถานี | Skill/QC ผิดตัวถูกปรับ | lineage comparison + confidence + Boss appeal |
| Producer/Judge evolve พร้อมกัน | พิสูจน์ improvement ไม่ได้ | separate seasons + frozen release tests |
| Judge source เปลี่ยนแต่ Release ไม่เปลี่ยน | คะแนนต่างรุ่นปนกัน | source hashes + OUTDATED block |
| เอกสารหลายไฟล์แยกทาง | Agent ทำตามกฎเก่า | One Fact One Home + version dependency + docs check |
| UI กลายเป็น source of truth | CLI/registry/UI ไม่ตรงกัน | core commands + generated read models + no UI-only state |
| UI ใช้ stale screen เปลี่ยน state | overwrite decision ใหม่ | optimistic concurrency + expected version |
| Boss feedback ถูกตีเป็น policy ทันที | กฎไวเกินและ overfit | case-specific default + batch calibration/policy release |
| เว็บ/โมเดลเปลี่ยนตามเวลา | replay ไม่ยุติธรรม | frozen evidence/runtime profile |
| SQLite เสีย | history หาย | JSON/JSONL เป็น source of truth |

---

## 12. Completion Criteria ของแผนทั้งหมด

แผนถือว่าพัฒนาเสร็จระดับ v1 เมื่อ:

- Station 06 ผ่าน Pilot อย่างน้อย 1 Season
- มี Evidence Capsule และ Arena Pack อย่างน้อย 2 ช่วงเวลา
- Title Match เทียบ Incumbent ได้
- `NO_PROMOTION` และ `PRODUCTION_CANDIDATE` ผ่าน test
- Manual Promote/Rollback ใช้งานได้
- Production Run บันทึก Champion provenance
- Champion ใหม่ได้รับการประเมินจากงานจริงใน Season ถัดไป
- ไม่มี critical regression
- Disk growth และ token budget อยู่ในเกณฑ์
- Station 06 Local Judge Release และ source-hash drift detection ใช้งานได้
- High Council Final review, Attribution Tribunal และ Boss Queue มีหลักฐาน Pilot
- Producer/Judge separate-season guard ผ่าน test
- Company News Constitution/Calibration source trace ได้และยังไม่ activate โดยไม่มี approval
- Human guide, Judge guide และ Current State ชี้ข้อมูลล่าสุดได้
- docs impact/build/check ตรวจ stale documents, broken refs และ active releases ได้
- Read-only Control Center MVP แสดง Overview, Judges, Champions, Packs, Seasons และ warnings จาก core read models
- Boss Review UX เป็น blind และ feedback ค่าเริ่มต้น case-specific
- Control Center write actions ที่เปิดแล้วมี audit/transaction/rollback; action ที่ยังไม่พร้อมต้องถูกปิด
- มีคู่มือเพิ่มสถานีใหม่, Station Adapter และ Local Judge template
- QA อิสระรับรอง no-production-write, hidden-set isolation, Judge isolation, UI boundary และ rollback

หลัง Pilot/v1 จึงเริ่ม Phase 14 ขยายไปสถานีอื่นทีละสถานี โดยไม่เปิดหลายสถานีพร้อมกันจนกว่าระบบ Pilot จะนิ่ง


## Checkpoint closeout — indexed plan

แทนที่ current_state ด้วย verified snapshot ตาม AGENTS#context-budget: Next Task ID + Next Task File (path#anchor), Active Phase, partial/full gates, blockers และ evidence pointers
ไม่ append task diary; command/stdout/reasoning เก็บ reports ของ Task ที่ทำ ใช้งบขนาดตาม AGENTS แล้วรัน `python -B skillforge/docs/check_plan_routing.py` ก่อน handoff
บันทึกผลจริงและ Next Task File ใน handoff template ทุกครั้ง ผู้รับงานเปิด Read/Input ของ part นั้นก่อนโหลด design/report เพิ่ม

<a id="judge-evidence-revision"></a>
## Judge evidence revision — implementation coverage

Canonical authority: [SF-JUDGE-024–028](../judges/design_spec.md#evidence-led-judge); นี่เป็นดัชนีงาน ไม่ใช่กฎอีกชุด
- SF-P1-T03 / SF-J1-T02: contracts และ standards compilation
- SF-P4-T00 / SF-J5-T02: family/exposure และ worked examples vs hidden benchmark
- SF-J5-T05: reference verification/controlled perturbations
- SF-J5-T00/T06/T03/T04: approved policy, random+risk audit, health metrics และ scoped certificate
- SF-J6-T02/T04 / SF-J7-T01–T04: verified downstream signal, independent benchmark และ explicit activation
- SF-C2-T02 / SF-C3-T01/T03: backend-owned health/queue และ independent review ก่อน AI assistance
Pilot gate ใช้ applicable verification/audit coverage ตาม approved scope; full-system DoD ต้องผ่าน negative cases ของ SF-JUDGE-024–028 และห้ามอ้างทุก modality จาก text/synthetic tests
Risk register เพิ่ม: score สูงแต่คุณภาพภายนอกลด, high-confidence silent errors, audit selection bias และ source contamination; หลักฐานแก้ risk อยู่ J5/J7 ตาม acceptance ไม่ใช้การเพิ่มจำนวน AI voters แทน verification
