# Postgres (Optional)

Enable Postgres support by installing the `postgres` extra and setting `TelemetryConfig(enable_postgres=True, postgres_dsn=...)`.

## Models

The package ships SQLAlchemy metadata in `aiogram_telemetry.storage.models`:

- `TelemetryEvent` – sampled events with latency, error type, and attributes (stored as JSONB).
- `TelemetryAggregateHourly` – JSONB payloads for hourly rollups.

Use `TelemetryConfig.postgres_schema` to place tables in a custom schema.

## Alembic Integration

Include telemetry metadata in your Alembic `env.py`:

```python
from aiogram_telemetry.storage.models import TelemetryBase

target_metadata = (AppBase.metadata, TelemetryBase.metadata)
```

Set `include_schemas=True` and ensure `version_table_schema="public"` (or your schema of choice). Run migrations as usual.

> **Note:** `postgres_auto_create=True` is intended for development only. Production deployments should rely on migrations.
