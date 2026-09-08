from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator, Literal

from skillforge.jsonl import JsonlError, read_records


CACHE_SCHEMA_VERSION = 1
CACHE_ROLE = "derived"
CACHE_REBUILDABLE = "true"
CACHE_AUTHORITY = "source_inputs_only"
SourceKind = Literal["manifest", "jsonl"]


class CacheBoundaryError(RuntimeError):
    """Base error for the derived-cache boundary."""


class CacheSourceError(CacheBoundaryError):
    """Raised when a source-of-truth input is missing, corrupt, or unstable."""


class CacheBuildError(CacheBoundaryError):
    """Raised when a derived cache cannot be built atomically."""


class CacheCorruptionError(CacheBoundaryError):
    """Raised when an existing cache violates the derived-cache contract."""


@dataclass(frozen=True)
class CacheSource:
    name: str
    path: Path
    kind: SourceKind

    def __post_init__(self) -> None:
        name = self.name.strip()
        if not name or "\x00" in name:
            raise ValueError("cache source name must be a non-empty logical identifier")
        if self.kind not in {"manifest", "jsonl"}:
            raise ValueError(f"unsupported cache source kind: {self.kind!r}")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "path", Path(self.path))


@dataclass(frozen=True)
class DerivedRow:
    source_name: str
    source_kind: SourceKind
    source_sha256: str
    record_index: int
    record: dict[str, Any]


@dataclass(frozen=True)
class CacheBuildResult:
    cache_path: Path
    source_count: int
    record_count: int
    source_set_sha256: str


@dataclass(frozen=True)
class _SourceSnapshot:
    name: str
    kind: SourceKind
    path: Path
    sha256: str
    size_bytes: int
    records: tuple[dict[str, Any], ...]


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant {value!r}")


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate object key {key!r}")
        result[key] = value
    return result


