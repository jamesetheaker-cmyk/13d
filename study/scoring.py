"""The criteria, as tests on one filing. Used by what_works.py (history) and the watcher (live).

Each test takes a dict of facts known on the day of the filing:
  is_activist, filer_type, filer_record, intent, has_letter, pct_class, persons, funds,
  mcap, run_up, prior_year, below_52w_high
and thresholds `th` worked out from history (the run-up and prior-year thirds).
A missing fact makes a test false, never true.
"""
import math


def num(x):
    try:
        x = float(x)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def _lt(v, t): v = num(v); return v is not None and v < t
def _ge(v, t): v = num(v); return v is not None and v >= t
def _btw(v, a, b): v = num(v); return v is not None and a <= v < b


TESTS = {
    "Filer: listed activist": lambda f, th: bool(f.get("is_activist")),
    "Filer: other fund": lambda f, th: not f.get("is_activist") and f.get("filer_type") == "fund",
    "Filer: individual": lambda f, th: f.get("filer_type") == "individual",
    "Filer: company": lambda f, th: f.get("filer_type") == "company",
    "Filer: good record (earlier targets beat IWM)": lambda f, th: _ge(f.get("filer_record"), 1e-12),
    "Filer: poor record": lambda f, th: num(f.get("filer_record")) is not None and num(f.get("filer_record")) <= 0,
    "Purpose: bid for control": lambda f, th: f.get("intent") == "control",
    "Purpose: board seats or proxy fight": lambda f, th: f.get("intent") == "board",
    "Purpose: push for a sale or break-up": lambda f, th: f.get("intent") == "sale",
    "Purpose: engage on value": lambda f, th: f.get("intent") == "engage",
    "Purpose: passive / investment only": lambda f, th: f.get("intent") == "passive",
    "Letter to the board attached": lambda f, th: str(f.get("has_letter")) == "True",
    "Stake under 7%": lambda f, th: _lt(f.get("pct_class"), 7),
    "Stake 7–10%": lambda f, th: _btw(f.get("pct_class"), 7, 10),
    "Stake 10–20%": lambda f, th: _btw(f.get("pct_class"), 10, 20),
    "Stake 20% or more": lambda f, th: _ge(f.get("pct_class"), 20),
    "Group of 3+ reporting persons": lambda f, th: _ge(f.get("persons"), 3),
    "Funded with working capital (fund money)": lambda f, th: f.get("funds") in ("WC", "AF"),
    "Funded with personal funds": lambda f, th: f.get("funds") == "PF",
    "Size: under $100m": lambda f, th: _lt(f.get("mcap"), 1e8),
    "Size: $100m–$500m": lambda f, th: _btw(f.get("mcap"), 1e8, 5e8),
    "Size: $500m–$2bn": lambda f, th: _btw(f.get("mcap"), 5e8, 2e9),
    "Size: over $2bn": lambda f, th: _ge(f.get("mcap"), 2e9),
    "Run-up before filing: low third": lambda f, th: num(f.get("run_up")) is not None and num(f.get("run_up")) <= th["run_up_low"],
    "Run-up before filing: high third": lambda f, th: _ge(f.get("run_up"), th["run_up_high"]),
    "Prior year: worst third vs IWM": lambda f, th: num(f.get("prior_year")) is not None and num(f.get("prior_year")) <= th["prior_low"],
    "Prior year: best third vs IWM": lambda f, th: _ge(f.get("prior_year"), th["prior_high"]),
    "Price 30%+ below 52-week high": lambda f, th: num(f.get("below_52w_high")) is not None and num(f.get("below_52w_high")) <= -0.3,
    "Price within 10% of 52-week high": lambda f, th: _ge(f.get("below_52w_high"), -0.1),
}


def score(facts, crit):
    """Points, and the criteria met for and against."""
    th = crit["thresholds"]
    pro = [c for c in crit["good"] if TESTS[c](facts, th)]
    con = [c for c in crit["bad"] if TESTS[c](facts, th)]
    return len(pro) - len(con), pro, con
