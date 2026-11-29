# Security

No accounts, cookies, analytics, or third-party trackers. The profile stays in the browser. The server sees coordinates rounded to about a kilometre and boolean flags for one request. Logs record request id, path, status, and latency. They do not record coordinates, the profile, or chat text (`core/logging.py`, `test_secrets_not_in_logs`).

| Threat | Control | Where | Test |
|---|---|---|---|
| Injection in the profile | No free-text profile field, `extra=forbid` | `services/contracts.py` | `test_extra_fields_forbidden` |
| Prompt injection | Keyword screen before any model call | `ai/guardrails.py` | `test_guardrail_injection_refused` |
| Invented numbers | Slots and stray-digit rejection | `ai/slots.py` | `test_slots_stray_digits_flagged` |
| Oversized body | 16 KB cap | `main.py` | `test_request_size_limit` |
| Abuse of model routes | Token bucket, 429, Retry-After | `core/rate_limit.py` | `test_rate_limit_returns_429_with_retry_after` |
| Clickjacking and sniffing | CSP without unsafe-inline, nosniff, frame deny | `core/security_headers.py` | `test_security_headers_present_on_all_routes` |
| Secret in the repo | `.env` ignored, `.env.example` only | `.gitignore` | review |
| Container root | Non-root uid 10001 | `Dockerfile` | image inspect |
| Leaked stack traces | One error envelope | `api/errors.py` | `test_error_envelope_never_leaks_internals` |
| Predicate injection | Whitelist interpreter, no eval | `knowledge/predicates.py` | `test_predicates_no_eval` |

OWASP: broken access control is reduced by having no accounts and no admin routes. Injection is covered above. Security misconfiguration is the header middleware. Vulnerable components are pinned via uv and npm lockfiles. Logging failures are the allow-listed formatter.

LLM risks: no network tools, four pure functions, bounded tokens, circuit breaker, emergency screen that skips the model and points to 112 in India.
