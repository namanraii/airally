# Efficiency

| Technique | Where |
|---|---|
| Shared httpx client, parallel air and weather | `core/http.py`, `services/runtime.py` |
| TTL caches and single-flight | `core/cache.py`, test with 50 waiters |
| One successful model call per plan | `ai/advisor.py` |
| Rounded coordinate cache keys | `core/privacy.py` |
| Gzip | `GZipMiddleware` |
| No web fonts, system stack | `base.css` |
| Chat and the lab call the API only after an explicit action | `App.tsx` |

Measured on this machine during the build: backend unit tests finish in a few seconds offline. A plan against the fake providers returns without a network call. Fill the cold-start and p50 rows after the first Cloud Run deploy using `scripts/live_check.py`.
