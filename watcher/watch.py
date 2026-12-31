#!/usr/bin/env python3
"""Scores new Schedule 13D filings on SEC EDGAR and sends the interesting ones to Telegram.

Each new filing is read (stake, stated purpose, filer, funding), priced (size, run-up, distance
from the 52-week high) and scored against the criteria the price study found to matter
(../study/results/criteria.json). Only filings at or above min_score are sent, with the story:
which criteria it meets, which count against it, and how filings with that score have done.

Run:  python3 watch.py          (Python 3.9+; prices need: pip install yfinance)
Env:  SEC_USER_AGENT   "Your Name your@email.com"  (the SEC requires a contact)
      TELEGRAM_TOKEN, TELEGRAM_CHAT_ID             (optional: without them it only prints)
"""
import csv, html, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "study"))
import filing_text, scoring  # noqa: E402  (shared with the study, so live and history judge alike)

CFG = json.loads((HERE / "config.json").read_text())
CRIT_FILE = Path(os.environ.get("CRITERIA_FILE", HERE.parent / "study" / "results" / "criteria.json"))
CRIT = json.loads(CRIT_FILE.read_text()) if CRIT_FILE.exists() else None
DATA = Path(os.environ.get("DATA_DIR", HERE))
STATE = DATA / "state" / "seen.json"
LOG = DATA / "filings.csv"
UA = os.environ.get("SEC_USER_AGENT", "").strip()
FIX = os.environ.get("FIXTURES")  # test mode: folder of saved responses
FEED = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type={t}&company=&dateb=&owner=include&count=100&output=atom"
# Old ("SC 13D") and post-Dec-2024 XML ("SCHEDULE 13D") form names. EDGAR matches the type as a prefix, so these cover /A too.
FORM_QUERIES = ["SCHEDULE 13D", "SC 13D"]


def get(url, kind="text"):
    if FIX:
        name = re.sub(r"[^a-z0-9]+", "_", re.sub(r"^https?://", "", url), flags=re.I)[:140]
        body = (Path(FIX) / (name + (".json" if kind == "json" else ".xml"))).read_text()
        return json.loads(body) if kind == "json" else body
    if not UA:
        sys.exit("Set SEC_USER_AGENT to your name and email, e.g. 'James T james@example.com'.")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8", "replace")
    time.sleep(0.15)  # stay well under the SEC's 10 requests a second
    return json.loads(body) if kind == "json" else body


def parse_feed(xml):
    """One Atom entry per party; group the Subject and Filed-by entries by accession number."""
    out = {}
    for e in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
        title = html.unescape(re.search(r"<title>(.*?)</title>", e, re.S).group(1)).strip()
        m = re.match(r"(.+?)\s+-\s+(.+?)\s+\((\d{10})\)\s+\((.+?)\)$", title)
        if not m:
            continue
        form, name, cik, role = m.groups()
        if "13D" not in form.upper():
            continue  # never 13G
        acc = re.search(r"accession-number=([\d-]+)", e).group(1)
        link = html.unescape(re.search(r'<link[^>]*href="([^"]+)"', e).group(1))
        updated = re.search(r"<updated>(.*?)</updated>", e).group(1)
        f = out.setdefault(acc, {"acc": acc, "form": form.strip(), "link": link, "filed": updated, "subject": None, "subject_cik": None, "filers": []})
        if role.lower().startswith("subject"):
            f["subject"], f["subject_cik"] = name.strip(), cik
        else:
            f["filers"].append(name.strip())
    return [f for f in out.values() if f["subject"]]


def details(f):
    """What the filing says: stake, purpose, funding, reporting persons. Best effort."""
    try:
        folder = f["link"].rsplit("/", 1)[0]
        idx = get(folder + "/index.json", "json")
        names = [i["name"] for i in idx["directory"]["item"]]
        doc = next((n for n in names if n.lower() == "primary_doc.xml"), None) or next((n for n in names if n.lower().endswith(".txt")), None) \
            or next((n for n in names if n.lower().endswith((".htm", ".html")) and "index" not in n.lower()), None)
        if not doc:
            return
        r = filing_text.read(get(folder + "/" + doc), ";".join(f["filers"]))
        if r["pct_class"]:
            f["pct"] = r["pct_class"]
        f.update(purpose=r["purpose"][:400], intent=r["intent"], funds=r["funds"], persons=r["persons"],
                 filer_type=r["filer_type"], has_letter=r["has_letter"])
    except Exception as e:  # never let one filing stop the run
        f["detail_error"] = str(e)


