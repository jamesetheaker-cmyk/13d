# Share-price reaction to original Schedule 13D filings

Sample: 3,046 events with usable prices, from 8,938 first-time targets (4,434 had no current ticker; 163 dropped for bad price data, a one-day move above +300% or below -90%; 1,295 lacked price history or traded under $1). Filings Jan/02/2015 to Dec/31/2025. Prices: yfinance. Benchmark: SPY. Market model estimated on trading days -250 to -30. Day 0 is the first trading day the market could react.

Trimmed mean: the average after capping the top and bottom 1% of results; t-stats and intervals use it. Closed-end funds (SIC 6726) are excluded. Days +21 to +250 use a buy-and-hold (compounded) return minus the S&P 500's over the same days.

Survivorship warning: targets later delisted (often acquired) mostly lack a current ticker and drop out. That removes many of the best outcomes, so these averages are likely biased downward.

## Cumulative abnormal return, days -20 to -1 (run up)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,046 | +3.29% | +0.94% | +3.52% | 5.71 | +2.18% to +4.43% |
| Listed activists | 219 | +2.45% | +1.46% | +2.30% | 2.93 | +0.78% to +4.11% |
| Other filers | 2,827 | +3.40% | +0.66% | +3.61% | 5.48 | +2.17% to +4.63% |
| Before the rule change | 2,343 | +2.53% | +0.67% | +2.84% | 4.20 | +1.33% to +3.68% |
| After the rule change | 703 | +5.94% | +1.27% | +5.77% | 3.93 | +3.04% to +8.97% |

## Cumulative abnormal return, days -1 to +1 (announce)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,046 | +1.93% | +0.64% | +2.20% | 10.21 | +1.57% to +2.29% |
| Listed activists | 219 | +3.49% | +1.52% | +3.53% | 7.85 | +2.64% to +4.41% |
| Other filers | 2,827 | +1.81% | +0.52% | +2.09% | 8.98 | +1.40% to +2.19% |
| Before the rule change | 2,343 | +1.96% | +0.66% | +2.18% | 9.76 | +1.57% to +2.35% |
| After the rule change | 703 | +1.98% | +0.55% | +2.25% | 4.05 | +1.06% to +2.93% |

## Cumulative abnormal return, days +0 to +20 (post)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,046 | +2.04% | +1.03% | +2.33% | 4.61 | +1.17% to +2.92% |
| Listed activists | 219 | +6.25% | +3.65% | +6.43% | 8.74 | +4.84% to +7.65% |
| Other filers | 2,827 | +1.71% | +0.71% | +2.02% | 3.60 | +0.77% to +2.62% |
| Before the rule change | 2,343 | +2.44% | +1.37% | +2.79% | 5.28 | +1.54% to +3.35% |
| After the rule change | 703 | +0.47% | -0.28% | +0.80% | 0.43 | -1.63% to +2.62% |

## Cumulative abnormal return, days -20 to +20 (full)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,046 | +5.60% | +2.45% | +5.85% | 7.38 | +4.17% to +7.07% |
| Listed activists | 219 | +8.35% | +4.60% | +8.73% | 7.82 | +6.23% to +10.47% |
| Other filers | 2,827 | +5.38% | +1.95% | +5.63% | 6.59 | +3.79% to +6.97% |
| Before the rule change | 2,343 | +5.38% | +2.51% | +5.64% | 6.63 | +3.87% to +6.97% |
| After the rule change | 703 | +6.54% | +1.73% | +6.57% | 3.40 | +2.80% to +10.57% |

## Cumulative abnormal return, days +21 to +250 (drift)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,045 | -13.93% | -19.79% | -12.11% | -12.38 | -16.04% to -11.82% |
| Listed activists | 219 | -8.30% | -5.86% | -7.81% | -4.40 | -11.82% to -4.38% |
| Other filers | 2,826 | -14.34% | -21.56% | -12.45% | -11.87 | -16.76% to -11.97% |
| Before the rule change | 2,343 | -11.76% | -18.28% | -9.78% | -9.33 | -14.19% to -9.30% |
| After the rule change | 702 | -21.05% | -27.03% | -19.89% | -8.47 | -25.83% to -16.13% |

## By year, days −20 to +20

| Year | N | Trimmed mean | Median |
|---|---:|---:|---:|
| 2015 | 227 | +7.07% | +2.72% |
| 2016 | 189 | +8.59% | +4.50% |
| 2017 | 243 | +6.07% | +0.51% |
| 2018 | 238 | +5.46% | +0.27% |
| 2019 | 235 | +8.80% | +4.76% |
| 2020 | 247 | +10.61% | +5.65% |
| 2021 | 265 | -9.32% | -5.24% |
| 2022 | 315 | +10.74% | +8.19% |
| 2023 | 345 | +2.38% | +2.24% |
| 2024 | 369 | +4.57% | +1.36% |
| 2025 | 373 | +7.86% | +1.37% |

Benchmark result to compare: Brav, Jiang, Partnoy and Thomas (Journal of Finance, 2008), 2001–2006 hedge fund activism: about +7% around announcement, no reversal over the next year.