# Stock Saving Calculator Constitution

## Core Principles

### I. Library-First Design
- Implement features as reusable packages under `pkg/`.
- Packages MUST expose deterministic APIs and include unit tests covering success paths,
  failure paths, and edge cases.
- Public package behavior MUST be documented with Google-style or NumPy-style **docstrings**
  (PEP 257 compliant) that describe inputs, outputs, raised exceptions, and side effects.
- Domain packages MUST NOT import from web framework, CLI, or I/O adapter layers.

Rationale: Library-first design keeps domain logic reusable, independently testable, and
decoupled from delivery mechanisms.

### II. Product Vision
- The project delivers a web-based one-stop platform for users to:
  1. Record their stock holdings and transactions.
  2. Forecast future portfolio growth under configurable assumptions.
  3. Estimate a target retirement date based on projected wealth and spending needs.
- Product decisions MUST prioritize clarity, trustworthiness of numbers, and the user's
  ability to understand *why* the system produced a given forecast.

Rationale: A calculator that users cannot trust or interpret provides no value regardless
of its technical quality.

### III. Server-Rendered First
- HTML MUST be rendered server-side. Single-page application frameworks (React, Vue,
  Angular, Svelte, etc.) are prohibited in production code.
- Interactivity MUST use progressive enhancement: HTMX for partial updates and AJAX
  replacements, Alpine.js for local DOM state, vanilla JS for everything else.
- A Node.js/npm build pipeline MUST NOT be introduced for production assets. Static assets
  come from (a) the backend as plain files, or (b) a CDN with Subresource Integrity (SRI)
  hashes pinned in the template.
- Charts and visualizations MUST use a CDN-delivered library (e.g. Chart.js, Plotly.js) or
  a server-rendered image/SVG alternative.

Rationale: A solo maintainer cannot afford to operate a JavaScript build toolchain in
parallel with a Python backend. Server-rendered templates + HTMX deliver the interactivity
the product needs at a fraction of the cognitive and maintenance cost.

### IV. Test-First Delivery (NON-NEGOTIABLE)
- Production behavior changes MUST start with failing tests before implementation code is
  added (red-green-refactor).
- Every feature or bug fix MUST include unit tests and update integration or e2e tests when
  interfaces or runtime behavior change.
- `pytest` MUST pass before merge.
- Flaky tests MAY be quarantined ONLY when:
  1. A GitHub issue is opened describing the flake and suspected cause.
  2. An owner and a fix-by date (maximum 7 calendar days) are assigned.
  3. The quarantine decorator references the issue number.
- Quarantined tests past their fix-by date MUST block further merges to the affected package
  until resolved.

Rationale: Red-green-refactor catches regressions early and keeps behavior changes
intentional. Bounded quarantine prevents test-suite rot without pretending flakes do not exist.

### V. Risk-Based End-to-End Verification
- e2e tests MUST run in Docker Compose with isolated networks and mock external services
  (no real market data APIs, no real email providers).
- e2e scenarios MUST cover all **critical user journeys**, at minimum:
  - Account registration and login.
  - Adding, editing, and removing a stock holding.
  - Generating a retirement forecast from recorded holdings.
  - Viewing historical portfolio value.
- Non-critical features MAY be covered by integration tests instead of e2e.
- e2e runs MUST produce report artifacts in `e2e/out/` (HTML reports, logs, screenshots on
  failure) for human and automated review.

Rationale: e2e tests are expensive; risk-based coverage focuses the budget where breakage
would most damage user trust.

### VI. Observability by Default
- Runtime logs MUST be structured (JSON) and include at minimum: timestamp, log level,
  request ID, user ID (hashed or pseudonymized), operation name, and error cause when
  applicable.
- External API calls (market data providers, auth providers) MUST log the source, latency,
  status code, and whether the response came from cache.
- Forecast computations MUST log the model version, input parameter hash, and computation
  duration to support reproducibility.
- Retry, rate-limit, and fatal-exit events MUST be emitted as distinct structured events,
  not free-form messages.
