# Share-price reaction to original Schedule 13D filings

Sample: 3,162 events with usable prices, from 8,938 first-time targets (4,434 had no current ticker; 1,342 lacked price history or traded under $1). Filings Jan/02/2015 to Dec/31/2025. Prices: yfinance. Benchmark: SPY. Market model estimated on trading days -250 to -30. Day 0 is the first trading day the market could react.

Trimmed mean: the average after capping the top and bottom 1% of results; t-stats and intervals use it. Closed-end funds (SIC 6726) are excluded.

Survivorship warning: targets later delisted (often acquired) mostly lack a current ticker and drop out. That removes many of the best outcomes, so these averages are likely biased downward.

## Cumulative abnormal return, days -20 to -1 (run up)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,162 | +3.58% | +0.87% | -171.89% | 5.51 | +2.33% to +4.92% |
| Listed activists | 218 | +2.38% | +1.41% | +2.22% | 2.83 | +0.69% to +3.97% |
| Other filers | 2,944 | +3.74% | +0.64% | -184.78% | 5.32 | +2.35% to +5.14% |
| Before the rule change | 2,413 | +2.37% | +0.59% | -228.25% | 3.62 | +1.07% to +3.61% |
| After the rule change | 749 | +7.60% | +1.36% | +9.69% | 4.18 | +4.14% to +11.12% |

## Cumulative abnormal return, days -1 to +1 (announce)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,162 | +1.91% | +0.60% | -30.95% | 9.16 | +1.49% to +2.32% |
| Listed activists | 218 | +3.51% | +1.52% | +3.55% | 7.86 | +2.61% to +4.38% |
| Other filers | 2,944 | +1.79% | +0.48% | -33.50% | 8.05 | +1.37% to +2.22% |
| Before the rule change | 2,413 | +1.95% | +0.64% | -41.44% | 8.82 | +1.51% to +2.34% |
| After the rule change | 749 | +1.63% | +0.45% | +2.85% | 3.24 | +0.65% to +2.59% |

## Cumulative abnormal return, days +0 to +20 (post)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,162 | +1.43% | +0.85% | -144.64% | 2.96 | +0.48% to +2.39% |
| Listed activists | 218 | +6.29% | +3.68% | +6.47% | 8.77 | +4.96% to +7.72% |
| Other filers | 2,944 | +1.09% | +0.45% | -155.83% | 2.09 | +0.04% to +2.11% |
| Before the rule change | 2,413 | +2.07% | +1.25% | -189.55% | 3.98 | +1.07% to +3.02% |
| After the rule change | 749 | -0.54% | -0.66% | +0.05% | -0.47 | -2.80% to +1.69% |

## Cumulative abnormal return, days -20 to +20 (full)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,162 | +6.32% | +2.31% | -316.53% | 6.87 | +4.52% to +8.15% |
| Listed activists | 218 | +8.31% | +4.59% | +8.70% | 7.75 | +6.23% to +10.39% |
| Other filers | 2,944 | +6.22% | +1.83% | -340.61% | 6.26 | +4.33% to +8.18% |
| Before the rule change | 2,413 | +5.78% | +2.46% | -417.80% | 5.98 | +3.98% to +7.65% |
| After the rule change | 749 | +7.49% | +1.37% | +9.74% | 3.36 | +3.07% to +11.85% |

## Cumulative abnormal return, days +21 to +250 (drift)

| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |
|---|---:|---:|---:|---:|---:|---|
| All first-time targets | 3,161 | +2.42% | +4.66% | -1653.90% | 1.08 | -2.08% to +6.65% |
| Listed activists | 218 | +15.15% | +11.41% | +15.23% | 5.67 | +9.69% to +20.22% |
| Other filers | 2,943 | +1.57% | +3.48% | -1777.54% | 0.65 | -3.34% to +6.16% |
| Before the rule change | 2,413 | +0.78% | +4.36% | -2172.56% | 0.31 | -4.18% to +5.47% |
| After the rule change | 748 | +8.29% | +6.40% | +19.27% | 1.64 | -1.64% to +18.48% |

## By year, days −20 to +20

| Year | N | Trimmed mean | Median |
|---|---:|---:|---:|
| 2015 | 238 | +4.15% | +2.44% |
| 2016 | 195 | +5.86% | +4.20% |
| 2017 | 246 | +6.74% | +0.54% |
| 2018 | 242 | +8.80% | +0.30% |
| 2019 | 243 | +7.59% | +4.71% |
| 2020 | 257 | +15.85% | +6.36% |
| 2021 | 276 | -11.61% | -6.15% |
| 2022 | 320 | +9.88% | +7.83% |
| 2023 | 354 | +3.34% | +2.27% |
| 2024 | 390 | +5.92% | +1.45% |
| 2025 | 401 | +9.23% | +1.03% |

Benchmark result to compare: Brav, Jiang, Partnoy and Thomas (Journal of Finance, 2008), 2001–2006 hedge fund activism: about +7% around announcement, no reversal over the next year.