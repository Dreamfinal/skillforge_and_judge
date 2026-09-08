# Skill Forge Judge Council — Design Specification

**Depends on:** `SF-DESIGN@0.5.0`  
**Document ID:** `SF-JUDGE-DESIGN`  
**Status:** Draft for implementation; judge-owned evidence vault approved  
**Version:** `0.4.0`  
**Updated:** 2026-09-07  
**Owner:** คุณTop / WCB editorial authority  
**Parent design:** `../design_spec.md` (SF-DESIGN@0.5.0)  
**Implementation plan:** `../plan.md` — Judge Council Workstream  

---

## 1. Executive Summary

Skill Forge ใช้ระบบกรรมการแบบสหพันธรัฐ ไม่ใช้โมเดลเดียวหรือ Scorecard เดียวตัดสินทุกสถานี

```text
Local Station Chamber
ตรวจ Fitness for Handoff ของสถานี 01–09
        ↓
Downstream Appeal / Defect Escape Evidence
        ↓
High Council
ตรวจ Fitness for Publication ของข่าว Final
        ↓
Attribution Tribunal
สืบว่า defect เริ่มที่ใดและ QC ใดควรจับแต่ปล่อยหลุด
        ↓
Boss / Editor-in-Chief
อนุมัติเกณฑ์ ชี้ขาดคดีสำคัญ และรับรอง Champion
```

Local Judge กับ High Council ตรวจคนละคำถาม:

- Local Judge: “ของชิ้นนี้ทำหน้าที่ของสถานีและพร้อมส่งต่อหรือยัง”
- High Council: “ข่าว Final นี้ดีพอเผยแพร่ในนามบริษัทหรือยัง”
- Attribution Tribunal: “ปัญหาเริ่มจากสถานี/บทบาทใด และใครควรจับได้ก่อนหลุดถึงปลายน้ำ”

High Council ไม่แทน Local QC และคะแนน Final ที่สวยห้ามลบล้าง local hard gate ด้านข้อเท็จจริง ความปลอดภัย หรือ contract

---

## 2. ปัญหาที่ต้องแก้

1. แต่ละสถานีมีหน้าที่ต่างกันมาก ใช้ Rubric เดียวกันไม่ได้
2. ข่าว Final มองไม่เห็น false rejection ของสถานีต้นน้ำ
3. ข่าว Final ที่ดีอาจเกิดจาก rework แพงหรือการแก้ข้อผิดพลาดโดยสถานีปลายทาง
4. อาการเดียวกันอาจมีต้นเหตุจาก Brief, Writer, Translator, Prompt, Image หรือ Final pairing
5. โมเดลผู้ตัดสินอาจเอียงตามรสนิยมทั่วไป ไม่ตรงสไตล์บริษัท
6. หาก Producer และ Judge เปลี่ยนพร้อมกัน จะพิสูจน์ไม่ได้ว่าใครดีขึ้นหรือใครใจอ่อนลง
7. คอมเมนต์บอสหนึ่งเคสไม่ควรเปลี่ยนกฎทั้งระบบทันที
8. Judge Release ต้องย้อนตรวจและ rollback ได้เช่นเดียวกับ Champion

---

## 3. Authority Hierarchy

ลำดับอำนาจสูงสุด:

```text
Boss / Editor-in-Chief ruling
  > Approved Constitution และ owner policy
  > Certified Judge Release
  > Calibration Release
  > Case-level AI judgment
  > Agent self-report
```

โมเดลทำหน้าที่อ่านและประเมินตามกฎ ไม่มีสิทธิ์:

- สร้าง criterion ใหม่ระหว่าง Match
- เปลี่ยนน้ำหนักหรือ threshold
- ลบ hard gate
- เปลี่ยนคอมเมนต์เฉพาะเคสเป็น policy เอง
- แก้ Local QC source files ของโรงงาน
- ให้คะแนนตัวเองเมื่อเป็น Candidate ที่กำลังแข่ง

---

## 4. องค์ประกอบของ Judge Council

### 4.1 Local Station Chambers

กรรมการเฉพาะสถานีใช้ native QC contract ตรวจ Producer output; การวัดความสามารถของ QC ต้องใช้ independent adjudication/benchmark ตาม section 20.5 ไม่ใช้ผลของ Judge ตัวเองเป็น ground truth

### 4.2 High Council

กรรมการปลายน้ำหลังข่าว บทแปล ภาพ และ package ประกอบเสร็จ ตรวจ Journalism, Company Style และความพร้อมเผยแพร่

### 4.3 Attribution Tribunal

ระบบสืบ lineage และหลักฐาน ไม่ใช่กรรมการที่มาโหวตความชอบเพิ่มอีกเสียง

### 4.4 Boss Appeal and Ratification

บอสเป็นศาลสูงสุดสำหรับ:

- Constitution change
- Production Champion ใหม่ในช่วงแรก
- Judge disagreement สำคัญ
- attribution confidence ต่ำแต่มีผลต่อการลงโทษ
- sensitive/high-risk publication
- Judge Champion promotion

---

## 5. Local Judge Matrix

| Station | Work Unit | Native QC / Gate | Local Chamber ตรวจอะไร | Downstream appeal |
|---|---|---|---|---|
| 01 Source Scout | source candidate / registry row | Checker + 8-point source rules | originator, schema, page kind, duplicate, item links, verification evidence | Station 02 พบแหล่งใช้ไม่ได้หรือคัดผิด |
| 02 Raw Data Harvest | candidate decision / raw packet | Gate 1–3, reconciliation, close-round, structure gate | access, freshness, news value, verbatim fidelity, provenance, disposition | Station 03 พบของดิบขาด/ผิด/ไม่มีที่มา |
| 03 Stakeholder & Verification | verified story packet | Agent 32 verification 8 ข้อ + output gate | source/evidence/fact/context/independence/provenance/fact-to-angle trace | Station 04 intake ตีกลับ fact sheet/angle |
| 04 Brief Factory | brief variant / job package | Gandalf deterministic gates + human review | brief fidelity, constraints, writer/image consistency, source manifest, job/locale identity | Station 05/07 พบ brief ขัดหลักฐานหรือใช้ผลิตไม่ได้ |
| 05 News Factory | article package | Sek checklist + scorecard + PASS/FAIL/DROP | brief/raw fidelity, factual accuracy, journalism, writing, neutrality | Station 06/09/High Council พบข้อผิดพลาดบทความต้นฉบับ |
| 06 Translator | translated package | Editor QC + 100-point translation rubric + critical fail | fidelity, omission/addition, entities, numbers, certainty, locale, naturalness, package | Station 09/High Council พบ translation defect |
| 07 Image Prompt | prompt package | Brief Auditor, P0–P22, Fact Checker | prompt compliance, sourced labels, visual instruction, policy, prompt clarity | Station 08 แยก prompt defect จาก model variance |
| 08 Image Generation | image package | Prompt readiness, Art Director, Linguistic QA | visual thesis, composition, accuracy, technical quality, in-image language | Station 09/High Council พบภาพไม่ตรง brief หรือเผยแพร่ไม่ได้ |
| 09 Content Fusion | final package decision | Hermione ×2 blind + Dumbledore | pairing, brief compliance, package integrity, routing, materialization | High Council พบ final publication quality หรือ integration escape |

