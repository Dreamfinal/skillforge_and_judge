"""Fail-closed safety checks for treating captured artifacts as untrusted data."""

from __future__ import annotations

import logging
import stat
from dataclasses import dataclass
from pathlib import Path


LOGGER = logging.getLogger(__name__)

MACRO_CAPABLE_EXTENSIONS = frozenset(
    {
        ".docm",
        ".dotm",
        ".xlsm",
        ".xltm",
        ".xlam",
        ".pptm",
        ".potm",
        ".ppam",
        ".ppsm",
        ".sldm",
    }
)

ARCHIVE_EXTENSIONS = frozenset(
    {
        ".zip",
        ".tar",
        ".tgz",
        ".tbz",
        ".tbz2",
        ".txz",
        ".gz",
        ".bz2",
        ".xz",
        ".7z",
        ".rar",
        ".jar",
        ".war",
        ".ear",
        ".whl",
    }
)


@dataclass(frozen=True)
class ArtifactSafetyPolicy:
    """Caller-owned size/type policy; no production defaults are supplied here."""

    max_size_bytes: int
    allowed_extensions: frozenset[str]

    def __post_init__(self) -> None:
        if isinstance(self.max_size_bytes, bool) or not isinstance(self.max_size_bytes, int):
            raise TypeError("max_size_bytes must be an integer")
        if self.max_size_bytes < 0:
            raise ValueError("max_size_bytes must be >= 0")
        if self.allowed_extensions is None:
            raise TypeError("allowed_extensions must be explicitly provided")

        normalized: set[str] = set()
        for extension in self.allowed_extensions:
            if not isinstance(extension, str):
                raise TypeError("allowed_extensions entries must be strings")
            value = extension.strip().casefold()
            if not value:
                raise ValueError("allowed_extensions entries must not be empty")
            if "/" in value or "\\" in value:
                raise ValueError("allowed_extensions entries must be extensions, not paths")
            if not value.startswith("."):
                value = f".{value}"
            normalized.add(value)
        object.__setattr__(self, "allowed_extensions", frozenset(normalized))


@dataclass(frozen=True)
class ArtifactSafetyDecision:
    """Auditable decision produced without executing or interpreting artifact content."""

    path: str
    allowed: bool
    reason_code: str
    size_bytes: int | None
    extension: str
    warning: str | None


REASON_ALLOWED = "ALLOWED"
REASON_POLICY_REQUIRED = "POLICY_REQUIRED"
REASON_MISSING = "MISSING"
REASON_UNSUPPORTED_KIND = "UNSUPPORTED_KIND"
REASON_UNREADABLE = "UNREADABLE"
REASON_MACRO_BLOCKED = "MACRO_BLOCKED"
REASON_ARCHIVE_BLOCKED = "ARCHIVE_BLOCKED"
REASON_SIZE_LIMIT_EXCEEDED = "SIZE_LIMIT_EXCEEDED"
REASON_TYPE_NOT_ALLOWED = "TYPE_NOT_ALLOWED"


def evaluate_artifact(
    source: str | Path,
    policy: ArtifactSafetyPolicy | None,
    *,
    logger: logging.Logger | None = None,
) -> ArtifactSafetyDecision:
    """Inspect metadata and minimal inert bytes, failing closed on unsafe/unknown inputs."""

    path = Path(source)
    extension = path.suffix.casefold()
    active_logger = logger or LOGGER

    if policy is None:
        return _skip(path, extension, REASON_POLICY_REQUIRED, None, active_logger)

    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return _skip(path, extension, REASON_MISSING, None, active_logger)
    except OSError:
        return _skip(path, extension, REASON_UNREADABLE, None, active_logger)

    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        return _skip(
            path,
            extension,
            REASON_UNSUPPORTED_KIND,
            metadata.st_size,
            active_logger,
        )

    if extension in MACRO_CAPABLE_EXTENSIONS:
        return _skip(path, extension, REASON_MACRO_BLOCKED, metadata.st_size, active_logger)

    if extension in ARCHIVE_EXTENSIONS:
        return _skip(path, extension, REASON_ARCHIVE_BLOCKED, metadata.st_size, active_logger)

    if metadata.st_size > policy.max_size_bytes:
        return _skip(
            path,
            extension,
            REASON_SIZE_LIMIT_EXCEEDED,
            metadata.st_size,
            active_logger,
        )

    if extension not in policy.allowed_extensions:
        return _skip(
            path,
            extension,
            REASON_TYPE_NOT_ALLOWED,
            metadata.st_size,
            active_logger,
        )

    try:
        with path.open("rb") as stream:
            stream.read(1)
    except FileNotFoundError:
        return _skip(path, extension, REASON_MISSING, None, active_logger)
    except OSError:
        return _skip(path, extension, REASON_UNREADABLE, metadata.st_size, active_logger)

    return ArtifactSafetyDecision(
        path=str(path),
        allowed=True,
        reason_code=REASON_ALLOWED,
        size_bytes=metadata.st_size,
        extension=extension,
        warning=None,
    )


def _skip(
    path: Path,
    extension: str,
    reason_code: str,
    size_bytes: int | None,
    logger: logging.Logger,
) -> ArtifactSafetyDecision:
    warning = f"artifact_safety_skip reason={reason_code} path={path}"
    logger.warning(warning)
    return ArtifactSafetyDecision(
        path=str(path),
        allowed=False,
        reason_code=reason_code,
        size_bytes=size_bytes,
        extension=extension,
        warning=warning,
    )
