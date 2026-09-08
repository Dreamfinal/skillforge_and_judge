from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import tempfile
from typing import BinaryIO, Iterator

DEFAULT_CHUNK_SIZE = 1024 * 1024
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ObjectStoreError(RuntimeError):
    """Base error for content-addressed object-store failures."""


class InvalidObjectDigestError(ObjectStoreError, ValueError):
    """Raised when a caller supplies a non-SHA-256 object identifier."""


class ObjectNotFoundError(ObjectStoreError, FileNotFoundError):
    """Raised when a requested content-addressed object does not exist."""


class ObjectIntegrityError(ObjectStoreError):
    """Raised when stored bytes do not match their content address."""


@dataclass(frozen=True)
class ObjectMetadata:
    """Caller-storable metadata for one object-store intake operation."""

    sha256: str
    size_bytes: int
    original_name: str
    source_ref: str | None
    object_relpath: str
    created_new: bool

    def as_record(self) -> dict[str, object]:
        return {
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
            "original_name": self.original_name,
            "source_ref": self.source_ref,
            "object_relpath": self.object_relpath,
            "created_new": self.created_new,
        }


def _validate_chunk_size(chunk_size: int) -> int:
    if isinstance(chunk_size, bool) or not isinstance(chunk_size, int) or chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer")
    return chunk_size


def _normalize_digest(digest: str) -> str:
    if not isinstance(digest, str):
        raise InvalidObjectDigestError("SHA-256 digest must be a string")
    normalized = digest.lower()
    if _SHA256_RE.fullmatch(normalized) is None:
        raise InvalidObjectDigestError("SHA-256 digest must contain exactly 64 hexadecimal characters")
    return normalized


def hash_stream(stream: BinaryIO, *, chunk_size: int = DEFAULT_CHUNK_SIZE) -> tuple[str, int]:
    """Hash a binary stream without reading the payload into memory at once."""

    chunk_size = _validate_chunk_size(chunk_size)
    hasher = hashlib.sha256()
    size_bytes = 0
    while True:
        chunk = stream.read(chunk_size)
        if not chunk:
            break
        hasher.update(chunk)
        size_bytes += len(chunk)
    return hasher.hexdigest(), size_bytes


def hash_file(path: str | os.PathLike[str], *, chunk_size: int = DEFAULT_CHUNK_SIZE) -> tuple[str, int]:
    source = Path(path)
    with source.open("rb") as handle:
        return hash_stream(handle, chunk_size=chunk_size)


def _fsync_parent(path: Path) -> None:
    if os.name == "nt":
        return
    try:
        directory_fd = os.open(path.parent, os.O_RDONLY)
    except OSError:
        return
    try:
        try:
            os.fsync(directory_fd)
        except OSError:
            return
    finally:
        os.close(directory_fd)


class ObjectStore:
    """Deterministic SHA-256 object store rooted at a caller-selected directory."""

    def __init__(self, root: str | os.PathLike[str], *, chunk_size: int = DEFAULT_CHUNK_SIZE) -> None:
        self.root = Path(root)
        self.chunk_size = _validate_chunk_size(chunk_size)

    def object_path(self, digest: str) -> Path:
        normalized = _normalize_digest(digest)
        return self.root / "sha256" / normalized[:2] / normalized[2:]

    def put_file(
        self,
        source_path: str | os.PathLike[str],
        *,
        original_name: str | None = None,
        source_ref: str | None = None,
    ) -> ObjectMetadata:
        source = Path(source_path)
        if not source.is_file():
            raise FileNotFoundError(source)

        intake_name = original_name if original_name is not None else source.name
        intake_ref = source_ref if source_ref is not None else str(source_path)
        staging_dir = self.root / ".tmp"
        staging_dir.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(dir=staging_dir, prefix="object-", suffix=".tmp")
        temp_path = Path(temp_name)
        published = False

        try:
            hasher = hashlib.sha256()
            size_bytes = 0
            with source.open("rb") as source_handle, os.fdopen(fd, "wb") as temp_handle:
                fd = -1
                while True:
                    chunk = source_handle.read(self.chunk_size)
                    if not chunk:
                        break
                    hasher.update(chunk)
                    size_bytes += len(chunk)
                    temp_handle.write(chunk)
                temp_handle.flush()
                os.fsync(temp_handle.fileno())

            digest = hasher.hexdigest()
            final_path = self.object_path(digest)
            final_path.parent.mkdir(parents=True, exist_ok=True)

            if final_path.exists():
                self._verify_path(final_path, digest, expected_size=size_bytes)
                created_new = False
            else:
                os.replace(temp_path, final_path)
                published = True
                created_new = True
                _fsync_parent(final_path)

            return ObjectMetadata(
                sha256=digest,
                size_bytes=size_bytes,
                original_name=intake_name,
                source_ref=intake_ref,
                object_relpath=final_path.relative_to(self.root).as_posix(),
                created_new=created_new,
            )
        finally:
            if fd >= 0:
                os.close(fd)
            if not published:
                try:
                    temp_path.unlink()
                except FileNotFoundError:
                    pass

    def verify_object(self, digest: str) -> bool:
        normalized = _normalize_digest(digest)
        path = self.object_path(normalized)
        if not path.is_file():
            raise ObjectNotFoundError(f"object not found: {normalized}")
        self._verify_path(path, normalized)
        return True

    def open_object(self, digest: str) -> BinaryIO:
        normalized = _normalize_digest(digest)
        path = self.object_path(normalized)
        try:
            return path.open("rb")
        except FileNotFoundError as exc:
            raise ObjectNotFoundError(f"object not found: {normalized}") from exc

    def iter_object(self, digest: str, *, chunk_size: int | None = None) -> Iterator[bytes]:
        read_size = self.chunk_size if chunk_size is None else _validate_chunk_size(chunk_size)
        with self.open_object(digest) as handle:
            while True:
                chunk = handle.read(read_size)
                if not chunk:
                    break
                yield chunk

    def _verify_path(self, path: Path, digest: str, *, expected_size: int | None = None) -> None:
        actual_digest, actual_size = hash_file(path, chunk_size=self.chunk_size)
        if actual_digest != digest:
            raise ObjectIntegrityError(
                f"object hash mismatch for {digest}: stored bytes hash to {actual_digest}"
            )
        if expected_size is not None and actual_size != expected_size:
            raise ObjectIntegrityError(
                f"object size mismatch for {digest}: expected {expected_size}, got {actual_size}"
            )
