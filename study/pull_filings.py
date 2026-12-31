#!/usr/bin/env python3
"""Builds data/filings_13d.csv: every original Schedule 13D on EDGAR between two years,
with the subject company, the filer(s) and the exact acceptance time.

Run:  SEC_USER_AGENT="Name email" python3 pull_filings.py --start 2014 --end 2026
Reruns skip filings already in the CSV, so a long pull can be done in pieces.
"""
import argparse, csv, gzip, io, json, os, re, sys, time, urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("DATA_DIR", HERE / "data")) / "filings_13d.csv"
UA = os.environ.get("SEC_USER_AGENT", "").strip()
FIX = os.environ.get("FIXTURES")
ORIGINALS = {"SC 13D", "SCHEDULE 13D"}            # before / after the Dec 18, 2024 XML switch
COLS = ["accession", "form", "date_filed", "accepted", "subject_cik", "subject_name", "subject_sic",
        "filer_ciks", "filer_names", "url"]


def fetch(url, max_bytes=None):
    if FIX:
        name = re.sub(r"[^a-z0-9]+", "_", re.sub(r"^https?://", "", url), flags=re.I)[:150]
        return (Path(FIX) / name).read_text()
    if not UA:
        sys.exit("Set SEC_USER_AGENT to your name and email.")
    headers = {"User-Agent": UA}
    if max_bytes:
        headers["Range"] = f"bytes=0-{max_bytes}"  # only the header block; no compression with ranges
    else:
        headers["Accept-Encoding"] = "gzip"
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
            time.sleep(0.12)  # the SEC allows 10 requests a second
            return raw.decode("latin-1")
        except Exception as e:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


LINE = re.compile(r"^(\S.*?)\s{2,}(.+?)\s{2,}(\d+)\s+(\d{4}-\d{2}-\d{2})\s+(edgar/\S+)\s*$")


def index_rows(year, q):
    """Original 13Ds in one quarter's form index. A filing appears once per party; keep one row each."""
    text = fetch(f"https://www.sec.gov/Archives/edgar/full-index/{year}/QTR{q}/form.idx")
    seen = {}
    for line in text.splitlines():
        m = LINE.match(line)
        if m and m.group(1).strip() in ORIGINALS:
            form, _, _, filed, path = (g.strip() for g in m.groups())
            seen.setdefault(path, (form, filed, path))
    return list(seen.values())


def section(hdr, label):
    m = re.search(label + r":(.*?)(?=\n(?:SUBJECT COMPANY|FILED BY|</SEC-HEADER>)|\Z)", hdr, re.S)
    return m.group(1) if m else ""


def field(block, name):
    m = re.search(name + r":\s*(.+)", block)
    return m.group(1).strip() if m else ""


def parse_header(text):
    hdr = text.split("</SEC-HEADER>")[0]
    subj = section(hdr, "SUBJECT COMPANY")
    filers = re.findall(r"FILED BY:(.*?)(?=\nFILED BY:|\nSUBJECT COMPANY:|\Z)", hdr, re.S)
    acc = re.search(r"<ACCEPTANCE-DATETIME>(\d{14})", hdr)
    return {
        "accepted": acc.group(1) if acc else "",
        "subject_cik": field(subj, "CENTRAL INDEX KEY").zfill(10) if subj else "",
        "subject_name": field(subj, "COMPANY CONFORMED NAME"),
        "subject_sic": re.sub(r"\D", "", field(subj, "STANDARD INDUSTRIAL CLASSIFICATION"))[-4:],
        "filer_ciks": ";".join(field(f, "CENTRAL INDEX KEY").zfill(10) for f in filers),
        "filer_names": ";".join(field(f, "COMPANY CONFORMED NAME") for f in filers),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=2014)
    ap.add_argument("--end", type=int, default=date.today().year)
    a = ap.parse_args()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        with OUT.open() as fh:
            done = {r["accession"] for r in csv.DictReader(fh)}
    new_file = not OUT.exists()
    added = failed = 0
    with OUT.open("a", newline="") as fh:
        w = csv.DictWriter(fh, COLS)
        if new_file:
            w.writeheader()
        today = date.today()
        for year in range(a.start, a.end + 1):
            for q in range(1, 5):
                if date(year, 3 * q - 2, 1) > today:
                    break
                try:
                    rows = index_rows(year, q)
                except Exception as e:
                    print(f"{year} Q{q}: index unavailable ({e})")
                    continue
                todo = [r for r in rows if Path(r[2]).stem not in done]
                print(f"{year} Q{q}: {len(rows)} original 13Ds, {len(todo)} to read")
                for form, filed, path in todo:
                    acc = Path(path).stem
                    try:
                        h = parse_header(fetch("https://www.sec.gov/Archives/" + path, max_bytes=16000))
                    except Exception:
                        failed += 1
                        continue
                    cik = path.split("/")[2]
                    w.writerow({"accession": acc, "form": form, "date_filed": filed, **h,
                                "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}-index.htm"})
                    done.add(acc)
                    added += 1
                fh.flush()
    print(f"added {added} filings ({failed} could not be read) -> {OUT}")


if __name__ == "__main__":
    main()
