"""
core/paths.py -- single source of truth for the Digital Todd root directory (roadmap P0-1 / B2).

DT_ROOT is the repository root derived from this file's location, or the DT_ROOT
environment variable when set (tests point it at an isolated copy). Every runtime
path under data/, logs/ or docs/ must go through dt_path() so that launching from
another working directory never creates a second, empty data/ tree.
"""
import os
from pathlib import Path


def _resolve_root():
    env = os.environ.get("DT_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    return Path(__file__).resolve().parents[1]


DT_ROOT = _resolve_root()


def dt_path(rel):
    """Absolute path (str) for a repo-relative path; absolute inputs pass through."""
    p = Path(str(rel))
    if p.is_absolute():
        return str(p)
    return str(DT_ROOT / p)
