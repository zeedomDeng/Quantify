import time
from typing import Any, Optional


cache_store: dict[str, tuple[Any, float]] = {}


def get(key: str) -> Optional[Any]:
    """Retrieve a value from cache if it exists and has not expired."""
    entry = cache_store.get(key)
    if entry is None:
        return None
    value, expiry = entry
    if time.time() > expiry:
        del cache_store[key]
        return None
    return value


def set(key: str, value: Any, ttl_seconds: int) -> None:
    """Store a value in cache with a TTL in seconds."""
    expiry = time.time() + ttl_seconds
    cache_store[key] = (value, expiry)


def clear() -> None:
    """Clear all entries from the cache."""
    cache_store.clear()