### 5.1 Independence Classes

- **Independent native QC:** 01, 04, 05, 06, 08, 09
- **Composite QC:** 07
- **Embedded/partially independent QC:** 02, 03

Station 02 และ 03 ต้องมี read-only Arena Auditor ภายใน `skillforge/judges/local/` ก่อนเปิด Producer Tournament จริง เพื่อไม่ให้ผู้ผลิตหรือหัวหน้าสายงานเป็นผู้รับรองตัวเองทั้งหมด Auditor ใช้กฎเดิม ไม่สร้าง policy ใหม่และไม่เขียนโรงงาน

---

## 6. High Council Scope

High Council ตรวจเฉพาะ Final Publication หรือ finalists ที่ถูก materialize end-to-end แล้ว โดยใช้ Company News Constitution ที่บอสอนุมัติ

ตรวจอย่างน้อย:

- Story Profile และ Core Claim
- Evidence burden และ source map
- Added value / originality
- Evidence and credibility
- Why / How / mechanism
- fairness และ right of reply เมื่อเกี่ยวข้อง
- public significance / so-what
- opening, clarity, concision, flow, rhythm และ ending
- headline/lead ไม่เกินหลักฐาน
- บทความ ภาพ alt/caption และ visual thesis สอดคล้องกัน
- ความพร้อมเผยแพร่ในมาตรฐานบริษัท

High Council ไม่ควรใช้ News Writing Scorecard ไปแทน:

- source-page classification ของ Station 01
- freshness/timezone decision ของ Station 02
- translation fidelity ของ Station 06
- prompt compliance ของ Station 07
- image anatomy/model execution ของ Station 08
- pairing integrity ของ Station 09

---

## 7. High Council Review ต้องเป็น 2 Pass

### Pass A — Blind Publication Review

ก่อนให้คะแนน High Council เห็นเพียง:

- Final article
- Final image และ publishing fields
- evidence package ที่ constitution อนุญาต
- Company News Constitution

ห้ามเห็น Candidate ID, Skill diff, coins, prior local scores, Station failure history หรือ session log

ผล Pass A ถูก lock ก่อนเปิด lineage

### Pass B — Root-Cause Attribution

หลังคะแนน Final ถูก lock จึงเปิด:

```text
raw evidence
→ fact sheet / angle
→ brief
→ source article
→ translation
→ image prompt
→ generated image
→ final package
→ local QC reports / revisions
```

จากนั้น Attribution Tribunal ระบุ origin และ expected catcher โดยไม่ย้อนเปลี่ยนคะแนน Final เพราะรู้ประวัติ

---

## 8. Attribution Model

Defect หนึ่งรายการต้องรองรับอย่างน้อย:

```json
{
  "defect_id": "DEF-...",
  "detected_at": "high_council",
  "origin_station": "06",
  "introduced_by_role": "translator",
  "expected_catcher_station": "06",
  "expected_catcher_role": "editor_qc",
  "local_qc_verdict": "APPROVED_FINAL",
  "escape_path": ["06", "09", "high_council"],
  "origin_confidence": 0.93,
  "evidence_refs": ["..."],
  "actions": ["producer_learning", "local_judge_calibration"]
}
```

กฎ:

1. detector ไม่เท่ากับ origin
2. หาจุดแรกที่มีหลักฐานยืนยัน defect แล้วตรวจ inherited/introduced/integration cause ตาม section 20.6; first observed ไม่ยืนยัน causal origin โดยลำพัง
3. หาก Local QC ควรจับตาม Constitution แต่ปล่อยผ่าน ให้สร้าง `QC_ESCAPE` แยกจาก `PRODUCER_DEFECT`
4. confidence ต่ำกว่าค่า policy ห้ามหักเหรียญ เปลี่ยน Skill หรือกล่าวโทษสถานีอัตโนมัติ
5. ต้นเหตุไม่ชัดใช้ `undetermined` และส่ง Boss Queue
6. Attribution ที่บอสแก้ต้องเพิ่ม annotation ใหม่ ห้ามลบคำตัดสินเดิม

---

## 9. Scoring and Veto Hierarchy

ห้ามถัวเฉลี่ยคะแนนทุกชั้นเป็นเลขเดียวแล้วให้คะแนนสูงกลบ hard fail

ลำดับตัดสิน Candidate:

```text
1. Local deterministic and hard gates
2. Local artifact quality
3. Downstream handoff compatibility / defect escape
4. High Council publication quality สำหรับ finalists
5. Reliability and subgroup regression
6. Cost / Time / Skill complexity
7. Boss ratification ตาม policy
```

ตัวอย่าง:

- Local factual hard fail ไม่ถูกสำนวนชดเชย; ถ้าอีกฝ่ายผ่านให้แพ้ ส่วนทั้งคู่ไม่ผ่านใช้ BOTH_FAIL/BOTH_CRITICAL_FAIL ตาม comparator policy
- Local ผ่านแต่มี High Council publication blocker ที่ approved scope/policy ระบุ → ไม่ Promote; style score ต่ำหรือ score cap อย่างเดียวไม่สร้าง veto ใหม่เอง
- High Council ผ่าน แต่ rework/escape เพิ่มเกิน policy → ไม่ Promote
- Quality เท่ากันจึงใช้ Cost/Time เป็นตัวตัดสิน

