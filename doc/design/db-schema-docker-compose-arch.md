# Design Doc — Database Schema & Docker Compose Architecture

> **Audience**: coding agents and human contributors scaffolding or extending the Stock
> Saving Calculator. This document captures concrete design decisions derived from the
> discussion that produced `constitution.md` v1.2.0. Read the constitution first; this
> document assumes its principles as context.

---

## 1. Database Schema

### 1.1 Design Principles

1. **Transactions are the single source of truth.** Current holdings are *derived* from the
   ordered sequence of transactions against a portfolio. A `holdings` table exists as a
   materialized cache for query performance, but it MUST be fully rebuildable from the
   transaction ledger alone. If they ever disagree, the ledger wins.

2. **Money is always `Decimal`, never `float`.** Every monetary column is
   `NUMERIC(19, 4)` at the DB level, `decimal.Decimal` at the application level. Any code
   that performs arithmetic on money using `float` is a bug, not a style issue. This rule
   is enforced by lint (pattern check) and code review.

3. **Every monetary value carries a currency.** There is no implicit "default currency" at
   the data layer. Cross-currency display happens at presentation time using stored
   `fx_rates`.

4. **UTC in storage, local at the edge.** All timestamp columns are `TIMESTAMPTZ` and
   stored in UTC. Time-zone formatting belongs to templates and user profile preferences,
   not the database.

5. **Soft delete for user-facing entities.** An `archived_at` column preserves history and
   keeps foreign-key integrity. Hard `ON DELETE CASCADE` is used only for account-level
   deletion (account-closure / GDPR purge).

6. **Forecast runs are auditable.** Every forecast result is persisted with its inputs,
   model version, and timing. This supports Principle VI (observability / reproducibility)
   and lets the UI show "this forecast was computed on X using assumptions Y".

7. **No DB-level ENUMs.** Enum-like columns are `VARCHAR` with application-side
   `choices`. This keeps migrations simple and avoids Django's historical friction with
   Postgres ENUM types.

### 1.2 Entity-Relationship Overview

```mermaid
erDiagram
    User ||--o{ Portfolio : owns
    User ||--o{ ForecastAssumption : saves
    User ||--o{ ForecastRun : triggers
    Portfolio ||--o{ Transaction : contains
    Portfolio ||--o{ Holding : summarizes
    Stock ||--o{ Transaction : referenced_by
    Stock ||--o{ PriceSnapshot : priced_by
    Stock ||--o{ Holding : appears_in
    ForecastAssumption ||--o{ ForecastRun : used_by
```

### 1.3 Tables

All tables have `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`. Mutable tables also have
`updated_at TIMESTAMPTZ NOT NULL DEFAULT now()` maintained by Django `auto_now=True`.

#### `users`
Django's auth user, extended with a 1:1 profile or additional columns on a custom user
model. The fields below are the non-default additions.

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `email` | `CITEXT UNIQUE NOT NULL` | login identifier |
| `password` | `TEXT NOT NULL` | argon2 via Django's `Argon2PasswordHasher` |
| `base_currency` | `VARCHAR(3) NOT NULL DEFAULT 'TWD'` | ISO 4217, display currency |
| `target_retirement_age` | `SMALLINT NULL` | |
| `target_annual_spending` | `NUMERIC(19, 4) NULL` | in `base_currency` |
| `date_joined` | `TIMESTAMPTZ NOT NULL` | |
| `is_active` | `BOOLEAN NOT NULL DEFAULT TRUE` | |

#### `portfolios`
A user's logical grouping of holdings (e.g. "Interactive Brokers", "Cathay TWD account").

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `user_id` | `BIGINT NOT NULL FK → users.id ON DELETE CASCADE` | |
| `name` | `VARCHAR(100) NOT NULL` | |
| `description` | `TEXT` | |
| `archived_at` | `TIMESTAMPTZ NULL` | soft delete |

Indexes: `(user_id, archived_at)` for listing active portfolios.

