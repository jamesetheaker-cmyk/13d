#!/usr/bin/env python3
"""Adds what each 13D says, and the target's size, to the study's events.

Reads results/events.csv (from event_study.py). For each event it reads the filing itself
(stake size, stated purpose, source of funds) and the target's share count from the SEC's
XBRL data. Writes data/features.csv and data/shares.json; reruns only fetch what's missing.

Run:  SEC_USER_AGENT="Name email" python3 enrich.py
"""
import csv, json, os, re, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import filing_text  # noqa: E402

DATA = Path(os.environ.get("DATA_DIR", HERE / "data"))
RES = Path(os.environ.get("RESULTS_DIR", HERE / "results"))
UA = os.environ.get("SEC_USER_AGENT", "").strip()
FIX = os.environ.get("FIXTURES")
COLS = ["accession", "pct_class", "intent", "intents", "funds", "persons", "filer_type", "has_letter", "purpose"]


def fetch(url, max_bytes=None):
    if FIX:
        name = re.sub(r"[^a-z0-9]+", "_", re.sub(r"^https?://", "", url), flags=re.I)[:150]
        p = Path(FIX) / name
        if not p.exists():
            raise FileNotFoundError(name)
        return p.read_text()
    if not UA:
        sys.exit("Set SEC_USER_AGENT to your name and email.")
    h = {"User-Agent": UA}
    if max_bytes:
        h["Range"] = f"bytes=0-{max_bytes}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
                raw = r.read()
            time.sleep(0.11)  # the SEC allows 10 requests a second
            return raw.decode("latin-1")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            time.sleep(2 ** attempt)
        except Exception:
            time.sleep(2 ** attempt)
    raise RuntimeError("fetch failed: " + url)


def submission_url(index_url):
    # .../data/CIK/ACCNODASH/ACC-index.htm  ->  .../data/CIK/ACCNODASH/ACC.txt
    return re.sub(r"-index\.html?$", ".txt", index_url)


def concept_history(cik, concept):
    """Values a company reported for one cover-page concept, e.g. dei:EntityPublicFloat (in dollars)."""
    try:
        j = json.loads(fetch(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik}/dei/{concept}.json"))
    except Exception:
        return []
    pts = []
    for unit in j.get("units", {}).values():
        for x in unit:
            if x.get("val") and x.get("end"):
                pts.append((x["end"], float(x["val"])))
    return sorted(set(pts))


def main():
    ev = list(csv.DictReader((RES / "events.csv").open()))
    idx = {r["accession"]: r for r in csv.DictReader((DATA / "filings_13d.csv").open())}
    out = DATA / "features.csv"
    done = set()
    if out.exists():
        done = {r["accession"] for r in csv.DictReader(out.open())}
    new = not out.exists()
    n = failed = 0
    with out.open("a", newline="") as fh:
        w = csv.DictWriter(fh, COLS)
        if new:
            w.writeheader()
        for e in ev:
            a = e["accession"]
            if a in done or a not in idx:
                continue
            try:
                raw = fetch(submission_url(idx[a]["url"]), max_bytes=400000)
                f = filing_text.read(raw, idx[a]["filer_names"])
            except Exception:
                failed += 1
                continue
            w.writerow({"accession": a, **{k: f[k] for k in COLS if k != "accession"}})
            n += 1
            if n % 200 == 0:
                fh.flush()
                print(f"read {n} filings")
    print(f"features: {n} new filings read ({failed} failed) -> {out}")

    # Size from the public float the company itself reports in dollars (10-K cover). Multiplying an old
    # share count by today's split-adjusted price overstates firms that later did reverse splits.
    fp = DATA / "float.json"
    flt = json.loads(fp.read_text()) if fp.exists() else {}
    ciks = sorted({e["subject_cik"].zfill(10) for e in ev if e.get("subject_cik")} - set(flt))
    for i, c in enumerate(ciks):
        flt[c] = concept_history(c, "EntityPublicFloat")
        if i % 200 == 199:
            fp.write_text(json.dumps(flt))
            print(f"public float: {i + 1}/{len(ciks)}")
    fp.write_text(json.dumps(flt))
    print(f"public float for {len(flt)} companies -> {fp}")


if __name__ == "__main__":
    main()