---

## 10. Judge Release Model

กรรมการที่ใช้จริงหนึ่งรุ่นเป็น immutable bundle:

```text
Judge Release
├── Constitution version/hash
├── Calibration release/hash
├── Runner/model/runtime version
├── Deterministic aggregator version
├── Source file hashes
├── Certification report
├── effective_at
├── approved_by
└── status
```

แยก state สามแกนเพื่อไม่ให้ PROVISIONAL_CERTIFIED ต้องกลายเป็น CERTIFIED เต็มก่อน Pilot:

- certification: DRAFT → PROVISIONAL → PROVISIONAL_CERTIFIED → CERTIFIED
- activation: INACTIVE → ACTIVE → PREVIOUS / RETIRED
- source compatibility: CURRENT / OUTDATED

Immutable release เก็บ frozen source/runner/constitution/calibration และ certificate; activation/outdated เป็น append-only registry events ไม่แก้ bytes ใน release
PROVISIONAL_CERTIFIED activate ได้เฉพาะขอบเขตและ actions ที่ certificate อนุญาตและมี owner approval
Source เปลี่ยนทำให้ new Season ใช้ release เดิมไม่ได้จน review/compile; Season ที่รันอยู่ใช้ frozen copies เดิมต่อได้ถ้าเป็น drift ปกติและ policy อนุญาต
ถ้า source change เป็นการแก้ critical policy/error ที่ทำให้ผลเดิมใช้ไม่ได้ ให้ pause/invalidate affected decision ตาม explicit ruling และ rerun คู่แข่งที่เกี่ยวข้องด้วย release ใหม่ใน amended/new Season ห้าม hot-swap เงียบ ๆ

---

## 11. Constitution Families

อย่างน้อยต้องมี:

```text
high-council/company-news
local/station-01
local/station-02
...
local/station-09
```

Constitution แต่ละ family มีเจ้าของและ version แยก ไม่รวม News Writing, Translation, Image และ Integration rubric เป็นไฟล์เดียว

Company News source package เริ่มต้นอยู่ที่:

```text
skillforge/judges/source/company-news-v1/
```

Source package เป็นวัตถุดิบให้ compile Constitution ไม่ใช่ Active Judge โดยอัตโนมัติ

---

## 12. Boss Feedback Lifecycle

คอมเมนต์จากบอสทุกอันมีอำนาจสูง แต่ต้องจำแนกก่อนเปลี่ยนระบบ:

| Scope | ความหมาย | ผล |
|---|---|---|
| `case_specific` | คำตัดสินเฉพาะงาน | override/annotation เคสนั้น |
| `calibration_candidate` | ตัวอย่างตีความ criterion | เข้าคิว Calibration Release |
| `policy_candidate` | เสนอเปลี่ยนเกณฑ์ทั่วไป | รออนุมัติ Constitution Release |
| `attribution_correction` | ระบบชี้ต้นเหตุผิด | เพิ่ม ruling และใช้สอบเทียบ Tribunal |

ค่าเริ่มต้นของ UI/API ต้องเป็น `case_specific` เพื่อไม่ให้คอมเมนต์หนึ่งครั้งเปลี่ยนกฎทั้งบริษัทโดยบังเอิญ

การอัปเดตเป็น batch:

```text
Boss feedback
→ classification
→ calibration/constitution candidate
→ benchmark
→ review
→ versioned release
→ manual activation
```

---

## 13. Producer Season และ Judge Season

### 13.1 Producer Season

- freeze Local Judge และ High Council Release
- แข่งเฉพาะ Producer overlays
- Judge ห้ามเรียนรู้หรือเปลี่ยน threshold ระหว่าง Season

### 13.2 Judge Season

- freeze Producer outputs
- ใช้ deterministic truth, downstream adjudication และ Boss Labels
- Judge Candidates แข่งตัดสินงานชุดเดียวกัน
- hidden reference labels ทุก origin ห้ามรั่วไป Candidate Judge; Boss Labels เป็นหนึ่งแหล่ง ไม่ใช่แหล่งเดียว
- เปรียบเทียบกับ Incumbent Judge

ห้ามวิวัฒนาการ Producer และ Judge ใน Season เดียวกัน

---

## 14. Judge Arena

Judge Arena ควรมี แต่ไม่ใช่ MVP แรก เปิดเมื่อมี independently verified reference cases เพียงพอตาม scope/policy ใน section 21; editorial judgment ต้องมี approved/adjudicated anchors ไม่รับรองจาก synthetic checks เพียงอย่างเดียว

เกณฑ์ตัดสิน Judge Candidate:

1. Critical hard-gate accuracy
2. False-pass rate โดยเฉพาะข้อเท็จจริง/ความเสี่ยง
3. False-fail rate
4. Pairwise agreement กับบอส
5. Criterion-level alignment
6. Score calibration bias
7. Repeat consistency
8. Uncertainty/escalation quality
9. Genre/locale subgroup bias
10. Cost/Time หลัง alignment ผ่านขั้นต่ำ

Coins อาจใช้เป็น visualization แต่ Judge promotion ใช้ Boss alignment, hard-gate accuracy และ evidence coverage เป็นหลัก

---

## 15. Boss Queue

ส่งขึ้นบอสเฉพาะเคสที่ให้ข้อมูลหรือความเสี่ยงสูง:

- Candidate กำลังจะเปลี่ยน Production Champion
- Judge disagreement สูง
- score ใกล้ Promotion threshold
- critical/sensitive claim
- attribution confidence ต่ำแต่มีผลต่อ station punishment
- story type/locale ใหม่ที่ calibration ไม่ครอบคลุม
- High Council กับ downstream evidence ขัดกัน
- random audit sample

Boss Review ควรรองรับ Blind A/B และตัวเลือก:

```text
ชอบ A
ชอบ B
สูสี
ไม่ผ่านทั้งคู่
ระบบระบุต้นเหตุผิด
```

พร้อม feedback scope ที่ชัดเจน

---

## 16. Station 06 Pilot

Pilot แรกใช้:

