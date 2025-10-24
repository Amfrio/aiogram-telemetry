# FAQ

**Does telemetry slow down my bot?**
Sampling and asynchronous IO keep overhead minimal. Redis operations run through pipelines, and Prometheus scrapes are read-only.

**How are labels kept under control?**
Values are sanitized and truncated to 80 characters. Custom attributes only allow `feature`, `phase`, and `route`.

**Can I disable Prometheus?**
Yes—set `enable_prometheus=False`.

**Why don't I see `handlers_total` fields or handler histograms?**
Detailed handler metrics are behind `TelemetryConfig.enable_detailed`. Enable it to publish `aiogram_handler_duration_seconds` and the Redis `handlers_total::{handler}` aggregates.

**How do I scrape metrics in Kubernetes?**
Expose the `/metrics` endpoint via a Service and configure a scrape job in your Prometheus operator.

**Is Postgres required?**
No. Install the `postgres` extra and enable it only if you need durable telemetry.
