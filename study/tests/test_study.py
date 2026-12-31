"""python3 tests/test_study.py — full pipeline on saved EDGAR samples and synthetic prices with planted jumps."""
import os, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
tmp = Path(tempfile.mkdtemp())
env = dict(os.environ, FIXTURES=str(HERE / "fixtures/edgar"), DATA_DIR=str(tmp / "data"), RESULTS_DIR=str(tmp / "results"),
           TICKER_FILE=str(HERE / "fixtures/tickers.json"), PRICES="csv", PRICE_DIR=str(HERE / "fixtures/prices"))
py = lambda *a: subprocess.run([sys.executable, *a], env=env, capture_output=True, text=True, check=True).stdout
print(py(str(HERE.parent / "pull_filings.py"), "--start", "2025", "--end", "2025").strip())

f = pd.read_csv(tmp / "data/filings_13d.csv", dtype=str)
assert len(f) == 5, f                              # originals only; 13D/A and 13G dropped; duplicates merged
acme = f[f.accession == "0000950170-25-000001"].iloc[0]
assert acme.subject_name == "ACME DEVICES INC" and acme.subject_cik == "0000111111"
assert "Pershing Square" in acme.filer_names and acme.filer_names.count(";") == 1
assert acme.accepted == "20250512100000"

print(py(str(HERE.parent / "pull_filings.py"), "--start", "2025", "--end", "2025").strip().splitlines()[-1])
assert len(pd.read_csv(tmp / "data/filings_13d.csv")) == 5, "rerun must not duplicate"

print(py(str(HERE.parent / "event_study.py")).strip())
ev = pd.read_csv(tmp / "results/events.csv")
assert set(ev.ticker) == {"ACME", "GBX", "INTC2"}, ev.ticker   # DEFUNCT has no ticker; 2nd ACME is not a first-time target
car = ev.set_index("ticker")["car_announce"]
assert 0.03 < car["ACME"] < 0.13, car                # planted +8% on day 0
assert 0.02 < car["INTC2"] < 0.11, car               # planted +6%
assert car["GBX"] < car["ACME"], car                 # planted +1%, filed after the close so day 0 is the next day
assert ev.set_index("ticker").loc["ACME", "activist"] == "Pershing Square"
s = (tmp / "results/summary.md").read_text()
assert "Listed activists" in s and "no current ticker" in s
for png in ["car_all.png", "car_activist.png", "car_rule.png"]:
    assert (tmp / "results" / png).stat().st_size > 10000, png
print(f"\nall checks passed · results in {tmp / 'results'}")
