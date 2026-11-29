# ADR 0006 — Number slots

Context: a fluent model will invent a plausible AQI.

Decision: computed values appear only as `[[fact:path]]` slots. Unknown slots and stray multi-digit numbers are rejected. One repair, then rules.

Consequences: every number on the plan was produced by tested code.
