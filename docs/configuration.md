# Configuration

`TelemetryConfig` loads from environment variables prefixed with `TELEM_`. Key fields:

| Field | Description | Default |
| --- | --- | --- |
| `service_name` | Service identifier used in labels. | `bot` |
| `environment` | Environment label (`dev`, `staging`, `prod`, ...). | `dev` |
| `redis_dsn` | Redis connection string. | `redis://localhost:6379/0` |
| `retention_hours` | TTL (hours) for hourly aggregates. | `720` |
| `retention_days` | TTL (days) for daily aggregates. | `365` |
| `sampling_rate` | Float in `[0, 1]` controlling telemetry sampling. | `1.0` |
| `anonymize` | Reserved flag for future anonymization. | `False` |
| `enable_detailed` | Enable handler-level histograms. | `False` |
| `raise_on_errors` | Propagate internal errors. | `False` |
| `enable_prometheus` | Launch Prometheus exporter. | `True` |
| `prometheus_host` | Exporter host. | `0.0.0.0` |
| `prometheus_port` | Exporter port. | `9102` |
| `prometheus_path` | Metrics path. | `/metrics` |
| `enable_postgres` | Toggle Postgres writer. | `False` |
| `postgres_dsn` | Async SQLAlchemy DSN. | `None` |
| `postgres_schema` | Schema for tables (documented in `docs/postgres.md`). | `public` |
| `postgres_pool_size` | Engine pool size. | `10` |
| `postgres_max_overflow` | Engine overflow. | `10` |
| `postgres_echo` | Enable SQL echo. | `False` |
| `postgres_auto_create` | Auto-create tables (dev only). | `False` |

Environment example:

```
TELEM_SERVICE_NAME=memorize-bot
TELEM_ENVIRONMENT=prod
TELEM_REDIS_DSN=redis://redis:6379/0
TELEM_ENABLE_PROMETHEUS=true
```
