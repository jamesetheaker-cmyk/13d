#!/usr/bin/env python3
"""Flags new Schedule 13D filings on SEC EDGAR and sends them to Telegram.

Run:  python3 watch.py          (Python 3.9+, no installs)
Env:  SEC_USER_AGENT   "Your Name your@email.com"  (the SEC requires a contact)
      TELEGRAM_TOKEN, TELEGRAM_CHAT_ID             (optional: without them it only prints)
"""
import csv, html, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "config.json").read_text())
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
    """Best effort: percent of class and stated purpose from the XML primary document."""
    try:
        folder = f["link"].rsplit("/", 1)[0]
        idx = get(folder + "/index.json", "json")
        names = [i["name"] for i in idx["directory"]["item"]]
        doc = next((n for n in names if n.lower() == "primary_doc.xml"), None) or next((n for n in names if n.lower().endswith(".xml")), None)
        if not doc:
            return
        x = get(folder + "/" + doc)
        pcts = [float(p) for p in re.findall(r"<(?:\w+:)?percentOfClass[^>]*>\s*([\d.]+)\s*<", x)]
        if pcts:
            f["pct"] = max(pcts)
        m = re.search(r"<(?:\w+:)?(?:transactionPurpose|purposeOfTransaction)[^>]*>(.*?)</", x, re.S)
        if m:
            f["purpose"] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()[:400]
    except Exception as e:  # never let one filing stop the run
        f["detail_error"] = str(e)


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
    if CFG.get("only_flagged") and not (f["activist"] or f["watched"]):
        return False
    return True


def when(iso):
    try:
        t = datetime.fromisoformat(iso)
        gst = t.astimezone(timezone(timedelta(hours=4)))
        return f"{t:%d %b %H:%M} ET ({gst:%H:%M} GST)"
    except ValueError:
        return iso


def message(f):
    kind = "13D/A amendment" if f["amendment"] else "NEW 13D"
    tags = [t for t in (f"ACTIVIST: {f['activist']}" if f["activist"] else "", "ON YOUR WATCHLIST" if f["watched"] else "") if t]
    who = ", ".join(f["filers"][:3]) or "Unknown filer"
    lines = [f"<b>{kind}</b>" + (" · " + " · ".join(tags) if tags else ""),
             f"{html.escape(who)} → <b>{html.escape(f['subject'])}</b>" + (f" ({f['ticker']})" if f["ticker"] else ""),
             (f"{f['pct']:g}% of class · " if "pct" in f else "") + f"filed {when(f['filed'])}"]
    if f.get("purpose"):
        lines.append("Purpose: " + html.escape(f["purpose"][:280]))
    lines.append(f["link"])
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
            w.writerow(["filed", "form", "filers", "subject", "ticker", "pct", "activist", "watched", "link"])
        for f in new:
            seen.add(f["acc"])
            if not classify(f, tick):
                continue
            details(f)
            msg = message(f)
            print(re.sub(r"<[^>]+>", "", msg), end="\n\n")
            telegram(msg)
            w.writerow([f["filed"], f["form"], "; ".join(f["filers"]), f["subject"], f["ticker"], f.get("pct", ""), f["activist"], f["watched"], f["link"]])
            flagged += 1
    STATE.write_text(json.dumps(sorted(seen)[-5000:]))
    print(f"checked {len(filings)} filings in feed · {len(new)} new · {flagged} flagged")


if __name__ == "__main__":
    main()