- Sensitive fields (passwords, session tokens, full account identifiers) MUST NEVER appear
  in logs.

Rationale: Structured, scoped logs let operators debug user-reported forecast issues
without guessing, while the sensitive-field rule prevents log aggregation from becoming a
data leak vector.

### VII. Zero-Trust Ingress
- The application MUST only be reachable via Cloudflare Tunnel (`cloudflared`). No origin
  container or host MUST expose a publicly reachable HTTP/HTTPS port.
- The VPS firewall MUST deny all inbound traffic by default. SSH MAY remain open but
  SHOULD be moved behind the tunnel or a bastion once tooling allows.
- Administrative paths (Django admin, metrics, debug tools, internal `/healthz` variants)
  MUST be protected by Cloudflare Access OAuth in addition to application-layer
  authentication. Single-factor protection is insufficient.
- Tunnel tokens, service tokens, and Access secrets MUST be injected via environment file
  or a secret manager. Committing any of these to the repository, even in examples, is a
  security incident.
- If Cloudflare is ever replaced, the replacement MUST provide equivalent guarantees
  (outbound-only origin, no open inbound ports, identity-aware access for admin surfaces).

Rationale: The origin has no public attack surface to defend. Identity-aware access on
admin paths gives a solo maintainer practical two-factor protection without building it.

### VIII. Versioning and Release Evidence
- Product releases MUST use semantic versioning `MAJOR.MINOR.PATCH`.
- The public HTTP API MUST be versioned in the URL path (e.g. `/api/v1/`) **independently**
  of the product version. Breaking API changes MUST introduce a new path prefix; the prior
  version MUST remain available for at least one MINOR product release cycle.
