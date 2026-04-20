# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] — 2026-04-19

### Added
- Django 5 scaffold with split settings (`dev`, `test`, `prod`).
- `uv` dependency management; `pyproject.toml` + committed `uv.lock`.
- `pkg/finance/money.py` — `Money` value object (frozen `Decimal` + ISO-4217,
  quantized to 4 decimal places on construction, banker's rounding).
- `pkg/forecast/` — pure-math modules ported from the legacy tkinter prototype:
  `compounding.annual_to_monthly_rate`; `annuity.fv_annuity`,
  `annuity.fv_with_principal`, `annuity.solve_pmt_for_target_fv`,
  `annuity.simulate_growth`; `dividends.monthly_dividend_income`,
  `dividends.required_principal_for_dividend`; `retirement.monthly_withdraw_for_years`,
  `retirement.swr_monthly`, `retirement.simulate_drawdown`.
- Architectural tests enforcing `pkg/` import purity, no `float` in money modules,
  and `__all__` declaration per module.
- `/healthz` endpoint with DB probe.
- Multi-stage `Dockerfile`; `docker-compose.yml` + dev override (app + Postgres 16).
- GitHub Actions CI pipeline (ruff, mypy, pytest, coverage gate, pip-audit) against
  a Postgres 16 service container.
- `scripts/coverage_gate.sh` enforcing >= 85% total / >= 90% patch coverage.

### Removed
- `etf_saver_gui.py` — tkinter prototype retired; math preserved in `pkg/forecast/`.
- `requirements.txt` — replaced by `pyproject.toml` + `uv.lock`.

### Security
- `Money` amounts are always `Decimal`; `float` is forbidden in `pkg/finance` and
  `pkg/forecast` (enforced by architecture test).

[0.1.0]: https://github.com/tig4605246/stock-saving-calculator/releases/tag/v0.1.0
