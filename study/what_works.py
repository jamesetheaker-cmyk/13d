#!/usr/bin/env python3
"""What makes one 13D worth more attention than another?

Joins the study's events (prices) with what each filing says (enrich.py), splits the sample in
time, picks criteria on the earlier years only, and tests them on the later years. The criteria
that survive go to results/criteria.json, which the live watcher uses to score new filings.

Outcomes, for an investor who buys at the close of the first day the market could react:
  20 days    abnormal return, days +1 to +20 (market model vs the S&P 500)
  one year   buy-and-hold return, days +1 to +250, minus the Russell 2000's (IWM)
"""
import json, os
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE / "data"))
RES = Path(os.environ.get("RESULTS_DIR", HERE / "results"))
TRAIN_END = int(os.environ.get("TRAIN_END", 2020))   # choose criteria on <= this year, test after
MIN_N = 40
rng = np.random.default_rng(11)


def wmean(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan
    if len(x) >= 50:
        x = np.clip(x, *np.percentile(x, [1, 99]))
    return x.mean()


def summary(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return dict(n=len(x), mean=wmean(x), median=np.median(x) if len(x) else np.nan, hit=(x > 0).mean() if len(x) else np.nan)


def pct(v):
    return "–" if v is None or not np.isfinite(v) else f"{v * 100:+.1f}%"


def load():
    ev = pd.read_csv(RES / "events.csv", dtype={"subject_cik": str, "subject_sic": str})
    ev["filed"] = pd.to_datetime(ev["filed"])
    ev["year"] = ev["filed"].dt.year
    ft = pd.read_csv(DATA / "features.csv", dtype=str)
    ev = ev.merge(ft, on="accession", how="left")
    ev["pct_class"] = pd.to_numeric(ev["pct_class"], errors="coerce")
    ev["persons"] = pd.to_numeric(ev["persons"], errors="coerce")
    shares = json.loads((DATA / "shares.json").read_text()) if (DATA / "shares.json").exists() else {}

    def mcap(r):
        pts = shares.get(str(r["subject_cik"]).zfill(10)) or []
        d = r["filed"].strftime("%Y-%m-%d")
        before = [v for end, v in pts if end <= d and (r["filed"] - pd.Timestamp(end)).days <= 730]
        return r["price_before"] * before[-1] if before and np.isfinite(r["price_before"]) else np.nan
    ev["mcap"] = ev.apply(mcap, axis=1)

    # The filer's record: how their earlier targets did over a year (only targets a year old or more).
    ev["lead_filer"] = ev["filer_names"].fillna("").str.split(";").str[0].str.upper().str.strip()
    ev = ev.sort_values("filed").reset_index(drop=True)
    rec = []
    for i, r in ev.iterrows():
        past = ev[(ev["lead_filer"] == r["lead_filer"]) & (ev["filed"] <= r["filed"] - pd.Timedelta(days=365))]["car_inv250"].dropna()
        rec.append(past.mean() if len(past) >= 2 else np.nan)
    ev["filer_record"] = rec
    return ev


def buckets(ev):
    """Every criterion that can be judged on the day of the filing. name -> boolean mask."""
    q = ev["car_run_up"]
    rl, rh = q.quantile([1 / 3, 2 / 3])
    py = ev["prior_year_vs_iwm"]
    pl, ph = py.quantile([1 / 3, 2 / 3])
    B = {
        "Filer: listed activist": ev["is_activist"],
        "Filer: other fund": (~ev["is_activist"]) & (ev["filer_type"] == "fund"),
        "Filer: individual": ev["filer_type"] == "individual",
        "Filer: company": ev["filer_type"] == "company",
        "Filer: good record (earlier targets beat IWM)": ev["filer_record"] > 0,
        "Filer: poor record": ev["filer_record"] <= 0,
        "Purpose: bid for control": ev["intent"] == "control",
        "Purpose: board seats or proxy fight": ev["intent"] == "board",
        "Purpose: push for a sale or break-up": ev["intent"] == "sale",
        "Purpose: engage on value": ev["intent"] == "engage",
        "Purpose: passive / investment only": ev["intent"] == "passive",
        "Letter to the board attached": ev["has_letter"].astype(str) == "True",
        "Stake under 7%": ev["pct_class"] < 7,
        "Stake 7–10%": ev["pct_class"].between(7, 10, inclusive="left"),
        "Stake 10–20%": ev["pct_class"].between(10, 20, inclusive="left"),
        "Stake 20% or more": ev["pct_class"] >= 20,
        "Group of 3+ reporting persons": ev["persons"] >= 3,
        "Funded with working capital (fund money)": ev["funds"].isin(["WC", "AF"]),
        "Funded with personal funds": ev["funds"] == "PF",
        "Size: under $100m": ev["mcap"] < 1e8,
        "Size: $100m–$500m": ev["mcap"].between(1e8, 5e8, inclusive="left"),
        "Size: $500m–$2bn": ev["mcap"].between(5e8, 2e9, inclusive="left"),
        "Size: over $2bn": ev["mcap"] >= 2e9,
        "Run-up before filing: low third": q <= rl,
        "Run-up before filing: high third": q >= rh,
        "Prior year: worst third vs IWM": py <= pl,
        "Prior year: best third vs IWM": py >= ph,
        "Price 30%+ below 52-week high": ev["below_52w_high"] <= -0.3,
        "Price within 10% of 52-week high": ev["below_52w_high"] >= -0.1,
    }
    return {k: v.fillna(False).astype(bool) for k, v in B.items()}


def main():
    ev = load()
    B = buckets(ev)
    train, test = ev["year"] <= TRAIN_END, ev["year"] > TRAIN_END
    base = {(o, s): wmean(ev.loc[m, o]) for o in ["car_inv20", "car_inv250"] for s, m in [("tr", train), ("te", test)]}

    rows = []
    for name, m in B.items():
        r = {"criterion": name}
        for o in ["car_inv20", "car_inv250"]:
            for s, per in [("tr", train), ("te", test)]:
                st = summary(ev.loc[m & per, o])
                r[f"{o}_{s}_n"], r[f"{o}_{s}"], r[f"{o}_{s}_hit"] = st["n"], st["mean"], st["hit"]
                r[f"{o}_{s}_lift"] = st["mean"] - base[(o, s)]
        rows.append(r)
    T = pd.DataFrame(rows)

    # Choose on the earlier years only: a one-year lift of 3+ points on 40+ events (or a drag of 3+ points).
    good = T[(T["car_inv250_tr_n"] >= MIN_N) & (T["car_inv250_tr_lift"] >= 0.03)]
    bad = T[(T["car_inv250_tr_n"] >= MIN_N) & (T["car_inv250_tr_lift"] <= -0.03)]
    crit = {"good": good["criterion"].tolist(), "bad": bad["criterion"].tolist(), "train_end": TRAIN_END}
    score = sum(B[c].astype(int) for c in crit["good"]) - sum(B[c].astype(int) for c in crit["bad"]) if (crit["good"] or crit["bad"]) else pd.Series(0, index=ev.index)
    ev["score"] = score
    ev["score_band"] = pd.cut(ev["score"], [-99, -1, 0, 1, 2, 99], labels=["−1 or less", "0", "1", "2", "3+"])

    # Did the score, built on the earlier years, sort the later years?
    S = []
    for band, d in ev[test].groupby("score_band", observed=True):
        a, b = summary(d["car_inv20"]), summary(d["car_inv250"])
        S.append((band, a["n"], a["mean"], a["hit"], b["n"], b["mean"], b["hit"]))
    top = ev[test & (ev["score"] >= 2)]["car_inv250"].dropna()
    rest = ev[test & (ev["score"] < 2)]["car_inv250"].dropna()
    boot = [rng.choice(top, len(top)).mean() - rng.choice(rest, len(rest)).mean() for _ in range(3000)] if len(top) > 5 and len(rest) > 5 else [np.nan]

    held = T[T["criterion"].isin(crit["good"]) & (T["car_inv250_te_lift"] > 0)]["criterion"].tolist() + \
           T[T["criterion"].isin(crit["bad"]) & (T["car_inv250_te_lift"] < 0)]["criterion"].tolist()
    crit["held_out_of_sample"] = held
    (RES / "criteria.json").write_text(json.dumps(crit, indent=1, ensure_ascii=False))
    ev.to_csv(RES / "events_scored.csv", index=False)

    L = [f"# What makes a 13D worth watching",
         "",
         f"{len(ev):,} first-time 13D targets, 2015–2025. Criteria chosen on {ev[train]['year'].min()}–{TRAIN_END} "
         f"({train.sum():,} events), tested on {TRAIN_END + 1}–{ev['year'].max()} ({test.sum():,} events).",
         f"Features read from the filings for {ev['intent'].notna().sum():,} events; market value known for {ev['mcap'].notna().sum():,}.",
         "",
         "Returns are for buying at the close of the first day the market could react. 20 days: abnormal return vs the S&P 500 (market model). "
         "One year: buy-and-hold minus the Russell 2000 (IWM). Means are trimmed (top and bottom 1% capped). Hit rate: share above zero.",
         "",
         f"All events: 20 days {pct(base[('car_inv20','tr')])} (earlier) / {pct(base[('car_inv20','te')])} (later); "
         f"one year {pct(base[('car_inv250','tr')])} / {pct(base[('car_inv250','te')])}.",
         "",
         "## Every criterion, earlier vs later years",
         "",
         "| Criterion | N earlier | 1y earlier | N later | 1y later | 1y hit later | 20d earlier | 20d later |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in T.sort_values("car_inv250_tr_lift", ascending=False).iterrows():
        mark = " ✓" if r["criterion"] in held else (" ✗" if r["criterion"] in crit["good"] + crit["bad"] else "")
        L.append(f"| {r['criterion']}{mark} | {int(r['car_inv250_tr_n'])} | {pct(r['car_inv250_tr'])} | {int(r['car_inv250_te_n'])} | "
                 f"{pct(r['car_inv250_te'])} | {pct(r['car_inv250_te_hit']).replace('+', '')} | {pct(r['car_inv20_tr'])} | {pct(r['car_inv20_te'])} |")
    L += ["", "✓ chosen on the earlier years and held in the later years. ✗ chosen but did not hold.", "",
          "## Chosen on the earlier years", "",
          "Adds a point: " + ("; ".join(crit["good"]) or "none"), "",
          "Takes a point away: " + ("; ".join(crit["bad"]) or "none"), "",
          "## The score on the later years (out of sample)", "",
          "| Score | N (20d) | 20 days | Hit | N (1y) | One year vs IWM | Hit |", "|---|---:|---:|---:|---:|---:|---:|"]
    for band, n1, m1, h1, n2, m2, h2 in S:
        L.append(f"| {band} | {n1} | {pct(m1)} | {pct(h1).replace('+', '')} | {n2} | {pct(m2)} | {pct(h2).replace('+', '')} |")
    L += ["", f"Score 2+ minus the rest, one year: {pct(np.nanmean(boot))} (95% interval {pct(np.nanpercentile(boot, 2.5))} to {pct(np.nanpercentile(boot, 97.5))})."]

    # 2021: why was it the one bad year?
    y21 = ev[ev["year"] == 2021]
    oth = ev[ev["year"] != 2021]
    L += ["", "## Why 2021 was different (days −20 to +20)", "", "| Group | 2021 share | Other years share | 2021 return | Other years return |", "|---|---:|---:|---:|---:|"]
    for name in ["Filer: individual", "Filer: other fund", "Filer: listed activist", "Size: under $100m", "Purpose: passive / investment only",
                 "Run-up before filing: high third", "Price within 10% of 52-week high"]:
        m21, mo = B[name][y21.index], B[name][oth.index]
        L.append(f"| {name} | {m21.mean():.0%} | {mo.mean():.0%} | {pct(wmean(y21.loc[m21, 'car_full']))} | {pct(wmean(oth.loc[mo, 'car_full']))} |")
    (RES / "what_works.md").write_text("\n".join(L))
    chart(S)
    print("\n".join(L[:12]))


def chart(S):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if not S:
        return
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    labels = [str(s[0]) for s in S]
    vals = [s[5] * 100 if np.isfinite(s[5]) else 0 for s in S]
    ax.bar(labels, vals, color=["#c1121f" if v < 0 else "#14213d" for v in vals])
    for i, s in enumerate(S):
        ax.text(i, vals[i] + (0.6 if vals[i] >= 0 else -1.6), f"n={s[4]}", ha="center", fontsize=8, color="#555")
    ax.axhline(0, color="#8d99ae", lw=0.8)
    ax.set_xlabel("Score at filing (criteria chosen on 2015–2020)")
    ax.set_ylabel("One-year return vs Russell 2000 (%)")
    ax.set_title("Out of sample, 2021–2025: does the score sort the winners?", loc="left", color="#14213d", fontweight="bold")
    fig.text(0.01, 0.01, "Source: SEC EDGAR Schedule 13D filings; daily prices; buy-and-hold vs IWM from the first reaction day's close. Trimmed means.",
             fontsize=7, style="italic", color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(RES / "score_out_of_sample.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
