from __future__ import annotations

import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping


class JsonlError(ValueError):
    """Base error for strict append-only JSONL operations."""


class JsonlCorruptionError(JsonlError):
    """Raised when an existing JSONL file is not a complete valid snapshot."""


class DuplicateKeyError(JsonlError):
    """Raised when an append would reuse an existing logical record key."""


class JsonlKeyError(JsonlError):
    """Raised when the configured record key is missing or unusable."""


def _canonical_line(record: Mapping[str, Any]) -> bytes:
    if not isinstance(record, Mapping):
        raise JsonlError("record must be a mapping")
    try:
        payload = json.dumps(
            dict(record),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise JsonlError(f"record is not JSON serializable: {exc}") from exc
    return (payload + "\n").encode("utf-8")


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"invalid JSON constant: {value}")


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON object key: {key}")
        value[key] = item
    return value


def _decode_snapshot(data: bytes, *, source: Path) -> list[dict[str, Any]]:
    if not data:
        return []
    if not data.endswith(b"\n"):
        raise JsonlCorruptionError(f"{source}: truncated final JSONL record")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise JsonlCorruptionError(f"{source}: invalid UTF-8 at byte {exc.start}") from exc

    rows: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        if not raw_line.strip():
            raise JsonlCorruptionError(f"{source}:{line_number}: blank JSONL record")
        try:
            value = json.loads(
                raw_line,
                object_pairs_hook=_strict_object,
                parse_constant=_reject_json_constant,
            )
        except json.JSONDecodeError as exc:
            raise JsonlCorruptionError(
                f"{source}:{line_number}: invalid JSON: {exc.msg}"
            ) from exc
        except ValueError as exc:
            raise JsonlCorruptionError(
                f"{source}:{line_number}: invalid JSON: {exc}"
            ) from exc
        if not isinstance(value, dict):
            raise JsonlCorruptionError(
                f"{source}:{line_number}: record must be a JSON object"
            )
        rows.append(value)
    return rows


def _key_value(record: Mapping[str, Any], key_field: str) -> str:
    if not isinstance(key_field, str) or not key_field.strip():
        raise JsonlKeyError("key_field must be a non-empty string")
    if key_field not in record:
        raise JsonlKeyError(f"missing duplicate-prevention key: {key_field}")
    value = record[key_field]
    if not isinstance(value, str) or not value.strip():
        raise JsonlKeyError(f"{key_field} must be a non-empty string")
    return value


def _validate_unique_keys(
    rows: Iterable[Mapping[str, Any]], *, key_field: str
) -> set[str]:
    seen: set[str] = set()
    for row in rows:
        value = _key_value(row, key_field)
        if value in seen:
            raise DuplicateKeyError(f"duplicate {key_field}: {value}")
        seen.add(value)
    return seen


@contextmanager
def _exclusive_lock(path: Path):
    lock_path = path.with_name(f".{path.name}.lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+b")
    try:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
            os.fsync(handle.fileno())
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally:
        handle.close()


def _fsync_parent(path: Path) -> None:
    if os.name == "nt":
        return
    try:
        directory_fd = os.open(path.parent, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)


def _atomic_replace_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    temp_path = Path(temp_name)
    replaced = False
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
        replaced = True
        _fsync_parent(path)
    finally:
        if not replaced:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass


def iter_records(path: str | os.PathLike[str]) -> Iterator[dict[str, Any]]:
    source = Path(path)
    try:
        data = source.read_bytes()
    except FileNotFoundError:
        return
    for row in _decode_snapshot(data, source=source):
        yield row


def read_records(path: str | os.PathLike[str]) -> list[dict[str, Any]]:
    return list(iter_records(path))


def append_record(
    path: str | os.PathLike[str],
    record: Mapping[str, Any],
    *,
    key_field: str,
) -> None:
    target = Path(path)
    encoded = _canonical_line(record)
    new_key = _key_value(record, key_field)
    with _exclusive_lock(target):
        try:
            existing = target.read_bytes()
        except FileNotFoundError:
            existing = b""
        rows = _decode_snapshot(existing, source=target)
        keys = _validate_unique_keys(rows, key_field=key_field)
        if new_key in keys:
            raise DuplicateKeyError(f"duplicate {key_field}: {new_key}")
        _atomic_replace_bytes(target, existing + encoded)


def compact_jsonl(
    path: str | os.PathLike[str],
    records: Iterable[Mapping[str, Any]],
    *,
    key_field: str,
) -> None:
    target = Path(path)
    rows = [dict(record) for record in records]
    _validate_unique_keys(rows, key_field=key_field)
    payload = b"".join(_canonical_line(row) for row in rows)
    with _exclusive_lock(target):
        try:
            current = target.read_bytes()
        except FileNotFoundError:
            current = b""
        _decode_snapshot(current, source=target)
        _atomic_replace_bytes(target, payload)