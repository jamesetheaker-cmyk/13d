"""python3 tests/test_watch.py — runs the watcher twice against saved EDGAR responses."""
import csv, json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
env = dict(os.environ, FIXTURES=str(HERE / "fixtures"), CRITERIA_FILE=str(HERE / "fixtures/criteria.json"))
tmp = Path(tempfile.mkdtemp())
env["DATA_DIR"] = str(tmp)
run = lambda: subprocess.run([sys.executable, str(HERE.parent / "watch.py")], env=env, capture_output=True, text=True, check=True).stdout

# 1. First run: nothing flagged, everything in the feed marked seen.
out = run()
assert "is live" in out and "3 filings" in out, out
assert len(json.loads((tmp / "state/seen.json").read_text())) == 3

# 2. Pretend we had only seen the old filing: both newer ones are scored, only the interesting one is sent.
(tmp / "state/seen.json").write_text(json.dumps(["0000000000-26-000099"]))
out = run()
print(out)
assert "2 new · 1 flagged" in out, out
send = [b for b in out.split("\n\n") if b.startswith("SEND")]
assert len(send) == 1 and "ACME" in send[0] and "20-DAY SETUP +3" in send[0], send
assert "owns 7.2%" in send[0] and "undervalued and wants changes" in send[0] and "For: Filer: listed activist; Purpose: engage on value; Stake 7–10%" in send[0], send[0]
assert "History: 211 past filings scoring ≥3: +8.8% vs the market over the next 20 days; 65% rose." in send[0], send[0]
assert any(b.startswith("skip") and "GLOBEX" in b and "13D/A amendment" in b for b in out.split("\n\n")), "the amendment is scored but not sent"
assert "Anson" not in out, "Hanson must not match Anson"
rows = list(csv.DictReader((tmp / "filings.csv").open()))
assert [r["ticker"] for r in rows] == ["GBX", "ACME"], rows
assert [r["sent"] for r in rows] == ["False", "True"] and rows[1]["score"] == "3", rows

# 3. Third run: nothing new.
assert "0 new · 0 flagged" in run()
print("all checks passed")
