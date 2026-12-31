# 13D watcher

Checks SEC EDGAR every 15 minutes for new Schedule 13D filings (5%+ stakes by holders who may seek to influence the company) and sends each one to Telegram:

```
NEW 13D · ACTIVIST: Pershing Square
Pershing Square Capital Management, L.P. → ACME DEVICES INC (ACME)
7.2% of class · filed 30 Dec 16:05 ET (01:05 GST)
Purpose: The Reporting Persons believe the shares are undervalued…
https://www.sec.gov/Archives/edgar/data/…
```

- Flags known activists by name, and any filing on a ticker in your watchlist.
- Reads stake size and stated purpose from the XML filing where present (filings since Dec 18, 2024).
- Amendments (13D/A) are labelled separately; switch them off in `config.json`.
- Every flagged filing is also logged to `filings.csv`.
- Ignores 13G (passive holders).
- First run sends no alerts: it marks what's already in EDGAR's feed as seen, then flags new ones.

## Set up (about 10 minutes)

1. **Telegram bot.** In Telegram, message **@BotFather** → `/newbot` → copy the token. Send your new bot any message, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
2. **GitHub repository.** New repository `13d-watcher`, **Public** (scheduled runs are free and unlimited on public repositories; a private one would use up the free 2,000 minutes a month at this schedule). Upload these files. If the hidden `.github` folder doesn't upload, create `.github/workflows/watch.yml` with **Add file → Create new file** and paste its contents.
3. **Secrets.** **Settings → Secrets and variables → Actions → New repository secret**, three times:
   - `SEC_USER_AGENT`: your name and email, e.g. `James T james@example.com` (the SEC requires a contact on automated requests)
   - `TELEGRAM_TOKEN`
   - `TELEGRAM_CHAT_ID`
4. **Start it.** **Actions → Flag new 13D filings → Run workflow.** Telegram says the watcher is live. From then on it runs every 15 minutes.

GitHub's schedule can lag 5–15 minutes at busy times. For tighter timing, run it on your own server every 2 minutes:
`*/2 * * * * cd /opt/13d && SEC_USER_AGENT="…" TELEGRAM_TOKEN="…" TELEGRAM_CHAT_ID="…" python3 watch.py >> watch.log 2>&1`

## Settings (`config.json`)

- `include_amendments`: `false` to ignore 13D/A.
- `only_flagged`: `true` to send only filings by a listed activist or on a watched ticker.
- `watch_tickers`: tickers you hold or follow.
- `activists`: names matched as whole words against the filer.

## Test

`python3 tests/test_watch.py` runs the watcher against saved EDGAR responses.
