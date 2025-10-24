# Metrics

All metrics share the labels `service` and `env`.

## Counters

- `aiogram_updates_total{update_type}` – count of processed updates.
- `aiogram_errors_total{update_type,error_type}` – exceptions raised by handlers.

## Histograms

All histograms use buckets `[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]`.

- `aiogram_update_latency_seconds{update_type}` – time to process an update end-to-end.
- `aiogram_handler_duration_seconds{update_type,handler}` – handler execution time (enabled when `enable_detailed=True`).
- `aiogram_custom_duration_seconds{name,feature,phase,route}` – durations recorded by `@track`.

`handlers_total::{handler}` fields in Redis aggregates and the `aiogram_handler_duration_seconds` histogram are populated only when `TelemetryConfig.enable_detailed` is set to `True`.

Example scrape:

```
aiogram_updates_total{service="memorize-bot",env="prod",update_type="message"} 42
aiogram_update_latency_seconds_bucket{service="memorize-bot",env="prod",update_type="message",le="0.1"} 40
aiogram_errors_total{service="memorize-bot",env="prod",update_type="callback_query",error_type="KeyError"} 2
```
