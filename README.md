# Stock Saving Calculator

Web-based platform for recording stock holdings, forecasting portfolio growth,
and estimating a retirement timeline. Constitution: `.claude/rules/constitution.md` v1.2.0.

## Status

**v0.1.0 — library-only (this release).** The user-facing web application lands
in subsequent milestones; see `doc/design/` for the decomposition. Sub-project #1
delivers the Django + `uv` scaffold and the pure-math `pkg/` domain library. No
authentication, no persistence, no portfolio UI yet. A `/healthz` endpoint exists.

## Prerequisites

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) (dependency manager)
- Docker + docker-compose (for local Postgres)

## Quick start (dev)

```bash
cp .env.example .env      # fill in POSTGRES_* values
uv sync
docker compose up db      # start postgres
uv run python manage.py migrate
uv run python manage.py runserver
curl http://localhost:8000/healthz
# → {"status":"ok","db":"ok"}
```

## Running tests

```bash
uv run pytest                   # full suite
bash scripts/coverage_gate.sh   # >=85% total, >=90% patch
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pip-audit --strict
```

## Layout

- `pkg/finance/` — `Money` value object (`Decimal` + ISO-4217, frozen, quantized).
- `pkg/forecast/` — pure compounding, annuity, retirement, and dividend math.
- `config/` — Django project with split settings (`dev`, `test`, `prod`).
- `apps/health/` — `/healthz` endpoint.
- `tests/` — mirrors source layout; `tests/architecture/` enforces import purity.

## License

MIT. See `LICENSE`.