- Every release MUST update `CHANGELOG.md` following the [Keep a Changelog](https://keepachangelog.com/)
  format (`Added` / `Changed` / `Deprecated` / `Removed` / `Fixed` / `Security`).
- Every release MUST include `docs/release-notes/<version>.md` with features, fixes,
  breaking changes, and migration guidance.
- Breaking changes MUST increment `MAJOR` and document rollback or mitigation steps.

Rationale: Explicit version semantics, a continuously maintained changelog, and a separate
API version prevent upgrade surprises and let API consumers migrate at their own pace.

### IX. SOLID Structural Boundaries
- Code structure MUST comply with SOLID: each package, class, and function MUST have one
  clear responsibility and one primary reason to change.
- High-level workflows MUST depend on narrow abstractions (typically `Protocol` or ABC
  interfaces) owned by the consuming package; domain packages MUST NOT depend on web
  framework objects, ORM models, or transport details.
- Interfaces MUST be minimal and purpose-specific; "god" classes, "god" protocols, and
  cyclic imports are prohibited.
- Feature growth MUST prefer composition or new implementations over modifying stable
  contracts unless a breaking change is intentionally approved and documented.

Rationale: SOLID boundaries keep forecast logic, persistence, and HTTP concerns
independently testable and safe to evolve without cross-layer coupling.

## Technology Stack

### Runtime & Language
- Python 3.12+ as the primary runtime.
- Django 5.x (LTS track) as the web framework.

### Frontend
- Django Templates + HTMX + Alpine.js.
- Chart.js or Plotly.js loaded from CDN with SRI hashes pinned in the base template.
- No npm or Node build pipeline in production (enforced by Principle III).

### Database
- PostgreSQL 16+ for development and production. CI MUST run its test suite against
  PostgreSQL.
- SQLite is permitted ONLY for fast local unit tests, and only when the tested code has no
  Postgres-specific behavior.
- All monetary columns MUST use `NUMERIC(19, 4)` (or finer precision where warranted); use
  of `FLOAT`, `DOUBLE PRECISION`, or Python `float` for money is prohibited.
- Schema changes MUST ship with reversible Django migrations.

### Dependency Management
- `uv` is the required dependency manager.
- `pyproject.toml` + `uv.lock` are authoritative; `uv.lock` MUST be committed.
- All development, testing, and runtime MUST occur inside a project-local virtual
  environment (`.venv/`). Installing packages into the system Python or any global
  interpreter is **prohibited**.
- CI and Docker images MUST use `uv sync --frozen`. A build that would mutate the lockfile
  MUST fail rather than auto-resolve.
- Adding a dependency: `uv add <pkg>` — MUST commit the updated `pyproject.toml` AND
  `uv.lock` in the same PR.
- `.venv/` MUST be in `.gitignore`.

### Quality Tooling
- Lint and format: `ruff` (replaces black, flake8, isort).
- Type check: `mypy` with `django-stubs`. Strict mode enforced on `pkg/`; relaxed
  configuration permitted on Django view/model layers where dynamic attributes are
  unavoidable.
- Tests: `pytest` + `pytest-django`, `factory-boy` for test data, `Playwright` (Python
  bindings) for e2e.
- Security scan: `pip-audit` or equivalent; `high`-severity findings block merge.

### Deployment
- Single VPS, containerized with Docker, orchestrated via `docker compose`.
- WSGI server: `gunicorn`.
- Reverse proxy: Caddy, listening only on internal Docker networks; NO host port mapping
  for HTTP(S).
- Ingress: Cloudflare Tunnel (`cloudflared`) as the sole public entry point.
- Administrative access: Cloudflare Access + OAuth for `/admin` and internal paths.

### Observability Tooling
- Structured logging: `structlog`, JSON output to stdout/stderr.
- Error tracking: Sentry, enabled in all non-test environments.
- Log collection: `docker logs` in dev; file-based rotation on the VPS in prod. Central log
  aggregation deferred until traffic warrants it.

## Quality Gates
- `pytest` MUST pass.
- `bash scripts/coverage_gate.sh` MUST pass with **total** coverage ≥ 85% AND **patch**
  coverage (new or modified files) ≥ 90%.
- `ruff check` and `ruff format --check` MUST pass.
- `mypy` MUST pass per the strictness policy above.
- `pip-audit` MUST pass; `high`-severity findings block merge.
- `uv sync --frozen` MUST succeed (guards against lockfile drift).
- `bash e2e/run_e2e.sh` MUST pass when a change affects any critical user journey defined
  in Principle V.
- Database schema changes MUST ship with reversible migrations (both `upgrade` and
  `downgrade` paths).
- Pull requests MUST include command output or CI links proving gate execution.
- Changes that add or reshape packages, interfaces, or adapters MUST document SOLID boundary
  decisions in the relevant spec, plan, or pull request.

## Governance
- This constitution supersedes conflicting local practices for this repository.
- Amendment procedure MUST follow all steps:
  1. Submit a PR that explains changed principles, migration impact, and synchronized
     templates.
  2. Obtain approval from at least one maintainer.
  3. Update the constitution version and `Last Amended` date in this file.
- Constitution semantic versioning policy:
  - MAJOR: remove or redefine a principle in a backward-incompatible way.
  - MINOR: add a principle/section or materially expand mandatory guidance.
  - PATCH: wording clarifications with no policy behavior change.
- Hotfix flow: production-impacting bug fixes MAY bypass the full e2e gate with explicit
  maintainer approval, but MUST still pass unit and integration tests AND open a follow-up
  PR within 48 hours to restore full gate coverage.
- Exception handling: any exemption from a MUST-level rule MUST be recorded in the
  feature's complexity-tracking document with:
  - The rule being waived.
  - Justification.
  - An expiration date (maximum 30 days).
  - The owner responsible for bringing the code back into compliance.
- Compliance review expectations:
  - Every plan, spec, and task artifact MUST include a constitution alignment check.
  - Architecture reviews MUST confirm responsibility boundaries, interface ownership, and
    dependency direction for new or changed packages.
  - Reviewers MUST block merges when MUST-level rules are unmet unless a dated exception is
    recorded per the exception handling rule above.
  - Template alignment under `.specify/templates/` MUST be reviewed on every constitution
    amendment.

**Version**: 1.2.0 | **Ratified**: 2026-04-19 | **Last Amended**: 2026-04-19