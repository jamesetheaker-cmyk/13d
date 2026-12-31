"""Reads what a Schedule 13D says: stake size, stated purpose, who filed, how it's funded.

Shared by the historical study (enrich.py) and the live watcher, so both judge a filing the same way.
Works on the full submission text (old HTML/text filings) and on the XML filings used since Dec 2024.
"""
import html
import re

INTENTS = {
    # Ordered from most to least forceful. A filing gets every tag it matches; "strongest" picks the first.
    "control": r"acquire (?:all|the remaining|control)|take (?:the company|the issuer|it) private|going[- ]private|tender offer|"
               r"proposal to acquire|non-binding (?:proposal|indication)|offer to (?:purchase|acquire)|merger proposal",
    "board": r"nominat\w+|board representation|board seats?|director candidates?|proxy (?:contest|solicitation)|solicit proxies|"
             r"special meeting|reconstitut\w+ the board|replace (?:the )?(?:board|directors)|cooperation agreement",
    "sale": r"strategic alternatives|sale of the (?:company|issuer)|sell the (?:company|issuer)|explore a sale|"
            r"strategic review|spin[- ]?off|separation of|divest\w*|business combination",
    "engage": r"undervalued|discussions? with (?:the )?(?:management|board)|engag\w+ (?:with|in discussions)|capital allocation|"
              r"return (?:of )?capital|share repurchase|buyback|operational improvements|cost (?:cuts|reductions)|"
              r"letter to the board|governance",
}
INTENT_RX = {k: re.compile(v, re.I) for k, v in INTENTS.items()}
PASSIVE_RX = re.compile(r"investment purposes?|for investment", re.I)

ORG = re.compile(r"\b(LLC|L\.?L\.?C|LP|L\.P\.|FUND|CAPITAL|PARTNERS|MANAGEMENT|ADVISORS?|ADVISERS?|INVESTMENTS?|ASSET|"
                 r"OPPORTUNIT\w*|MASTER|TRUST|LTD|LIMITED|HOLDINGS?|GROUP|INC|CORP\w*|COMPANY|CO\b|AG|SA|PLC|BANK|FOUNDATION)\b", re.I)
CORP = re.compile(r"\b(INC|CORP\w*|COMPANY|PLC|AG|SA|N\.V\.|LTD)\b", re.I)
FUNDISH = re.compile(r"\b(FUND|CAPITAL|PARTNERS|MANAGEMENT|ADVISORS?|ADVISERS?|INVESTMENTS?|ASSET|MASTER|OPPORTUNIT\w*|LP|L\.P\.|LLC)\b", re.I)


def plain(raw):
    """Text of a filing with tags and entities removed."""
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t).replace("\xa0", " ")
    return re.sub(r"[ \t\r\f\v]+", " ", t)


def percent_of_class(raw, text):
    xs = [float(p) for p in re.findall(r"<(?:\w+:)?percentOfClass[^>]*>\s*([\d.]+)\s*<", raw)]
    if not xs:
        for m in re.finditer(r"PERCENT\s+OF\s+CLASS\s+REPRESENTED\s+BY\s+AMOUNT\s+IN\s+ROW", text, re.I):
            n = re.search(r"(\d{1,2}(?:\.\d+)?|100(?:\.0+)?)\s*%", text[m.end(): m.end() + 400])
            if n:
                xs.append(float(n.group(1)))
    xs = [x for x in xs if 0 < x <= 100]
    return max(xs) if xs else None  # the group's aggregate is the largest cover-page figure


def purpose(raw, text):
    m = re.search(r"<(?:\w+:)?(?:transactionPurpose|purposeOfTransaction)[^>]*>(.*?)</", raw, re.S)
    if m:
        return re.sub(r"\s+", " ", plain(m.group(1))).strip()[:6000]
    for m in re.finditer(r"item\s*4\s*[\.\-–—:]*\s*(?:\(?[a-z]\)?\s*)?purpose\s+of\s+(?:the\s+)?transaction\s*\.?(.*?)item\s*5\s*[\.\-–—:]",
                         text, re.I | re.S):
        body = re.sub(r"\s+", " ", m.group(1)).strip()
        if len(body) > 40:
            return body[:6000]
    return ""


def source_of_funds(text):
    m = re.search(r"SOURCE\s+OF\s+FUNDS[^\n]{0,80}?\b(WC|PF|OO|AF|BK|SC)\b", text, re.I)
    return m.group(1).upper() if m else ""


def reporting_persons(text):
    return len(re.findall(r"NAMES?\s+OF\s+REPORTING\s+PERSONS?", text, re.I))


def filer_type(names):
    names = [n for n in (names or "").split(";") if n.strip()]
    if not names:
        return "unknown"
    if any(FUNDISH.search(n) for n in names):
        return "fund"
    if any(CORP.search(n) for n in names):
        return "company"
    if not any(ORG.search(n) for n in names):
        return "individual"
    return "other"


def intents(purpose_text):
    tags = [k for k, rx in INTENT_RX.items() if rx.search(purpose_text or "")]
    if not tags:
        tags = ["passive"] if PASSIVE_RX.search(purpose_text or "") or purpose_text else ["unknown"]
    return tags


def read(raw, filer_names=""):
    """Everything the scoring uses from one filing."""
    text = plain(raw)
    p = purpose(raw, text)
    tags = intents(p)
    return {
        "pct_class": percent_of_class(raw, text),
        "purpose": p[:600],
        "intents": ";".join(tags),
        "intent": tags[0],
        "funds": source_of_funds(text),
        "persons": reporting_persons(text),
        "filer_type": filer_type(filer_names),
        "has_letter": bool(re.search(r"letter to (?:the )?board|exhibit\s*99\.?\d*\s*[-–:]?\s*letter", text, re.I)),
    }
