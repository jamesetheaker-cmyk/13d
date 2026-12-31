# Share-price reaction to original Schedule 13D filings

Sample: 439 events with usable prices, from 821 first-time targets (179 had no current ticker; 203 lacked price history or traded under $1). Filings Jan/02/2025 to Dec/31/2025. Prices: yfinance. Benchmark: SPY. Market model estimated on trading days -250 to -30. Day 0 is the first trading day the market could react.

Trimmed mean: the average after capping the top and bottom 1% of results; t-stats and intervals use it. Closed-end funds (SIC 6726) are excluded.

Survivorship warning: targets later delisted (often acquired) mostly lack a current ticker and drop out. That removes many of the best outcomes, so these averages are likely biased downward.

## Cumulative abnormal return, days -20 to -1 (run up)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 439 | +9.03% | +1.67% | +10.84% | 3.72 | +4.65% to +13.95% |
| Listed activists | 12 | +1.22% | +1.93% | +1.22% | 0.65 | -2.51% to +4.30% |
| Other filers | 427 | +9.25% | +1.67% | +11.11% | 3.70 | +4.54% to +14.28% |
| Before the rule change | 0 | – | – | – | – | – to – |
| After the rule change | 439 | +9.03% | +1.67% | +10.84% | 3.72 | +4.38% to +13.77% |

## Cumulative abnormal return, days -1 to +1 (announce)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 439 | +1.54% | +0.42% | +3.32% | 2.13 | +0.16% to +3.00% |
| Listed activists | 12 | +3.04% | +1.46% | +3.04% | 1.41 | -0.47% to +7.47% |
| Other filers | 427 | +1.50% | +0.39% | +3.33% | 2.03 | +0.18% to +2.94% |
| Before the rule change | 0 | – | – | – | – | – to – |
| After the rule change | 439 | +1.54% | +0.42% | +3.32% | 2.13 | +0.07% to +2.92% |

## Cumulative abnormal return, days +0 to +20 (post)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 439 | -0.82% | -0.13% | -0.54% | -0.47 | -4.30% to +2.65% |
| Listed activists | 12 | +6.86% | +7.79% | +6.86% | 2.35 | +1.39% to +12.18% |
| Other filers | 427 | -1.04% | -0.38% | -0.75% | -0.58 | -4.64% to +2.57% |
| Before the rule change | 0 | – | – | – | – | – to – |
| After the rule change | 439 | -0.82% | -0.13% | -0.54% | -0.47 | -4.25% to +2.64% |

## Cumulative abnormal return, days -20 to +20 (full)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 439 | +7.97% | +1.22% | +10.29% | 2.55 | +2.02% to +14.14% |
| Listed activists | 12 | +8.08% | +7.31% | +8.08% | 2.52 | +2.16% to +13.92% |
| Other filers | 427 | +7.97% | +1.03% | +10.36% | 2.47 | +1.76% to +14.55% |
| Before the rule change | 0 | – | – | – | – | – to – |
| After the rule change | 439 | +7.97% | +1.22% | +10.29% | 2.55 | +2.05% to +14.42% |

## Cumulative abnormal return, days +21 to +250 (drift)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 438 | -1.25% | +1.44% | +0.65% | -0.18 | -15.08% to +11.90% |
| Listed activists | 12 | +7.93% | +8.93% | +7.93% | 0.70 | -11.18% to +30.75% |
| Other filers | 426 | -1.41% | +1.22% | +0.44% | -0.20 | -15.21% to +11.87% |
| Before the rule change | 0 | – | – | – | – | – to – |
| After the rule change | 438 | -1.25% | +1.44% | +0.65% | -0.18 | -14.50% to +12.01% |

## By year, days −20 to +20

| Year | N | Trimmed mean | Median |
|---|---:|---:|---:|
| 2025 | 439 | +7.97% | +1.22% |

Benchmark result to compare: Brav, Jiang, Partnoy and Thomas (Journal of Finance, 2008), 2001–2006 hedge fund activism: about +7% around announcement, no reversal over the next year.