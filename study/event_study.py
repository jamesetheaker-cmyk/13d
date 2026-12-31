#!/usr/bin/env python3
"""Event study: how target share prices move around an original Schedule 13D.

Reads data/filings_13d.csv (from pull_filings.py), maps each target to a ticker, loads daily
prices, and measures abnormal returns as the stock's return minus the Russell 2000's (IWM).

Run:  python3 event_study.py                  (prices from Yahoo via yfinance, free)
      PRICES=tiingo TIINGO_KEY=... python3 event_study.py
      PRICES=csv PRICE_DIR=my_prices python3 event_study.py   (one TICKER.csv per stock: date,close)
Writes results/: events.csv, summary.md, car_*.png
"""
import json, os, re, sys, time, urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "config.json").read_text())
DATA = Path(os.environ.get("DATA_DIR", HERE / "data"))
RES = Path(os.environ.get("RESULTS_DIR", HERE / "results"))
PRICES = os.environ.get("PRICES", "yfinance")
BENCH = CFG.get("benchmark", "SPY")
SMALL = CFG.get("small_cap_benchmark", "IWM")         # Russell 2000: the right yardstick for small targets
RULE = pd.Timestamp(CFG["rule_change_date"])          # 5-business-day deadline in force
EST = CFG["estimation_window"]                        # e.g. [-250, -30]
WIN = CFG["event_window"]                             # e.g. [-20, 20]
DRIFT = CFG.get("drift_end", 250)
rng = np.random.default_rng(7)


# ---------- inputs ----------
def ticker_map():
    if os.environ.get("TICKER_FILE"):
        data = json.loads(Path(os.environ["TICKER_FILE"]).read_text())
    else:
        ua = os.environ.get("SEC_USER_AGENT") or sys.exit("Set SEC_USER_AGENT to your name and email.")
        req = urllib.request.Request("https://www.sec.gov/files/company_tickers.json", headers={"User-Agent": ua})
        data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    out = {}
    for v in data.values():  # the SEC lists a company's main ticker first; later ones are other classes or preferreds
        out.setdefault(str(v["cik_str"]).zfill(10), v["ticker"].replace(".", "-"))
    return out


def accepted_day(row):
    """Trading day the market could first react. Filings accepted after 16:00 ET count from the next day."""
    s = str(row["accepted"])
    if len(s) == 14:
        t = pd.Timestamp(f"{s[:4]}-{s[4:6]}-{s[6:8]} {s[8:10]}:{s[10:12]}")
        return t.normalize() + pd.Timedelta(days=1) if t.hour >= 16 else t.normalize()
    return pd.Timestamp(row["date_filed"])


