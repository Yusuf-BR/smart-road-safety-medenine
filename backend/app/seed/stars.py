"""Demo Star Rating rows, spatially coherent (CR-02).

These are demo *imports*, not a computation: no segment attribute is used to
derive a star value. A fixed random seed gives the same rows on every run.
"""

import math
import random


def counts_from_percentages(percentages: dict[int, float], total: int) -> dict[int, int]:
    """Convert percentages to integer counts that sum exactly to `total`.

    Largest-remainder rounding: the values stay within one row of the target.
    """
    exact = {star: pct / 100 * total for star, pct in percentages.items()}
    counts = {star: math.floor(value) for star, value in exact.items()}
    missing = total - sum(counts.values())
    by_remainder = sorted(exact, key=lambda star: exact[star] - counts[star], reverse=True)
    for star in by_remainder[:missing]:
        counts[star] += 1
    return counts


def build_runs(counts: dict[int, int], rng: random.Random, min_run: int = 3, max_run: int = 10) -> list[int]:
    """Turn counts into a sequence made of coherent runs of the same star value.

    Real roads show stretches of constant star rating, not random noise. Blocks
    of 3 to 10 segments are shuffled, so the sequence looks like runs on a map.
    """
    blocks: list[tuple[int, int]] = []
    for star in sorted(counts):
        remaining = counts[star]
        while remaining > 0:
            size = min(remaining, rng.randint(min_run, max_run))
            blocks.append((star, size))
            remaining -= size
    rng.shuffle(blocks)
    sequence: list[int] = []
    for star, size in blocks:
        sequence.extend([star] * size)
    return sequence