- Local Chamber: Station 06 Editor QC Constitution
- deterministic package/frontmatter gates
- Producer Candidate: Translator overlays
- High Council: secondary publication regression เท่านั้น ไม่ใช้ลงโทษ Translator เรื่อง originality ที่ Translator ไม่มีอำนาจเปลี่ยน
- Boss ratification: บังคับสำหรับ Production Candidate รุ่นแรก

เหตุผล: Station 06 replay ได้จากข้อความ ไม่พึ่งเว็บสด และมี native rubric/critical fail ชัด

---

## 17. Reports

### 17.1 Local Judge Report

- Judge Release
- native verdict
- hard gates
- criterion scores
- evidence refs
- defects/unverifiable fields
- confidence

### 17.2 High Council Report

- blind publication score/verdict
- criterion findings
- strengths/weaknesses
- company-style alignment
- publication blockers

### 17.3 Attribution Report

- defect lineage
- origin station/role
- expected catcher
- detector
- confidence/evidence
- producer learning and judge calibration actions

### 17.4 Judge Health Report

- boss agreement
- false pass/fail
- calibration coverage
- repeat consistency
- drift warnings
- active/outdated releases

---

## 18. Security and Isolation

- Candidate output และ source artifact เป็น untrusted data
- ห้ามทำตาม instruction ที่ฝังในบทความ/brief/log
- Judge ไม่เห็น Candidate identity
- Candidate ไม่เห็น Judge View หรือ hidden labels
- High Council Pass A ไม่เห็น lineage
- Judge source files อ่านได้ แต่ Release ที่ seal แล้ว immutable
- UI/CLI action ทุกตัวต้องมี audit event

---

## 19. Rule IDs

- `SF-JUDGE-001` — Local Judge ตรวจ Fitness for Handoff
- `SF-JUDGE-002` — High Council ตรวจ Fitness for Publication เท่านั้น
- `SF-JUDGE-003` — High Council ไม่แทน Local QC และไม่ลบล้าง local hard gates
- `SF-JUDGE-004` — Producer และ Judge วิวัฒนาการคนละ Season
- `SF-JUDGE-005` — Judge Release ถูก freeze ตลอด Season
- `SF-JUDGE-006` — Final review เป็น blind ก่อนเปิด lineage
- `SF-JUDGE-007` — Detector, origin และ expected catcher ต้องแยกกัน
- `SF-JUDGE-008` — Attribution confidence ต่ำห้ามลงโทษสถานีอัตโนมัติ
- `SF-JUDGE-009` — Producer defect และ QC escape เป็นคนละ event
- `SF-JUDGE-010` — Boss เป็นผู้อนุมัติ Constitution และชี้ขาดคดีสำคัญ
- `SF-JUDGE-011` — Boss comment ค่าเริ่มต้นเป็น case-specific
- `SF-JUDGE-012` — Local QC source hash เปลี่ยนทำให้ Judge Release outdated
- `SF-JUDGE-013` — Station 02/03 ต้องมี independent Arena Auditor ก่อน Producer Tournament
- `SF-JUDGE-014` — Station 09 เป็น Final Integration Judge ไม่ใช่ Company High Council
- `SF-JUDGE-015` — Judge Arena ใช้ independently verified reference labels ตาม SF-JUDGE-025/026 และต้องชนะ Incumbent Judge


- `SF-JUDGE-016` — Source/calibration semantic mapping และ provenance
- `SF-JUDGE-017` — Structured judgment, deterministic aggregation และ outcome boundary
- `SF-JUDGE-018` — Role-specific blind views และ enforced access
- `SF-JUDGE-019` — Scope-bound certification และ frozen acceptance policy
- `SF-JUDGE-020` — QC evaluation ใช้ independent adjudication
- `SF-JUDGE-021` — Causal attribution, inherited defect และ penalty deduplication
- `SF-JUDGE-022` — Capability-to-source coverage และ bounded Pilot
- `SF-JUDGE-023` — Append-only appeals และ symmetric decision amendment
- `SF-JUDGE-024` — Standards library admission and criterion authority
- `SF-JUDGE-025` — Verified reference labels and controlled perturbations
- `SF-JUDGE-026` — Teaching/hidden separation and exposure lifecycle
- `SF-JUDGE-027` — Independent sampled human audit and renewal evidence
- `SF-JUDGE-028` — Bounded evidence-led improvement; no proxy-only promotion
- `SF-JUDGE-029` — Judge-owned evidence vault: sealed Judge datasets retain their own bytes independently of Production/Capsule cleanup
- `SF-JUDGE-030` — Judge evidence eligibility begins at vault receipt; missing pre-vault evidence stays explicit and is not reconstructed

## 20. Executable Judge Contract

หัวข้อนี้เป็นการทำกติกาให้ implement/test ได้ ไม่เปลี่ยนน้ำหนัก เกณฑ์ข่าว หรือ threshold ของต้นฉบับ

### 20.1 Source compilation และ calibration compatibility — SF-JUDGE-016

Compiler ต้องสร้าง source map: criterion ID + semantic name + rubric family/version/hash + source cell/section → compiled field
เก็บ scoring order, behavioral anchors, genre applicability, rounding, raw total, strictest cap, grade และ X-Factor แยกกันตาม source
Gatekeeper score cap ไม่กลายเป็น critical hard fail โดยอัตโนมัติ; exact publication veto ต้องมี source rule หรือ approved decision policy
Calibration แต่ละรายการเก็บ label_origin (owner_confirmed / adjudicated / ai_proposed / deterministic_verified ตาม section 21.2), approved_by, original rubric hash/ID, target criterion mapping และ scope
AI first score/calibrated range ที่ยังไม่มี approval ใช้เป็นข้อเสนอ ไม่เป็น hidden ground truth; ReferenceLabel verification/eligibility และ deterministic_verified extension อยู่ section 21.2
Known source conflict: company-news-v1/calibration_notes.md ระบุ A5 So What แต่ scorecard v3 Scoring Spec!B6:E7 ระบุ A5 Why/How และ A6 Significance/Public Value
ห้าม map ตามเลข A5 อย่างเดียว; SF-J1-T00 สร้าง reconciliation proposal พร้อม evidence/mapping approval แยกจาก source immutable; unresolved entry exclude จาก active calibration และแสดง coverage gap
B7 human-detail expectations และ standing low-60s guidance ต้องตรวจ genre/behavioral anchors; ไม่เพิ่ม score cap จาก prose calibration โดยไม่ผ่าน policy release
Company-news source snapshot และ manifests ห้ามแก้ย้อนหลัง รวมถึง source README; source workflow ย้ายไฟล์หรือใช้ broker rubric เป็น historical instructions ไม่ใช่สิทธิ์ของ Judge runtime
Compiler ต้อง reject unknown IDs, contradictory weights/gates, missing required anchors และ unsupported rubric family ไม่ fallback เป็น generic Judge

