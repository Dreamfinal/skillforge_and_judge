# Runner/Teremetry Wait-Gate Plan Revision — 2026-09-08

## Scope

ปรับ routing ของ SF-PLAN เพื่อให้ session อื่นทำ provider-independent work ต่อได้โดยไม่เดา polling wire contract.

## Canonical route

- `skillforge/plan.md#runner-teremetry-wait-gate`
- Core runway: `SF-P1-T04 → SF-P1-T05 → SF-P3-T01/P3-T02`
- Provider stop line: `SF-P2-T00 = WAITING_PROVIDER`
- Judge runway: `SF-J1-T02 → J1-T03 → J1-T04 → J3-T00`; J5 fixture/evidence lane เดินต่อเมื่อ dependency พร้อม

## Provider Gate

ต้องมี versioned successor contract + provider-owned golden fixtures ครอบคลุม identity hierarchy, durable events/gaps/restart, S09 join binding, QC/completion, timing และ execution mode. Legacy sequential fixture ใช้ได้เฉพาะ backward compatibility.

## Resume after gate

`P2 ingestion/ledger → P3 receipts/watcher/Capsule → P5 S06 adapter → P4 curation → P6/P7/P8/P9/P12` ตาม task dependencies.

## Safety

- ไม่แก้ `teremetry/**`, `pipeline/**`, Station 01–09 หรือ root files
- ไม่สร้าง wire field/schema ใหม่แทน provider
- ไม่รัน model/Arena/Replay/live certification
- ไม่ commit/push

## Verification

- `python -B skillforge/docs/check_plan_routing.py` → PASS, 172 tasks / 32 parts / 43 active Markdown / 0 errors
- `python -B skillforge/docs/check_plan_routing.py --self-test` → PASS, 9 negative cases
- `python -m unittest discover -s skillforge/tests -v` → PASS, 25/25
- stale `SF-PLAN@0.5.0` / `SF-CURRENT-STATE@0.5.1` references → none
- `plan.md` 164 lines / 15,293 UTF-8 bytes; `current_state.md` 80 lines / 10,516 bytes — within document budgets
