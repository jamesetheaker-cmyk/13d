# 13D tools

- `watcher/`: checks SEC EDGAR every 15 minutes for new Schedule 13D filings and sends each to Telegram. Settings in `watcher/config.json`.
- `study/`: event study of share-price reactions around original 13Ds, 2014 onwards, and the effect of the Feb/05/2024 five-business-day deadline. Run from **Actions → Run the 13D price study**.

Secrets (Settings → Secrets and variables → Actions): `SEC_USER_AGENT` (your name and email), `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`.

Details in each folder's README.
