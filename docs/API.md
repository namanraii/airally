# API

Base path `/api/v1`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness |
| GET | `/ready` | Knowledge base loaded |
| GET | `/locations/search?q=` | City search |
| GET | `/air?lat=&lon=&scale=&country=` | Snapshot, series, windows |
| POST | `/plan` | Facts, narrative, meta |
| POST | `/simulate/indoor` | Indoor model |
| POST | `/chat` | SSE follow-up |
| POST | `/community-brief` | One-page advisory |

Errors: `{ "error": { "code", "message", "details", "request_id" } }`.
