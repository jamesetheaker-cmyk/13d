#!/usr/bin/env python3
"""Is the 20-day setup a 13D effect, or a price pattern any small cap would show?

For each first-time 13D target, find stocks with no 13D near that date whose price setup on the
same day looked the same: 20-day move vs IWM, prior-year move vs IWM, distance below the 52-week
high, and price level. Then compare what happened over the next 20 trading days.

Everything here is measured the same way for targets and controls: buy at the close of the first
reaction day, hold 20 trading days, return minus IWM over the same days.

Reads results/events_scored.csv, data/filings_13d.csv, data/prices/*.csv. Writes results/control_test.md and .png.
"""
import json, os, sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
DATA = Path(os.environ.get("DATA_DIR", HERE / "data"))
RES = Path(os.environ.get("RESULTS_DIR", HERE / "results"))
K = 5            # controls per target
TRAIN_END = int(os.environ.get("TRAIN_END", 2020))
rng = np.random.default_rng(3)


def wmean(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) >= 50:
        x = np.clip(x, *np.percentile(x, [1, 99]))
    return x.mean() if len(x) else np.nan


def pct(v):
    return "–" if v is None or not np.isfinite(v) else f"{v * 100:+.1f}%"


def panel():
    """Closing prices, one column per ticker, on the IWM trading calendar."""
    files = sorted((DATA / "prices").glob("*.csv"))
    cols = {}
    for f in files:
        try:
            s = pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0]
            s = s[~s.index.duplicated()].astype(float)
            if len(s) > 300:
                cols[f.stem] = s
        except Exception:
            pass
    iwm = cols.pop("IWM")
    cols.pop("SPY", None)
    P = pd.DataFrame(cols).reindex(iwm.index).sort_index()
    return P.astype("float32"), iwm.astype("float32")


