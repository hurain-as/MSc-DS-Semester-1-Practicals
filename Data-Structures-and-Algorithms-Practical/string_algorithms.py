"""Safe, dataset-independent helpers for arbitrary text labels."""

from typing import Any


def casefold_text(value: Any) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip().casefold()
    return normalized or None


def normalize_headers(values: list[Any]) -> tuple[list[str], dict[str, str]]:
    """Make unique usable labels and retain each exact source label by output name."""
    headers: list[str] = []
    original_names: dict[str, str] = {}
    used: set[str] = set()
    for position, value in enumerate(values, start=1):
        original = "" if value is None else str(value)
        base = original.strip() or f"Column {position}"
        candidate = base
        suffix = 2
        while candidate.casefold() in used:
            candidate = f"{base} ({suffix})"
            suffix += 1
        used.add(candidate.casefold())
        headers.append(candidate)
        original_names[candidate] = original
    return headers, original_names
