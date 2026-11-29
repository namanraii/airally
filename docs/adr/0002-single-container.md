# ADR 0002 — Single container

Context: reviewers need one URL and no CORS puzzle.

Decision: Vite builds static files. FastAPI serves them from the same image.

Consequences: one Dockerfile, portable to Cloud Run, Render, or Fly.
