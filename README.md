# SikaFlow risk engine

How much can a bank safely advance to cocoa farmers against a lot of stored beans? This repository holds a Monte Carlo model that answers that question for one lot, plus a browser prototype showing how a cooperative would use the answer.

![Mean bank loss by advance rate, normal season against a stylised 2025/26 crisis](figures/loss_vs_advance_rate.png)

## Why I built this

Côte d'Ivoire sets the price paid to cocoa farmers. For the 2025/26 main crop it was a record 2,800 CFA francs per kilogram. World prices then fell below that level, exporters slowed their purchases, and beans sat in cooperative warehouses for months. By May 2026, farmers in several regions said they had still not been paid for cocoa delivered between October 2025 and March 2026. The government cut the farmgate price to 1,200 CFA/kg in March 2026.

On paper the fixed price protected farmers from price risk. In practice they carried it anyway, as late payment and spoiled stock. This project asks what it would take for a lender to carry that gap instead, and at what advance rate the lender stays safe. It continues my earlier farm to shelf simulation, *Who Carries the Risk?*

## The model

Each simulated season draws two things for one lot in a certified warehouse:

1. The offtake delay D, in days, until the exporter collects. It is lognormal with a chosen mean (45 days in a normal season) and a log spread of 0.6.
2. Whether the contracted exporter defaults. If it does, the lot is resold at a discount 30 days later.

Per unit of lot value, at advance rate *a* and annual bank rate *r*:

```
recovery = max(0, 1 - decay × D / 30) × (1 - discount if the exporter defaults, else 1)
owed     = a × (1 + r × D / 365)
loss     = max(0, owed - recovery) / a        (as a share of the advance)
```

Beans stored above 8% moisture decay 2.5 times faster. Days already spent in storage are added to D.

`recommend_rate` returns the highest advance rate, from 10% to 90%, whose mean loss stays at or under 0.5% of the advance. I use the mean and not the 95th percentile because the percentile jumps around when the default probability sits near 5%: a handful of draws decide which side of the cut the percentile falls on. `grade` gives each lot a letter from A to E using its mean loss at a common 65% rate, so lots can be compared on one scale.

The same random draws are reused across advance rates (common random numbers), so the loss curve is smooth and the search is stable for a given seed.

## Results

5,000 simulated seasons per scenario, seed 2026:

| Scenario | Highest safe advance | Mean loss at 65% | 95th percentile loss at 65% |
| --- | --- | --- | --- |
| Normal season | 73% | 0.03% | 0.00% |
| 2025/26 crisis (stylised) | 25% | 17.96% | 58.27% |

In the crisis scenario the safe advance falls by about two thirds. A lender who kept advancing 65% in a crisis year would lose about 18% of every advance on average.

![Distribution of losses at a 65% advance](figures/loss_distribution.png)

## Run it

Python 3.10 or later.

```bash
pip install -r requirements.txt
pytest                          # 10 tests
python scripts/run_scenarios.py # prints the table above and redraws the charts
```

```python
from sikarisk import NORMAL_SEASON, Params, recommend_rate, grade

recommend_rate(NORMAL_SEASON)                                   # 0.73
wet_old_lot = Params(moisture_pct=9.5, days_already_stored=40)
recommend_rate(wet_old_lot), grade(wet_old_lot)
```

## Prototype

`prototype/index.html` is a single file with no build step. Open it in a browser. It runs in French by default, with an English toggle. You can record a delivery and watch it pass or fail the plot, moisture and warehouse checks. Eligible lots can be paid an advance and then settled when the exporter collects, and you can export a due diligence file in GeoJSON for the EU Deforestation Regulation (EUDR). The risk tab reruns the model in JavaScript as you move the sliders.

Every farmer, plot and amount in the prototype is fictional sample data. No money moves.

## Assumptions and limits

The parameters are planning assumptions, not estimates. None of them has been fitted to real warehouse, payment or default records yet. The crisis scenario is a stylised version of the 2025/26 season, shaped by news reports rather than data.

The model treats one lot at a time. In a real crisis every lot in a region waits at once and defaults cluster, so a portfolio built from this model would understate tail losses. Decay is linear in time, which is a simplification for cocoa stored in humid conditions. The JavaScript version in the prototype uses a different random number generator, so its recommended rates can differ from the Python ones by a point or two.

## Next steps

- Fit the delay and default parameters to cooperative warehouse records.
- Add correlated delays and defaults across lots, then compute portfolio losses.
- Model the price path, so a lender can see how a farmgate price change during storage shifts the risk.

## Sources

- Unpaid deliveries and protests: [Reuters via CNBC Africa, May 2026](https://www.cnbcafrica.com/2026/ivory-coast-will-send-officials-to-calm-protests-by-cocoa-farmers-source-says); [AFP via Channels TV, March 2026](https://www.channelstv.com/2026/03/24/anger-brews-in-cote-divoire-over-unsold-cocoa/)
- Farmgate prices: [Reuters via Devdiscourse, August 2026](https://www.devdiscourse.com/article/international/3969218-ivory-coast-to-maintain-reduced-cocoa-farmgate-price-for-202627-sources-say)
- EUDR application dates: [European Commission, Access2Markets](https://trade.ec.europa.eu/access-to-markets/en/news/delay-until-december-2026-and-other-developments-implementation-eudr-regulation)
- Warehouse receipt financing in Côte d'Ivoire: [Financial Afrik, April 2026](https://www.financialafrik.com/en/2026/04/21/uemoa-what-if-the-warehouse-receipt-finally-became-an-agricultural-currency/)
- Smallholder finance: [CGAP national survey of smallholder households](https://cgap.org/node/1615)

## How this was made

The first version of the code, tests and prototype was drafted with Claude (Anthropic) from my research question and assumptions.

## License

MIT. See [LICENSE](LICENSE).
