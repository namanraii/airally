# ADR 0003 — No database

Context: accounts add PII, attack surface, and setup time.

Decision: the profile lives in versioned `localStorage`. The server is stateless aside from TTL caches.

Consequences: nothing to breach, and a fresh instance still answers.
