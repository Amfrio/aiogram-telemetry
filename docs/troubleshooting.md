# Troubleshooting

## Redis is down

Telemetry falls back to logging warnings and continues processing updates. Set `TelemetryConfig.raise_on_errors=True` to fail fast in development environments.

## Prometheus port already in use

Change `prometheus_port` or `prometheus_host` in `TelemetryConfig`.

## No metrics appear

Ensure `sampling_rate` is above `0` (a value of `0` disables all telemetry) and the middleware is attached to the dispatcher before handlers are registered.

## Handler labels look strange

Labels are sanitized to limit cardinality. Override names with `@track("my_name")` when needed.

## Postgres writes missing

Confirm the `postgres` extra is installed and `enable_postgres=True` with a valid DSN. Connection issues are logged as warnings unless `raise_on_errors=True`.

## Sampling confusion

Sampling is applied once at the start of `UpdateTelemetryMiddleware`. When an update is dropped, no Prometheus metrics, Redis aggregates, or Postgres writes are attempted for that update.
