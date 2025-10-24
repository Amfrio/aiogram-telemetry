# Quickstart

1. Install dependencies:
   ```bash
   pip install aiogram-telemetry
   ```
2. Start Redis (and optionally Postgres) locally or via Docker Compose.
3. Create a `TelemetryConfig` and call `setup_telemetry` with your `Dispatcher`.
4. Scrape Prometheus metrics from `http://<host>:9102/metrics`.
5. Inspect Redis keys like `metr:v1:agg:hour:2025102409` for aggregates.
