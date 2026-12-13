"""Compare the normal-season and crisis scenarios and save two charts.

Run from the repository root:  python scripts/run_scenarios.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from sikarisk import CRISIS_2025_26, NORMAL_SEASON, draw, losses, recommend_rate, summarize

OUT = Path(__file__).resolve().parent.parent / "figures"
OUT.mkdir(exist_ok=True)
SCEN = {"Normal season": NORMAL_SEASON, "2025/26 crisis (stylised)": CRISIS_2025_26}
COLORS = {"Normal season": "#0b5d63", "2025/26 crisis (stylised)": "#b3261e"}
rates = np.round(np.arange(0.10, 0.901, 0.01), 2)

print(f"{'Scenario':24} {'Max rate':>9} {'Mean loss @65%':>15} {'P95 loss @65%':>14}")
fig, ax = plt.subplots(figsize=(8, 4.5))
for name, p in SCEN.items():
    d = draw(p)
    rec = recommend_rate(p, d)
    s65 = summarize(losses(p, d, 0.65))
    print(f"{name:24} {rec:>9.0%} {s65.mean:>15.2%} {s65.p95:>14.2%}")
    curve = [summarize(losses(p, d, float(r))).mean for r in rates]
    ax.plot(rates * 100, np.array(curve) * 100, color=COLORS[name], lw=2, label=name)
    if rec > 0:
        ax.axvline(rec * 100, color=COLORS[name], ls="--", lw=1)
        ax.annotate(f"max {rec:.0%}", (rec * 100, 2.0), xytext=(4, 0), textcoords="offset points", color=COLORS[name])
ax.axhline(0.5, color="#5b6470", lw=1)
ax.annotate("0.5% loss limit", (11, 0.5), xytext=(0, 4), textcoords="offset points", color="#5b6470", fontsize=9)
ax.set_xlabel("Advance rate (% of lot value)")
ax.set_ylabel("Mean bank loss (% of advance)")
ax.set_title("A crisis cuts the safe advance rate from 73% to 25%")
ax.set_ylim(0, 15)
ax.legend(frameon=False)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "loss_vs_advance_rate.png", dpi=150)

fig, ax = plt.subplots(figsize=(8, 4.5))
bins = np.linspace(0, 140, 57)
for name, p in SCEN.items():
    loss = losses(p, draw(p), 0.65) * 100
    ax.hist(loss[loss > 0], bins=bins, alpha=0.6, color=COLORS[name], label=f"{name}: {(loss > 0).mean():.0%} of seasons lose")
ax.set_xlabel("Bank loss when there is one (% of advance), at a 65% advance")
ax.set_ylabel("Simulated seasons (of 5,000)")
ax.set_title("Losses are rare in a normal season and deep in a crisis")
ax.legend(frameon=False)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "loss_distribution.png", dpi=150)
print(f"Charts saved to {OUT}")