def main():
    P, iwm = panel()
    print(f"price panel: {P.shape[1]} stocks x {P.shape[0]} days")
    r = P.pct_change(fill_method=None)
    ri = iwm.pct_change()
    # Facts known at the close of day 0, measured identically for every stock.
    run = (P / P.shift(20) - 1).sub(iwm / iwm.shift(20) - 1, axis=0)
    prior = (P.shift(20) / P.shift(250) - 1).sub(iwm.shift(20) / iwm.shift(250) - 1, axis=0)
    below = P / P.rolling(250, min_periods=150).max() - 1
    fwd = (P.shift(-20) / P - 1).sub(iwm.shift(-20) / iwm - 1, axis=0)
    # Bad data or extreme names: any one-day move above +300% or below -90% in the past year or next 20 days.
    wild = ((r > 3) | (r < -0.9)).astype("float32")
    bad = (wild.rolling(250, min_periods=1).max() + wild[::-1].rolling(21, min_periods=1).max()[::-1]) > 0
    logp = np.log(P)

    # Stocks with any 13D (original or amendment of an original) within a year before or 20 days after: not controls.
    ev = pd.read_csv(RES / "events_scored.csv", dtype={"subject_cik": str})
    ev["filed"] = pd.to_datetime(ev["filed"])
    tick_of = dict(zip(ev["subject_cik"].astype(str).str.zfill(10), ev["ticker"]))
    allf = pd.read_csv(DATA / "filings_13d.csv", dtype=str)
    # Entry day = the first day the market could react (a filing after 16:00 ET counts from the next day),
    # the same rule as the event study. Buying at the filing date's close would include the reaction.
    from event_study import accepted_day
    react = {r["accession"]: accepted_day(r) for _, r in allf.iterrows()}
    allf["d"] = pd.to_datetime(allf["date_filed"])
    allf["ticker"] = allf["subject_cik"].str.zfill(10).map(tick_of)
    hits = allf.dropna(subset=["ticker"])
    hits = hits[hits["ticker"].isin(P.columns)]
    blocked = pd.DataFrame(False, index=P.index, columns=P.columns)
    pos = P.index
    for t, g in hits.groupby("ticker"):
        for d in g["d"]:
            i = pos.searchsorted(d)
            blocked.iloc[max(0, i - 20): min(len(pos), i + 250), blocked.columns.get_loc(t)] = True  # day d blocks the next year

    rows = []
    for _, e in ev.iterrows():
        t = e["ticker"]
        if t not in P.columns:
            continue
        i = pos.searchsorted(react.get(e["accession"], pd.Timestamp(e["filed"])))
        if i >= len(pos) - 21 or i < 250:
            continue
        d = pos[i]
        x = np.array([run.at[d, t], prior.at[d, t], below.at[d, t], logp.at[d, t]], dtype=float)
        y = fwd.at[d, t]
        if not np.isfinite(x).all() or not np.isfinite(y) or bad.at[d, t] or P.at[d, t] < 1:
            continue
        C = pd.DataFrame({"run": run.loc[d], "prior": prior.loc[d], "below": below.loc[d], "logp": logp.loc[d], "fwd": fwd.loc[d]})
        ok = C.notna().all(axis=1) & ~bad.loc[d] & ~blocked.loc[d] & (P.loc[d] >= 1)
        ok[t] = False
        C = C[ok]
        if len(C) < 50:
            continue
        # Nearest neighbours on the standardised setup (scaled by the day's cross-section).
        Z = C[["run", "prior", "below", "logp"]].to_numpy()
        sd = Z.std(axis=0); sd[sd == 0] = 1
        dist = np.sqrt((((Z - x) / sd) ** 2).sum(axis=1))
        idx = np.argsort(dist)[:K]
        rows.append({"accession": e["accession"], "ticker": t, "year": e["filed"].year, "y": y, "c": float(C["fwd"].iloc[idx].mean()),
                     "dist": float(dist[idx].mean()), "clean_trade": e.get("clean_trade"), "score_trade": e.get("score_trade"),
                     "is_activist": bool(e["is_activist"]), "intent": e.get("intent"), "run": x[0], "prior": x[1], "below": x[2]})
    M = pd.DataFrame(rows)
    M["gap"] = M["y"] - M["c"]
    M.to_csv(RES / "control_matches.csv", index=False)

    def line(name, d):
        g = d["gap"].to_numpy()
        gw = np.clip(g, *np.percentile(g, [1, 99])) if len(g) >= 50 else g
        boot = rng.choice(gw, (3000, len(gw))).mean(axis=1) if len(gw) > 5 else np.array([np.nan])
        return (f"| {name} | {len(d)} | {pct(wmean(d['y']))} | {pct(wmean(d['c']))} | {pct(gw.mean() if len(gw) else np.nan)} | "
                f"{pct(np.nanpercentile(boot, 2.5))} to {pct(np.nanpercentile(boot, 97.5))} | {(d['y'] > d['c']).mean():.0%} |"), (wmean(d["y"]), wmean(d["c"]), len(d))

    later = M["year"] > TRAIN_END
    L = ["# Is it the 13D, or just the price pattern?", "",
         f"{len(M):,} first-time 13D targets, each matched with the {K} stocks that looked most alike on the same day "
         "(20-day move vs IWM, prior-year move vs IWM, distance below the 52-week high, price level) and had no 13D in the year before "
         "or the 20 days after. Return: buy at that day's close, hold 20 trading days, minus IWM. Trimmed means.",
         f"Control pool: {P.shape[1]:,} US stocks that were 13D targets at some point between 2015 and 2025, used only on dates far from any 13D.", "",
         "| Group | N | 13D targets | Look-alikes | 13D premium | 95% CI | Targets beat their look-alikes |", "|---|---:|---:|---:|---:|---|---:|"]
    chart = []
    for name, m in [("All targets", M.index == M.index), ("All targets, 2021–2025", later)]:
        s, v = line(name, M[m]); L.append(s)
    L += ["", "## By setup score (criteria chosen on 2015–2020), later years 2021–2025", "",
          "| Score | N | 13D targets | Look-alikes | 13D premium | 95% CI | Targets beat their look-alikes |", "|---|---:|---:|---:|---:|---|---:|"]
    band = pd.cut(M["clean_trade"], [-99, 0, 2, 99], labels=["0 or less", "1–2", "3+"])
    for b in ["0 or less", "1–2", "3+"]:
        d = M[later & (band == b)]
        if len(d):
            s, v = line(b, d); L.append(s); chart.append((b, *v))
    L += ["", "## Who filed and why, all years", "",
          "| Group | N | 13D targets | Look-alikes | 13D premium | 95% CI | Targets beat their look-alikes |", "|---|---:|---:|---:|---:|---|---:|"]
    for name, m in [("Listed activists", M["is_activist"]), ("Other filers", ~M["is_activist"]),
                    ("Purpose: board seats or proxy fight", M["intent"] == "board"), ("Purpose: push for a sale", M["intent"] == "sale"),
                    ("Purpose: engage on value", M["intent"] == "engage"), ("Purpose: passive", M["intent"] == "passive"),
                    ("Purpose: bid for control", M["intent"] == "control")]:
        if m.sum() >= 20:
            s, v = line(name, M[m]); L.append(s)
    L += ["", f"Match quality: mean standardised distance {M['dist'].mean():.2f} (0 = identical setup).",
          "Survivorship: the control pool and the targets both come from stocks that still have a ticker today, so the bias is shared."]
    (RES / "control_test.md").write_text("\n".join(L))
    plot(chart)
    print("\n".join(L))


def plot(chart):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if not chart:
        return
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    x = np.arange(len(chart)); w = 0.38
    ax.bar(x - w / 2, [c[1] * 100 for c in chart], w, color="#14213d", label="13D targets")
    ax.bar(x + w / 2, [c[2] * 100 for c in chart], w, color="#8d99ae", label="Look-alikes with no 13D")
    for i, c in enumerate(chart):
        ax.text(i, max(c[1], c[2], 0) * 100 + 0.4, f"n={c[3]}", ha="center", fontsize=8, color="#555")
    ax.set_xticks(x, [c[0] for c in chart])
    ax.axhline(0, color="#8d99ae", lw=0.8)
    ax.set_xlabel("Setup score at filing (criteria chosen on 2015–2020)")
    ax.set_ylabel("Next 20 trading days vs IWM (%)")
    ax.set_title("2021–2025: 13D targets against look-alike stocks", loc="left", color="#14213d", fontweight="bold")
    ax.legend(frameon=False, loc="upper left")
    fig.text(0.01, 0.01, "Source: SEC EDGAR Schedule 13D filings; daily prices. Look-alikes: 5 nearest stocks on the same day by price setup. Trimmed means.",
             fontsize=7, style="italic", color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(RES / "control_test.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
