"""python3 tests/test_watch.py — runs the watcher twice against saved EDGAR responses."""
import csv, json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
env = dict(os.environ, FIXTURES=str(HERE / "fixtures"))
tmp = Path(tempfile.mkdtemp())
env["DATA_DIR"] = str(tmp)
run = lambda: subprocess.run([sys.executable, str(HERE.parent / "watch.py")], env=env, capture_output=True, text=True, check=True).stdout

# 1. First run: nothing flagged, everything in the feed marked seen.
out = run()
assert "is live" in out and "3 filings" in out, out
assert len(json.loads((tmp / "state/seen.json").read_text())) == 3

# 2. Pretend we had only seen the old filing: the two newer ones get flagged.
(tmp / "state/seen.json").write_text(json.dumps(["0000000000-26-000099"]))
out = run()
print(out)
assert "2 new · 2 flagged" in out
assert "ACTIVIST: Pershing Square" in out and "(ACME)" in out and "7.2% of class" in out and "undervalued" in out
assert "13D/A amendment" in out and "GLOBEX" in out
assert "ACTIVIST: Anson" not in out, "Hanson must not match Anson"
rows = list(csv.DictReader((tmp / "filings.csv").open()))
assert [r["ticker"] for r in rows] == ["GBX", "ACME"], rows

# 3. Third run: nothing new.
assert "0 new · 0 flagged" in run()
print("all checks passed")
