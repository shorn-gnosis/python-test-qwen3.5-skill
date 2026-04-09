"""Statistics calculations and formatting helpers."""

import math
from typing import Any


def mean(xs: list[float]) -> float:
    """Calculate arithmetic mean of a list of floats."""
    return sum(xs) / len(xs)


def stdev(xs: list[float]) -> float:
    """Calculate sample standard deviation."""
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def fmt_ms(values: list[float]) -> str:
    """Format millisecond values as 'mean ± stdev'."""
    if not values:
        return "N/A"
    return f"{mean(values):.1f} ± {stdev(values):.1f}"


def fmt_mbit(values: list[float]) -> str:
    """Format Mbit/s values as 'mean ± stdev'."""
    if not values:
        return "N/A"
    return f"{mean(values):.2f} ± {stdev(values):.2f}"


def col(
    value: Any,
    width: int,
    decimals: int = 2,
    align: str = ">"
) -> str:
    """Format a single column value.

    Args:
        value: The value to format (None, float, or other).
        width: Minimum field width.
        decimals: Decimal places for floats.
        align: Alignment character ('>', '<', or '^').

    Returns:
        Formatted string.
    """
    if value is None:
        s = "–"
    elif isinstance(value, float):
        s = f"{value:.{decimals}f}"
    else:
        s = str(value)
    return f"{s:{align}{width}}"


def size_label(size_bytes: int) -> str:
    """Format byte count as human-readable label."""
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.0f}MB"
    return f"{size_bytes / 1024:.0f}KB"
