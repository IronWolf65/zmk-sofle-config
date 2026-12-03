"""Expand build.yaml into build targets, mirroring the ZMK build matrix.

`include` entries are used as-is; top-level `board`/`shield` lists expand to
their cross product, so one repository can build several controllers at once.
"""

from __future__ import annotations


def as_list(value: object) -> list:
    """Return a scalar as a one-item list, keep lists, drop None."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def expand(data: dict) -> list[dict]:
    """Return one dict per target."""
    targets = [dict(item) for item in data.get("include") or [] if isinstance(item, dict)]
    boards = as_list(data.get("board"))
    shields = as_list(data.get("shield"))
    targets.extend({"board": board, "shield": shield} for board in boards for shield in shields)
    return targets
