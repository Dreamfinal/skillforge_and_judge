"""Read-only documentation guard. Run from any cwd; no runtime imports or writes."""
from __future__ import annotations
import json
from pathlib import Path
import re
import sys
import unicodedata

MODULE = Path(__file__).resolve().parents[1]
PROJECT = MODULE.parent
PREFIX = "TM" if MODULE.name == "teremetry" else "SF"
LIMITS = {"current_state.md": (120, 12000), "plan.md": (220, 22000)}
TASK = re.compile(r"^### ((?:TM|SF)-[A-Z0-9-]+)\b", re.M)
errors: list[str] = []

def fail(message):
    errors.append(message)

def read(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")

def unfenced(text):
    kept, fence = [], None
    for line in text.splitlines():
        marker = re.match(r"^\s*(\x60{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)[0]
            fence = token if fence is None else (None if token == fence else fence)
            continue
        if fence is None:
            kept.append(line)
    return "\n".join(kept)

def slug(text):
    text = text.lower().replace(chr(96), "")
    return "".join(c for c in text if unicodedata.category(c)[0] in "LN" or c.isspace() or c in "_-").replace(" ", "-")

def anchors(text):
    clean = unfenced(text)
    result = set(re.findall(r'<a\s+id="([^"]+)"', clean))
    counts = {}
    for title in re.findall(r"^#{1,6}\s+(.+?)\s*#*$", clean, re.M):
        base = slug(title)
        n = counts.get(base, 0)
        counts[base] = n + 1
        result.add(base if n == 0 else f"{base}-{n}")
    return result

def links(path, text):
    clean = unfenced(text)
    for target in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", clean):
        target = target.strip("<>")
        if re.match(r"(?:https?:|mailto:|app:|codex:)", target):
            continue
        filename, _, fragment = target.partition("#")
        destination = (path.parent / filename).resolve() if filename else path
        if not destination.exists():
            fail(f"Missing link: {path.relative_to(PROJECT)} -> {target}")
        elif fragment and destination.suffix == ".md" and fragment not in anchors(read(destination)):
            fail(f"Missing anchor: {path.relative_to(PROJECT)} -> {target}")

def budget(path, max_lines, max_bytes):
    text = read(path)
    count, size = len(text.splitlines()), len(text.encode("utf-8"))
    if count > max_lines or size > max_bytes:
        fail(f"Context budget: {path.name} = {count} lines/{size} bytes; max {max_lines}/{max_bytes}")

def main():
    errors.clear()
    index = read(MODULE / "plan.md")
    state = read(MODULE / "current_state.md")
    agents = read(MODULE / "AGENTS.md")
    for name, limit in LIMITS.items():
        budget(MODULE / name, *limit)
    if TASK.search(unfenced(index)) or TASK.search(unfenced(state)):
        fail("Task definitions belong only in plan parts, not index/current_state")
    if re.search(r"^# Phase \d", unfenced(index), re.M):
        fail("Phase bodies moved back into plan.md")
    if "context-budget" not in anchors(agents) or "check_plan_routing.py" not in agents:
        fail("AGENTS must retain context-budget routing and closeout guard")
    if "worker-resume" not in anchors(index):
        fail("Missing stable plan.md#worker-resume entry")
    for required in ("Read/Input", "Next Task File", "check_plan_routing.py"):
        if required not in index:
            fail(f"Index missing routing requirement: {required}")
    parts = sorted(p for p in (MODULE / "plan").glob("*.md") if p.name != "reference.md")
    definitions, documents = {}, {}
    for part in parts:
        body = read(part)
        budget(part, 260, 24000)
        if f"plan/{part.name}" not in index:
            fail(f"Part missing from index: {part.name}")
        if "## Read/Input และงานเก่าที่จำเป็น" not in body:
            fail(f"Part missing scoped prior-work inputs: {part.name}")
        if not re.search(r"(Gate|Gatekeeper)", body):
            fail(f"Part missing gate: {part.name}")
        ids = TASK.findall(unfenced(body))
        if not ids:
            fail(f"Part has no task definitions: {part.name}")
        for task in ids:
            if not task.startswith(PREFIX + "-"):
                fail(f"Wrong module task: {task}")
            if task in definitions:
                fail(f"Duplicate task: {task}")
            definitions[task] = part
            if task.lower() not in anchors(body):
                fail(f"Missing stable task anchor: {task}")
    for label in ("Next Task", "Next Judge Task"):
        ids = re.findall(rf"^- {label}: ([A-Z0-9-]+)\s*$", state, re.M)
        if label == "Next Judge Task" and not ids:
            continue
        if len(ids) != 1:
            fail(f"State must have exactly one '{label}: ID'")
            continue
        task = ids[0]
        pointer = re.search(rf"^- {label} File: \[[^\]]+\]\(([^)]+)\)", state, re.M)
        if not pointer:
            fail(f"State missing {label} File")
            continue
        expected = definitions.get(task)
        actual, _, fragment = pointer.group(1).partition("#")
        if expected is None or (MODULE / actual).resolve() != expected.resolve() or fragment != task.lower():
            fail(f"Wrong resume route for {task}: {pointer.group(1)}")
    active = [p for p in MODULE.rglob("*.md") if not set(p.relative_to(MODULE).parts) & {"reports", "source", "tests", "runs", "evidence", "__pycache__"}]
    for path in active:
        text = read(path)
        links(path, text)
        if TASK.search(unfenced(text)) and path not in parts:
            fail(f"Task definitions outside plan part: {path.relative_to(PROJECT)}")
        found_id = re.search(r"\*\*Document ID:\*\*\s*\x60([^\x60]+)\x60", text)
        found_version = re.search(r"\*\*Version:\*\*\s*\x60([^\x60]+)\x60", text)
        if found_id and found_version:
            docid = found_id.group(1)
            if docid in documents:
                fail(f"Duplicate document ID: {docid}")
            documents[docid] = (path, found_version.group(1))
    all_tasks = set(definitions)
    other_module = PROJECT / ("skillforge" if PREFIX == "TM" else "teremetry")
    if (other_module / "plan").is_dir():
        for other_part in (other_module / "plan").glob("*.md"):
            all_tasks.update(TASK.findall(unfenced(read(other_part))))
    for path in active:
        for task in re.findall(r"\b(?:TM|SF)-(?:P\d+[A-Z]?|[JCD]\d)(?:-SXX)?-[TR]\d{2}[A-Z]?\b", unfenced(read(path))):
            if task not in all_tasks:
                fail(f"Unknown task reference: {path.relative_to(PROJECT)} -> {task}")
    for docid, (path, version) in documents.items():
        for dep, dep_version in re.findall(r"\b([A-Z][A-Z0-9-]+)@(\d+\.\d+\.\d+)", read(path).split("\n## ", 1)[0]):
            if dep in documents and documents[dep][1] != dep_version:
                fail(f"Stale local dependency: {path.name} -> {dep}@{dep_version}")
    registry_path = MODULE / "docs/document_registry.json"
    if registry_path.exists():
        registry = json.loads(read(registry_path))["documents"]
        by_id, owners = {}, {}
        for doc in registry:
            if doc["document_id"] in by_id:
                fail(f"Duplicate registered Document ID: {doc['document_id']}")
            by_id[doc["document_id"]] = doc
            file = PROJECT / doc["path"]
            if not file.is_file():
                fail(f"Missing registered document: {doc['path']}")
                continue
            text = read(file)
            for field, expected in (("Document ID", doc["document_id"]), ("Version", doc["version"])):
                if not re.search(rf"\*\*{field}:\*\*\s*\x60{re.escape(expected)}\x60", text):
                    fail(f"Registry {field} mismatch: {doc['path']}")
            for owner in doc.get("owns", []):
                if owner in owners:
                    fail(f"Duplicate ownership: {owner}")
                owners[owner] = doc["document_id"]
        for doc in registry:
            for dependency in doc.get("depends_on", []):
                dep, version = dependency.split("@", 1)
                if dep not in by_id or by_id[dep]["version"] != version:
                    fail(f"Stale dependency: {doc['document_id']} -> {dependency}")
        for docid, (path, version) in documents.items():
            if docid not in by_id:
                fail(f"Unregistered canonical/entry document: {docid}")
            for dep, dep_version in re.findall(r"\b([A-Z][A-Z0-9-]+)@(\d+\.\d+\.\d+)", read(path).split("\n## ", 1)[0]):
                if dep in by_id and by_id[dep]["version"] != dep_version:
                    fail(f"Stale header: {path.name} -> {dep}@{dep_version}")
    result = {"module": MODULE.name, "status": "FAIL" if errors else "PASS",
              "task_definitions": len(definitions), "plan_parts": len(parts),
              "checked_active_markdown": len(active), "errors": errors}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return bool(errors)


def self_test():
    """Exercise failure paths in memory; never change workspace documents."""
    from contextlib import redirect_stdout
    from io import StringIO
    from unittest.mock import patch
    output = StringIO()
    with redirect_stdout(output):
        if main():
            print(output.getvalue(), file=sys.stderr)
            return True
    real_read = read
    state_path = MODULE / "current_state.md"
    index_path = MODULE / "plan.md"
    part_path = sorted(p for p in (MODULE / "plan").glob("phase-*.md"))[1]
    state, index, part = real_read(state_path), real_read(index_path), real_read(part_path)
    cases = [
        ("wrong resume link", state_path, state.replace("](plan/", "](plan/missing/", 1), "Wrong resume route"),
        ("state log growth", state_path, state + "\nold execution log\n" * 130, "Context budget"),
        ("state byte growth", state_path, state + "\n" + "\u0e01" * 5000, "Context budget"),
        ("phase body in index", index_path, index + "\n# Phase 99\n### " + PREFIX + "-P99-T01\n", "Phase bodies moved back"),
        ("missing part index link", index_path, index.replace("plan/" + part_path.name, "plan/missing.md"), "Part missing from index"),
        ("duplicate task", part_path, part + "\n" + TASK.search(part).group(0) + "\n", "Duplicate task"),
        ("missing Read/Input", part_path, part.replace("## Read/Input และงานเก่าที่จำเป็น", "## Inputs"), "Part missing scoped"),
        ("unknown dependency", part_path, part + "\nDependency: " + PREFIX + "-P99-T99\n", "Unknown task reference"),
    ]
    if (MODULE / "docs/document_registry.json").exists():
        reg_path = MODULE / "docs/document_registry.json"
        reg = json.loads(real_read(reg_path))
        next(d for d in reg["documents"] if d["document_id"] == "SF-PLAN")["version"] = "0.0.0"
        cases.append(("stale registry", reg_path, json.dumps(reg), "Registry Version mismatch"))
    for name, target, replacement, expected in cases:
        def fake_read(path):
            return replacement if path == target else real_read(path)
        with patch(__name__ + ".read", fake_read), redirect_stdout(StringIO()):
            failed = main()
        if not failed or not any(expected in error for error in errors):
            print(json.dumps({"self_test": "FAIL", "case": name, "errors": errors}))
            return True
    errors.clear()
    print(json.dumps({"module": MODULE.name, "self_test": "PASS", "negative_cases": len(cases)}))
    return False


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else main())