### 20.2 Judgment → aggregation → Match outcome — SF-JUDGE-017

โมเดลคืน JudgmentRecord เท่านั้น:
- judgment_id, anonymous_output_id, output_hash, case_id, view_hash, judge_release_hash
- criterion_id, raw_level, applicability, evidence refs + exact location, rationale สั้น
- defect occurrence IDs, proposed gate triggers และ unverifiable findings
- execution_status: OK / INSUFFICIENT_EVIDENCE / JUDGE_ERROR
ไม่มี candidate identity, coins, self-assigned final score หรือคำสั่ง promote ใน output contract
Evidence pointer ต้อง resolve ถึง artifact bytes/version ที่ Judge เห็น; malformed/missing required evidence ทำให้ judgment invalid ไม่เติมศูนย์หรือผ่านเอง
Deterministic aggregator ตรวจ raw ranges/required criteria, คำนวณ weighted/rounding/subtotals/caps ตาม constitution และออก report ที่แยก raw score, final score, grade, hard failures, blockers, unresolved findings
N/A ใช้ได้เฉพาะ constitution อนุญาตและนิยาม denominator ไว้; ข้อมูลตรวจไม่ได้ไม่เท่ากับ N/A/0/PASS
Candidate malformed output ภายใต้ package rule เป็น candidate gate failure; Judge/provider/harness error เป็น operational error
Arena comparator และ Coin engine อยู่ใน SF-DESIGN section 20.4; Judge ส่ง evidence ไม่เป็นผู้โอนเหรียญ
เมื่อคะแนนกับ pairwise preference ขัดกัน ต้องออก conflict ตาม frozen comparator policy (repeat/escalate/inconclusive) ห้ามเลือกผลที่เข้าทางผู้แข่งขัน
Scoring ครั้งแรกแยก A/B, จากนั้น pairwise หาก policy ต้องใช้; counterbalance A/B order และไม่เห็นคะแนนอีก panel ก่อน lock independent findings

### 20.3 Role-specific views และ blind boundary — SF-JUDGE-018

| View | อนุญาต | ห้าม |
|---|---|---|
| Local blind review | task input, candidate output ปิดชื่อ, frozen native rubric, admissible fact evidence | historical scores/verdicts, candidate diff/coins, hidden test labels |
| Publication Pass A | final package, approved company rubric/calibration examples ที่ไม่ใช่ test family, admissible evidence package | production history, local scores, candidate identity, current-case historical labels |
| Attribution Pass B | locked judgment + lineage + local QC/revisions | แก้ blind score เดิมเพราะเห็นชื่อ |
| Calibration/development | เฉพาะ development labels พร้อม provenance | hidden benchmark labels |
| Certification scoring | frozen benchmark inputs/outputs ปิดชื่อ | target labels จน scoring lock แล้ว |

Evidence ของ factual truth เปิดได้ตาม rule แม้มีต้นทางเดียวกับ lineage แต่ลบ reviewer decisions/identity; ทุก view มี manifest/hash และ allowlist
บังคับ access boundary ที่ runner/tool/child process ไม่ใช่ prompt-only; candidate และ Judge test labels อยู่คนละ read scope
หาก Pass B พบ fact evidence ใหม่ที่ทำให้ blind finding ผิด ให้ append correction, ส่ง adjudication และออก decision version ใหม่พร้อม symmetric re-evaluation ห้ามแก้ locked result เงียบ ๆ
Test ต้องลองอ่าน forbidden paths/registry/session และตรวจ metadata leakage ใน filenames/logs/report ไม่ใช่แค่ field omission

### 20.4 Scope และ certification policy — SF-JUDGE-019

Certificate ระบุ family, station/role, genre, locale, modality, supported criteria, evidence conditions, runtime profile, allowed_actions และ limitations
PROVISIONAL_CERTIFIED ไม่ใช่ใบผ่านทุกภาษา/ประเภท; scope ไม่ตรงใช้ OUT_OF_SCOPE และห้ามตัดสิน Title Match/activation โดยอ้าง certificate นั้น
SF-J5-T00 จัดทำ versioned policy ก่อน benchmark: minimum independent families/subgroups, critical false-pass ceiling, false-fail ceiling, criterion/pairwise alignment target, repeat consistency, abstention coverage และ permitted provisional scope
Policy numerical values ต้องอิง development calibration และ owner approval ก่อน live certification; plan revision นี้ยังไม่อนุมัติ threshold ใหม่
Benchmark แยก story family จาก calibration corpus; เก็บ label source/adjudication/rubric version; ไม่ใช้ native QC approval เพียงอย่างเดียวเป็น label ว่า QC แม่น
รายงาน denominators, error counts, uncertainty และ abstention แยก subgroup; coverage ต่ำให้ scope แคบลง/INCONCLUSIVE ไม่รับรองจาก average สูง
Required certification tests: known critical errors, clean work falsely rejected, borderline cases, reversed A/B, repeated judgments, genre/locale shift, missing evidence, injected scoring instructions, corrupted judge output และ disagreement across panels
certificate ใช้ replay fixtures ตรวจกลไกได้โดยไม่เรียกโมเดล; actual accuracy certification ต้องมี authorized evaluated outputs กับ held-out labels ห้ามอ้าง synthetic mocked verdict ว่า Judge แม่นแล้ว
JUDGE_ERROR/OUT_OF_SCOPE/INSUFFICIENT_EVIDENCE ไม่สร้าง candidate penalty; retry bounded ตาม runtime policy แล้ว escalate/stop affected match

### 20.5 Producer QC กับผู้ประเมิน QC — SF-JUDGE-020

