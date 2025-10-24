# Basic Bot Example

This example shows how to integrate `aiogram-telemetry` with a minimal aiogram 3 bot.

## Setup

1. Copy `.env.example` to `.env` and set `BOT_TOKEN`.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install -e ../..  # install aiogram-telemetry locally
   ```
3. Start Redis (and optionally Postgres):
   ```bash
   docker compose up -d redis
   ```
4. Run the bot:
   ```bash
   python bot.py
   ```
5. Scrape metrics from `http://localhost:9102/metrics`.
