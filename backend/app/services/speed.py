"""Retained speed (CR-05).

The retained speed is the maximum of the speed limit and the measured V85.
When one value is missing, the other is used. When both are missing, there is no
retained speed and the score redistributes the speed weight.
"""


def retained_speed(limit: int | float | None, v85: int | float | None) -> int | None:
    """max(limit, V85) as an integer, or None when both inputs are missing."""
    if limit is None and v85 is None:
        return None
    if limit is None:
        return int(round(v85))  # type: ignore[arg-type]
    if v85 is None:
        return int(round(limit))
    return int(round(max(limit, v85)))
