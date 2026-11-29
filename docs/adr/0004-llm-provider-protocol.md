# ADR 0004 — LLM provider protocol

Context: Gemini SDK shapes change.

Decision: `LLMClient` is the only interface. `ai/gemini.py` is the only importer of `google-genai`. The model id comes from `GEMINI_MODEL`.

Consequences: tests use `FakeLLM`. Production without a key uses the rule narrative.