#### `stocks`
Reference table of tradable instruments. Shared across all users.

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `ticker` | `VARCHAR(20) NOT NULL` | e.g. `AAPL`, `2330.TW` |
| `name` | `VARCHAR(200) NOT NULL` | |
| `currency` | `VARCHAR(3) NOT NULL` | ISO 4217 |
| `exchange` | `VARCHAR(20) NOT NULL` | e.g. `NASDAQ`, `TWSE` |
| `asset_class` | `VARCHAR(20) NOT NULL` | `equity` / `etf` / `bond` / `reit` / `cash` |
| `is_active` | `BOOLEAN NOT NULL DEFAULT TRUE` | |

Constraint: `UNIQUE (ticker, exchange)`.

#### `transactions`
Append-only ledger. Core table of the system.

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `portfolio_id` | `BIGINT NOT NULL FK → portfolios.id ON DELETE RESTRICT` | |
| `stock_id` | `BIGINT NULL FK → stocks.id ON DELETE RESTRICT` | null for cash-only events |
| `type` | `VARCHAR(20) NOT NULL` | `BUY` / `SELL` / `DIVIDEND` / `SPLIT` / `DEPOSIT` / `WITHDRAWAL` / `FEE` |
| `executed_at` | `TIMESTAMPTZ NOT NULL` | |
| `quantity` | `NUMERIC(19, 6) NULL` | shares; null for cash-only |
| `price_per_share` | `NUMERIC(19, 4) NULL` | in `stock.currency`; null for cash-only |
| `amount` | `NUMERIC(19, 4) NULL` | for cash-only entries |
| `currency` | `VARCHAR(3) NOT NULL` | always set |
| `fee` | `NUMERIC(19, 4) NOT NULL DEFAULT 0` | |
| `tax` | `NUMERIC(19, 4) NOT NULL DEFAULT 0` | |
| `notes` | `TEXT` | |

Indexes: `(portfolio_id, executed_at)`, `(stock_id, executed_at)`.

Application-level invariants (enforced in the `pkg/` domain layer and asserted with tests;
Postgres CHECK constraints MAY mirror them where cheap):

- `type IN ('BUY', 'SELL')` ⇒ `quantity > 0 AND price_per_share IS NOT NULL AND stock_id IS NOT NULL`
- `type IN ('DEPOSIT', 'WITHDRAWAL')` ⇒ `amount IS NOT NULL AND stock_id IS NULL`
- `type = 'DIVIDEND'` ⇒ `amount IS NOT NULL AND stock_id IS NOT NULL`
- `type = 'SPLIT'` ⇒ `quantity` expresses the ratio numerator

#### `holdings` (materialized cache)
Derived from `transactions`. Rebuildable by replaying the ledger.

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `portfolio_id` | `BIGINT NOT NULL FK` | |
| `stock_id` | `BIGINT NOT NULL FK` | |
| `shares` | `NUMERIC(19, 6) NOT NULL` | |
| `average_cost` | `NUMERIC(19, 4) NOT NULL` | per share, in `stock.currency` |
| `last_computed_at` | `TIMESTAMPTZ NOT NULL` | |

Constraint: `UNIQUE (portfolio_id, stock_id)`.

Rebuild mechanism:
- Django signal on `Transaction` save/delete recomputes the affected holding row.
- Management command `python manage.py rebuild_holdings [--portfolio-id=N]` replays the
  ledger from scratch, used for disaster recovery and verification.

#### `price_snapshots`
Historical end-of-day prices. Populated by a scheduled ingestion job.

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `stock_id` | `BIGINT NOT NULL FK` | |
| `date` | `DATE NOT NULL` | |
| `close_price` | `NUMERIC(19, 4) NOT NULL` | in `stock.currency` |
| `source` | `VARCHAR(30) NOT NULL` | e.g. `yahoo_finance`, `manual` |

Constraint: `UNIQUE (stock_id, date)`. Index: `(stock_id, date DESC)`.

#### `fx_rates`
Daily FX rates for cross-currency display.

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `from_currency` | `VARCHAR(3) NOT NULL` | |
| `to_currency` | `VARCHAR(3) NOT NULL` | |
| `date` | `DATE NOT NULL` | |
| `rate` | `NUMERIC(19, 8) NOT NULL` | `1 from_currency = rate × to_currency` |
| `source` | `VARCHAR(30) NOT NULL` | |

