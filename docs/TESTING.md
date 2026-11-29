# Testing

- Unit and property: `cd backend && uv run pytest tests/unit tests/property`
- API integration: `uv run pytest tests/integration`
- Open-Meteo contracts (respx, offline): `uv run pytest tests/contract`
- Narrative evals on the fake model: `uv run pytest tests/evals`
- Frontend: `cd frontend && npm test`
- All: `make test`

Coverage gates: backend 90% (branch coverage in pytest-cov), frontend 80% lines. Hypothesis properties live in `tests/property/test_properties.py`.
