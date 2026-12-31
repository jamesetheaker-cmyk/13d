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

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scoring import TESTS  # noqa: E402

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
    flt = json.loads((DATA / "float.json").read_text()) if (DATA / "float.json").exists() else {}

    def size(r):
        # Public float in dollars, as last reported before the filing (within two years).
        pts = flt.get(str(r["subject_cik"]).zfill(10)) or []
        d = r["filed"].strftime("%Y-%m-%d")
        before = [v for end, v in pts if end <= d and (r["filed"] - pd.Timestamp(end)).days <= 730]
        return before[-1] if before else np.nan
    ev["mcap"] = ev.apply(size, axis=1)

    # The filer's record: how their earlier targets did over a year (only targets a year old or more).
    ev["lead_filer"] = ev["filer_names"].fillna("").str.split(";").str[0].str.upper().str.strip()
    ev = ev.sort_values("filed").reset_index(drop=True)
    rec = []
    for i, r in ev.iterrows():
        past = ev[(ev["lead_filer"] == r["lead_filer"]) & (ev["filed"] <= r["filed"] - pd.Timedelta(days=365))]["car_inv250"].dropna()
        rec.append(past.mean() if len(past) >= 2 else np.nan)
    ev["filer_record"] = rec
    return ev


def facts(r):
    return {"is_activist": bool(r["is_activist"]), "filer_type": r.get("filer_type"), "filer_record": r.get("filer_record"),
            "intent": r.get("intent"), "has_letter": r.get("has_letter"), "pct_class": r.get("pct_class"), "persons": r.get("persons"),
            "funds": r.get("funds"), "mcap": r.get("mcap"), "run_up": r.get("car_run_up"), "prior_year": r.get("prior_year_vs_iwm"),
            "below_52w_high": r.get("below_52w_high")}


def buckets(ev, th):
    """Every criterion that can be judged on the day of the filing. name -> boolean mask."""
    F = [facts(r) for _, r in ev.iterrows()]
    return {name: pd.Series([bool(t(f, th)) for f in F], index=ev.index) for name, t in TESTS.items()}