Constraint: `UNIQUE (from_currency, to_currency, date)`.

#### `forecast_assumptions`
Named scenarios a user saves for later reuse.

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `user_id` | `BIGINT NOT NULL FK ON DELETE CASCADE` | |
| `name` | `VARCHAR(100) NOT NULL` | e.g. "Conservative", "Base case" |
| `annual_return_rate` | `NUMERIC(7, 4) NOT NULL` | 0.0700 = 7% |
| `annual_contribution` | `NUMERIC(19, 4) NOT NULL` | |
| `inflation_rate` | `NUMERIC(7, 4) NOT NULL` | |
| `safe_withdrawal_rate` | `NUMERIC(7, 4) NOT NULL` | e.g. 0.0400 |
| `retirement_age` | `SMALLINT NOT NULL` | |

#### `forecast_runs`
Audit trail of executed forecasts.

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL PK` | |
| `user_id` | `BIGINT NOT NULL FK` | |
| `assumption_id` | `BIGINT NULL FK` | null if ad-hoc inputs |
| `input_hash` | `VARCHAR(64) NOT NULL` | SHA-256 of canonical JSON input |
| `model_version` | `VARCHAR(20) NOT NULL` | e.g. `determ-v1`, `mc-v1` |
| `computed_at` | `TIMESTAMPTZ NOT NULL` | |
| `duration_ms` | `INTEGER NOT NULL` | |
| `result` | `JSONB NOT NULL` | full result payload |

Indexes: `(user_id, computed_at DESC)`, `(input_hash)` for result caching.

### 1.4 Foreign Key Policy

- `ON DELETE CASCADE` — only for data strictly owned by a user (their portfolios,
  assumptions, forecast runs). Used for account closure.
- `ON DELETE RESTRICT` — for reference tables (`stocks`) and audit-critical chains
  (`transactions` referencing `stocks`, `holdings` referencing either). Prevents silent
  data loss.
- `ON DELETE SET NULL` — not used in this schema.

### 1.5 Package & Model Layering

`pkg/` contains pure domain logic with no Django imports:

```python
# pkg/finance/money.py
from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError("Money.amount must be Decimal, got " + type(self.amount).__name__)
```

```python
# pkg/forecast/deterministic.py
from decimal import Decimal
from pkg.finance.money import Money

def project_wealth(
    starting: Money,
    annual_contribution: Money,
    annual_return_rate: Decimal,
    years: int,
) -> list[Money]:
    """Project wealth year-by-year under a constant-return assumption.

    Args:
        starting: Initial portfolio value.
        annual_contribution: Fixed yearly contribution.
        annual_return_rate: e.g. Decimal("0.07") for 7%.
        years: Number of years to project.

    Returns:
        List of end-of-year balances, length == years.

    Raises:
        ValueError: If currencies mismatch or years < 1.
    """
    ...
```

Django models live in app directories (e.g. `app/portfolio/models.py`) and orchestrate I/O.
They convert ORM fields to/from domain value objects at the boundary. Django views and
forms MUST NOT import from `pkg/` and then implement domain logic inline — they call into
`pkg/` functions.

### 1.6 Migration Policy

- Every migration MUST be reversible. A missing `reverse_code` or destructive `RunPython`
  without an inverse blocks merge (Principle VIII / Quality Gates).
- Data migrations go in their own migration file, separate from schema migrations.
- Column renames use Django's `RenameField` + a follow-up migration; never edit previous
  migrations.

---

## 2. Docker Compose Architecture

### 2.1 Topology

```
                        Cloudflare edge
                              │
                         (outbound-only
                          tunnel, mTLS)
                              │