def market(f):
    """Size and price action at the filing: market value, 20-day run-up and prior year vs IWM, distance from the high."""
    if FIX or not f.get("ticker"):
        return
    try:
        import yfinance as yf
        px = yf.download([f["ticker"], "IWM"], period="400d", auto_adjust=True, progress=False)["Close"].dropna()
        s, b = px[f["ticker"]], px["IWM"]
        if len(s) < 60:
            return
        f["price"] = float(s.iloc[-1])
        f["below_52w_high"] = float(s.iloc[-1] / s.iloc[-250:].max() - 1)
        f["run_up"] = float((s.iloc[-1] / s.iloc[-21] - 1) - (b.iloc[-1] / b.iloc[-21] - 1))
        if len(s) > 250:
            f["prior_year"] = float((s.iloc[-21] / s.iloc[-250] - 1) - (b.iloc[-21] / b.iloc[-250] - 1))
        sh = get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{f['subject_cik']}/dei/EntityCommonStockSharesOutstanding.json", "json")
        pts = sorted((x["end"], x["val"]) for u in sh.get("units", {}).values() for x in u if x.get("val"))
        if pts:
            f["mcap"] = f["price"] * float(pts[-1][1])
    except Exception as e:
        f["market_error"] = str(e)


def rate(f):
    """Score the filing against the study's criteria."""
    if not CRIT or "horizons" not in CRIT:
        f["score"], f["pro"], f["con"] = None, [], []
        return
    lead = (f["filers"][0] if f["filers"] else "").upper().strip()
    facts = {"is_activist": bool(f.get("activist")), "filer_type": f.get("filer_type"), "filer_record": CRIT.get("filer_records", {}).get(lead),
             "intent": f.get("intent"), "has_letter": f.get("has_letter"), "pct_class": f.get("pct"), "persons": f.get("persons"),
             "funds": f.get("funds"), "mcap": f.get("mcap"), "run_up": f.get("run_up"), "prior_year": f.get("prior_year"),
             "below_52w_high": f.get("below_52w_high")}
    th = CRIT["thresholds"]
    # The 20-day setup decides what is sent; the one-year score is shown for context.
    f["score"], f["pro"], f["con"] = scoring.score(facts, {**CRIT["horizons"]["trade"], "thresholds": th})
    if "hold" in CRIT["horizons"]:
        f["hold_score"], f["hold_pro"], f["hold_con"] = scoring.score(facts, {**CRIT["horizons"]["hold"], "thresholds": th})


def tickers():
    try:
        data = get("https://www.sec.gov/files/company_tickers.json", "json")
        return {str(v["cik_str"]).zfill(10): v["ticker"] for v in data.values()}
    except Exception:
        return {}


