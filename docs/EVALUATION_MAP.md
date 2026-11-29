# Evaluation map

| Criterion | Evidence |
|---|---|
| Code quality | `api / services / domain / providers / ai`, `mypy --strict`, ruff, tsc strict, eslint jsx-a11y, ADRs, `scripts/check_shape.py`, `frontend/src/api/generated.ts` from the response models |
| Problem alignment | README traceability table, About section, features for family, community, routine, indoor lab, impact |
| Security | `docs/SECURITY.md`, extra=forbid models, security-header tests, guardrails, non-root image, no PII store |
| Efficiency | TTL caches, single-flight test, one successful model call per plan, gzip, no web fonts |
| Testing | pytest coverage gate 90%, Hypothesis properties, respx contracts, Vitest gate 80%, named tests from the plan |
| Accessibility | Skip link, labels, text plus icon, chart table, lang switch, reduced motion, high-contrast theme, axe in unit tests |