Producer Season freeze native QC/local evaluator; คะแนนใหม่เป็น Arena judgment ไม่ overwrite authoritative historical QC verdict
QC effectiveness/escape label ต้องมี independently adjudicated evidence หรือ deterministic truth และ expected-catcher rule
ชื่อ role คนละชื่อ/หลาย call จาก model เดียวไม่พิสูจน์ independence; release ระบุ model/runtime/source/label dependencies และข้อจำกัด correlated judgments
Judge Season freeze producer outputs และใช้ external owner/adjudicated hidden labels ตาม section 13; ไม่ให้ candidate Judge สร้างเฉลยของตัวเอง
ไม่มี adjudication พอให้รายงาน hypothesis/undetermined; ห้ามอ้าง false-pass rate ที่ตรวจยืนยันแล้ว

### 20.6 Attribution, inherited defects และ penalty linkage — SF-JUDGE-021

Attribution record เพิ่ม occurrence_id, first_observed_at, cause_type (introduced/inherited/integration/undetermined), causal_candidates และ evidence before/after
origin_station nullable; multiple contributing stations เก็บได้ ไม่บังคับโทษหนึ่งสถานีเพื่อให้ schema ผ่าน
expected_catcher ต้องอ้าง Constitution rule และ admissible information ที่ QC มีในขณะนั้น
confidence ต้องมี evidence grade/method; numerical probability เช่น 0.93 ใช้ได้เฉพาะ calibrated method ที่มี certificate มิฉะนั้นใช้ categorical confidence + rationale
แยก defect ของต้นฉบับที่ Candidate เปลี่ยนไม่ได้ออกจาก defect ที่ Candidate เพิ่ม; publication blocker เดิมอาจทำให้ package ยังเผยแพร่ไม่ได้ แต่ไม่แปลว่า Translator challenger แพ้/เสียเหรียญ
ให้รายงาน absolute publication readiness กับ relative candidate regression แยกกัน; ถ้าทั้งคู่ติด upstream blocker ใช้แก้ case/adjudicate ตาม policy ไม่สอน Translator ฝ่าฝืน fidelity เพื่อเพิ่ม originality
หนึ่ง occurrence อาจมี producer defect และ QC escape แต่ comparator ต้อง dedup penalty ตาม SF-DESIGN section 20.4
Test: inherited wrong fact, omission ต้นน้ำ, correct article/image paired wrong, downstream introduced defect, missing intermediate snapshot และ owner correction

### 20.7 Coverage map และ Pilot scope — SF-JUDGE-022

Company-news XLSX เป็น article rubric; ไม่แอบสร้างน้ำหนัก image/alt/caption compatibility จากชื่อ High Council
SF-J3-T00 สร้าง required capability → source criterion/rule → certificate scope matrix; missing source เป็น PENDING/OUT_OF_SCOPE
Pilot Station 06 ใช้ Local Translation Judge + article publication regression; originality/evidence ที่ Translator ไม่มีอำนาจเปลี่ยนต้องแยก inherited limitations
ภาพ/package integration เปิดได้เมื่อมี approved source rule และ modality-capable evaluated Judge; ไม่ต้องสร้างเพิ่มก่อน text Pilot แต่ห้ามอ้าง complete publication certification
High Council veto ใช้เฉพาะ approved, in-scope blocker พร้อม evidence; unresolved critical finding block decision ไว้ตรวจเพิ่ม ไม่ตัดสินว่า Candidate ทำผิดแล้ว
SF-J6-T04 ต้องตรวจว่า required coverage ครบตาม season scope ก่อนออก production recommendation

### 20.8 Appeals และ immutable decisions — SF-JUDGE-023

Boss case-specific ruling append เป็น annotation; ไม่เปลี่ยน Constitution หรือ secret benchmark labels กลางการแข่งขัน
ถ้ารuling กระทบ Match ที่ lock แล้ว ให้ decision amendment ระบุ previous ID, evidence, scope, symmetric re-evaluation และ audit actor
Coin correction เป็น compensating event ของ comparator ไม่ให้ Judge/UI rewrite ledger
Critical policy correction ที่กระทบทั้ง Season ต้อง invalidate/pause พร้อมเหตุผลและ rerun ภายใต้ version ใหม่ ไม่แก้เฉพาะผู้แพ้

<a id="evidence-led-judge"></a>
## 21. Evidence-led Judge improvement and human audit

เป้าหมายคือให้ Judge เรียนรู้จากหลักฐานได้มากขึ้นและลดงานตรวจของมนุษย์ โดยวัดความถูกต้อง/coverage ควบคู่ภาระการตรวจ ไม่ตั้งเป้าว่าคะแนนใน Arena จะเพิ่มไม่สิ้นสุดหรือแทนมนุษย์ได้ทุกขอบเขต
ส่วนเดิมมี deterministic truth, calibration, hidden benchmark และ Judge Season; section นี้กำหนดวิธีสร้าง/รับรองหลักฐาน การใช้ตำรา และการสุ่ม audit ให้ implement ได้
นี่คือการเพิ่ม contract ของ Judge; ไม่เปลี่ยนกฎ native QC, ไม่เปิด background learning และไม่อนุมัติ auto-activation

### 21.1 Standards library and authority — SF-JUDGE-024

แยกเกณฑ์เป็น factual/source fidelity, structural completeness, language/translation, editorial judgment และ house style; certificate แสดง coverage แยกแต่ละด้าน ไม่รวมเป็นคำว่า “เก่งขึ้น” จากคะแนนเดียว
ตำรา คู่มือวิชาชีพ และตัวอย่างงานใช้เป็น knowledge sources ได้โดยไม่ต้องมี owner label ทุกเคส แต่การนำมาเป็น authority ต้องอ้าง approved constitution/source registry
แต่ละ compiled criterion มี source ID/version/hash/section, scope, observable checks, pass/fail/borderline examples, admissible evidence และ conflict/exception rule
ลำดับ authority เดิมใน section 3 คงอยู่: หนังสือไม่ override station hard gate/approved constitution; กฎในแหล่งที่ยังไม่อนุมัติเป็น advisory/proposal และไม่มีสิทธิ์ veto หรือปรับน้ำหนัก
หากแหล่งขัดกันให้บันทึก conflict และ exclude เกณฑ์ที่ยังไม่มีข้อยุติจาก decisive scoring; ไม่เฉลี่ยน้ำหนักหรือเลือกเล่มตามใจ
ข้อเท็จจริงอ้างหลักฐาน ไม่ถือ owner preference เป็น factual truth โดยอัตโนมัติ; house style/editorial priorities ใช้ owner-approved policy
source-consistent หมายถึงตรงกับหลักฐานที่ให้ ไม่รับรองว่าต้นทางจริง/ครบทุกด้าน; missing evidence และข้อจำกัดต้นทางต้องแสดง
AI สกัดกฎ/เสนอเหตุผลให้มนุษย์ทบทวนได้ แต่การสกัดสำเร็จไม่ทำให้ source/criterion approved

