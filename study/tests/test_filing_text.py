"""python3 tests/test_filing_text.py — reading stake size, purpose and filer type from 13D text."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import filing_text as ft

old = """<html><body><p>(1) NAMES OF REPORTING PERSONS</p><p>Bluebird Capital Partners LP</p>
<p>(4) SOURCE OF FUNDS (SEE INSTRUCTIONS) WC</p>
<p>(13) PERCENT OF CLASS REPRESENTED BY AMOUNT IN ROW (11)</p><p>8.4%</p>
<p>(1) NAMES OF REPORTING PERSONS</p><p>Bluebird GP LLC</p>
<p>(13) PERCENT OF CLASS REPRESENTED BY AMOUNT IN ROW (11)</p><p>8.4%</p>
<p>Item 4. Purpose of Transaction.</p><p>The Reporting Persons believe the Issuer's shares are undervalued and intend to
nominate director candidates for election at the 2026 annual meeting. They may also urge the Board to explore strategic alternatives.</p>
<p>Item 5. Interest in Securities of the Issuer.</p></body></html>"""
r = ft.read(old, "Bluebird Capital Partners LP;Bluebird GP LLC")
assert r["pct_class"] == 8.4, r
assert r["intent"] == "board" and "sale" in r["intents"] and "engage" in r["intents"], r
assert r["funds"] == "WC" and r["persons"] == 2 and r["filer_type"] == "fund", r

xml = """<edgarSubmission><coverPageHeader/><reportingPersons><reportingPersonInfo><percentOfClass>12.5</percentOfClass></reportingPersonInfo>
<reportingPersonInfo><percentOfClass>6.1</percentOfClass></reportingPersonInfo></reportingPersons>
<items1To7><item4><transactionPurpose>The Reporting Person acquired the shares for investment purposes.</transactionPurpose></item4></items1To7></edgarSubmission>"""
r = ft.read(xml, "SMITH JOHN A")
assert r["pct_class"] == 12.5 and r["intent"] == "passive" and r["filer_type"] == "individual", r

r = ft.read("<p>Item 4. Purpose of Transaction</p><p>On May 1 the Reporting Person delivered a non-binding proposal to acquire all outstanding shares not owned by it.</p><p>Item 5. Interest</p>", "ACME HOLDINGS INC")
assert r["intent"] == "control" and r["filer_type"] == "company", r
print("filing text checks passed")
