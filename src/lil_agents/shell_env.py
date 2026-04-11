"""Shell environment resolution and binary discovery."""
from __future__ import annotations
import os
import shutil
from pathlib import Path

EXTRA_SEARCH_PATHS = [
    str(Path.home() / ".local" / "bin"),
    "/usr/local/bin",
    str(Path.home() / ".goose" / "bin"),
]

_env_cache: dict[str, str] | None = None


def find_binary(name: str) -> str | None:
    """Find a binary by name, checking PATH then extra search paths."""
    found = shutil.which(name)
    if found:
        return found
    for search_dir in EXTRA_SEARCH_PATHS:
        candidate = os.path.join(search_dir, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def build_process_env() -> dict[str, str]:
    """Build environment dict for spawning CLI subprocesses."""
    global _env_cache
    if _env_cache is not None:
        return dict(_env_cache)
    env = dict(os.environ)
    existing = env.get("PATH", "").split(os.pathsep)
    existing_set = set(existing)
    prepend = [p for p in EXTRA_SEARCH_PATHS if p not in existing_set]
    env["PATH"] = os.pathsep.join(prepend + existing)
    env["TERM"] = "dumb"
    _env_cache = env
    return dict(env)
