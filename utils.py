"""Utility functions for the CleverParser project."""

from typing import Any


def as_dict(value: Any) -> dict[str, Any] | None:
    """Return value if it's a dict, otherwise None."""
    return value if isinstance(value, dict) else None


def as_list(value: Any) -> list[Any] | None:
    """Return value if it's a list, otherwise None."""
    return value if isinstance(value, list) else None
