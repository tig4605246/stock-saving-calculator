# Design Spec — Sub-project #1: Scaffold & Domain Kernel

**Status:** Draft
**Date:** 2026-04-19
**Author:** HP Hsu (with coding agent)
**Supersedes:** `doc/design/plan/2026-04-19-monte-carlo-simulation-plan.md` (now obsolete — that plan targeted the tkinter prototype; this program replaces it)
**Constitution:** v1.2.0 (`.claude/rules/constitution.md`, ratified 2026-04-19)
**Companion design:** `doc/design/db-schema-docker-compose-arch.md`

---

## 1. Context

The constitution and companion design doc landed on 2026-04-19, after the Monte Carlo
plan was drafted against `etf_saver_gui.py` (a tkinter prototype using Python `float` for
money). The constitution mandates a web-based Django + Postgres platform with a
library-first `pkg/` domain layer, `Decimal` for money, `uv` tooling, and test-first
delivery. The existing tkinter code violates every one of these rules.

Rather than extend the prototype, the project is decomposed into five sub-projects:

| # | Sub-project | Delivers | Depends on |
|---|---|---|---|
| **1** | **Scaffold & domain kernel** *(this spec)* | Django skeleton, `uv` tooling, CI, `pkg/finance` + `pkg/forecast` library, `/healthz` | — |
| 2 | Persistence + auth | Schema migrations per db-schema doc, custom user, register/login | 1 |
| 3 | Deterministic forecast UI slice | Portfolio/transaction CRUD, `ForecastRun` persistence, Chart.js via CDN | 2 |
| 4 | Monte Carlo (`mc-v1`) | `pkg/forecast/monte_carlo.py`, confidence-band UI, `ForecastRun` tagged `mc-v1` | 3 |
| 5 | Production ingress & ops | Caddy, cloudflared, Sentry, backup cron, e2e profile | 3 |

Monte Carlo — the feature that originally triggered this work — lands in sub-project #4,
matching the db-schema doc's stated sequencing (`determ-v1` first, then `mc-v1` "when users
ask about probability-of-success").

## 2. Goal

Lay a foundation that every subsequent sub-project can build on without re-litigating
constitutional rules. Port the pure-math content of `etf_saver_gui.py` into a typed,
tested, `Decimal`-based `pkg/` library. Retire the tkinter prototype.

## 3. Non-goals