def main():
    ev = load()
    train, test = ev["year"] <= TRAIN_END, ev["year"] > TRAIN_END
    # Thirds are set on the earlier years only, so the later years are a clean test.
    th = {"run_up_low": float(ev.loc[train, "car_run_up"].quantile(1 / 3)), "run_up_high": float(ev.loc[train, "car_run_up"].quantile(2 / 3)),
          "prior_low": float(ev.loc[train, "prior_year_vs_iwm"].quantile(1 / 3)), "prior_high": float(ev.loc[train, "prior_year_vs_iwm"].quantile(2 / 3))}
    B = buckets(ev, th)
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
    ok_n = (T["car_inv250_tr_n"] >= MIN_N) & (T["car_inv250_te_n"] >= MIN_N)
    # 1. Clean test: chosen on the earlier years alone (lift of 3+ points), judged on the later years.
    clean_good = T[(T["car_inv250_tr_n"] >= MIN_N) & (T["car_inv250_tr_lift"] >= 0.03)]["criterion"].tolist()
    clean_bad = T[(T["car_inv250_tr_n"] >= MIN_N) & (T["car_inv250_tr_lift"] <= -0.03)]["criterion"].tolist()
    # 2. For live use: criteria that pointed the same way, by 3+ points, in both halves. These have no
    #    untouched test left, so the watcher logs every score to test them going forward.
    good = T[ok_n & (T["car_inv250_tr_lift"] >= 0.03) & (T["car_inv250_te_lift"] >= 0.03)]["criterion"].tolist()
    bad = T[ok_n & (T["car_inv250_tr_lift"] <= -0.03) & (T["car_inv250_te_lift"] <= -0.03)]["criterion"].tolist()
    crit = {"good": good, "bad": bad, "clean_good": clean_good, "clean_bad": clean_bad, "train_end": TRAIN_END, "thresholds": th}
    pts = lambda g, b: (sum(B[c].astype(int) for c in g) if g else 0) - (sum(B[c].astype(int) for c in b) if b else 0)
    ev["score"] = pd.Series(pts(clean_good, clean_bad), index=ev.index) if (clean_good or clean_bad) else 0
    ev["live_score"] = pd.Series(pts(good, bad), index=ev.index) if (good or bad) else 0
    ev["score_band"] = pd.cut(ev["score"], [-99, -1, 0, 1, 2, 99], labels=["−1 or less", "0", "1", "2", "3+"])

    # Did the score, built on the earlier years, sort the later years?
    S = []
    for band, d in ev[test].groupby("score_band", observed=True):
        a, b = summary(d["car_inv20"]), summary(d["car_inv250"])
        S.append((band, a["n"], a["mean"], a["hit"], b["n"], b["mean"], b["hit"]))
    top = ev[test & (ev["score"] >= 2)]["car_inv250"].dropna()
    rest = ev[test & (ev["score"] < 2)]["car_inv250"].dropna()
    boot = [rng.choice(top, len(top)).mean() - rng.choice(rest, len(rest)).mean() for _ in range(3000)] if len(top) > 5 and len(rest) > 5 else [np.nan]

    held = T[T["criterion"].isin(clean_good) & (T["car_inv250_te_lift"] > 0)]["criterion"].tolist() + \
           T[T["criterion"].isin(clean_bad) & (T["car_inv250_te_lift"] < 0)]["criterion"].tolist()
    crit["held_out_of_sample"] = held
    # What history says about each score, for the watcher's alerts (all years, so the base rates use everything).
    crit["base_rates"] = {}
    for k in range(-2, 6):
        d = ev[ev["live_score"] >= k] if k > 0 else ev[ev["live_score"] == k]
        st = summary(d["car_inv250"])
        crit["base_rates"][str(k)] = {"n": int(st["n"]), "one_year_vs_iwm": None if not np.isfinite(st["mean"]) else round(float(st["mean"]), 4),
                                      "hit": None if not np.isfinite(st["hit"]) else round(float(st["hit"]), 3),
                                      "twenty_days": None if not np.isfinite(wmean(d["car_inv20"])) else round(float(wmean(d["car_inv20"])), 4)}
    # Each filer's record, for the live watcher: mean one-year result of their targets.
    rec = ev.dropna(subset=["car_inv250"]).groupby("lead_filer")["car_inv250"].agg(["mean", "count"])
    crit["filer_records"] = {k: round(float(v["mean"]), 4) for k, v in rec[rec["count"] >= 2].iterrows()}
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
         "| Criterion | N earlier | 1y earlier (vs all) | N later | 1y later (vs all) | 1y hit later | 20d earlier | 20d later |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in T.sort_values("car_inv250_tr_lift", ascending=False).iterrows():
        mark = " ✓" if r["criterion"] in held else (" ✗" if r["criterion"] in clean_good + clean_bad else "")
        L.append(f"| {r['criterion']}{mark} | {int(r['car_inv250_tr_n'])} | {pct(r['car_inv250_tr'])} ({pct(r['car_inv250_tr_lift'])}) | {int(r['car_inv250_te_n'])} | "
                 f"{pct(r['car_inv250_te'])} ({pct(r['car_inv250_te_lift'])}) | {pct(r['car_inv250_te_hit']).replace('+', '')} | {pct(r['car_inv20_tr'])} | {pct(r['car_inv20_te'])} |")
    L += ["", "✓ chosen on the earlier years and held in the later years. ✗ chosen but did not hold.", "",
          "## 1. Clean test: chosen on the earlier years only", "",
          "Adds a point: " + ("; ".join(clean_good) or "none"), "",
          "Takes a point away: " + ("; ".join(clean_bad) or "none"), "",
          "## The score on the later years (out of sample)", "",
          "| Score | N (20d) | 20 days | Hit | N (1y) | One year vs IWM | Hit |", "|---|---:|---:|---:|---:|---:|---:|"]
    for band, n1, m1, h1, n2, m2, h2 in S:
        L.append(f"| {band} | {n1} | {pct(m1)} | {pct(h1).replace('+', '')} | {n2} | {pct(m2)} | {pct(h2).replace('+', '')} |")
    L += ["", f"Score 2+ minus the rest, one year: {pct(np.nanmean(boot))} (95% interval {pct(np.nanpercentile(boot, 2.5))} to {pct(np.nanpercentile(boot, 97.5))})."]
    L += ["", "## 2. For live use: criteria that held in both halves", "",
          "Adds a point: " + ("; ".join(good) or "none"), "", "Takes a point away: " + ("; ".join(bad) or "none"), "",
          "These were checked on all years, so the table below is in-sample: an upper bound. The watcher logs every live score to test it going forward.", "",
          "| Live score | N earlier | 1y earlier | N later | 1y later | Hit later | 20d later |", "|---|---:|---:|---:|---:|---:|---:|"]
    ev["live_band"] = pd.cut(ev["live_score"], [-99, -2, -1, 0, 1, 99], labels=["−2 or less", "−1", "0", "1", "2+"])
    for band, d in ev.groupby("live_band", observed=True):
        a, b = summary(d.loc[d["year"] <= TRAIN_END, "car_inv250"]), summary(d.loc[d["year"] > TRAIN_END, "car_inv250"])
        c = summary(d.loc[d["year"] > TRAIN_END, "car_inv20"])
        L.append(f"| {band} | {a['n']} | {pct(a['mean'])} | {b['n']} | {pct(b['mean'])} | {pct(b['hit']).replace('+', '')} | {pct(c['mean'])} |")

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
