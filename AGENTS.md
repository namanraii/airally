# Rules for any AI agent working in this repo

- Architecture is in ARCHITECTURE.md. Respect the layering: api → services → domain/providers/ai.
- Never let the LLM produce computed numbers; use [[fact:...]] slots.
- Never add dependencies without a reason noted in the PR description.
- Every new function: type hints, docstring explaining why, and a test.
- Keep files under about 250 lines and functions under about 40 lines. No TODOs, no commented-out code, no print.
- Run `make lint test` before declaring a task done. Do not skip or weaken tests.
- Accessibility is a requirement: labels, keyboard support, no colour-only meaning, axe clean.
- Never put secrets in code or fixtures. Use env vars and .env.example.
- Every numeric constant lives in YAML with a source field.