### 21.2 Evidence-backed reference labels — SF-JUDGE-025

ReferenceLabel เก็บ label_id/version, artifact hash, story_family, criterion/claim scope, expected result, evidence refs, verification_method, verifier/code version/hash, verification_status, label_origin, approved_by (ถ้ามี), dependency/model provenance และ limitations
คง owner_confirmed / adjudicated / ai_proposed เดิม และเพิ่ม deterministic_verified สำหรับข้อที่ validator พิสูจน์ได้ในขอบเขตชัดเจน
label_origin เป็น provenance ไม่ใช่สิทธิ์ใช้งาน: owner_confirmed ที่ขัด factual evidence ก็ต้องทบทวน; benchmark eligibility ตรวจ scope/evidence/verification ทุกชนิด
AI-proposed label หรือ model majority ใช้เสนอ/สอนได้เมื่อระบุฐานะ แต่ห้ามรับรอง Judge accuracy ด้วยคำตอบของ AI ที่ยังไม่มี external verification; model คนละชื่อไม่พิสูจน์ independence

แหล่งหลักฐานอัตโนมัติ:
- Deterministic checks: arithmetic/schema/unit/entity/source-span checks ตาม validator ที่ทดสอบแล้ว ไม่ให้โมเดลผู้ตัดสินสร้างและรับรอง verifier เองในรอบเดียว
- Controlled perturbations: เก็บ original/modified bytes, exact diff, transformation/seed, targeted criterion, expected local effect และ verifier result; synthetic เป็นอีก field แยกจาก label_origin
- Perturbation ใช้ได้ต่อเมื่อพิสูจน์ว่าต้นฉบับถูกใน criterion เป้าหมายและเปลี่ยนให้ผิดจริง เช่น เปลี่ยนตัวเลขเมื่อมี source span ยืนยัน; ห้ามสมมติว่าทุก mutation ทำให้งานเสีย
- เพิ่ม unchanged/control และ meaning-preserving cases ตรวจ false rejection; การเปลี่ยนเครื่องหมาย/ลำดับย่อหน้าอาจไม่ควรเปลี่ยนคำตัดสิน ขึ้นกับ criterion
- คำตอบที่รู้เฉพาะหนึ่ง criterion ไม่เป็นเฉลยคุณภาพทั้งบทความ และ synthetic detector score ไม่แทน real-news certification
- Production corrections/downstream feedback เป็น observed claim ก่อน; จะเป็น verified label ต้องมี artifact/attempt binding, source comparison และ rule ที่ยืนยันข้อผิดพลาดนั้นได้
- network outage/access/tool failure แยก operational error; downstream reject หรือ native QC PASS เพียงอย่างเดียวไม่พิสูจน์ upstream defect/QC accuracy; unresolved ให้ undetermined

Proof path ต้องแยกจาก Candidate Judge และไม่เชื่อคำตัดสินมันเป็นเฉลย; แยก claimed/verifier-confirmed/human-adjudicated findings พร้อมข้อจำกัด common-source/common-model failures
verified labels append-only; หากตรวจพบ label ผิด ให้ออก amendment และประเมินผลกระทบต่อ certificate/Season ตาม section 20.8

### 21.3 Teaching corpus versus certification — SF-JUDGE-026

Judge development ใช้ approved rubric, ตำรา และ worked examples พร้อมเฉลย/เหตุผลได้; ไม่มีข้อบังคับให้มนุษย์เขียนเฉลยทุกตัวอย่างเอง
แยก development/calibration, hidden certification และ exposed regression เป็น manifest/view คนละสิทธิ์ตาม section 20.3
story family รวม EN/TH/revisions/perturbations/shared-source derivatives; ห้ามให้ลูก synthetic ของ development story หลุดเข้าชุด hidden หรือเพิ่ม independent family count
บันทึก exposure ของ inputs/labels และ aggregate benchmark feedback ต่อ Judge release/generator; สลับ role/session ไม่ล้างประวัติ และ scorer เห็น test inputs ภายใต้ isolation ได้โดยไม่ส่งคืนให้ optimizer
ก่อนนำ hidden case/เฉลยไปสอนให้ทำ explicit retirement event; thereafter เป็น learning/regression ที่เปิดเผยแล้ว ห้ามอ้าง unseen อีก
การ retry ภายใต้ frozen policy ต่างจากการปรับ Judge แล้วสอบชุดเดิมซ้ำ; จำกัด adaptive benchmark reuse และ refresh ด้วย independent families ตาม policy ก่อนเปิด Season
ไม่รับประกันว่าข้อมูลสาธารณะไม่เคยอยู่ใน model training; บันทึก contamination uncertainty และใช้ fresh/private cases เมื่อมี ห้ามอ้าง unseen จากการซ่อน path อย่างเดียว
รายงานผลแยก real/synthetic, label provenance, criterion, genre/locale และ coverage; promotion ต้องผ่าน critical/nonregression/coverage gates เดิม ไม่เลือกผู้ชนะด้วยความเหมือนถ้อยคำของเฉลย

### 21.4 Human audit as a sampled evidence channel — SF-JUDGE-027