def classify(f, tick):
    f["ticker"] = tick.get(f["subject_cik"], "")
    f["amendment"] = f["form"].upper().endswith("/A")
    who = " ".join(f["filers"])
    f["activist"] = next((a for a in CFG["activists"] if re.search(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", who, re.I)), "")
    f["watched"] = f["ticker"].upper() in {t.upper() for t in CFG.get("watch_tickers", [])}
    if f["amendment"] and not CFG.get("include_amendments", True):
        return False
    return True


def worth_sending(f):
    if f["watched"]:
        return True
    if f.get("score") is None:  # no criteria yet: fall back to activists only, or everything
        return bool(f["activist"]) or not CFG.get("only_flagged")
    return f["score"] >= CFG.get("min_score", 3)


def when(iso):
    try:
        t = datetime.fromisoformat(iso)
        gst = t.astimezone(timezone(timedelta(hours=4)))
        return f"{t:%d %b %H:%M} ET ({gst:%H:%M} GST)"
    except ValueError:
        return iso


INTENT_WORDS = {"control": "wants to buy the company", "board": "wants board seats", "sale": "is pushing for a sale or break-up",
                "engage": "says the shares are undervalued and wants changes", "passive": "says it's an investment only", "unknown": ""}


def money(x):
    return f"${x / 1e9:.1f}bn" if x >= 1e9 else f"${x / 1e6:.0f}m"


def message(f):
    kind = "13D/A amendment" if f["amendment"] else "NEW 13D"
    who = ", ".join(f["filers"][:2]) or "Unknown filer"
    head = f"<b>{kind}</b>" + (f" · 20-DAY SETUP {f['score']:+d}" if f.get("score") is not None else "") + (" · ON YOUR WATCHLIST" if f["watched"] else "")
    lines = [head, f"<b>{html.escape(f['subject'])}</b>" + (f" ({f['ticker']})" if f["ticker"] else "")]
    # The story in one line: who, how much, what they want, and where the stock is.
    story = html.escape(who) + (f" ({html.escape(f['activist'])})" if f["activist"] and f["activist"].lower() not in who.lower() else "")
    if "pct" in f:
        story += f" owns {f['pct']:g}%"
    if INTENT_WORDS.get(f.get("intent") or ""):
        story += " and " + INTENT_WORDS[f["intent"]]
    bits = []
    if f.get("mcap"):
        bits.append(f"worth {money(f['mcap'])}")
    if f.get("below_52w_high") is not None:
        bits.append(f"{abs(f['below_52w_high']):.0%} below its 52-week high" if f["below_52w_high"] < -0.02 else "at its 52-week high")
    if f.get("run_up") is not None:
        bits.append(f"{f['run_up']:+.0%} vs small caps in the last 20 days")
    lines.append(story + "." + (" Stock " + ", ".join(bits) + "." if bits else ""))
    if f.get("pro"):
        lines.append("<b>For:</b> " + "; ".join(html.escape(c) for c in f["pro"]))
    if f.get("con"):
        lines.append("<b>Against:</b> " + "; ".join(html.escape(c) for c in f["con"]))
    sc = f.get("score")
    if sc is not None:
        key = str(min(sc, 5)) if sc > 0 else str(max(sc, -2))
        br = CRIT["horizons"]["trade"].get("base_rates", {}).get(key)
        if br and br.get("n") and br.get("mean") is not None:
            lines.append(f"<b>History:</b> {br['n']} past filings scoring {'≥' + key if sc > 0 else key}: "
                         f"{br['mean']:+.1%} vs the market over the next 20 days; {br['hit']:.0%} rose.")
    if f.get("hold_score") is not None:
        hk = str(min(f["hold_score"], 5)) if f["hold_score"] > 0 else str(max(f["hold_score"], -3))
        hb = CRIT["horizons"]["hold"].get("base_rates", {}).get(hk)
        if hb and hb.get("mean") is not None:
            lines.append(f"<b>One-year score {f['hold_score']:+d}:</b> past filings like it {hb['mean']:+.0%} vs Russell 2000, {hb['hit']:.0%} beat it.")
    if f.get("purpose"):
        lines.append("<i>Item 4:</i> " + html.escape(f["purpose"][:240]) + ("…" if len(f["purpose"]) > 240 else ""))
    lines.append(f"Filed {when(f['filed'])} · {f['link']}")
    return "\n".join(lines)


def telegram(text):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (tok and chat) or FIX:
        return False
    data = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": "true"}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data, timeout=20).read()
    return True


def main():
    seen = set(json.loads(STATE.read_text())) if STATE.exists() else set()
    first_run = not seen
    filings = {}
    for q in FORM_QUERIES:
        for f in parse_feed(get(FEED.format(t=urllib.parse.quote(q)))):
            filings[f["acc"]] = f
    new = [f for a, f in sorted(filings.items(), key=lambda kv: kv[1]["filed"]) if a not in seen]
    if first_run:
        # Don't flood on day one: mark what's already in the feed as seen.
        seen |= set(filings)
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps(sorted(seen)))
        note = f"13D watcher is live. {len(filings)} filings already in EDGAR's feed marked as seen; new ones will be flagged from now on."
        print(note)
        telegram(note)
        return
    tick = tickers() if new else {}
    flagged = 0
    write_header = not LOG.exists()
    with LOG.open("a", newline="") as fh:
        w = csv.writer(fh)
        if write_header:
            w.writerow(["filed", "form", "filers", "subject", "ticker", "pct", "activist", "watched", "link", "intent", "score", "for", "against", "sent"])
        for f in new:
            seen.add(f["acc"])
            if not classify(f, tick):
                continue
            details(f)
            market(f)
            rate(f)
            send = worth_sending(f)
            msg = message(f)
            print(("SEND " if send else "skip ") + re.sub(r"<[^>]+>", "", msg), end="\n\n")
            if send:
                telegram(msg)
                flagged += 1
            w.writerow([f["filed"], f["form"], "; ".join(f["filers"]), f["subject"], f["ticker"], f.get("pct", ""), f["activist"], f["watched"], f["link"],
                        f.get("intent", ""), f.get("score", ""), "; ".join(f.get("pro", [])), "; ".join(f.get("con", [])), send])
    STATE.write_text(json.dumps(sorted(seen)[-5000:]))
    print(f"checked {len(filings)} filings in feed · {len(new)} new · {flagged} flagged")


if __name__ == "__main__":
    main()
