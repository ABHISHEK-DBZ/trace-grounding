from __future__ import annotations

from pathlib import Path


class PathTraversalError(ValueError):
    """Raised when a path escapes its allowed root directory."""


def resolve_within(base_dir: Path, relative_or_child: str | Path) -> Path:
    """Resolve a path and guarantee it remains inside `base_dir`."""
    root = base_dir.resolve()
    candidate = (root / relative_or_child).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise PathTraversalError(
            f"Path '{relative_or_child}' resolves to '{candidate}', outside '{root}'"
        ) from exc
    return candidate


def normalize_lf(text: str) -> str:
    """Normalize line endings to Unix LF for Linux container scripts."""
    return text.replace("\r\n", "\n").replace("\r", "\n")