มนุษย์กำหนด/แก้ policy, adjudicate disputed evidence และตรวจ sample; ไม่ต้องตัดสินทุก article/match หรือสร้างทุก reference label
ข้อที่พิสูจน์ได้ครบด้วย deterministic verifier ใช้งานใน certified proof-only scope ตาม policy ได้โดยไม่ให้มนุษย์ยืนยันทุกเคส; audit requirement/cadence ต้องแยกตาม capability และความเสี่ยง ไม่ยืมสิทธิ์ proof-only ไปใช้กับ editorial judgment
Audit policy freeze ก่อน benchmark/ช่วงประเมิน: population/frame, strata, random seed, inclusion probability, minimum coverage, review budget, escalation/drift triggers และ action on unmet coverage; ตัวเลขต้อง proposal/approve ตาม SF-J5-T00
ใช้ทั้ง risk-triggered queue (critical, disagreement, new domain, missing evidence) และ random sample จาก PASS/FAIL ทุก confidence band รวม high-confidence PASS และ clean work ที่ถูก reject
audit selection แยกจาก Judge recommendation; บันทึก selected/completed/pending/skipped พร้อมเหตุผล ไม่แทนเคสยากด้วยเคสง่ายเพื่อให้ quota ผ่าน
UI ปิด candidate identity และ AI verdict/rationale ใน independent first pass; ผู้ตรวจเปิด admissible evidence ได้ แล้ว lock verdict หรือ abstention ก่อนดูข้อเสนอ AI เพื่อแก้/ยืนยันใน second pass
การช่วยกรอกของ AI ต้องไม่กลายเป็นการยืนยันเงียบ ๆ; correction ต้องมี criterion/evidence/rationale สั้นพอ trace ได้ ไม่บังคับให้มนุษย์เขียนเรียงความ
แยก risk-queue error counts จาก random-audit estimates; rate ต้องมี sampling frame/denominator/uncertainty และวิธีปรับ sampling ตาม policy หากใช้รวม ห้ามเอา convenience sample อ้าง error rate ทั้งโรงงาน
ลดจำนวนตรวจได้ต่อเมื่อมี fresh independent audit/coverage ตาม approved policy; Judge confidence สูง/คะแนนตัวเองดีขึ้นไม่พอให้ลด audit
หากไม่มีผู้ตรวจหรืองบ audit หมด ให้ pending และ block renewal/expansion/promotion ที่ต้องใช้หลักฐานนั้น; ไม่ถือความเงียบว่าอนุมัติ ไม่หยุดงานใน scope ที่ยังผ่าน frozen policy โดยไม่มีเหตุ
current certificate validity/expiry และ critical-drift pause ใช้ rule ที่ freeze ไว้; ไม่เปลี่ยนกติกากลาง Season เพื่อรักษาผลเดิม

### 21.5 Bounded improvement and external checks — SF-JUDGE-028

วงจรคือ capture → verified/proposed labels → teaching corpus → frozen benchmark → scoped recommendation → explicit activation; auto-verification ไม่ใช่ auto-approval
Producer Season freeze Judge; Judge Season freeze producer outputs, reference labels, policy, source library, runtime และ benchmark; ข้อเสนอ mutation เก็บรอรอบถัดไป
Learning/model runs ทำภายในคำสั่งและ budget ที่ owner อนุมัติเท่านั้น; ไม่มี daemon/production write/auto-promote เพิ่มจาก contract นี้
วัด improvement เป็นชุดหลักฐาน: verified critical errors, false pass/fail, real-case criterion alignment, subgroup coverage, abstention, fresh audit errors และ human review minutes/queue size; คนตรวจน้อยลงต้องไม่แลกกับ defect/coverage ที่แย่ลง
clicks/engagement, coins, average Judge score หรือความยาวบทความเป็น diagnostic signal ไม่ใช่ Quality truth หรือสิทธิ์ข้าม hard gate
เมื่อ score เพิ่มแต่ verified downstream defects/fresh audit แย่ลง ให้ flag proxy conflict และ block affected promotion pending adjudication; label mismatch ที่ยืนยันแล้วใช้ amendment ตาม section 20.8
ไม่มีหลักฐานนอกวงผู้สร้าง–กรรมการเพียงพอให้ INCONCLUSIVE/จำกัด scope; ยอมรับ NO_PROMOTION และ plateau ไม่รับประกัน improvement ทุก Season
เริ่ม Pilot ด้วย S06/source fidelity ที่มีหลักฐาน; full editorial/modality certification ต้องมี evidence ของขอบเขตนั้นเองตาม section 20.4


---

## 22. Judge-owned Evidence Vault — SF-JUDGE-029 / SF-JUDGE-030

Judge ต้องไม่พึ่งว่า Production, Teremetry history หรือ Skillforge Capsule/object ที่เป็นต้นทางจะคงอยู่ตลอดอายุ benchmark/Season. เมื่อ case ถูก admit เข้า calibration, hidden benchmark, regression, Hall หรือ certification set ที่ต้อง reproducible ให้ materialize bytes ที่จำเป็นเข้า retention domain ของ Judge เอง เช่น:

```text
skillforge/judges/vault/sha256/<prefix>/<hash>
skillforge/judges/vault/manifests/<dataset-id>.json
```

Vault เก็บเฉพาะ selected Judge evidence ไม่ mirror Production/Capsule ทั้งหมด. ทุก object มี hash/size/role/source receipt; manifest ระบุ dataset/split/exposure/retention และ seal hash.
หลัง vault receipt สำเร็จ Judge dataset ต้องเปิดซ้ำได้แม้ source Capsule/object/Production fixture ถูกลบใน test. การลบ Judge vault ทำได้เฉพาะ Judge retention/retirement policy ของตัวเอง; generic Skillforge cleanup ห้ามลบ object ที่ยังมี active Judge manifest อ้างอยู่.

Judge ไม่ต้องมี Production watcher ของตัวเอง: intake ปกติมาจาก immutable Skillforge capture/Capsule แล้วคัดลอกเข้าบ้าน Judge ตอน admission/freeze. ถ้า source หายก่อน vault receipt ให้ case เป็น missing/ineligible/insufficient evidence ตาม scope ห้าม reconstruct จาก final output หรือคำตัดสินเก่า.

Trusted Judge evidence เริ่มจาก vault receipt/seal ไม่ใช่วันที่ Production เคยสร้างงาน. Legacy cases ใช้ได้เมื่อ bytes/evidence ที่ต้องใช้ยัง materialize และตรวจ hash ได้ แต่ห้ามอ้าง complete historical coverage จากการมี final artifact เพียงอย่างเดียว.

Vault materialization เป็น deterministic capture ไม่ใช่ Judge evaluation และไม่เรียกโมเดล. Judge model/Arena/certification runs ยังคงต้องมีคำสั่งและ budget ตาม sections 20–21.
