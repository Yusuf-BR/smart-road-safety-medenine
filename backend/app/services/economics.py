"""Economic helpers (CR-07): annuity factor and benefit-cost ratio.

Plain functions. Every rate, period and money value is passed in, so the
parameters stay versioned elsewhere.
"""


def annuity_factor(rate: float, years: int) -> float:
    """Present value of 1 DT per year for `years` years at `rate` (fraction).

    (1 - (1 + rate)^-years) / rate. A zero rate degenerates to `years`.
    """
    if rate == 0:
        return float(years)
    return (1 - (1 + rate) ** -years) / rate


def bcr(pv_benefit: float | None, cost: float | None) -> float | None:
    """Benefit-cost ratio, or None when a value is missing or cost is zero."""
    if pv_benefit is None or cost is None or cost == 0:
        return None
    return pv_benefit / cost
