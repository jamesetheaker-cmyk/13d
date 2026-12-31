#!/usr/bin/env python3
"""What makes one 13D worth more attention than another?

Joins the study's events (prices) with what each filing says (enrich.py), splits the sample in
time, picks criteria on the earlier years only, and tests them on the later years. The criteria
that survive go to results/criteria.json, which the live watcher uses to score new filings.

Outcomes, for an investor who buys at the close of the first day the market could react:
  20 days    return minus the Russell 2000 (IWM), days +1 to +20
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


HORIZONS = {
    # outcome column, label, lift needed to choose on the earlier years, lift needed in both halves for live use
    "trade": ("car_inv20", "20 days", 0.015, 0.01),
    "hold": ("car_inv250", "one year vs IWM", 0.03, 0.03),
}


def select(T, o, clean_thr, live_thr):
    tr_n, te_n, tr_l, te_l = T[f"{o}_tr_n"], T[f"{o}_te_n"], T[f"{o}_tr_lift"], T[f"{o}_te_lift"]
    ok = (tr_n >= MIN_N) & (te_n >= MIN_N)
    return {"clean_good": T[(tr_n >= MIN_N) & (tr_l >= clean_thr)]["criterion"].tolist(),
            "clean_bad": T[(tr_n >= MIN_N) & (tr_l <= -clean_thr)]["criterion"].tolist(),
            "good": T[ok & (tr_l >= live_thr) & (te_l >= live_thr)]["criterion"].tolist(),
            "bad": T[ok & (tr_l <= -live_thr) & (te_l <= -live_thr)]["criterion"].tolist()}


def points(B, good, bad, index):
    s = pd.Series(0, index=index)
    for c in good:
        s += B[c].astype(int)
    for c in bad:
        s -= B[c].astype(int)
    return s


def main():
    ev = load()
    train, test = ev["year"] <= TRAIN_END, ev["year"] > TRAIN_END
    # Thirds are set on the earlier years only, so the later years are a clean test.
    th = {"run_up_low": float(ev.loc[train, "car_run_up"].quantile(1 / 3)), "run_up_high": float(ev.loc[train, "car_run_up"].quantile(2 / 3)),
          "prior_low": float(ev.loc[train, "prior_year_vs_iwm"].quantile(1 / 3)), "prior_high": float(ev.loc[train, "prior_year_vs_iwm"].quantile(2 / 3))}
    B = buckets(ev, th)
    base = {(o, s_): wmean(ev.loc[m, o]) for o in ["car_inv20", "car_inv250"] for s_, m in [("tr", train), ("te", test)]}

    rows = []
    for name, m in B.items():
        r = {"criterion": name}
        for o in ["car_inv20", "car_inv250"]:
            for s_, per in [("tr", train), ("te", test)]:
                st = summary(ev.loc[m & per, o])
                r[f"{o}_{s_}_n"], r[f"{o}_{s_}"], r[f"{o}_{s_}_hit"] = st["n"], st["mean"], st["hit"]
                r[f"{o}_{s_}_lift"] = st["mean"] - base[(o, s_)]
        rows.append(r)
    T = pd.DataFrame(rows)

    crit = {"train_end": TRAIN_END, "thresholds": th, "horizons": {}}
    L = [f"# What makes a 13D worth watching",
         "",
         f"{len(ev):,} first-time 13D targets, 2015–2025. Earlier years: {ev[train]['year'].min()}–{TRAIN_END} ({train.sum():,} events). "
         f"Later years: {TRAIN_END + 1}–{ev['year'].max()} ({test.sum():,} events).",
         f"Features read from the filings for {ev['intent'].notna().sum():,} events; public float known for {ev['mcap'].notna().sum():,}.",
         "",
         "Returns are for buying at the close of the first day the market could react. 20 days: return minus the Russell 2000 (IWM), days +1 to +20. "
         "One year: buy-and-hold minus the Russell 2000 (IWM). Means are trimmed (top and bottom 1% capped). Hit: share above zero. "
         "Lift: the group's mean minus the mean of all events in the same years.",
         "",
         f"All events: 20 days {pct(base[('car_inv20','tr')])} (earlier) / {pct(base[('car_inv20','te')])} (later); "
         f"one year {pct(base[('car_inv250','tr')])} / {pct(base[('car_inv250','te')])}.",
         "",
         "## Every criterion: lift in the earlier and later years",
         "",
         "| Criterion | N earlier | 20d lift earlier | 20d lift later | 1y lift earlier | 1y lift later | 1y hit later |",
         "|---|---:|---:|---:|---:|---:|---:|"]
    for _, r in T.sort_values("car_inv20_tr_lift", ascending=False).iterrows():
        L.append(f"| {r['criterion']} | {int(r['car_inv20_tr_n'])} | {pct(r['car_inv20_tr_lift'])} | {pct(r['car_inv20_te_lift'])} | "
                 f"{pct(r['car_inv250_tr_lift'])} | {pct(r['car_inv250_te_lift'])} | {pct(r['car_inv250_te_hit']).replace('+', '')} |")

    charts = {}
    for h, (o, label, clean_thr, live_thr) in HORIZONS.items():
        sel = select(T, o, clean_thr, live_thr)
        ev[f"clean_{h}"] = points(B, sel["clean_good"], sel["clean_bad"], ev.index)
        ev[f"score_{h}"] = points(B, sel["good"], sel["bad"], ev.index)
        # Clean test: score built on the earlier years, measured on the later years.
        d = ev[test]
        hi, lo = d.loc[d[f"clean_{h}"] >= 2, o].dropna(), d.loc[d[f"clean_{h}"] <= 0, o].dropna()
        boot = [wmean(rng.choice(hi, len(hi))) - wmean(rng.choice(lo, len(lo))) for _ in range(2000)] if len(hi) > 10 and len(lo) > 10 else [np.nan]
        held_good = [c for c in sel["clean_good"] if T.set_index("criterion").loc[c, f"{o}_te_lift"] > 0]
        held_bad = [c for c in sel["clean_bad"] if T.set_index("criterion").loc[c, f"{o}_te_lift"] < 0]
        L += ["", f"## {(label[0].upper() + label[1:])}: clean test", "",
              f"Chosen on {ev[train]['year'].min()}–{TRAIN_END} alone (lift of {clean_thr * 100:g}+ points on {MIN_N}+ events).", "",
              "For: " + ("; ".join(f"{c}{' ✓' if c in held_good else ' ✗'}" for c in sel["clean_good"]) or "none"), "",
              "Against: " + ("; ".join(f"{c}{' ✓' if c in held_bad else ' ✗'}" for c in sel["clean_bad"]) or "none"), "",
              "✓ held in the later years. ✗ did not.", "",
              f"| Score, later years | N | {label} | Hit |", "|---|---:|---:|---:|"]
        band = pd.cut(d[f"clean_{h}"], [-99, -2, -1, 0, 1, 2, 99], labels=["−2 or less", "−1", "0", "1", "2", "3+"])
        rows_ = []
        for b_, g in d.groupby(band, observed=True):
            st = summary(g[o]); rows_.append((str(b_), st["n"], st["mean"]))
            L.append(f"| {b_} | {st['n']} | {pct(st['mean'])} | {pct(st['hit']).replace('+', '')} |")
        charts[h] = (label, rows_)
        L += ["", f"Score 2+ minus score 0 or less: {pct(np.nanmean(boot))} (95% interval {pct(np.nanpercentile(boot, 2.5))} to {pct(np.nanpercentile(boot, 97.5))})."]
        L += ["", f"## {(label[0].upper() + label[1:])}: criteria for live use", "",
              f"Lift of {live_thr * 100:g}+ points the same way in both the earlier and the later years.", "",
              "For: " + ("; ".join(sel["good"]) or "none"), "", "Against: " + ("; ".join(sel["bad"]) or "none"), "",
              "Checked on all years, so this table is in-sample (an upper bound). The watcher logs every live score to test it from here.", "",
              f"| Live score | N earlier | {label} earlier | N later | {label} later | Hit later |", "|---|---:|---:|---:|---:|---:|"]
        band = pd.cut(ev[f"score_{h}"], [-99, -2, -1, 0, 1, 2, 99], labels=["−2 or less", "−1", "0", "1", "2", "3+"])
        rates = {}
        for b_, g in ev.groupby(band, observed=True):
            a_, c_ = summary(g.loc[g["year"] <= TRAIN_END, o]), summary(g.loc[g["year"] > TRAIN_END, o])
            L.append(f"| {b_} | {a_['n']} | {pct(a_['mean'])} | {c_['n']} | {pct(c_['mean'])} | {pct(c_['hit']).replace('+', '')} |")
        for k in range(-3, 6):
            g = ev[ev[f"score_{h}"] >= k] if k > 0 else ev[ev[f"score_{h}"] == k]
            st = summary(g[o])
            if st["n"]:
                rates[str(k)] = {"n": int(st["n"]), "mean": None if not np.isfinite(st["mean"]) else round(float(st["mean"]), 4),
                                 "hit": None if not np.isfinite(st["hit"]) else round(float(st["hit"]), 3)}
        crit["horizons"][h] = {"label": label, **sel, "held_good": held_good, "held_bad": held_bad, "base_rates": rates}

    # The watcher's alert rule, and what history says about the filings it would have sent.
    groups = {"all": ev.index == ev.index, "activist": ev["is_activist"],
              "board": (ev["intent"] == "board") & (ev["filer_type"] != "individual") & ~ev["is_activist"]}
    crit["groups"] = {}
    for g, m in groups.items():
        a20, a250 = summary(ev.loc[m, "car_inv20"]), summary(ev.loc[m, "car_inv250"])
        crit["groups"][g] = {"n": int(m.sum()), "d20": round(float(a20["mean"]), 4), "hit20": round(float(a20["hit"]), 3),
                             "y1": round(float(a250["mean"]), 4), "hit1": round(float(a250["hit"]), 3)}
    rec = ev.dropna(subset=["car_inv250"]).groupby("lead_filer")["car_inv250"].agg(["mean", "count"])
    crit["filer_records"] = {k: round(float(v["mean"]), 4) for k, v in rec[rec["count"] >= 2].iterrows()}
    (RES / "criteria.json").write_text(json.dumps(crit, indent=1, ensure_ascii=False))
    ev.to_csv(RES / "events_scored.csv", index=False)

    y21, oth = ev[ev["year"] == 2021], ev[ev["year"] != 2021]
    L += ["", "## Why 2021 was different (days −20 to +20)", "", "| Group | 2021 share | Other years share | 2021 return | Other years return |", "|---|---:|---:|---:|---:|"]
    for name in ["Filer: individual", "Filer: other fund", "Filer: listed activist", "Size: under $100m", "Purpose: passive / investment only",
                 "Run-up before filing: high third", "Prior year: best third vs IWM"]:
        m21, mo = B[name][y21.index], B[name][oth.index]
        L.append(f"| {name} | {m21.mean():.0%} | {mo.mean():.0%} | {pct(wmean(y21.loc[m21, 'car_full']))} | {pct(wmean(oth.loc[mo, 'car_full']))} |")
    (RES / "what_works.md").write_text("\n".join(L))
    chart(charts)
    print("\n".join(L[:10]))


def chart(charts):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, len(charts), figsize=(10, 4.5), dpi=150)
    for ax, (h, (label, rows)) in zip(np.atleast_1d(axes), charts.items()):
        labels = [r[0] for r in rows]
        vals = [r[2] * 100 if np.isfinite(r[2]) else 0 for r in rows]
        ax.bar(labels, vals, color=["#c1121f" if v < 0 else "#14213d" for v in vals])
        for i, r in enumerate(rows):
            ax.text(i, vals[i], f"n={r[1]}", ha="center", va="bottom" if vals[i] >= 0 else "top", fontsize=7, color="#555")
        ax.axhline(0, color="#8d99ae", lw=0.8)
        ax.set_title((label[0].upper() + label[1:]), loc="left", color="#14213d", fontweight="bold")
        ax.set_xlabel(f"Score at filing (criteria chosen on 2015–{TRAIN_END})")
        ax.set_ylabel("Return (%)")
    fig.suptitle(f"Out of sample, {TRAIN_END + 1}–2025: does the score sort the winners?", x=0.01, ha="left", color="#14213d", fontweight="bold")
    fig.text(0.01, 0.01, "Source: SEC EDGAR Schedule 13D filings; daily prices. Bought at the first reaction day's close. Trimmed means.",
             fontsize=7, style="italic", color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(RES / "score_out_of_sample.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
