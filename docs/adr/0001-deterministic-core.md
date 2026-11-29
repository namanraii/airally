# ADR 0001 — Deterministic core

Context: air-quality numbers must be testable and stable.

Decision: AQI, doses, indoor concentrations, windows, and rankings are pure functions. The model never computes them.

Consequences: Hypothesis tests cover the maths. A model outage still returns a full plan.