┌─────────────────────────────┴───────────────────────────────┐
│ VPS                                                         │
│                                                             │
│   ┌─────────────┐      edge net       ┌──────────────┐      │
│   │ cloudflared │──────────────────── │    caddy     │      │
│   └─────────────┘                     └──────┬───────┘      │
│                                              │              │
│                                       internal net          │
│                                              │              │
│                               ┌──────────────┴───────┐      │
│                               │         app          │      │
│                               │  (gunicorn+django)   │      │
│                               └──────────┬───────────┘      │
│                                          │                  │
│                                   internal net              │
│                                          │                  │
│                                  ┌───────┴────────┐         │
│                                  │       db       │         │
│                                  │ (postgres 16)  │         │
│                                  └────────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

- `cloudflared` initiates the outbound connection; the VPS opens zero inbound ports.
- `db` is on `internal` only — `cloudflared` has no network path to it.

### 2.2 Services

#### `app` — Django
- **Base image**: `python:3.12-slim`
- **Process**: `gunicorn config.wsgi --workers 3 --bind 0.0.0.0:8000`
- **Environment** (via `.env`):
  - `DATABASE_URL`
  - `SECRET_KEY`
  - `SENTRY_DSN`
  - `DJANGO_SETTINGS_MODULE=config.settings.prod`
  - `ALLOWED_HOSTS`
  - `CSRF_TRUSTED_ORIGINS`
- **Depends on**: `db` (condition: `service_healthy`)
- **Networks**: `internal`
- **Host ports**: none

#### `db` — PostgreSQL
- **Image**: `postgres:16-alpine`
- **Volume**: `pgdata:/var/lib/postgresql/data`
- **Environment**: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- **Healthcheck**: `pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"`
- **Networks**: `internal`
- **Host ports**: none

#### `caddy` — reverse proxy
- **Image**: `caddy:2-alpine`
- **Mounts**: `./Caddyfile:/etc/caddy/Caddyfile:ro`
- **Volume**: `caddy_data:/data`
- **Networks**: `edge`, `internal`
- **Host ports**: none

#### `cloudflared` — tunnel
- **Image**: `cloudflare/cloudflared:latest`
- **Command**: `tunnel --no-autoupdate run`
- **Environment**: `TUNNEL_TOKEN` (from `.env`, never committed)
- **Depends on**: `caddy`
- **Networks**: `edge` only
- **Host ports**: none

### 2.3 Networks

| Network | Members | Purpose |
|---|---|---|
| `edge` | `cloudflared`, `caddy` | Tunnel ingress path only. |
| `internal` | `caddy`, `app`, `db` | Proxy→app and app→DB traffic. |

The separation prevents `cloudflared` from reaching `db` even under misconfiguration.

### 2.4 Volumes

| Volume | Mount | Backup strategy |
|---|---|---|
| `pgdata` | `db:/var/lib/postgresql/data` | Nightly `pg_dump -Fc` to off-site (Backblaze B2 or equivalent). |
| `caddy_data` | `caddy:/data` | Non-critical runtime state. |

The `app` container has no persistent volume in production; its image is immutable.

### 2.5 Compose File Layout

- `docker-compose.yml` — base definition (services, networks, volumes, healthchecks).
- `docker-compose.override.yml` — dev profile, auto-loaded. Mounts source, enables Django
  `runserver`, increases log verbosity.
- `docker-compose.prod.yml` — production overrides. Uses gunicorn, minimal logging,
  restart policy `unless-stopped`.
- `docker-compose.e2e.yml` — e2e orchestration. Adds a mock market-data HTTP service and a
  Playwright runner container.

Commands:
```bash
# Dev
docker compose up

# Production
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# E2E
docker compose -f docker-compose.yml -f docker-compose.e2e.yml up --abort-on-container-exit
```

### 2.6 Caddyfile (illustrative)

```caddy
{
    # No public TLS needed: Cloudflare Tunnel terminates TLS at the edge.
    auto_https off
    servers {
        # Caddy must know it is behind a trusted proxy so access logs show real client IPs.
        trusted_proxies static private_ranges
    }
}

:80 {
    # cloudflared forwards with CF-Connecting-IP; propagate for Django.
    request_header X-Forwarded-Proto https
    request_header X-Real-IP {http.request.header.CF-Connecting-IP}

    reverse_proxy app:8000

    log {
        output stdout
        format json
    }
}
```

