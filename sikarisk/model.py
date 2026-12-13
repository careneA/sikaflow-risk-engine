"""Monte Carlo model of a bank advance against a lot of stored cocoa.

A cooperative stores a lot of cocoa in a certified warehouse. A bank advances
a share of the lot's value to the farmers. The bank is repaid, with interest,
when an exporter collects the lot and pays for it. This module estimates how
much the bank can lose, and what advance rate keeps that loss acceptable.

Uncertain quantities, drawn once per simulated season:

* offtake delay D (days until the exporter collects): lognormal with a chosen
  mean and log-scale spread ``sigma``;
* exporter default: with probability ``default_prob`` the contracted exporter
  never collects. The lot is resold at a discount after ``resale_extra_days``
  more days.

Recovery per unit of lot value, for a season with delay D:

    recovery = max(0, 1 - decay * D / 30) * (1 - discount if default else 1)

Amount owed per unit of lot value, at advance rate a and annual bank rate r:

    owed = a * (1 + r * D / 365)

Loss, as a share of the advance:

    loss = max(0, owed - recovery) / a

All parameters are planning assumptions, not calibrated estimates.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np


@dataclass(frozen=True)
class Params:
    """Inputs for one lot. Rates are fractions (0.05 means 5%)."""

    mean_delay_days: float = 45.0
    sigma: float = 0.6
    default_prob: float = 0.05
    resale_discount: float = 0.30
    resale_extra_days: float = 30.0
    decay_per_month: float = 0.02
    bank_rate: float = 0.12
    days_already_stored: float = 0.0
    moisture_pct: float = 7.5
    moisture_limit_pct: float = 8.0
    wet_decay_multiplier: float = 2.5

    def __post_init__(self) -> None:
        if self.mean_delay_days <= 0:
            raise ValueError("mean_delay_days must be positive")
        if self.sigma < 0:
            raise ValueError("sigma must be non-negative")
        for name in ("default_prob", "resale_discount"):
            v = getattr(self, name)
            if not 0 <= v <= 1:
                raise ValueError(f"{name} must be between 0 and 1")
        if self.decay_per_month < 0 or self.bank_rate < 0:
            raise ValueError("decay_per_month and bank_rate must be non-negative")

    @property
    def effective_decay(self) -> float:
        """Monthly decay, higher for beans stored above the moisture limit."""
        wet = self.moisture_pct > self.moisture_limit_pct
        return self.decay_per_month * (self.wet_decay_multiplier if wet else 1.0)


@dataclass(frozen=True)
class Draws:
    """Random draws shared across advance rates (common random numbers)."""

    delay_days: np.ndarray
    default: np.ndarray


def draw(params: Params, n: int = 5000, seed: int = 2026) -> Draws:
    """Draw ``n`` seasons. The lognormal is set so its mean is ``mean_delay_days``."""
    if n <= 0:
        raise ValueError("n must be positive")
    rng = np.random.default_rng(seed)
    mu = np.log(params.mean_delay_days) - params.sigma**2 / 2
    delay = rng.lognormal(mean=mu, sigma=params.sigma, size=n)
    default = rng.random(n) < params.default_prob
    delay = delay + params.days_already_stored + np.where(default, params.resale_extra_days, 0.0)
    return Draws(delay_days=delay, default=default)


def losses(params: Params, draws: Draws, advance_rate: float) -> np.ndarray:
    """Bank loss per simulated season, as a share of the advance."""
    if not 0 < advance_rate <= 1:
        raise ValueError("advance_rate must be in (0, 1]")
    d = draws.delay_days
    recovery = np.maximum(0.0, 1.0 - params.effective_decay * d / 30.0)
    recovery = recovery * np.where(draws.default, 1.0 - params.resale_discount, 1.0)
    owed = advance_rate * (1.0 + params.bank_rate * d / 365.0)
    return np.maximum(0.0, owed - recovery) / advance_rate


@dataclass(frozen=True)
class Summary:
    mean: float
    p95: float
    prob_any_loss: float


def summarize(loss: np.ndarray) -> Summary:
    return Summary(
        mean=float(loss.mean()),
        p95=float(np.quantile(loss, 0.95)),
        prob_any_loss=float((loss > 0).mean()),
    )


def recommend_rate(
    params: Params,
    draws: Draws | None = None,
    max_mean_loss: float = 0.005,
    grid: np.ndarray | None = None,
) -> float:
    """Highest advance rate on the grid whose mean loss is at most ``max_mean_loss``.

    Returns 0.0 when no rate on the grid qualifies (do not lend).
    The mean is used rather than a tail percentile because it is stable when
    the default probability sits near the percentile's cut-off.
    """
    draws = draws if draws is not None else draw(params)
    grid = grid if grid is not None else np.round(np.arange(0.10, 0.901, 0.01), 2)
    best = 0.0
    for rate in grid:
        if summarize(losses(params, draws, float(rate))).mean <= max_mean_loss:
            best = float(rate)
    return best


def grade(params: Params, draws: Draws | None = None, reference_rate: float = 0.65) -> str:
    """Letter grade A to E from the mean loss at a common reference rate."""
    draws = draws if draws is not None else draw(params)
    m = summarize(losses(params, draws, reference_rate)).mean
    for limit, letter in ((0.002, "A"), (0.005, "B"), (0.015, "C"), (0.04, "D")):
        if m < limit:
            return letter
    return "E"


def settle(lot_value: float, advance: float, days: float, bank_rate: float) -> dict[str, float]:
    """Cash split when the exporter pays: bank repaid with simple interest, balance to the farmer."""
    interest = advance * bank_rate * days / 365.0
    balance = max(0.0, lot_value - advance - interest)
    return {"value": lot_value, "advance": advance, "interest": interest, "balance": balance}


def with_changes(params: Params, **changes) -> Params:
    return replace(params, **changes)
