# Share-price reaction to original Schedule 13D filings

Sample: 385 events with usable prices, from 821 first-time targets (179 had no current ticker; 257 lacked price history or traded under $1). Filings Jan/02/2025 to Dec/31/2025. Prices: yfinance. Benchmark: SPY. Market model estimated on trading days -250 to -30. Day 0 is the first trading day the market could react.

Survivorship warning: targets later delisted (often acquired) mostly lack a current ticker and drop out. That removes many of the best outcomes, so these averages are likely biased downward.

## Cumulative abnormal return, days -20 to -1 (run up)

| Group | N | Mean | Median | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---|
| All first-time targets | 385 | +9.30% | +1.42% | 3.01 | +3.55% to +15.42% |
| Listed activists | 11 | +0.87% | +1.26% | 0.43 | -3.41% to +4.40% |
| Other filers | 374 | +9.55% | +1.46% | 3.00 | +3.63% to +16.19% |
| Before the rule change | 0 | – | – | – | – to – |
| After the rule change | 385 | +9.30% | +1.42% | 3.01 | +3.53% to +15.73% |

## Cumulative abnormal return, days -1 to +1 (announce)

| Group | N | Mean | Median | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---|
| All first-time targets | 385 | +1.74% | +0.35% | 2.24 | +0.34% to +3.27% |
| Listed activists | 11 | +2.02% | -0.52% | 0.87 | -1.64% to +6.97% |
| Other filers | 374 | +1.73% | +0.38% | 2.18 | +0.20% to +3.37% |
| Before the rule change | 0 | – | – | – | – to – |
| After the rule change | 385 | +1.74% | +0.35% | 2.24 | +0.32% to +3.28% |

## Cumulative abnormal return, days +0 to +20 (post)

| Group | N | Mean | Median | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---|
| All first-time targets | 385 | +0.72% | +0.44% | 0.34 | -3.48% to +5.09% |
| Listed activists | 11 | +6.92% | +4.64% | 2.65 | +2.16% to +11.64% |
| Other filers | 374 | +0.54% | +0.02% | 0.24 | -3.75% to +5.13% |
| Before the rule change | 0 | – | – | – | – to – |
| After the rule change | 385 | +0.72% | +0.44% | 0.34 | -3.41% to +4.92% |

## Cumulative abnormal return, days -20 to +20 (full)

| Group | N | Mean | Median | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---|
| All first-time targets | 385 | +10.03% | +1.22% | 2.53 | +2.19% to +18.06% |
| Listed activists | 11 | +7.79% | +5.17% | 2.54 | +2.25% to +13.51% |
| Other filers | 374 | +10.09% | +1.11% | 2.47 | +2.17% to +18.87% |
| Before the rule change | 0 | – | – | – | – to – |
| After the rule change | 385 | +10.03% | +1.22% | 2.53 | +2.55% to +17.83% |

## Cumulative abnormal return, days +21 to +250 (drift)

| Group | N | Mean | Median | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---|
| All first-time targets | 384 | -0.27% | +1.34% | -0.02 | -27.16% to +23.89% |
| Listed activists | 11 | +4.68% | -2.29% | 0.39 | -16.01% to +29.06% |
| Other filers | 373 | -0.42% | +1.35% | -0.03 | -27.81% to +25.91% |
| Before the rule change | 0 | – | – | – | – to – |
| After the rule change | 384 | -0.27% | +1.34% | -0.02 | -25.06% to +24.82% |

## By year, days −20 to +20

| Year | N | Mean |
|---|---:|---:|
| 2025 | 385 | +10.03% |

Benchmark result to compare: Brav, Jiang, Partnoy and Thomas (Journal of Finance, 2008), 2001–2006 hedge fund activism: about +7% around announcement, no reversal over the next year.