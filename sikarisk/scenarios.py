"""Named parameter sets. Both are illustrative assumptions, not estimates.

NORMAL_SEASON: exporters collect within about six weeks and rarely walk away.

CRISIS_2025_26: shaped after the 2025/26 Ivorian main crop, when world prices
fell below the fixed farmgate price, exporters slowed purchases and stock sat
in cooperative warehouses for months. The numbers are stylised; the episode is
described in news reports listed in the README.
"""

from .model import Params

NORMAL_SEASON = Params(
    mean_delay_days=45,
    default_prob=0.05,
    resale_discount=0.30,
    decay_per_month=0.02,
    bank_rate=0.12,
)

CRISIS_2025_26 = Params(
    mean_delay_days=150,
    default_prob=0.35,
    resale_discount=0.55,
    decay_per_month=0.03,
    bank_rate=0.12,
)
