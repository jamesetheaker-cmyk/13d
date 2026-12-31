# 13D price study

How do target share prices move around an original Schedule 13D, and did the SEC's shorter filing deadline change that?

**Benchmark to test against.** Brav, Jiang, Partnoy and Thomas (Journal of Finance, 2008) found about +7% abnormal return around the announcement of hedge fund activism, 2001–2006, with no reversal over the following year.

**The new angle.** From Feb/05/2024 an initial 13D is due within five business days, not ten calendar days. Less time to buy before disclosure should mean less of the price move happens before the filing. `car_rule.png` and the run-up table test that.

## What it does

1. `pull_filings.py` reads EDGAR's quarterly form indexes and keeps every original 13D (old `SC 13D` and new `SCHEDULE 13D` names). For each filing it reads the header for the target company, the filer(s) and the exact acceptance time. Reruns skip filings already pulled.
2. `event_study.py`:
   - keeps first-time targets (no original 13D on the company in the prior year);
   - maps each target to its current ticker and loads daily prices;
   - sets day 0 to the first trading day the market could react (filings accepted after 16:00 ET count from the next day);
   - estimates each stock's normal relationship to SPY over trading days −250 to −30;
   - measures cumulative abnormal returns: run-up (−20 to −1), announcement (−1 to +1), post (0 to +20), full (−20 to +20), drift (+21 to +250);
   - splits listed activists against other filers, and before against after the rule change;
   - reports mean, median, t-stat and bootstrapped 95% intervals.
3. Output in `results/`: `summary.md` (tables), `events.csv` (one row per event, with its EDGAR link), and three charts.

## Run it from your iPhone

Same GitHub account as jetset.dj Sets.

1. Put these files in a repository named `13d-study` (or ask Claude to push them).
2. **Settings → Secrets and variables → Actions → New repository secret**: `SEC_USER_AGENT` = your name and email.
3. **Actions → Run the 13D price study → Run workflow.** Leave the defaults (2014–2026, free prices) and tap **Run workflow**.
4. The first run takes 1–2 hours (about 2,000 EDGAR requests per year of filings at the SEC's speed limit). Later runs reuse what's pulled.
5. When it turns green, open the `results` folder in the repository. `summary.md` shows as a formatted page; tap the `.png` files for the charts.

Start with a short test: run once with start `2025`, end `2025`.

## Known weaknesses

- **Survivorship.** Targets later delisted (often acquired) have no current ticker and drop out. Those are many of the best outcomes, so free-data results understate returns. `summary.md` reports how many were lost. The fix is a price source with delisted history: CRSP via WRDS (academic access), or a paid source. To use one, export one CSV per ticker (`date,close`) into a folder and run with `PRICES=csv PRICE_DIR=<folder>`.
- **Free prices.** Yahoo (via yfinance) can throttle GitHub's servers. If many tickers fail, rerun: prices already downloaded are kept.
- **Ticker reuse.** A ticker now held by a different company can attach the wrong price history to an old event. Rare, but check outliers in `events.csv` before publishing.
- **Activist label.** Filers are matched by name against the list in `config.json`; edit it to widen or narrow the activist group.

## Test

`python3 tests/test_study.py` runs the whole pipeline on saved EDGAR samples and synthetic prices with planted jumps, and checks each jump is measured on the right day at the right size.
