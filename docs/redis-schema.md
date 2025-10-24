# Redis Schema

Aggregates are stored using two key families:

- Hourly: `metr:v1:agg:hour:{YYYYMMDDHH}`
- Daily: `metr:v1:agg:day:{YYYYMMDD}`

Each key is a hash with fields like:

- `updates_total::{update_type}`
- `errors_total::{error_type}::{update_type}`
- `handlers_total::{handler}` (emitted when `enable_detailed=True`)

Example entries:

```
Key: metr:v1:agg:hour:2025102409
  updates_total::message = 123
  errors_total::ValueError::message = 3
  handlers_total::greet_handler = 45
```

TTL is applied on each write:

- Hourly keys: `retention_hours * 3600` seconds
- Daily keys: `retention_days * 86400` seconds