def _canonical_json(record: dict[str, Any]) -> str:
    return json.dumps(
        record,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def _parse_manifest(raw: bytes, *, path: Path) -> dict[str, Any]:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CacheSourceError(f"{path}: manifest is not valid UTF-8") from exc
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise CacheSourceError(f"{path}: invalid manifest JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise CacheSourceError(f"{path}: manifest root must be a JSON object")
    return value


def _read_source_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise CacheSourceError(f"cannot read cache source {path}: {exc}") from exc


def _snapshot_source(source: CacheSource) -> _SourceSnapshot:
    if not source.path.is_file():
        raise CacheSourceError(f"cache source does not exist: {source.path}")

    raw_before = _read_source_bytes(source.path)
    if source.kind == "manifest":
        records = (_parse_manifest(raw_before, path=source.path),)
    else:
        try:
            records = tuple(read_records(source.path))
        except JsonlError as exc:
            raise CacheSourceError(f"{source.path}: invalid JSONL source: {exc}") from exc
        raw_after = _read_source_bytes(source.path)
        if raw_after != raw_before:
            raise CacheSourceError(f"{source.path}: JSONL source changed while being read")

    return _SourceSnapshot(
        name=source.name,
        kind=source.kind,
        path=source.path,
        sha256=hashlib.sha256(raw_before).hexdigest(),
        size_bytes=len(raw_before),
        records=records,
    )


def _snapshot_sources(cache_path: Path, sources: Iterable[CacheSource]) -> tuple[_SourceSnapshot, ...]:
    target = cache_path.resolve(strict=False)
    materialized = tuple(sources)
    names = [source.name for source in materialized]
    if len(names) != len(set(names)):
        raise CacheSourceError("cache source names must be unique")

    for source in materialized:
        if source.path.resolve(strict=False) == target:
            raise CacheSourceError("cache path must not alias a source-of-truth input")

    return tuple(_snapshot_source(source) for source in sorted(materialized, key=lambda item: item.name))


def _source_set_sha256(snapshots: tuple[_SourceSnapshot, ...]) -> str:
    digest = hashlib.sha256()
    digest.update(f"skillforge-derived-cache-v{CACHE_SCHEMA_VERSION}\0".encode("ascii"))
    for snapshot in snapshots:
        digest.update(snapshot.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(snapshot.kind.encode("ascii"))
        digest.update(b"\0")
        digest.update(snapshot.sha256.encode("ascii"))
        digest.update(b"\0")
    return digest.hexdigest()


def _create_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        PRAGMA foreign_keys = ON;
        CREATE TABLE cache_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        ) WITHOUT ROWID;
        CREATE TABLE cache_sources (
            source_order INTEGER PRIMARY KEY,
            source_name TEXT NOT NULL UNIQUE,
            source_kind TEXT NOT NULL CHECK (source_kind IN ('manifest', 'jsonl')),
            source_sha256 TEXT NOT NULL,
            size_bytes INTEGER NOT NULL CHECK (size_bytes >= 0),
            record_count INTEGER NOT NULL CHECK (record_count >= 0)
        );
        CREATE TABLE derived_records (
            source_order INTEGER NOT NULL,
            record_index INTEGER NOT NULL CHECK (record_index >= 0),
            record_json TEXT NOT NULL,
            PRIMARY KEY (source_order, record_index),
            FOREIGN KEY (source_order) REFERENCES cache_sources(source_order)
        ) WITHOUT ROWID;
        """
    )
    connection.execute(f"PRAGMA user_version = {CACHE_SCHEMA_VERSION}")


def _insert_snapshot_rows(
    connection: sqlite3.Connection,
    snapshots: tuple[_SourceSnapshot, ...],
) -> None:
    for source_order, snapshot in enumerate(snapshots):
        connection.execute(
            """
            INSERT INTO cache_sources(
                source_order, source_name, source_kind, source_sha256, size_bytes, record_count
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                source_order,
                snapshot.name,
                snapshot.kind,
                snapshot.sha256,
                snapshot.size_bytes,
                len(snapshot.records),
            ),
        )
        connection.executemany(
            "INSERT INTO derived_records(source_order, record_index, record_json) VALUES (?, ?, ?)",
            (
                (source_order, record_index, _canonical_json(record))
                for record_index, record in enumerate(snapshot.records)
            ),
        )


def _write_cache_file(path: Path, snapshots: tuple[_SourceSnapshot, ...]) -> CacheBuildResult:
    source_hash = _source_set_sha256(snapshots)
    record_count = sum(len(snapshot.records) for snapshot in snapshots)
    metadata = {
        "authority": CACHE_AUTHORITY,
        "cache_role": CACHE_ROLE,
        "cache_schema_version": str(CACHE_SCHEMA_VERSION),
        "rebuildable": CACHE_REBUILDABLE,
        "record_count": str(record_count),
        "source_count": str(len(snapshots)),
        "source_set_sha256": source_hash,
    }

    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA journal_mode = DELETE")
        connection.execute("PRAGMA synchronous = FULL")
        _create_schema(connection)
        with connection:
            connection.executemany(
                "INSERT INTO cache_metadata(key, value) VALUES (?, ?)",
                sorted(metadata.items()),
            )
            _insert_snapshot_rows(connection, snapshots)
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if integrity is None or integrity[0] != "ok":
            raise CacheBuildError(f"SQLite integrity check failed: {integrity!r}")
    finally:
        connection.close()

    with path.open("r+b", buffering=0) as handle:
        os.fsync(handle.fileno())

    return CacheBuildResult(
        cache_path=path,
        source_count=len(snapshots),
        record_count=record_count,
        source_set_sha256=source_hash,
    )


def _assert_replaceable_target(cache_path: Path) -> None:
    if not cache_path.exists():
        return
    if not cache_path.is_file():
        raise CacheBuildError(f"cache target is not a file: {cache_path}")
    try:
        with open_cache(cache_path):
            pass
    except CacheBoundaryError as exc:
        raise CacheBuildError(
            f"refusing to overwrite non-derived or invalid cache target {cache_path}"
        ) from exc


def _atomic_build(cache_path: Path, snapshots: tuple[_SourceSnapshot, ...]) -> CacheBuildResult:
    _assert_replaceable_target(cache_path)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        dir=cache_path.parent,
        prefix=f".{cache_path.name}.",
        suffix=".tmp",
    )
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        result = _write_cache_file(temp_path, snapshots)
        os.replace(temp_path, cache_path)
        return CacheBuildResult(
            cache_path=cache_path,
            source_count=result.source_count,
            record_count=result.record_count,
            source_set_sha256=result.source_set_sha256,
        )
    except CacheBoundaryError:
        raise
    except (OSError, sqlite3.Error) as exc:
        raise CacheBuildError(f"failed to build derived cache {cache_path}: {exc}") from exc
    finally:
        temp_path.unlink(missing_ok=True)


def initialize_cache(cache_path: str | os.PathLike[str]) -> CacheBuildResult:
    """Create an empty, explicitly derived/rebuildable cache."""

    return _atomic_build(Path(cache_path), ())