- No persistence layer. No models, no migrations beyond Django built-ins.
- No auth. No user-facing views except `/healthz`.
- No Monte Carlo. (#4.)
- No Caddy, cloudflared, or Sentry. (#5.)
- No Playwright, no e2e. (First critical user journey lands in #3.)
- No portfolio/transaction entities.

## 4. Deliverables

1. Python project managed by `uv` (`pyproject.toml` + committed `uv.lock`).
2. Django 5.x skeleton at `config/` with `settings/{base,dev,test,prod}.py` split.
3. `pkg/finance/money.py` — `Money` value object (frozen dataclass, `Decimal` + ISO-4217
   currency, quantized to 4 decimal places on construction).
4. `pkg/forecast/` — four modules (`compounding.py`, `annuity.py`, `retirement.py`,
   `dividends.py`) containing all 10 ported functions, typed with `Money` / `Decimal` /
   `int`.
5. `apps/health/views.py` → `/healthz` returning 200 + `{"status":"ok","db":"ok"}`.
6. `docker-compose.yml` + `docker-compose.override.yml` dev profile (`app` + `db`
   Postgres 16) with healthchecks.
7. `Dockerfile` (multi-stage, non-root, per db-schema doc §2.7).
8. `.env.example` listing all required variables; `.env` gitignored.
9. CI: `.github/workflows/ci.yml` running ruff, mypy (strict on `pkg/`), pytest, coverage
   gate, pip-audit, `uv sync --frozen`, against a Postgres 16 service container.
10. `scripts/coverage_gate.sh` enforcing total ≥ 85%, patch ≥ 90%.
11. `CHANGELOG.md` (Keep a Changelog format, starting at `0.1.0`).
12. `docs/release-notes/0.1.0.md`.
13. Deletions: `etf_saver_gui.py`, `requirements.txt`. `README.md` rewritten.

## 5. Repo layout

```
stock-saving-calculator/
├── config/                          # Django project (thin orchestration)
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py                  # common settings
│   │   ├── dev.py                   # DEBUG=True, runserver
│   │   ├── test.py                  # SQLite default; CI overrides to Postgres via env
│   │   └── prod.py                  # gunicorn target; placeholders for #5
│   ├── urls.py                      # routes /healthz only
│   ├── wsgi.py
│   └── asgi.py
├── pkg/                             # Library-first domain (Principle I)
│   ├── __init__.py
│   ├── finance/
│   │   ├── __init__.py
│   │   └── money.py                 # Money value object
│   └── forecast/
│       ├── __init__.py
│       ├── _power.py                # Decimal ** non-int helper (ln/exp based)
│       ├── compounding.py           # annual_to_monthly_rate
│       ├── annuity.py               # fv_annuity, fv_with_principal,
│       │                            #   solve_pmt_for_target_fv, simulate_growth
│       ├── retirement.py            # monthly_withdraw_for_years, swr_monthly,
│       │                            #   simulate_drawdown
│       └── dividends.py             # monthly_dividend_income,
│                                    #   required_principal_for_dividend
├── apps/
│   └── health/
│       ├── __init__.py
│       ├── apps.py
│       ├── urls.py
│       └── views.py                 # /healthz
├── tests/                           # Mirrors pkg/ and apps/
│   ├── __init__.py
│   ├── architecture/
│   │   ├── __init__.py
│   │   ├── test_pkg_purity.py       # no django/apps/config/matplotlib/tkinter in pkg/
│   │   ├── test_no_floats_in_money.py  # no float( or isinstance(.., float) in pkg/{finance,forecast}
│   │   └── test_modules_declare_all.py # every pkg module has __all__
│   ├── pkg/
│   │   ├── __init__.py
│   │   ├── finance/
│   │   │   ├── __init__.py
│   │   │   └── test_money.py
│   │   └── forecast/
│   │       ├── __init__.py
│   │       ├── test_compounding.py
│   │       ├── test_annuity.py
│   │       ├── test_retirement.py
│   │       └── test_dividends.py
│   └── apps/
│       ├── __init__.py
│       └── health/
│           ├── __init__.py
│           └── test_healthz.py
├── scripts/
│   └── coverage_gate.sh
├── .github/workflows/ci.yml
├── docker-compose.yml
├── docker-compose.override.yml      # dev profile (auto-loaded)
├── Dockerfile
├── .dockerignore
├── .env.example
├── .gitignore                       # .venv/, .env, __pycache__/, .coverage, coverage.xml, htmlcov/
├── pyproject.toml
├── uv.lock
├── manage.py
├── CHANGELOG.md
├── docs/
│   └── release-notes/
│       └── 0.1.0.md
├── LICENSE                          # unchanged
└── README.md                        # rewritten
```

### 5.1 Dependency direction (enforced)

- `pkg/finance/money.py` depends only on `decimal`.
- `pkg/forecast/*` depends only on `pkg/finance` and `decimal`.
- `pkg/**` MUST NOT import `django`, `apps`, `config`, `matplotlib`, or `tkinter`.
  Enforced by `tests/architecture/test_pkg_purity.py`.
- `apps/health` depends on `django` and `pkg` (never the reverse).
- `tests/` mirrors source layout, one test file per source file.

### 5.2 Settings rationale

- `config/settings/test.py` defaults to in-memory SQLite for fast local unit runs. The
  constitution permits this because `pkg/` has no Postgres-specific behavior and the
  only view in this sub-project (`/healthz`) is tested with the test client and a
  mockable DB check.
- CI overrides `DATABASES` via environment (`DATABASE_URL`) to point at the Postgres 16
  service container, satisfying "CI MUST run its test suite against PostgreSQL."

## 6. Domain library

### 6.1 `Money` value object

```python
# pkg/finance/money.py
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN

_ISO_4217: frozenset[str] = frozenset({"TWD", "USD", "JPY", "EUR", "GBP", "HKD", "CNY"})
_MONEY_QUANT = Decimal("0.0001")  # matches NUMERIC(19,4)

@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError(
                f"Money.amount must be Decimal, got {type(self.amount).__name__}"
            )
        if self.currency not in _ISO_4217:
            raise ValueError(f"unknown currency: {self.currency!r}")
        object.__setattr__(
            self,
            "amount",
            self.amount.quantize(_MONEY_QUANT, rounding=ROUND_HALF_EVEN),
        )

    def __add__(self, other: "Money") -> "Money":
        self._require_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: "Money") -> "Money":
        self._require_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __mul__(self, factor: Decimal) -> "Money":
        if not isinstance(factor, Decimal):
            raise TypeError("Money * scalar: scalar must be Decimal")
        return Money(self.amount * factor, self.currency)

    def _require_same_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise ValueError(
                f"currency mismatch: {self.currency} vs {other.currency}"
            )
```

Design choices:

- **Frozen + slots** — immutable, hashable, no accidental attribute growth.
- **Quantize on construction** — every `Money` has exactly 4 decimal places; eliminates
  rounding drift across long compounding chains and matches what the future DB will store.
- **`ROUND_HALF_EVEN`** (banker's rounding) — standard for financial math; avoids
  systematic bias that `ROUND_HALF_UP` introduces over many iterations.
- **No `Money * int`** — forces callers to pass `Decimal("12")`; prevents `float` sneak-in
  via integer promotion.
- **No currency conversion** — deferred to `pkg/finance/fx.py` in sub-project #2 when
  `fx_rates` exists.

### 6.2 Project-wide typing conventions

- Monetary values: `Money`.
- Annual/monthly rates and yields: `Decimal` fractions (`Decimal("0.07")` = 7%), never
  percent. UI layer converts `"7"` → `Decimal("0.07")` at the boundary.
- Counts (months, years): `int`.
- Rationale: percent-vs-fraction confusion is the #1 source of off-by-100 bugs; pick one
  representation for the domain and force conversion at the edge.

### 6.3 Porting map

Every function below is ported as a separate task following Red → Green → Refactor TDD.
Each gets a dedicated test file.

| Legacy (`etf_saver_gui.py`) | New location | New signature |
|---|---|---|
| `annual_to_monthly_rate(r_annual_pct: float) -> float` | `pkg/forecast/compounding.py` | `annual_to_monthly_rate(annual_rate: Decimal) -> Decimal` |
| `fv_annuity(pmt, i, n, due)` | `pkg/forecast/annuity.py` | `fv_annuity(pmt: Money, monthly_rate: Decimal, months: int, *, due: bool = False) -> Money` |
| `fv_with_principal(pv, pmt, i, n, due)` | `pkg/forecast/annuity.py` | `fv_with_principal(pv: Money, pmt: Money, monthly_rate: Decimal, months: int, *, due: bool = False) -> Money` |
| `solve_pmt_for_target_fv(fv_target, pv, i, n, due)` | `pkg/forecast/annuity.py` | `solve_pmt_for_target_fv(fv_target: Money, pv: Money, monthly_rate: Decimal, months: int, *, due: bool = False) -> Money` |
| `simulate_growth(pv, pmt, i, months, due)` | `pkg/forecast/annuity.py` | `simulate_growth(pv: Money, pmt: Money, monthly_rate: Decimal, months: int, *, due: bool = False) -> list[Money]` |
| `monthly_dividend_income(principal, dividend_yield_pct)` | `pkg/forecast/dividends.py` | `monthly_dividend_income(principal: Money, annual_yield: Decimal) -> Money` |
| `required_principal_for_dividend(target_monthly, dividend_yield_pct)` | `pkg/forecast/dividends.py` | `required_principal_for_dividend(target_monthly: Money, annual_yield: Decimal) -> Money` |
| `monthly_withdraw_for_years(corpus, annual_return_pct, years)` | `pkg/forecast/retirement.py` | `monthly_withdraw_for_years(corpus: Money, annual_rate: Decimal, years: int) -> Money` |
| `swr_monthly(corpus, swr_pct)` | `pkg/forecast/retirement.py` | `swr_monthly(corpus: Money, swr_rate: Decimal) -> Money` |
| `simulate_drawdown(corpus, monthly_withdraw, annual_return_pct, months)` | `pkg/forecast/retirement.py` | `simulate_drawdown(corpus: Money, monthly_withdraw: Money, annual_rate: Decimal, months: int) -> list[Money]` |

### 6.4 Signature rules

- `*` before `due` — keyword-only boolean, prevents positional-arg mistakes.
- `years: int`, `months: int` — never `float`. Old code's `years: float` silently accepted
  `0.5`, which is semantically meaningless; new code forces explicit integer choice.
- Rates are fractional `Decimal`, never percent.
- All `Money` inputs to multi-money functions share a currency; mismatch raises
  `ValueError`.

### 6.5 Invariants & error handling

- `months < 0` → `ValueError`.
- `months == 0`:
  - `fv_annuity` → returns `Money(Decimal(0), pmt.currency)` (no periods, no accumulation).
  - `fv_with_principal` → returns `pv` (principal untouched, zero annuity accumulation).
  - `simulate_growth` → returns `[pv]` (length 1).
  - `simulate_drawdown` → returns `[corpus]` (length 1).
  - `solve_pmt_for_target_fv` → `ValueError` (undefined: no periods to spread PMT over).
- `monthly_rate == 0` → uses the `pmt * months` branch (matches legacy behavior).
- `solve_pmt_for_target_fv` with a factor below `Decimal("1e-12")` → `ValueError` with
  clear message.
- `required_principal_for_dividend` with `annual_yield <= 0` → `ValueError`.
- `monthly_withdraw_for_years` with `years <= 0` → `ValueError`.
- `simulate_drawdown` — when balance hits or crosses zero at month *t*, records `Money(0)`
  and stops iterating (list length = *t* + 1, not `months + 1`). Matches legacy behavior.
- `Money` supports `+`, `-`, and `*` (by `Decimal`) only. `Money + Decimal`,
  `Money * int`, and `Money * float` raise `TypeError`. No division, no comparison
  operators beyond `==` (inherited from dataclass) until a caller needs them.

### 6.6 Decimal power implementation

`pkg/forecast/_power.py` provides `decimal_power(base: Decimal, exponent: Decimal) -> Decimal`
using `Decimal.ln()` and `Decimal.exp()` with the default 28-digit precision. Used by
`annual_to_monthly_rate` for the `(1+r)**(1/12)` conversion. Documented tolerance for
regression tests against the legacy `float` implementation: `abs(new - old) < 1e-6`.

### 6.7 Quantization discipline

`simulate_growth` records each month's balance as a `Money` (quantized to 4dp). The
intermediate arithmetic inside the loop operates on raw `Decimal` values and only wraps
in `Money` at each recorded step. This matches what the database will store (one
`NUMERIC(19,4)` row per observation) and keeps in-memory results identical to what a
future persistence layer would write. Tests verify that over a 600-month (50-year)
simulation, the quantize step does not accumulate drift beyond `Decimal("0.01")` per
step vs. unquantized reference.

## 7. Tooling

### 7.1 `pyproject.toml` (abridged)

```toml
[project]
name = "stock-saving-calculator"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "django>=5.0,<6.0",
    "psycopg[binary]>=3.2",
    "structlog>=24",
]

[dependency-groups]
dev = [
    "pytest>=8",
    "pytest-django>=4.9",
    "pytest-cov>=5",
    "diff-cover>=9",
    "ruff>=0.6",
    "mypy>=1.11",
    "django-stubs[compatible-mypy]>=5",
    "pip-audit>=2.7",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "N", "ANN", "RUF"]

[tool.mypy]
python_version = "3.12"
strict = true
files = ["pkg", "tests/architecture"]

[[tool.mypy.overrides]]
module = ["apps.*", "config.*"]
disallow_untyped_defs = false

[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "config.settings.test"
addopts = """
  -ra --strict-markers
  --cov=pkg --cov=apps
  --cov-branch
  --cov-report=term-missing
  --cov-report=xml
"""
testpaths = ["tests"]
```

### 7.2 Coverage gate script

`scripts/coverage_gate.sh` enforces total ≥ 85% and patch ≥ 90% using `coverage.xml`
and `diff-cover` against `origin/main` (base branch configurable via `COVERAGE_BASE`).
Runs locally and in CI. CI must `fetch-depth: 0` for diff-cover to work.

### 7.3 CI workflow

`.github/workflows/ci.yml` runs on every PR and push to `main`:

1. Checkout with full history.
2. Install `uv`.
3. `uv sync --frozen` (fails if the lockfile would mutate).
4. `uv run ruff check .`
5. `uv run ruff format --check .`
6. `uv run mypy`
7. `uv run pytest` against a Postgres 16 service container.
8. `bash scripts/coverage_gate.sh`
9. `uv run pip-audit --strict` (high-severity findings block merge).

### 7.4 Docker dev profile

`docker-compose.yml` defines `app` (built from `Dockerfile`) and `db` (postgres:16-alpine)
on an `internal` network. `docker-compose.override.yml` (auto-loaded in dev) runs
`python manage.py runserver 0.0.0.0:8000`, mounts the source tree, and exposes `8000`
on the host. The dev profile does not include Caddy or cloudflared — those arrive in
sub-project #5. Production compose overlays are stubbed with `TODO(#5)` markers for now.

### 7.5 Architecture tests

- `tests/architecture/test_pkg_purity.py` — AST-walks every `*.py` under `pkg/` and
  asserts no import of `django`, `apps`, `config`, `matplotlib`, or `tkinter`.
- `tests/architecture/test_no_floats_in_money.py` — AST-walks every `*.py` under
  `pkg/finance` and `pkg/forecast` and asserts no `float(` calls, no
  `isinstance(..., float)`, no `Decimal(str(` pattern (which usually indicates a float
  being laundered into Decimal).
- `tests/architecture/test_modules_declare_all.py` — asserts every `*.py` under `pkg/`
  exposes an `__all__` list.

Failing any of these fails CI; the rules are not optional.

## 8. Testing strategy

### 8.1 Test pyramid

| Layer | Target count | Runtime | Proves |
|---|---|---|---|
| Unit (`tests/pkg/`) | ~60 | <2s local | Every ported function: happy, boundary, failure, known-value regression |
| Architecture (`tests/architecture/`) | 3 | <1s | pkg purity, no floats in money, `__all__` present |
| Django (`tests/apps/health/`) | 2 | <1s | `/healthz` 200 + DB up, 503 + DB down (mocked) |

### 8.2 TDD discipline (Principle IV)

Every implementation task follows Red → Green → Refactor:

1. Write the failing test; run `pytest` to confirm failure for the expected reason.
2. Implement the minimum code to pass; run `pytest` to confirm green.
3. Commit (one logical change per commit).
4. Refactor only after green, with tests still passing.

No commit introduces implementation without a test. No quarantined tests.

### 8.3 Known-value regression pins

Each ported function's test file includes a `KNOWN_VALUES` table recording outputs from
the legacy `float` implementation (to 10 decimal places). The new `Decimal` implementation
must match within `Decimal("1e-6")`. This pins porting semantics: any unintentional
change is caught.

### 8.4 Coverage expectations

- `pkg/finance/money.py`: 100%.
- `pkg/forecast/*`: ≥ 95% branch coverage (every `if monthly_rate == 0`, every error
  path, every `due=True/False` branch).
- `apps/health/views.py`: 100%.
- Total project ≥ 85% (gate); patch ≥ 90% (gate).

### 8.5 Explicitly deferred testing

- e2e (Playwright) — #3 when the first critical user journey exists.
- Schema-level tests — #2 when models exist.
- Load / performance tests — out of scope until traffic is real.

## 9. Constitution alignment check

| Principle | How this sub-project satisfies it |
|---|---|
| I. Library-First | All math in `pkg/`; pure; NumPy-style docstrings; purity enforced by test. |
| II. Product Vision | Foundation only; forecast features land in #3/#4 along the stated product vision. |
| III. Server-Rendered First | No SPA, no npm. `/healthz` returns JSON. First HTML template arrives in #2. |
| IV. Test-First (NON-NEGOTIABLE) | Red → Green → Refactor per task; coverage ≥85%/≥90%; no quarantine. |
| V. Risk-Based E2E | No critical user journey yet; e2e deferred to #3. |
| VI. Observability | `structlog` wired for `/healthz`; full structured request logging arrives with real views in #3. |
| VII. Zero-Trust Ingress | No public ingress. Dev compose exposes `8000` on host (dev profile only, documented, acceptable). Prod-only ingress lands in #5. |
| VIII. Versioning & Release Evidence | `0.1.0` in `pyproject.toml`; `CHANGELOG.md` + `docs/release-notes/0.1.0.md` initialized. API versioning N/A (no API). |
| IX. SOLID | `pkg/` / `apps/` / `config/` boundaries enforced by test; no cyclic imports possible given direction rules. |
| Tech Stack | Python 3.12, Django 5.x, Postgres 16 in Compose + CI, `uv` + `uv.lock` committed, `.venv/` gitignored, ruff + mypy strict on `pkg/` + pytest + pip-audit wired. |
| Quality Gates | pytest ✓ coverage_gate.sh ✓ ruff ✓ ruff format ✓ mypy ✓ pip-audit ✓ `uv sync --frozen` ✓. Migration reversibility N/A (no schema changes). |

No MUST-level waivers. No complexity-tracking exceptions required.

## 10. Risks & mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| `Decimal` `(1+r)**(1/12)` diverges from legacy `float` enough to break regression tests | Medium | Medium | Set `decimal.getcontext().prec = 28`; use `Decimal.ln()` / `Decimal.exp()` via `pkg/forecast/_power.py`; tolerance is `Decimal("1e-6")`. |
| `diff-cover` fails on shallow CI clones | Low | Low | CI sets `fetch-depth: 0`; gate script documents `COVERAGE_BASE` override. |
| `mypy --strict` + `django-stubs` frictions on the pkg/apps boundary | Low | Medium | `pkg/` has zero Django imports → zero django-stubs interaction. Strict scoped to `pkg` + `tests/architecture`. |
| Forbidding `Money * int` noisy at call sites | Medium | Low | Accepted cost; prevents `float` sneak-in via integer promotion. |
| Developers launder `float` via `Decimal(str(...))` | Low | High | Architecture test scans for `Decimal(str(` and `float(` inside `pkg/{finance,forecast}`. CI fails on violation. |
| Dropping tkinter app leaves no usable UI until #3 | High | Low | Accepted; prototype had no external users. README explains v0.1.0 is library-only; UI in v0.3.0. |
| `Money` quantize-on-construction double-rounds long compounding chains | Medium | Medium | `simulate_growth` internal loop uses raw `Decimal`; only wraps each recorded step in `Money`. Test verifies <`0.01` drift per step over 600 months. |

## 11. Acceptance criteria

Sub-project #1 is complete when:

1. `uv sync --frozen` succeeds on a clean clone.
2. `uv run pytest` passes locally and in CI.
3. `bash scripts/coverage_gate.sh` passes (total ≥ 85%, patch ≥ 90%).
4. `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`,
   `uv run pip-audit --strict` all pass.
5. `docker compose up` starts `app` and `db`; `curl http://localhost:8000/healthz`
   returns 200 with `{"status":"ok","db":"ok"}`.
6. `etf_saver_gui.py`, `requirements.txt`, and any matplotlib/tkinter dependency no
   longer appear in the repo.
7. `CHANGELOG.md` and `docs/release-notes/0.1.0.md` describe the 0.1.0 release.
8. Every function in the porting map (§6.3) exists at its new location with its new
   signature, has a NumPy-style docstring, and has ≥ 3 tests (happy / boundary /
   failure) plus a known-value regression pin.

## 12. What comes next

After this spec is approved, the `writing-plans` skill produces a task-by-task
implementation plan (TDD per task, one commit per task) at
`doc/design/plan/2026-04-19-scaffold-domain-kernel-plan.md`. That plan is what an
agent then executes under `executing-plans`.

Sub-projects #2–#5 each get their own brainstorm → spec → plan → execute cycle when the
prior one lands.
