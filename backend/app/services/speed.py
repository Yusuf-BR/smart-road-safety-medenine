"""Retained speed (CR-05).

The retained speed is the maximum of the speed limit and the measured V85.
When one value is missing, the other is used. When both are missing, there is no
retained speed and the score redistributes the speed weight.
"""


def retained_speed(limit: float | None, v85: float | None) -> int | None:
    """max(limit, V85) as an integer, or None when both inputs are missing."""
    if limit is None:
        return None if v85 is None else round(v85)
    if v85 is None:
        return round(limit)
    return round(max(limit, v85))
