# Share-price reaction to original Schedule 13D filings

Sample: 3,047 events with usable prices, from 8,938 first-time targets (4,434 had no current ticker; 163 dropped for bad price data, a one-day move above +300% or below -90%; 1,294 lacked price history or traded under $1). Filings Jan/02/2015 to Dec/31/2025. Prices: yfinance. Benchmark: SPY. Abnormal return: the stock's daily return minus the Russell 2000's (IWM). Day 0 is the first trading day the market could react.

Trimmed mean: the average after capping the top and bottom 1% of results; t-stats and intervals use it. Closed-end funds (SIC 6726) are excluded. Days +21 to +250 and the one-year holding (+1 to +250) use a buy-and-hold (compounded) return minus the Russell 2000's (IWM) over the same days.

Survivorship warning: targets later delisted (often acquired) mostly lack a current ticker and drop out. That removes many of the best outcomes, so these averages are likely biased downward.

## Abnormal return, days -20 to -1 (run up)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +3.38% | +0.77% | +3.61% | 6.12 | +2.32% to +4.46% |
| Listed activists | 219 | +1.02% | +1.09% | +0.83% | 1.38 | -0.49% to +2.53% |
| Other filers | 2,828 | +3.63% | +0.70% | +3.83% | 6.08 | +2.46% to +4.82% |
| Before the rule change | 2,344 | +2.90% | +0.70% | +3.19% | 5.02 | +1.72% to +4.03% |
| After the rule change | 703 | +4.92% | +1.00% | +5.01% | 3.30 | +2.22% to +7.93% |

## Abnormal return, days -1 to +1 (announce)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +1.94% | +0.75% | +2.19% | 10.57 | +1.59% to +2.29% |
| Listed activists | 219 | +3.38% | +1.71% | +3.41% | 8.13 | +2.61% to +4.21% |
| Other filers | 2,828 | +1.83% | +0.65% | +2.09% | 9.31 | +1.46% to +2.23% |
| Before the rule change | 2,344 | +1.97% | +0.82% | +2.20% | 10.06 | +1.60% to +2.36% |
| After the rule change | 703 | +1.89% | +0.55% | +2.15% | 3.95 | +0.99% to +2.82% |

## Abnormal return, days +0 to +20 (post)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +1.87% | +0.56% | +2.20% | 4.59 | +1.08% to +2.70% |
| Listed activists | 219 | +4.52% | +3.45% | +4.72% | 6.67 | +3.22% to +5.88% |
| Other filers | 2,828 | +1.65% | +0.23% | +2.01% | 3.77 | +0.72% to +2.49% |
| Before the rule change | 2,344 | +2.56% | +0.82% | +2.95% | 6.05 | +1.76% to +3.41% |
| After the rule change | 703 | -0.53% | -0.79% | -0.30% | -0.50 | -2.55% to +1.59% |

## Abnormal return, days -20 to +20 (full)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,047 | +5.48% | +1.87% | +5.82% | 7.87 | +4.14% to +6.88% |
| Listed activists | 219 | +5.16% | +3.14% | +5.54% | 5.54 | +3.24% to +7.06% |
| Other filers | 2,828 | +5.50% | +1.70% | +5.84% | 7.32 | +3.99% to +7.02% |
| Before the rule change | 2,344 | +5.78% | +2.30% | +6.15% | 7.88 | +4.35% to +7.24% |
| After the rule change | 703 | +4.56% | +0.30% | +4.71% | 2.53 | +0.92% to +8.27% |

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
| All first-time targets | 3,047 | +0.48% | -0.18% | +0.81% | 1.25 | -0.26% to +1.24% |
| Listed activists | 219 | +1.70% | +1.47% | +1.91% | 2.93 | +0.58% to +2.86% |
| Other filers | 2,828 | +0.37% | -0.45% | +0.72% | 0.91 | -0.42% to +1.20% |
| Before the rule change | 2,344 | +1.20% | +0.16% | +1.59% | 2.97 | +0.41% to +2.00% |
| After the rule change | 703 | -1.98% | -1.61% | -1.80% | -2.03 | -3.84% to +0.08% |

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
| run up | +2.90% | +4.92% | +2.02% | -1.12% to +5.23% | 0.215 |
| announce | +1.97% | +1.89% | -0.09% | -1.11% to +0.96% | 0.840 |
| bought after the filing, 20 days | +1.20% | -1.98% | -3.18% | -5.19% to -1.11% | 0.003 |
| full | +5.78% | +4.56% | -1.22% | -4.84% to +2.74% | 0.536 |

## By year, days −20 to +20

| Year | N | Trimmed mean | Median |
|---|---:|---:|---:|
| 2015 | 227 | +7.20% | +3.55% |
| 2016 | 189 | +5.49% | +1.29% |
| 2017 | 243 | +6.44% | +2.69% |
| 2018 | 238 | +6.53% | +1.81% |
| 2019 | 235 | +7.55% | +1.86% |
| 2020 | 247 | +10.93% | +6.12% |
| 2021 | 266 | +5.45% | +0.92% |
| 2022 | 315 | +4.94% | +2.29% |
| 2023 | 345 | -0.19% | +1.26% |
| 2024 | 369 | +2.98% | +0.54% |
| 2025 | 373 | +5.87% | +0.30% |

Benchmark result to compare: Brav, Jiang, Partnoy and Thomas (Journal of Finance, 2008), 2001–2006 hedge fund activism: about +7% around announcement, no reversal over the next year.