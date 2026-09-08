"""Derived SQLite cache boundary for Skillforge.

JSON/JSONL/manifests remain authoritative. Objects exposed here only materialize
rebuildable read models from those source-of-truth inputs.
"""

from .boundary import (
    CACHE_AUTHORITY,
    CACHE_REBUILDABLE,
    CACHE_ROLE,
    CACHE_SCHEMA_VERSION,
    CacheBoundaryError,
    CacheBuildError,
    CacheBuildResult,
    CacheCorruptionError,
    CacheSource,
    CacheSourceError,
    DerivedRow,
    delete_cache,
    initialize_cache,
    open_cache,
    query_metadata,
    query_records,
    rebuild_cache,
)

__all__ = [
    "CACHE_AUTHORITY",
    "CACHE_REBUILDABLE",
    "CACHE_ROLE",
    "CACHE_SCHEMA_VERSION",
    "CacheBoundaryError",
    "CacheBuildError",
    "CacheBuildResult",
    "CacheCorruptionError",
    "CacheSource",
    "CacheSourceError",
    "DerivedRow",
    "delete_cache",
    "initialize_cache",
    "open_cache",
    "query_metadata",
    "query_records",
    "rebuild_cache",
]
