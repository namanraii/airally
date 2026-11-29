# Architecture

Style: functions stay short, modules stay focused, public functions say why they exist. Constants live in YAML with a source. No global mutable state outside the caches.

## Layers

```
api → services → domain
               → providers
               → ai
```

`domain` may use the knowledge package and the standard library. `providers` and `ai` may use `core` and domain models. `providers/fakes.py` may import the fake model because the spec puts `FakeLLM` there. Nothing imports `api` except `main.py`. `tests/unit/test_cache_arch.py` walks the import graph.

## Request

`POST /api/v1/plan` validates a strict profile, rounds coordinates to two decimals, fetches air and weather through a TTL cache with single-flight, runs AQI, smog-trap, windows, ranking, and impact, then asks the advisor for one structured narrative. Slots are resolved in `ai/slots.py`. One repair, then `ai/fallback.py`.

## ADRs

- [docs/adr/0001-deterministic-core.md](docs/adr/0001-deterministic-core.md)
- [docs/adr/0002-single-container.md](docs/adr/0002-single-container.md)
- [docs/adr/0003-no-database.md](docs/adr/0003-no-database.md)
- [docs/adr/0004-llm-provider-protocol.md](docs/adr/0004-llm-provider-protocol.md)
- [docs/adr/0005-plain-css-a11y.md](docs/adr/0005-plain-css-a11y.md)
- [docs/adr/0006-number-slots.md](docs/adr/0006-number-slots.md)