### 2.7 Dockerfile (app, illustrative)

```dockerfile
# syntax=docker/dockerfile:1.6
FROM python:3.12-slim AS builder
RUN pip install --no-cache-dir uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

FROM python:3.12-slim AS runtime
RUN useradd -m -u 1000 appuser && \
    apt-get update && apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY --chown=appuser:appuser . .
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8000/healthz || exit 1
CMD ["gunicorn", "config.wsgi:application", "--workers=3", "--bind=0.0.0.0:8000"]
```

Notes:
- Multi-stage build so the runtime image does not contain `uv`, build tools, or pip cache.
- Runs as non-root `appuser`.
- `HEALTHCHECK` hits a dedicated `/healthz` endpoint that verifies DB connectivity.

### 2.8 Django Settings for This Topology

```python
# config/settings/prod.py (excerpt)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_TRUSTED_ORIGINS = [os.environ["PUBLIC_ORIGIN"]]  # e.g. https://stocks.example.com

# Trust Caddy/cloudflared headers for client IP
def get_client_ip(request):
    return (
        request.META.get("HTTP_CF_CONNECTING_IP")
        or request.META.get("HTTP_X_REAL_IP")
        or request.META.get("REMOTE_ADDR")
    )
```

### 2.9 Secrets Management

- `.env` on the VPS with mode `600`, owned by the deployment user, gitignored.
- `.env.example` lists every required variable with placeholder values — keeps the
  coding agent honest and new contributors unblocked.
- Secrets MUST never appear in commits, logs, issues, PR descriptions, or Sentry events.
  Sentry's `send_default_pii=False` and a scrubbing middleware for known-sensitive
  headers are required.
- Secret rotation is documented in `docs/runbooks/rotate-secrets.md`.

### 2.10 Backup & Restore

- Host cron runs nightly at 03:00 local:
  ```bash
  docker compose exec -T db pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB" \
    | rclone rcat b2:backups/stocks/$(date +%Y-%m-%d).dump
  ```
- Retention: 7 daily, 4 weekly, 12 monthly (enforced by rclone lifecycle or a pruning
  script).
- **Quarterly restore drill** is MANDATORY and documented in
  `docs/runbooks/db-restore.md`. An untested backup is a fiction.

### 2.11 Administrative Access (Cloudflare Access)

- `/admin/` and `/internal/*` paths require Cloudflare Access (OAuth via Google or
  passkey) before the request reaches Caddy.
- Cloudflare injects a `Cf-Access-Jwt-Assertion` header after successful auth. Django
  middleware MUST verify this JWT against Cloudflare's public keys for admin paths; an
  unverifiable token returns 403 before Django's own auth runs.
- Cloudflare Access rules are managed in the Cloudflare dashboard; a screenshot or export
  lives in `docs/infra/cloudflare-access.md` for audit.

---

## 3. Open Questions / Deferred Decisions

| Topic | Current state | Decision trigger |
|---|---|---|
| Caching layer (Redis) | Not included. | Revisit if forecast p95 > 500ms or session store contention appears. |
| Background jobs (Celery/RQ) | None. Scheduled tasks via host cron → `docker compose exec app python manage.py <cmd>`. | Revisit when async job count > ~5 distinct workflows. |
| FX data source | Undecided: ECB Daily / Fixer.io / Open Exchange Rates. | Before first multi-currency test user. |
| Price ingestion cadence | Start end-of-day only. | Revisit when UI needs intraday valuation. |
| Forecast model | Deterministic constant-return (`determ-v1`) first. | Monte Carlo (`mc-v1`) becomes needed when users ask about probability-of-success. |
| Central log aggregation | Stdout + file rotation only. | Revisit when VPS log volume exceeds ~1 GB/day or multi-host becomes real. |
| Tailwind or alternative CSS | Undecided. Must not introduce npm build per Principle III. | Pick between (a) Tailwind CLI as pre-deploy step, (b) Pico.css / Bulma via CDN, (c) hand-written CSS. |
| Public API consumers | None yet. `/api/v1/` prefix reserved but unbuilt. | Any third-party / mobile integration plan. |