def load_events():
    f = pd.read_csv(DATA / "filings_13d.csv", dtype=str).dropna(subset=["subject_cik"])
    f["filed"] = pd.to_datetime(f["date_filed"])
    f["react_day"] = f.apply(accepted_day, axis=1)
    f = f.sort_values("filed")
    # A first-time target: no original 13D on the same company in the prior year.
    f["prev"] = f.groupby("subject_cik")["filed"].shift()
    f["first_in_year"] = f["prev"].isna() | ((f["filed"] - f["prev"]).dt.days > 365)
    if CFG.get("first_time_targets_only", True):
        f = f[f["first_in_year"]]
    if CFG.get("exclude_funds", True):
        # SIC 6726: closed-end funds and similar investment vehicles. Their prices track a portfolio, not a business.
        f = f[f["subject_sic"].fillna("").astype(str).str.zfill(4) != "6726"]
    names = f["filer_names"].fillna("")
    pats = [(a, re.compile(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", re.I)) for a in CFG["activists"]]
    f["activist"] = names.map(lambda n: next((a for a, p in pats if p.search(n)), ""))
    f["is_activist"] = f["activist"] != ""
    f["period"] = np.where(f["filed"] >= RULE, "after rule (5 business days)", "before rule (10 days)")
    return f


# ---------- prices ----------
def load_prices(tickers, start, end):
    cache = DATA / "prices"
    cache.mkdir(parents=True, exist_ok=True)
    out, need = {}, []
    for t in tickers:
        p = cache / f"{t}.csv"
        if p.exists():
            s = pd.read_csv(p, index_col=0, parse_dates=True).iloc[:, 0]
            if len(s) and s.index.min() <= start + pd.Timedelta(days=10) and s.index.max() >= min(end, pd.Timestamp.today()) - pd.Timedelta(days=10):
                out[t] = s
                continue
        need.append(t)
    got = {}
    if need and PRICES == "csv":
        d = Path(os.environ.get("PRICE_DIR", "prices"))
        for t in need:
            p = d / f"{t}.csv"
            if p.exists():
                df = pd.read_csv(p, parse_dates=[0])
                got[t] = df.set_index(df.columns[0])[df.columns[1]].astype(float)
    elif need and PRICES == "tiingo":
        key = os.environ.get("TIINGO_KEY") or sys.exit("Set TIINGO_KEY.")
        for t in need:
            try:
                url = f"https://api.tiingo.com/tiingo/daily/{t}/prices?startDate={start:%Y-%m-%d}&endDate={end:%Y-%m-%d}&token={key}"
                j = json.loads(urllib.request.urlopen(url, timeout=60).read())
                if j:
                    got[t] = pd.Series({pd.Timestamp(x["date"][:10]): x["adjClose"] for x in j})
            except Exception:
                pass
            time.sleep(0.05)
    elif need:
        import yfinance as yf
        for i in range(0, len(need), 100):
            chunk = need[i:i + 100]
            df = yf.download(chunk, start=start, end=end, auto_adjust=True, progress=False, group_by="ticker", threads=True)
            for t in chunk:
                try:
                    s = (df[t]["Close"] if len(chunk) > 1 else df["Close"]).dropna()
                    if isinstance(s, pd.DataFrame):
                        s = s.iloc[:, 0]
                    if len(s):
                        got[t] = s
                except Exception:
                    pass
    for t, s in got.items():
        s = s.sort_index()
        s.index = pd.to_datetime(s.index).tz_localize(None)
        s.to_frame("close").to_csv(cache / f"{t}.csv")
        out[t] = s
    return out


# ---------- the study ----------
def abnormal_returns(stock, mkt, day, small):
    """Market-model abnormal returns for one event, plus price features known at the filing."""
    r = pd.concat([stock.pct_change(), mkt.pct_change(), small.pct_change()], axis=1, keys=["i", "m", "s"]).dropna()
    r = r[np.isfinite(r).all(axis=1)]
    idx = r.index.searchsorted(day)          # first trading day on or after the reaction day
    if idx >= len(r) or idx + EST[0] < 0:
        return None
    est = r.iloc[max(0, idx + EST[0]): idx + EST[1]]
    if len(est) < 120:
        return None
    # Bad price data: a one-day move above +300% or below -90% around the event is almost always
    # a split the data source failed to adjust, or a misprinted quote. Such events are dropped.
    span = r["i"].iloc[max(0, idx + EST[0]): idx + DRIFT + 1]
    if (span > 3).any() or (span < -0.9).any():
        return "bad"
    # Abnormal return = the stock's return minus the Russell 2000's (IWM), day by day (market-adjusted).
    # A market model fitted on the prior year would carry that year's alpha forward: for a stock that
    # fell 40% it adds several points of "abnormal" return to any later 20-day window, and the reverse
    # for last year's winners. Market-adjusted returns have no such tilt.
    lo, hi = idx + WIN[0], min(len(r) - 1, idx + DRIFT)
    seg = r.iloc[lo: hi + 1]
    ar = seg["i"] - seg["s"]
    ar.index = range(WIN[0], WIN[0] + len(ar))
    # Buy-and-hold abnormal return for long windows: compounded, so it can't fall below -100%.
    # Long windows: buy-and-hold against the Russell 2000 (IWM). Compounding a fitted daily alpha
    # over a year explodes for small stocks, and the S&P 500 beat small caps for most of the decade.
    bh = pd.DataFrame({"i": seg["i"].values, "e": seg["s"].values}, index=ar.index)
    # Known at the filing: distance below the 52-week high, and the prior year's return against IWM.
    px = stock.reindex(r.index)
    before = px.iloc[max(0, idx - 250): idx]
    feats = {"below_52w_high": before.iloc[-1] / before.max() - 1 if len(before) > 60 else np.nan}
    yr = r.iloc[max(0, idx - 250): max(0, idx - 20)]
    feats["prior_year_vs_iwm"] = (1 + yr["i"]).prod() - (1 + yr["s"]).prod() if len(yr) > 150 else np.nan
    return ar, stock.loc[:r.index[idx]].iloc[-2] if idx > 0 else np.nan, bh, feats


WINDOWS = {"run_up": (-20, -1), "announce": (-1, 1), "post": (0, 20), "full": (-20, 20), "drift": (21, 250),
           "inv20": (1, 20), "inv250": (1, 250)}
# inv20 / inv250: what an investor who bought at the close of the first reaction day would have earned.
BUY_HOLD = {"drift", "inv250"}


def car(ar, lo, hi):
    s = ar.loc[lo:hi]
    return s.sum() if len(s) == hi - lo + 1 else np.nan


def bhar(bh, lo, hi):
    s = bh.loc[lo:hi]
    if len(s) != hi - lo + 1:
        return np.nan
    return (1 + s["i"]).prod() - (1 + s["e"]).prod()


def stats(x):
    """Mean, median, and a 1%-trimmed (winsorised) mean with its t-stat and bootstrap interval.
    Winsorising caps the top and bottom 1% so a few micro-cap moves of several hundred percent
    can't dominate the average."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2:
        return dict(n=n, mean=np.nan, median=np.nan, wmean=np.nan, t=np.nan, lo=np.nan, hi=np.nan)
    lo_c, hi_c = np.percentile(x, [1, 99]) if n >= 50 else (x.min(), x.max())
    w = np.clip(x, lo_c, hi_c)
    boot = rng.choice(w, size=(2000, n)).mean(axis=1)
    return dict(n=n, mean=x.mean(), median=np.median(x), wmean=w.mean(), t=w.mean() / (w.std(ddof=1) / np.sqrt(n)),
                lo=np.percentile(boot, 2.5), hi=np.percentile(boot, 97.5))


def wins(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) >= 50:
        x = np.clip(x, *np.percentile(x, [1, 99]))
    return x


def diff_test(before, after, n=4000):
    b, a = wins(before), wins(after)
    boot = rng.choice(a, (n, len(a))).mean(1) - rng.choice(b, (n, len(b))).mean(1)
    d = a.mean() - b.mean()
    # Two-sided p from the bootstrap: how often the resampled difference lands on the other side of zero.
    p = min(1.0, 2 * min((boot <= 0).mean(), (boot >= 0).mean()))
    return dict(b=b.mean(), a=a.mean(), d=d, lo=np.percentile(boot, 2.5), hi=np.percentile(boot, 97.5), p=p)


def pct(v):
    return "–" if not np.isfinite(v) else f"{v * 100:+.2f}%"


def main():
    RES.mkdir(parents=True, exist_ok=True)
    ev = load_events()
    tick = ticker_map()
    ev["ticker"] = ev["subject_cik"].map(tick)
    n_all = len(ev)
    ev = ev.dropna(subset=["ticker"])
    start = ev["react_day"].min() - pd.Timedelta(days=420)
    end = ev["react_day"].max() + pd.Timedelta(days=380)
    px = load_prices(sorted(set(ev["ticker"]) | {BENCH, SMALL}), start, end)
    if BENCH not in px or SMALL not in px:
        sys.exit(f"No prices for the benchmarks {BENCH} / {SMALL}.")
    mkt, small = px[BENCH], px[SMALL]
    rows, paths, n_bad = [], {}, 0
    for _, e in ev.iterrows():
        s = px.get(e["ticker"])
        if s is None or len(s) < 150:
            continue
        res = abnormal_returns(s, mkt, e["react_day"], small)
        if res is None:
            continue
        if isinstance(res, str):
            n_bad += 1
            continue
        ar, p_before, bh, feats = res
        if not (p_before >= CFG.get("min_price", 1.0)):
            continue
        rec = {k: e[k] for k in ["accession", "filed", "subject_name", "ticker", "subject_cik", "subject_sic", "filer_names", "activist", "is_activist", "period", "url"]}
        rec.update(feats, price_before=p_before)
        for w, (lo, hi) in WINDOWS.items():
            # Short windows: summed abnormal returns. The one-year drift: buy-and-hold, compounded.
            rec["car_" + w] = bhar(bh, lo, hi) if w in BUY_HOLD else car(ar, lo, hi)
        rows.append(rec)
        paths[e["accession"]] = ar.loc[WIN[0]:WIN[1]]
    out = pd.DataFrame(rows)
    out.to_csv(RES / "events.csv", index=False)

    # ---------- summary ----------
    groups = {"All first-time targets": out,
              "Listed activists": out[out["is_activist"]],
              "Other filers": out[~out["is_activist"]],
              "Before the rule change": out[out["period"].str.startswith("before")],
              "After the rule change": out[out["period"].str.startswith("after")]}
    lines = [f"# Share-price reaction to original Schedule 13D filings",
             "",
             f"Sample: {len(out):,} events with usable prices, from {n_all:,} first-time targets "
             f"({n_all - len(ev):,} had no current ticker; {n_bad:,} dropped for bad price data, a one-day move above +300% or below -90%; "
             f"{len(ev) - len(out) - n_bad:,} lacked price history or traded under ${CFG.get('min_price', 1):g}). "
             f"Filings {out['filed'].min():%b/%d/%Y} to {out['filed'].max():%b/%d/%Y}. Prices: {PRICES}. Benchmark: {BENCH}. "
             f"Abnormal return: the stock's daily return minus the Russell 2000's (IWM). Day 0 is the first trading day the market could react.",
             "",
             "Trimmed mean: the average after capping the top and bottom 1% of results; t-stats and intervals use it. Closed-end funds (SIC 6726) are excluded. Days +21 to +250 and the one-year holding (+1 to +250) use a buy-and-hold (compounded) return minus the Russell 2000's (IWM) over the same days.",
             "",
             "Survivorship warning: targets later delisted (often acquired) mostly lack a current ticker and drop out. "
             "That removes many of the best outcomes, so these averages are likely biased downward.",
             ""]
    names = {"run_up": "run up", "announce": "announce", "post": "post", "full": "full", "drift": "drift, vs IWM",
             "inv20": "bought after the filing, 20 days", "inv250": "bought after the filing, one year vs IWM"}
    for w, (lo, hi) in WINDOWS.items():
        lines += [f"## Abnormal return, days {lo:+d} to {hi:+d} ({names[w]})", "",
                  "| Group | N | Trimmed mean | Median | Raw mean | t-stat | 95% CI (bootstrap) |", "|---|---:|---:|---:|---:|---:|---|"]
        for g, d in groups.items():
            st = stats(d["car_" + w]) if len(d) else stats([])
            lines.append(f"| {g} | {st['n']:,} | {pct(st['wmean'])} | {pct(st['median'])} | {pct(st['mean'])} | {('–' if not np.isfinite(st['t']) else f"{st['t']:.2f}")} | {pct(st['lo'])} to {pct(st['hi'])} |")
        lines.append("")
    # Did the shorter deadline change anything? Difference after minus before, with a bootstrap interval.
    b, a = out[out["period"].str.startswith("before")], out[out["period"].str.startswith("after")]
    lines += ["## Before vs after the Feb/05/2024 rule: is the difference real?", "",
              "| Window | Before | After | Difference | 95% CI of difference | p (two-sided) |", "|---|---:|---:|---:|---|---:|"]
    for w in ["run_up", "announce", "inv20", "full"]:
        d = diff_test(b["car_" + w], a["car_" + w])
        lines.append(f"| {names[w]} | {pct(d['b'])} | {pct(d['a'])} | {pct(d['d'])} | {pct(d['lo'])} to {pct(d['hi'])} | {d['p']:.3f} |")
    lines.append("")
    yr = out.assign(year=pd.to_datetime(out["filed"]).dt.year)
    lines += ["## By year, days −20 to +20", "", "| Year | N | Trimmed mean | Median |", "|---|---:|---:|---:|"]
    for y, d in yr.groupby("year"):
        st = stats(d["car_full"])
        lines.append(f"| {y} | {st['n']} | {pct(st['wmean'])} | {pct(st['median'])} |")
    lines += ["", "Benchmark result to compare: Brav, Jiang, Partnoy and Thomas (Journal of Finance, 2008), "
              "2001–2006 hedge fund activism: about +7% around announcement, no reversal over the next year."]
    (RES / "summary.md").write_text("\n".join(lines))

    charts(out, paths)
    print("\n".join(lines[:4]))
    print(f"results -> {RES}")


def charts(out, paths):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    NAVY, BLUE, RED, GREY = "#14213d", "#1d4ed8", "#c1121f", "#8d99ae"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    def caar(ids):
        m = pd.DataFrame({k: paths[k] for k in ids if k in paths})
        if m.empty:
            return None
        c = m.cumsum()
        mean = c.mean(axis=1)
        se = c.std(axis=1, ddof=1) / np.sqrt(c.count(axis=1))
        return mean, se, m.shape[1]

    def plot(sets, fname, title):
        fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
        for label, ids, col in sets:
            r = caar(ids)
            if r is None:
                continue
            mean, se, n = r
            ax.plot(mean.index, mean * 100, color=col, lw=2, label=f"{label} (n={n:,})")
            ax.fill_between(mean.index, (mean - 1.96 * se) * 100, (mean + 1.96 * se) * 100, color=col, alpha=0.12, lw=0)
        ax.axvline(0, color=GREY, lw=1, ls="--")
        ax.axhline(0, color=GREY, lw=0.8)
        ax.set_xlabel("Trading days relative to the first day the market could react")
        ax.set_ylabel("Cumulative abnormal return (%)")
        ax.set_title(title, loc="left", color=NAVY, fontweight="bold")
        ax.legend(frameon=False, loc="upper left")
        fig.text(0.01, 0.01, "Source: SEC EDGAR Schedule 13D filings; daily prices; returns minus the Russell 2000 (IWM). Shaded: 95% interval.",
                 fontsize=7, style="italic", color="#555")
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        fig.savefig(RES / fname)
        plt.close(fig)

    ids = out["accession"]
    plot([("All first-time targets", ids, NAVY)], "car_all.png", "Target shares around an original 13D")
    plot([("Listed activists", out.loc[out["is_activist"], "accession"], RED),
          ("Other filers", out.loc[~out["is_activist"], "accession"], BLUE)], "car_activist.png", "Activists against other 13D filers")
    plot([("Before Feb/05/2024 (10 days to file)", out.loc[out["period"].str.startswith("before"), "accession"], GREY),
          ("After (5 business days)", out.loc[out["period"].str.startswith("after"), "accession"], RED)], "car_rule.png",
         "Did the shorter deadline shrink the pre-filing run-up?")


if __name__ == "__main__":
    main()
