# Share-price reaction to original Schedule 13D filings

Sample: 3,047 events with usable prices, from 8,938 first-time targets (4,434 had no current ticker; 163 dropped for bad price data, a one-day move above +300% or below -90%; 1,294 lacked price history or traded under $1). Filings Jan/02/2015 to Dec/31/2025. Prices: yfinance. Benchmark: SPY. Market model estimated on trading days -250 to -30. Day 0 is the first trading day the market could react.

Trimmed mean: the average after capping the top and bottom 1% of results; t-stats and intervals use it. Closed-end funds (SIC 6726) are excluded. Days +21 to +250 and the one-year holding (+1 to +250) use a buy-and-hold (compounded) return minus the Russell 2000's (IWM) over the same days.

Survivorship warning: targets later delisted (often acquired) mostly lack a current ticker and drop out. That removes many of the best outcomes, so these averages are likely biased downward.

## Abnormal return, days -20 to -1 (run up)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +3.29% | +0.92% | +3.51% | 5.70 | +2.16% to +4.41% |
| Listed activists | 219 | +2.45% | +1.46% | +2.30% | 2.93 | +0.77% to +4.10% |
| Other filers | 2,828 | +3.39% | +0.65% | +3.61% | 5.47 | +2.14% to +4.60% |
| Before the rule change | 2,344 | +2.52% | +0.66% | +2.84% | 4.19 | +1.31% to +3.76% |
| After the rule change | 703 | +5.94% | +1.27% | +5.77% | 3.93 | +3.16% to +8.91% |

## Abnormal return, days -1 to +1 (announce)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +1.93% | +0.64% | +2.20% | 10.21 | +1.57% to +2.28% |
| Listed activists | 219 | +3.49% | +1.52% | +3.53% | 7.85 | +2.64% to +4.38% |
| Other filers | 2,828 | +1.81% | +0.52% | +2.09% | 8.98 | +1.42% to +2.20% |
| Before the rule change | 2,344 | +1.96% | +0.66% | +2.18% | 9.77 | +1.58% to +2.35% |
| After the rule change | 703 | +1.98% | +0.55% | +2.25% | 4.05 | +1.07% to +2.92% |

## Abnormal return, days +0 to +20 (post)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +2.03% | +1.03% | +2.33% | 4.60 | +1.19% to +2.92% |
| Listed activists | 219 | +6.25% | +3.65% | +6.43% | 8.74 | +4.84% to +7.65% |
| Other filers | 2,828 | +1.70% | +0.70% | +2.01% | 3.59 | +0.79% to +2.61% |
| Before the rule change | 2,344 | +2.44% | +1.36% | +2.79% | 5.28 | +1.57% to +3.36% |
| After the rule change | 703 | +0.47% | -0.28% | +0.80% | 0.43 | -1.68% to +2.64% |

## Abnormal return, days -20 to +20 (full)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +5.59% | +2.45% | +5.84% | 7.37 | +4.14% to +7.11% |
| Listed activists | 219 | +8.35% | +4.60% | +8.73% | 7.82 | +6.26% to +10.56% |
| Other filers | 2,828 | +5.37% | +1.95% | +5.62% | 6.58 | +3.74% to +7.05% |
| Before the rule change | 2,344 | +5.36% | +2.49% | +5.63% | 6.62 | +3.75% to +6.95% |
| After the rule change | 703 | +6.54% | +1.73% | +6.57% | 3.40 | +2.83% to +10.56% |

## Abnormal return, days +21 to +250 (drift, vs IWM)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,046 | -10.44% | -16.20% | -8.68% | -9.41 | -12.56% to -8.21% |
| Listed activists | 219 | -4.48% | -2.16% | -4.29% | -2.55 | -7.90% to -0.87% |
| Other filers | 2,827 | -10.78% | -18.56% | -9.02% | -9.02 | -13.22% to -8.39% |
| Before the rule change | 2,344 | -7.46% | -13.62% | -5.48% | -6.09 | -9.87% to -5.00% |
| After the rule change | 702 | -20.61% | -27.42% | -19.36% | -8.32 | -25.48% to -15.55% |

## Abnormal return, days +1 to +20 (bought after the filing, 20 days)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +0.63% | +0.25% | +0.93% | 1.53 | -0.16% to +1.42% |
| Listed activists | 219 | +3.37% | +2.04% | +3.58% | 5.39 | +2.19% to +4.60% |
| Other filers | 2,828 | +0.40% | -0.11% | +0.72% | 0.91 | -0.48% to +1.27% |
| Before the rule change | 2,344 | +1.11% | +0.51% | +1.41% | 2.54 | +0.26% to +2.02% |
| After the rule change | 703 | -0.99% | -0.96% | -0.68% | -0.99 | -2.92% to +1.12% |

## Abnormal return, days +1 to +250 (bought after the filing, one year vs IWM)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,046 | -10.67% | -16.77% | -8.25% | -9.11 | -12.93% to -8.42% |
| Listed activists | 219 | -3.23% | -1.59% | -2.84% | -1.68 | -7.00% to +0.37% |
| Other filers | 2,827 | -11.23% | -19.03% | -8.67% | -8.95 | -13.70% to -8.80% |
| Before the rule change | 2,344 | -7.18% | -13.66% | -4.52% | -5.56 | -9.63% to -4.68% |
| After the rule change | 702 | -22.34% | -30.48% | -20.73% | -8.41 | -27.16% to -16.84% |

## Before vs after the Feb/05/2024 rule: is the difference real?

| Window | Before | After | Difference | 95% CI of difference | p (two-sided) |
|---|---:|---:|---:|---|---:|
| run up | +2.52% | +5.94% | +3.41% | +0.25% to +6.64% | 0.036 |
| announce | +1.96% | +1.98% | +0.01% | -1.03% to +1.09% | 0.985 |
| bought after the filing, 20 days | +1.11% | -0.99% | -2.10% | -4.23% to +0.07% | 0.059 |
| full | +5.36% | +6.54% | +1.18% | -2.74% to +5.31% | 0.576 |

## By year, days −20 to +20

| Year | N | Trimmed mean | Median |
|---|---:|---:|---:|
| 2015 | 227 | +7.07% | +2.72% |
| 2016 | 189 | +8.59% | +4.50% |
| 2017 | 243 | +6.07% | +0.51% |
| 2018 | 238 | +5.46% | +0.27% |
| 2019 | 235 | +8.80% | +4.76% |
| 2020 | 247 | +10.61% | +5.65% |
| 2021 | 266 | -9.36% | -5.50% |
| 2022 | 315 | +10.74% | +8.19% |
| 2023 | 345 | +2.38% | +2.24% |
| 2024 | 369 | +4.57% | +1.36% |
| 2025 | 373 | +7.86% | +1.37% |

Benchmark result to compare: Brav, Jiang, Partnoy and Thomas (Journal of Finance, 2008), 2001–2006 hedge fund activism: about +7% around announcement, no reversal over the next year.