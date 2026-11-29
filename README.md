# AirAlly

AirAlly turns live air-quality and weather data into a personalised, quantified daily plan for a household or a community, and explains in plain numbers what each choice actually changes.

The engine computes. The language model explains. The model never invents a number: it writes `[[fact:window.exercise.start]]` and the server fills the slot from tested code.

Live URL: deploy with `scripts/deploy.sh` (Cloud Run, `asia-south1`). The script prints the URL only after `scripts/live_check.py` passes. Demo script: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Problem → features

| Problem-statement clause | Feature | Where it lives |
|---|---|---|
| GenAI-powered assistant | Gemini structured narrative, tool-grounded chat, rule fallback | `backend/src/airally/ai/` |
| helps families | Household profile and per-member cards | `domain/household.py`, household section |
| helps communities | One-page community brief and print stylesheet | `services/community_service` path `services/community.py` |
| navigate severe winter smog | Smog-trap index and 48-hour best/avoid windows | `domain/stagnation.py`, `domain/windows.py` |
| urban air pollution | PM2.5, PM10, NO₂, O₃, NAQI or US AQI | `providers/open_meteo.py` |
| low-emission daily routines | Hour blocks for commute, exercise, ventilation | `domain/routine.py` |
| indoor air quality hacks | Indoor lab: purifier sizing and ventilation | `domain/indoor.py` |
| sustainable alternatives | Action catalogue filtered by city and lifestyle | `knowledge/actions.yaml` |
| direct impact of choices | Before/after ranges, assumptions, confidence | `domain/impact.py` |

## How it works

1. The browser keeps the household profile in `localStorage`. No accounts.
2. `GET /api/v1/air` returns the current index, smog-trap risk, and 48-hour series. No model call.
3. `POST /api/v1/plan` rounds coordinates, fetches air and weather, and runs the deterministic engine.
4. One Gemini call writes a narrative of slots. A verifier checks the schema, action ids, and stray numbers.
5. If Gemini fails, the same schema is filled by rules. The badge says which one ran.
6. Chat may call four pure tools. The tools compute. The model only phrases the result.

```mermaid
flowchart LR
  UI[React UI] --> API[FastAPI]
  API --> SVC[Services]
  SVC --> DOM[Domain engine]
  SVC --> AI[Advisor]
  DOM --> KB[YAML knowledge]
  SVC --> OM[Open-Meteo]
  AI --> GEM[Gemini]
```

## Evaluation evidence

See [docs/EVALUATION_MAP.md](docs/EVALUATION_MAP.md). Short version: layered packages, `mypy --strict`, ruff, Hypothesis properties, contract tests, security headers, slot verifier, English and Hindi, axe checks, and a non-root container.

## Quick start

Works with no API key. The narrative then comes from the built-in rules.

```bash
cd backend && uv sync --group dev && uv run uvicorn airally.main:app --host 127.0.0.1 --port 8000
cd frontend && npm ci && npm run dev
```

Open `http://127.0.0.1:5173` and press **Quick start**. Docker: `docker compose up --build` (fake providers, port 8080).

## Stack

Python 3.12, FastAPI, Pydantic v2, httpx, uv. React 18, TypeScript strict, Vite, plain CSS. Open-Meteo for air, weather, and geocoding. Gemini behind `ai/gemini.py` only. One container.

## Quality gates

`make test` runs pytest (backend coverage gate 90%) and Vitest (frontend line gate 80%). `make lint` runs ruff, mypy, tsc, and eslint with jsx-a11y.

## Accessibility and security

[docs/ACCESSIBILITY.md](docs/ACCESSIBILITY.md) and [docs/SECURITY.md](docs/SECURITY.md). Skip link, labels, text-plus-icon AQI, chart table alternative, reduced motion, high contrast, no `dangerouslySetInnerHTML`.

## Data and limits

Open-Meteo serves CAMS model estimates, not ground monitors. The smog-trap score is a documented heuristic. Emission factors are DESNZ/DEFRA 2025 UK factors used as a labelled proxy outside the UK. This is precautionary public-health guidance, not a diagnosis. Emergency care in India: 112.

## Licence

MIT. See [LICENSE](LICENSE).