def rebuild_cache(
    cache_path: str | os.PathLike[str],
    sources: Iterable[CacheSource],
) -> CacheBuildResult:
    """Atomically rebuild a cache from source-of-truth manifest/JSONL inputs."""

    target = Path(cache_path)
    snapshots = _snapshot_sources(target, sources)
    return _atomic_build(target, snapshots)


def delete_cache(cache_path: str | os.PathLike[str]) -> None:
    """Delete only a verified derived cache; source-of-truth inputs are never touched."""

    target = Path(cache_path)
    if not target.exists():
        return
    try:
        with open_cache(target):
            pass
    except CacheBoundaryError as exc:
        raise CacheBoundaryError(
            f"refusing to delete non-derived or invalid cache target {target}"
        ) from exc

    for candidate in (
        target,
        Path(f"{target}-journal"),
        Path(f"{target}-wal"),
        Path(f"{target}-shm"),
    ):
        candidate.unlink(missing_ok=True)


def _metadata_from_connection(connection: sqlite3.Connection) -> dict[str, str]:
    try:
        return dict(connection.execute("SELECT key, value FROM cache_metadata ORDER BY key"))
    except sqlite3.Error as exc:
        raise CacheCorruptionError(f"cache metadata is unavailable: {exc}") from exc


def _verify_cache(connection: sqlite3.Connection) -> dict[str, str]:
    try:
        user_version = connection.execute("PRAGMA user_version").fetchone()[0]
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
    except sqlite3.Error as exc:
        raise CacheCorruptionError(f"cannot inspect derived cache: {exc}") from exc
    if user_version != CACHE_SCHEMA_VERSION:
        raise CacheCorruptionError(
            f"unsupported cache schema version {user_version}; expected {CACHE_SCHEMA_VERSION}"
        )
    if integrity is None or integrity[0] != "ok":
        raise CacheCorruptionError(f"SQLite integrity check failed: {integrity!r}")

    metadata = _metadata_from_connection(connection)
    expected = {
        "authority": CACHE_AUTHORITY,
        "cache_role": CACHE_ROLE,
        "cache_schema_version": str(CACHE_SCHEMA_VERSION),
        "rebuildable": CACHE_REBUILDABLE,
    }
    for key, value in expected.items():
        if metadata.get(key) != value:
            raise CacheCorruptionError(f"cache metadata {key!r} must be {value!r}")
    return metadata


@contextmanager
def open_cache(cache_path: str | os.PathLike[str]) -> Iterator[sqlite3.Connection]:
    """Open an existing derived cache read-only after validating its boundary metadata."""

    target = Path(cache_path)
    if not target.is_file():
        raise CacheBoundaryError(f"derived cache does not exist: {target}")
    uri = f"{target.resolve().as_uri()}?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as exc:
        raise CacheCorruptionError(f"cannot open derived cache {target}: {exc}") from exc
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA query_only = ON")
        _verify_cache(connection)
        yield connection
    finally:
        connection.close()


def query_metadata(cache_path: str | os.PathLike[str]) -> dict[str, str]:
    with open_cache(cache_path) as connection:
        return _metadata_from_connection(connection)


def _decode_cached_record(raw: str, *, source_name: str, record_index: int) -> dict[str, Any]:
    try:
        value = json.loads(
            raw,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise CacheCorruptionError(
            f"derived row {source_name}[{record_index}] is invalid JSON: {exc}"
        ) from exc
    if not isinstance(value, dict):
        raise CacheCorruptionError(
            f"derived row {source_name}[{record_index}] must contain a JSON object"
        )
    return value


def query_records(cache_path: str | os.PathLike[str]) -> tuple[DerivedRow, ...]:
    with open_cache(cache_path) as connection:
        try:
            rows = connection.execute(
                """
                SELECT s.source_name, s.source_kind, s.source_sha256,
                       r.record_index, r.record_json
                FROM derived_records AS r
                JOIN cache_sources AS s USING (source_order)
                ORDER BY s.source_name, r.record_index
                """
            ).fetchall()
        except sqlite3.Error as exc:
            raise CacheCorruptionError(f"cannot query derived rows: {exc}") from exc

    return tuple(
        DerivedRow(
            source_name=row["source_name"],
            source_kind=row["source_kind"],
            source_sha256=row["source_sha256"],
            record_index=row["record_index"],
            record=_decode_cached_record(
                row["record_json"],
                source_name=row["source_name"],
                record_index=row["record_index"],
            ),
        )
        for row in rows
    )
