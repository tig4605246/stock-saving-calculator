# Scaffold & Domain Kernel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the tkinter prototype with a Django 5 + `uv` scaffold, port all 10 pure-math functions from `etf_saver_gui.py` into a typed, tested `pkg/` library using `Decimal`-based `Money`, wire CI with ruff/mypy/pytest/coverage-gate/pip-audit against Postgres 16, and ship a `/healthz` endpoint.

**Architecture:** Library-first. `pkg/finance/money.py` holds the `Money` value object (frozen `Decimal` + ISO-4217 currency, quantized on construction). `pkg/forecast/` holds pure-math modules that take `Money` / `Decimal` / `int` and never touch Django, web, or I/O. Django lives in `config/` + `apps/health/` and depends on `pkg/` (never the reverse). Architectural purity is asserted by tests.

**Tech Stack:** Python 3.12, Django 5.x, PostgreSQL 16, `uv` + `pyproject.toml` + `uv.lock`, `ruff`, `mypy` (strict on `pkg/`), `pytest` + `pytest-django` + `pytest-cov` + `diff-cover`, `pip-audit`, Docker + docker-compose, GitHub Actions.

**Spec:** `doc/design/2026-04-19-scaffold-domain-kernel-design.md`.

**Constitution:** `.claude/rules/constitution.md` v1.2.0.

---

## Task 1: Initialize `uv` project with `pyproject.toml`

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore` (overwrite)
- Create: `.python-version`

- [ ] **Step 1: Verify uv is available**

Run: `uv --version`
Expected: `uv 0.4.x` or later. If not installed, run `curl -LsSf https://astral.sh/uv/install.sh | sh` then re-open the shell.

- [ ] **Step 2: Write `.python-version`**

File: `.python-version`
```
3.12
```

- [ ] **Step 3: Write `pyproject.toml`**

File: `pyproject.toml`
```toml
[project]
name = "stock-saving-calculator"
version = "0.1.0"
description = "Web-based stock holdings & retirement forecasting platform."
requires-python = ">=3.12"
readme = "README.md"
license = { file = "LICENSE" }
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

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["ANN", "N802"]
"config/settings/*.py" = ["F403", "F405"]

[tool.mypy]
python_version = "3.12"
strict = true
files = ["pkg", "tests/architecture"]
plugins = ["mypy_django_plugin.main"]

[[tool.mypy.overrides]]
module = ["apps.*", "config.*"]
disallow_untyped_defs = false

[tool.django-stubs]
django_settings_module = "config.settings.test"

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

[tool.coverage.run]
branch = true
source = ["pkg", "apps"]
omit = ["*/migrations/*", "*/tests/*"]

[tool.coverage.report]
show_missing = true
skip_covered = false
fail_under = 85
```

- [ ] **Step 4: Write `.gitignore`**

File: `.gitignore`
```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
*.egg-info/
.eggs/
build/
dist/

# Virtualenv
.venv/
venv/

# Env / secrets
.env
.env.local

# Coverage
.coverage
.coverage.*
coverage.xml
htmlcov/

# mypy / ruff
.mypy_cache/
.ruff_cache/

# pytest
.pytest_cache/

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db
```

- [ ] **Step 5: Lock dependencies and create venv**

Run: `uv sync`
Expected: `.venv/` directory created, `uv.lock` file created, all dependencies resolved.

- [ ] **Step 6: Verify Python version and core packages**

Run: `uv run python -c "import django, psycopg, structlog; print(django.get_version())"`
Expected: `5.x.x` printed (x varies).

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml uv.lock .python-version .gitignore
git commit -m "chore: bootstrap uv project with django, ruff, mypy, pytest

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 2: Scaffold Django project skeleton (`config/`)

**Files:**
- Create: `manage.py`
- Create: `config/__init__.py`
- Create: `config/settings/__init__.py`
- Create: `config/settings/base.py`
- Create: `config/settings/dev.py`
- Create: `config/settings/test.py`
- Create: `config/settings/prod.py`
- Create: `config/urls.py`
- Create: `config/wsgi.py`
- Create: `config/asgi.py`

- [ ] **Step 1: Write `manage.py`**

File: `manage.py`
```python
#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Write `config/__init__.py` and `config/settings/__init__.py`**

Both files are empty.

Run: `mkdir -p config/settings && touch config/__init__.py config/settings/__init__.py`

- [ ] **Step 3: Write `config/settings/base.py`**

File: `config/settings/base.py`
```python
"""Base Django settings. Shared by dev/test/prod overlays."""
from __future__ import annotations

import os
import urllib.parse as _url
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-not-for-prod")

DEBUG = False
ALLOWED_HOSTS: list[str] = []

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.staticfiles",
    "apps.health",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    },
]

WSGI_APPLICATION = "config.wsgi.application"

_db_url = os.environ.get("DATABASE_URL")
if _db_url:
    _p = _url.urlparse(_db_url)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": _p.path.lstrip("/"),
            "USER": _p.username or "",
            "PASSWORD": _p.password or "",
            "HOST": _p.hostname or "",
            "PORT": str(_p.port or 5432),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "en-us"

STATIC_URL = "static/"
```

- [ ] **Step 4: Write `config/settings/dev.py`**

File: `config/settings/dev.py`
```python
"""Development settings: debug on, permissive hosts."""
from config.settings.base import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ["*"]
```

- [ ] **Step 5: Write `config/settings/test.py`**

File: `config/settings/test.py`
```python
"""Test settings: in-memory SQLite by default; CI overrides via DATABASE_URL."""
import os

from config.settings.base import *  # noqa: F401,F403

if not os.environ.get("DATABASE_URL"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }
```

- [ ] **Step 6: Write `config/settings/prod.py`**

File: `config/settings/prod.py`
```python
"""Production settings. Ingress hardening (Caddy/cloudflared) lands in sub-project #5."""
import os

from config.settings.base import *  # noqa: F401,F403

DEBUG = False
ALLOWED_HOSTS = [h for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h]
```

- [ ] **Step 7: Write `config/urls.py`**

File: `config/urls.py`
```python
"""Root URL configuration."""
from django.urls import include, path

urlpatterns = [
    path("", include("apps.health.urls")),
]
```

- [ ] **Step 8: Write `config/wsgi.py` and `config/asgi.py`**

File: `config/wsgi.py`
```python
"""WSGI entry point."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
application = get_wsgi_application()
```

File: `config/asgi.py`
```python
"""ASGI entry point."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
application = get_asgi_application()
```

- [ ] **Step 9: Verify Django loads (check skipped — no apps yet)**

Run: `uv run python -c "import django; django.setup(); print('ok')" 2>&1 || true`
Expected: `ok` or an error about apps.health not existing. Either is acceptable here — Task 3 adds the health app. The real verification comes in Task 19 when `/healthz` is tested.

- [ ] **Step 10: Commit**

```bash
git add manage.py config/
git commit -m "chore: scaffold django project with split settings

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 3: Scaffold `apps/health` with empty `healthz` view stub

**Files:**
- Create: `apps/__init__.py`
- Create: `apps/health/__init__.py`
- Create: `apps/health/apps.py`
- Create: `apps/health/urls.py`
- Create: `apps/health/views.py`

This task creates a stub view so `config.urls` imports cleanly. TDD for the view's real behavior happens in Task 19 once Postgres is wired.

- [ ] **Step 1: Create directories and empty init files**

Run: `mkdir -p apps/health && touch apps/__init__.py apps/health/__init__.py`

- [ ] **Step 2: Write `apps/health/apps.py`**

File: `apps/health/apps.py`
```python
from django.apps import AppConfig


class HealthConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.health"
    label = "health"
```

- [ ] **Step 3: Write `apps/health/views.py` with stub**

File: `apps/health/views.py`
```python
"""Health-check endpoints. Real implementation in Task 19."""
from django.http import JsonResponse


def healthz(request):  # type: ignore[no-untyped-def]
    return JsonResponse({"status": "ok", "db": "unknown"}, status=200)
```

- [ ] **Step 4: Write `apps/health/urls.py`**

File: `apps/health/urls.py`
```python
from django.urls import path

from apps.health.views import healthz

urlpatterns = [
    path("healthz", healthz, name="healthz"),
]
```

- [ ] **Step 5: Verify Django `check` passes**

Run: `uv run python manage.py check`
Expected: `System check identified no issues (0 silenced).`

- [ ] **Step 6: Commit**

```bash
git add apps/
git commit -m "chore: scaffold apps/health with stub healthz view

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 4: Create `pkg/` skeleton and test scaffolding

**Files:**
- Create: `pkg/__init__.py`
- Create: `pkg/finance/__init__.py`
- Create: `pkg/forecast/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/pkg/__init__.py`
- Create: `tests/pkg/finance/__init__.py`
- Create: `tests/pkg/forecast/__init__.py`
- Create: `tests/apps/__init__.py`
- Create: `tests/apps/health/__init__.py`
- Create: `tests/architecture/__init__.py`

- [ ] **Step 1: Create all directories and empty init files**

Run:
```bash
mkdir -p pkg/finance pkg/forecast tests/pkg/finance tests/pkg/forecast tests/apps/health tests/architecture
touch pkg/__init__.py pkg/finance/__init__.py pkg/forecast/__init__.py
touch tests/__init__.py tests/pkg/__init__.py tests/pkg/finance/__init__.py tests/pkg/forecast/__init__.py
touch tests/apps/__init__.py tests/apps/health/__init__.py
touch tests/architecture/__init__.py
```

- [ ] **Step 2: Verify pytest discovers zero tests without errors**

Run: `uv run pytest --collect-only`
Expected: `collected 0 items` and exit code 5 (pytest's "no tests" code). Exit code 5 is expected; it is not a failure of the scaffold.

- [ ] **Step 3: Commit**

```bash
git add pkg/ tests/
git commit -m "chore: create pkg and tests directory skeletons

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 5: `Money` value object — construction validation (TDD)

**Files:**
- Create: `tests/pkg/finance/test_money.py`
- Create: `pkg/finance/money.py`

- [ ] **Step 1: Write failing tests for construction validation**

File: `tests/pkg/finance/test_money.py`
```python
"""Tests for pkg.finance.money.Money construction & validation."""
from decimal import Decimal

import pytest

from pkg.finance.money import Money


class TestMoneyConstruction:
    def test_stores_decimal_amount_and_currency(self) -> None:
        m = Money(Decimal("100"), "TWD")
        assert m.amount == Decimal("100.0000")
        assert m.currency == "TWD"

    def test_quantizes_to_four_decimal_places(self) -> None:
        m = Money(Decimal("100.123456789"), "USD")
        assert m.amount == Decimal("100.1235")

    def test_rejects_float_amount(self) -> None:
        with pytest.raises(TypeError, match="must be Decimal"):
            Money(100.0, "USD")  # type: ignore[arg-type]

    def test_rejects_int_amount(self) -> None:
        with pytest.raises(TypeError, match="must be Decimal"):
            Money(100, "USD")  # type: ignore[arg-type]

    def test_rejects_unknown_currency(self) -> None:
        with pytest.raises(ValueError, match="unknown currency"):
            Money(Decimal("100"), "XYZ")

    def test_accepts_all_iso_currencies_in_allowlist(self) -> None:
        for code in ("TWD", "USD", "JPY", "EUR", "GBP", "HKD", "CNY"):
            assert Money(Decimal("1"), code).currency == code

    def test_is_frozen(self) -> None:
        m = Money(Decimal("100"), "TWD")
        with pytest.raises(Exception):  # dataclasses.FrozenInstanceError
            m.amount = Decimal("200")  # type: ignore[misc]

    def test_is_hashable(self) -> None:
        m = Money(Decimal("100"), "TWD")
        assert hash(m) == hash(m)
        assert {m, m} == {m}

    def test_equality_requires_same_amount_and_currency(self) -> None:
        assert Money(Decimal("100"), "TWD") == Money(Decimal("100"), "TWD")
        assert Money(Decimal("100"), "TWD") != Money(Decimal("100"), "USD")
        assert Money(Decimal("100"), "TWD") != Money(Decimal("200"), "TWD")
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/finance/test_money.py -v`
Expected: All tests fail with `ModuleNotFoundError: No module named 'pkg.finance.money'`.

- [ ] **Step 3: Implement minimal `Money`**

File: `pkg/finance/money.py`
```python
"""Money value object — Decimal amount + ISO-4217 currency, frozen and hashable."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN

__all__ = ["Money"]

_ISO_4217: frozenset[str] = frozenset({"TWD", "USD", "JPY", "EUR", "GBP", "HKD", "CNY"})
_MONEY_QUANT = Decimal("0.0001")


@dataclass(frozen=True, slots=True)
class Money:
    """Immutable monetary value.

    Attributes:
        amount: Decimal quantized to 4 decimal places (banker's rounding) on construction.
        currency: ISO-4217 alphabetic code from the project allowlist.

    Raises:
        TypeError: If ``amount`` is not a :class:`decimal.Decimal`.
        ValueError: If ``currency`` is not in the allowlist.
    """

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
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/finance/test_money.py -v`
Expected: 9 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/finance/money.py tests/pkg/finance/test_money.py
git commit -m "feat(pkg/finance): add Money value object with construction validation

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 6: `Money` arithmetic operators (TDD)

**Files:**
- Modify: `tests/pkg/finance/test_money.py` (append)
- Modify: `pkg/finance/money.py`

- [ ] **Step 1: Append failing tests for arithmetic**

Append to `tests/pkg/finance/test_money.py`:
```python


class TestMoneyArithmetic:
    def test_add_same_currency(self) -> None:
        assert Money(Decimal("100"), "TWD") + Money(Decimal("50"), "TWD") == Money(
            Decimal("150"), "TWD"
        )

    def test_add_rejects_currency_mismatch(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            Money(Decimal("100"), "TWD") + Money(Decimal("50"), "USD")

    def test_sub_same_currency(self) -> None:
        assert Money(Decimal("100"), "TWD") - Money(Decimal("30"), "TWD") == Money(
            Decimal("70"), "TWD"
        )

    def test_sub_rejects_currency_mismatch(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            Money(Decimal("100"), "TWD") - Money(Decimal("30"), "USD")

    def test_mul_by_decimal(self) -> None:
        assert Money(Decimal("100"), "TWD") * Decimal("1.5") == Money(
            Decimal("150"), "TWD"
        )

    def test_mul_rejects_int(self) -> None:
        with pytest.raises(TypeError, match="scalar must be Decimal"):
            Money(Decimal("100"), "TWD") * 2  # type: ignore[operator]

    def test_mul_rejects_float(self) -> None:
        with pytest.raises(TypeError, match="scalar must be Decimal"):
            Money(Decimal("100"), "TWD") * 1.5  # type: ignore[operator]

    def test_add_rejects_non_money(self) -> None:
        with pytest.raises(TypeError):
            Money(Decimal("100"), "TWD") + Decimal("50")  # type: ignore[operator]
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/finance/test_money.py::TestMoneyArithmetic -v`
Expected: All 8 tests fail (AttributeError / TypeError because operators not implemented).

- [ ] **Step 3: Extend `Money` with operators**

Append to `pkg/finance/money.py` the methods below (inside the class, after `__post_init__`):
```python
    def __add__(self, other: "Money") -> "Money":
        if not isinstance(other, Money):
            return NotImplemented  # type: ignore[return-value]
        self._require_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: "Money") -> "Money":
        if not isinstance(other, Money):
            return NotImplemented  # type: ignore[return-value]
        self._require_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __mul__(self, factor: Decimal) -> "Money":
        if type(factor) is not Decimal:
            raise TypeError(
                "Money * scalar: scalar must be Decimal, got "
                f"{type(factor).__name__}"
            )
        return Money(self.amount * factor, self.currency)

    def _require_same_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise ValueError(
                f"currency mismatch: {self.currency} vs {other.currency}"
            )
```

Note: `type(factor) is not Decimal` is stricter than `isinstance` — prevents `bool` (subclass of `int`) or any custom `Decimal` subclass from sliding through. `float` fails the check cleanly because `type(1.5) is float`, not `Decimal`.

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/finance/test_money.py -v`
Expected: 17 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/finance/money.py tests/pkg/finance/test_money.py
git commit -m "feat(pkg/finance): add Money arithmetic operators

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 7: Architecture test — `pkg/` import purity

**Files:**
- Create: `tests/architecture/test_pkg_purity.py`

- [ ] **Step 1: Write the architecture test**

File: `tests/architecture/test_pkg_purity.py`
```python
"""Enforces Principle I: pkg/ is pure domain with no web/UI dependencies."""
from __future__ import annotations

import ast
import pathlib

FORBIDDEN: frozenset[str] = frozenset({
    "django",
    "apps",
    "config",
    "matplotlib",
    "tkinter",
})

PKG_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent / "pkg"


def _top_level(module: str) -> str:
    return module.split(".")[0]


def test_pkg_has_no_web_or_ui_imports() -> None:
    offenders: list[str] = []
    for path in PKG_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if _top_level(alias.name) in FORBIDDEN:
                        offenders.append(f"{path}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                if _top_level(node.module) in FORBIDDEN:
                    offenders.append(f"{path}: from {node.module}")
    assert not offenders, "forbidden imports in pkg/:\n  " + "\n  ".join(offenders)
```

- [ ] **Step 2: Run to verify pass (pkg/ is currently pure)**

Run: `uv run pytest tests/architecture/test_pkg_purity.py -v`
Expected: 1 passed.

- [ ] **Step 3: Sanity-check by temporarily adding a forbidden import**

Temporarily add `import django` to the top of `pkg/finance/money.py`, run the test, confirm it fails, then remove the line:

Run: `uv run pytest tests/architecture/test_pkg_purity.py -v`
Expected after adding the line: 1 failed, offender message names `pkg/finance/money.py`.

Remove the `import django` line and re-run: 1 passed.

- [ ] **Step 4: Commit**

```bash
git add tests/architecture/test_pkg_purity.py
git commit -m "test(architecture): enforce pkg/ has no web or UI imports

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 8: Architecture test — no `float` in money-carrying modules

**Files:**
- Create: `tests/architecture/test_no_floats_in_money.py`

- [ ] **Step 1: Write the test**

File: `tests/architecture/test_no_floats_in_money.py`
```python
"""Enforces: pkg/finance and pkg/forecast never touch float."""
from __future__ import annotations

import ast
import pathlib

ROOTS: tuple[pathlib.Path, ...] = (
    pathlib.Path(__file__).resolve().parent.parent.parent / "pkg" / "finance",
    pathlib.Path(__file__).resolve().parent.parent.parent / "pkg" / "forecast",
)


def _is_float_call(node: ast.AST) -> bool:
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "float"


def _is_decimal_of_str(node: ast.AST) -> bool:
    # Pattern: Decimal(str(...))  — launders a float into Decimal
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Decimal"):
        return False
    return any(
        isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name) and arg.func.id == "str"
        for arg in node.args
    )


def _is_isinstance_float(node: ast.AST) -> bool:
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "isinstance"):
        return False
    if len(node.args) != 2:
        return False
    second = node.args[1]
    if isinstance(second, ast.Name) and second.id == "float":
        return True
    if isinstance(second, ast.Tuple):
        return any(isinstance(el, ast.Name) and el.id == "float" for el in second.elts)
    return False


def test_no_float_in_money_modules() -> None:
    offenders: list[str] = []
    for root in ROOTS:
        for path in root.rglob("*.py"):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if _is_float_call(node):
                    offenders.append(f"{path}:{node.lineno}: float(...) call")
                elif _is_decimal_of_str(node):
                    offenders.append(f"{path}:{node.lineno}: Decimal(str(...)) — float laundering")
                elif _is_isinstance_float(node):
                    offenders.append(f"{path}:{node.lineno}: isinstance(..., float)")
    assert not offenders, "float leaks in pkg/finance or pkg/forecast:\n  " + "\n  ".join(offenders)
```

- [ ] **Step 2: Run to verify pass**

Run: `uv run pytest tests/architecture/test_no_floats_in_money.py -v`
Expected: 1 passed.

- [ ] **Step 3: Commit**

```bash
git add tests/architecture/test_no_floats_in_money.py
git commit -m "test(architecture): forbid float calls in pkg/finance and pkg/forecast

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 9: Architecture test — every `pkg/` module declares `__all__`

**Files:**
- Create: `tests/architecture/test_modules_declare_all.py`

- [ ] **Step 1: Write the test**

File: `tests/architecture/test_modules_declare_all.py`
```python
"""Enforces: every non-__init__ module under pkg/ declares __all__."""
from __future__ import annotations

import ast
import pathlib

PKG_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent / "pkg"


def test_every_module_declares_all() -> None:
    offenders: list[str] = []
    for path in PKG_ROOT.rglob("*.py"):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text())
        has_all = False
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "__all__":
                        has_all = True
        if not has_all:
            offenders.append(str(path))
    assert not offenders, "modules missing __all__:\n  " + "\n  ".join(offenders)
```

- [ ] **Step 2: Run to verify pass (only `pkg/finance/money.py` exists, and it declares `__all__`)**

Run: `uv run pytest tests/architecture/test_modules_declare_all.py -v`
Expected: 1 passed.

- [ ] **Step 3: Commit**

```bash
git add tests/architecture/test_modules_declare_all.py
git commit -m "test(architecture): require __all__ in every pkg module

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 10: `pkg/forecast/_power.py` — Decimal power helper (TDD)

**Files:**
- Create: `tests/pkg/forecast/test_power.py`
- Create: `pkg/forecast/_power.py`

- [ ] **Step 1: Write failing tests**

File: `tests/pkg/forecast/test_power.py`
```python
"""Tests for pkg.forecast._power.decimal_power."""
from decimal import Decimal

import pytest

from pkg.forecast._power import decimal_power


class TestDecimalPower:
    def test_integer_exponent(self) -> None:
        assert decimal_power(Decimal("2"), Decimal("3")) == Decimal("8")

    def test_zero_exponent_returns_one(self) -> None:
        assert decimal_power(Decimal("5"), Decimal("0")) == Decimal("1")

    def test_fractional_exponent_matches_math_pow_within_tolerance(self) -> None:
        # (1.07) ** (1/12) == 1.00565414538...
        result = decimal_power(Decimal("1.07"), Decimal(1) / Decimal(12))
        expected = Decimal("1.00565414538")
        assert abs(result - expected) < Decimal("1e-9")

    def test_negative_exponent(self) -> None:
        result = decimal_power(Decimal("2"), Decimal("-1"))
        assert abs(result - Decimal("0.5")) < Decimal("1e-9")

    def test_rejects_non_decimal_base(self) -> None:
        with pytest.raises(TypeError):
            decimal_power(2, Decimal("3"))  # type: ignore[arg-type]

    def test_rejects_non_decimal_exponent(self) -> None:
        with pytest.raises(TypeError):
            decimal_power(Decimal("2"), 3)  # type: ignore[arg-type]

    def test_rejects_non_positive_base_for_fractional_exp(self) -> None:
        with pytest.raises(ValueError, match="positive base"):
            decimal_power(Decimal("0"), Decimal("0.5"))
        with pytest.raises(ValueError, match="positive base"):
            decimal_power(Decimal("-1"), Decimal("0.5"))
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_power.py -v`
Expected: All tests fail with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `_power.py`**

File: `pkg/forecast/_power.py`
```python
"""Decimal power helper — supports fractional exponents via ln/exp."""
from __future__ import annotations

from decimal import Decimal

__all__ = ["decimal_power"]


def decimal_power(base: Decimal, exponent: Decimal) -> Decimal:
    """Compute ``base ** exponent`` in pure Decimal arithmetic.

    For non-integer exponents, uses the identity ``base**exp = exp(exp * ln(base))``,
    which Python's :mod:`decimal` supports at the configured context precision
    (default 28 digits).

    Args:
        base: The base; must be positive when ``exponent`` is non-integer.
        exponent: The exponent.

    Returns:
        Decimal result.

    Raises:
        TypeError: If either argument is not Decimal.
        ValueError: If base is non-positive and exponent is non-integer.
    """
    if type(base) is not Decimal:
        raise TypeError(f"base must be Decimal, got {type(base).__name__}")
    if type(exponent) is not Decimal:
        raise TypeError(f"exponent must be Decimal, got {type(exponent).__name__}")

    if exponent == exponent.to_integral_value():
        return base ** int(exponent)

    if base <= 0:
        raise ValueError("positive base required for non-integer exponent")

    return (exponent * base.ln()).exp()
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_power.py -v`
Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/_power.py tests/pkg/forecast/test_power.py
git commit -m "feat(pkg/forecast): add Decimal power helper with ln/exp fallback

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 11: `compounding.annual_to_monthly_rate` (TDD)

**Files:**
- Create: `tests/pkg/forecast/test_compounding.py`
- Create: `pkg/forecast/compounding.py`

- [ ] **Step 1: Write failing tests**

File: `tests/pkg/forecast/test_compounding.py`
```python
"""Tests for pkg.forecast.compounding.annual_to_monthly_rate."""
from decimal import Decimal

import pytest

from pkg.forecast.compounding import annual_to_monthly_rate


class TestAnnualToMonthlyRate:
    def test_zero_annual_rate_is_zero_monthly(self) -> None:
        assert annual_to_monthly_rate(Decimal("0")) == Decimal("0")

    def test_seven_percent_annual(self) -> None:
        # Legacy float: (1.07) ** (1/12) - 1 = 0.0056541453828...
        result = annual_to_monthly_rate(Decimal("0.07"))
        assert abs(result - Decimal("0.00565414538")) < Decimal("1e-9")

    def test_four_percent_annual(self) -> None:
        # (1.04) ** (1/12) - 1 = 0.003273739...
        result = annual_to_monthly_rate(Decimal("0.04"))
        assert abs(result - Decimal("0.00327373978")) < Decimal("1e-9")

    def test_rejects_float(self) -> None:
        with pytest.raises(TypeError):
            annual_to_monthly_rate(0.07)  # type: ignore[arg-type]

    def test_rejects_int(self) -> None:
        with pytest.raises(TypeError):
            annual_to_monthly_rate(7)  # type: ignore[arg-type]

    def test_negative_annual_rate_rejected(self) -> None:
        with pytest.raises(ValueError, match="annual_rate must be > -1"):
            annual_to_monthly_rate(Decimal("-1.5"))
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_compounding.py -v`
Expected: All tests fail with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `compounding.py`**

File: `pkg/forecast/compounding.py`
```python
"""Compounding rate conversions."""
from __future__ import annotations

from decimal import Decimal

from pkg.forecast._power import decimal_power

__all__ = ["annual_to_monthly_rate"]

_ONE = Decimal(1)
_TWELVE = Decimal(12)


def annual_to_monthly_rate(annual_rate: Decimal) -> Decimal:
    """Convert an annual CAGR (as a fractional Decimal) to an effective monthly rate.

    Formula: ``i_m = (1 + r_a) ** (1/12) - 1``.

    Args:
        annual_rate: Annual rate as a Decimal fraction (0.07 for 7%).

    Returns:
        The effective monthly rate as a Decimal.

    Raises:
        TypeError: If ``annual_rate`` is not a Decimal.
        ValueError: If ``annual_rate <= -1`` (ln(0) or ln of negative is undefined).
    """
    if type(annual_rate) is not Decimal:
        raise TypeError(
            f"annual_rate must be Decimal, got {type(annual_rate).__name__}"
        )
    if annual_rate <= Decimal("-1"):
        raise ValueError("annual_rate must be > -1")
    return decimal_power(_ONE + annual_rate, _ONE / _TWELVE) - _ONE
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_compounding.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/compounding.py tests/pkg/forecast/test_compounding.py
git commit -m "feat(pkg/forecast): port annual_to_monthly_rate to Decimal

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 12: `annuity.fv_annuity` (TDD)

**Files:**
- Create: `tests/pkg/forecast/test_annuity.py`
- Create: `pkg/forecast/annuity.py`

- [ ] **Step 1: Write failing tests**

File: `tests/pkg/forecast/test_annuity.py`
```python
"""Tests for pkg.forecast.annuity."""
from decimal import Decimal

import pytest

from pkg.finance.money import Money
from pkg.forecast.annuity import fv_annuity


TWD = "TWD"


class TestFvAnnuity:
    def test_zero_months_returns_zero(self) -> None:
        assert fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=0,
        ) == Money(Decimal("0"), TWD)

    def test_zero_rate_is_linear_sum(self) -> None:
        assert fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0"),
            months=12,
        ) == Money(Decimal("1200"), TWD)

    def test_ordinary_annuity_known_value(self) -> None:
        # Legacy float: 100 * ((1.005**12 - 1)/0.005) = 1233.5562...
        result = fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
        )
        assert abs(result.amount - Decimal("1233.5562")) < Decimal("0.001")

    def test_annuity_due_multiplies_by_one_plus_rate(self) -> None:
        ordinary = fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
            due=False,
        )
        due = fv_annuity(
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
            due=True,
        )
        expected = ordinary.amount * Decimal("1.005")
        assert abs(due.amount - expected) < Decimal("0.001")

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be >= 0"):
            fv_annuity(
                pmt=Money(Decimal("100"), TWD),
                monthly_rate=Decimal("0.005"),
                months=-1,
            )

    def test_due_is_keyword_only(self) -> None:
        # Passing `due` positionally must raise TypeError (keyword-only).
        with pytest.raises(TypeError):
            fv_annuity(Money(Decimal("100"), TWD), Decimal("0.005"), 12, True)  # type: ignore[misc]
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_annuity.py -v`
Expected: All fail (`fv_annuity` does not exist).

- [ ] **Step 3: Implement `annuity.py` (`fv_annuity` only for now)**

File: `pkg/forecast/annuity.py`
```python
"""Annuity and growth-simulation functions."""
from __future__ import annotations

from decimal import Decimal

from pkg.finance.money import Money

__all__ = ["fv_annuity"]

_ZERO = Decimal(0)
_ONE = Decimal(1)


def fv_annuity(
    pmt: Money,
    monthly_rate: Decimal,
    months: int,
    *,
    due: bool = False,
) -> Money:
    """Future value of a level-payment annuity, monthly compounding.

    Formula: ``FV = pmt * ((1+i)**n - 1)/i``; if ``due`` is True, multiply by ``(1+i)``.
    When ``i == 0``, degenerate to ``pmt * n``.

    Args:
        pmt: Level monthly contribution.
        monthly_rate: Effective monthly rate as a Decimal fraction.
        months: Number of compounding periods; must be >= 0.
        due: If True, annuity-due (deposit at period start); default ordinary (end).

    Returns:
        Future value as Money (same currency as ``pmt``).

    Raises:
        ValueError: If ``months < 0``.
    """
    if months < 0:
        raise ValueError("months must be >= 0")
    if months == 0:
        return Money(_ZERO, pmt.currency)
    i = monthly_rate
    n = months
    if i == _ZERO:
        return pmt * Decimal(n)
    factor = ((_ONE + i) ** n - _ONE) / i
    if due:
        factor *= _ONE + i
    return pmt * factor
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_annuity.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/annuity.py tests/pkg/forecast/test_annuity.py
git commit -m "feat(pkg/forecast): port fv_annuity to Money/Decimal

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 13: `annuity.fv_with_principal` (TDD)

**Files:**
- Modify: `tests/pkg/forecast/test_annuity.py` (append)
- Modify: `pkg/forecast/annuity.py`

- [ ] **Step 1: Append failing tests**

Append to `tests/pkg/forecast/test_annuity.py`:
```python


from pkg.forecast.annuity import fv_with_principal  # noqa: E402


class TestFvWithPrincipal:
    def test_zero_months_returns_pv(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        result = fv_with_principal(
            pv=pv,
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=0,
        )
        assert result == pv

    def test_known_value(self) -> None:
        # Legacy: 1000*(1.005)**12 + 100*((1.005)**12-1)/0.005 = 2295.234...
        result = fv_with_principal(
            pv=Money(Decimal("1000"), TWD),
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
        )
        assert abs(result.amount - Decimal("2295.2340")) < Decimal("0.01")

    def test_currency_mismatch_raises(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            fv_with_principal(
                pv=Money(Decimal("1000"), "TWD"),
                pmt=Money(Decimal("100"), "USD"),
                monthly_rate=Decimal("0.005"),
                months=12,
            )

    def test_zero_rate_linear(self) -> None:
        result = fv_with_principal(
            pv=Money(Decimal("1000"), TWD),
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0"),
            months=12,
        )
        assert result == Money(Decimal("2200"), TWD)

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be >= 0"):
            fv_with_principal(
                pv=Money(Decimal("1000"), TWD),
                pmt=Money(Decimal("100"), TWD),
                monthly_rate=Decimal("0.005"),
                months=-1,
            )
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_annuity.py::TestFvWithPrincipal -v`
Expected: All fail (`fv_with_principal` does not exist).

- [ ] **Step 3: Extend `annuity.py`**

Update `pkg/forecast/annuity.py` `__all__` and append function:
```python
# Replace __all__ line with:
__all__ = ["fv_annuity", "fv_with_principal"]
```

Append (end of file):
```python


def fv_with_principal(
    pv: Money,
    pmt: Money,
    monthly_rate: Decimal,
    months: int,
    *,
    due: bool = False,
) -> Money:
    """Future value of an initial principal plus a level annuity.

    Formula: ``FV = pv*(1+i)**n + fv_annuity(pmt, i, n, due)``.

    Args:
        pv: Initial principal.
        pmt: Level monthly contribution (same currency as ``pv``).
        monthly_rate: Effective monthly rate as a Decimal fraction.
        months: Number of compounding periods; must be >= 0.
        due: If True, contributions at period start.

    Returns:
        Future value as Money (currency matches ``pv``).

    Raises:
        ValueError: If currencies mismatch or ``months < 0``.
    """
    if pv.currency != pmt.currency:
        raise ValueError(
            f"currency mismatch: {pv.currency} vs {pmt.currency}"
        )
    if months < 0:
        raise ValueError("months must be >= 0")
    if months == 0:
        return pv
    growth = pv * ((_ONE + monthly_rate) ** months)
    return growth + fv_annuity(pmt, monthly_rate, months, due=due)
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_annuity.py -v`
Expected: 11 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/annuity.py tests/pkg/forecast/test_annuity.py
git commit -m "feat(pkg/forecast): port fv_with_principal to Money/Decimal

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 14: `annuity.solve_pmt_for_target_fv` (TDD)

**Files:**
- Modify: `tests/pkg/forecast/test_annuity.py` (append)
- Modify: `pkg/forecast/annuity.py`

- [ ] **Step 1: Append failing tests**

Append to `tests/pkg/forecast/test_annuity.py`:
```python


from pkg.forecast.annuity import solve_pmt_for_target_fv  # noqa: E402


class TestSolvePmtForTargetFv:
    def test_solve_round_trips_with_fv_with_principal(self) -> None:
        pv = Money(Decimal("10000"), TWD)
        target = Money(Decimal("100000"), TWD)
        rate = Decimal("0.005")
        months = 120
        pmt = solve_pmt_for_target_fv(
            fv_target=target, pv=pv, monthly_rate=rate, months=months
        )
        # Plugging pmt back into fv_with_principal should recover target (within quant drift)
        back = fv_with_principal(pv=pv, pmt=pmt, monthly_rate=rate, months=months)
        assert abs(back.amount - target.amount) < Decimal("0.01")

    def test_zero_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be > 0"):
            solve_pmt_for_target_fv(
                fv_target=Money(Decimal("100000"), TWD),
                pv=Money(Decimal("10000"), TWD),
                monthly_rate=Decimal("0.005"),
                months=0,
            )

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be > 0"):
            solve_pmt_for_target_fv(
                fv_target=Money(Decimal("100000"), TWD),
                pv=Money(Decimal("10000"), TWD),
                monthly_rate=Decimal("0.005"),
                months=-5,
            )

    def test_currency_mismatch_raises(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            solve_pmt_for_target_fv(
                fv_target=Money(Decimal("100000"), "USD"),
                pv=Money(Decimal("10000"), "TWD"),
                monthly_rate=Decimal("0.005"),
                months=120,
            )

    def test_zero_rate_is_linear(self) -> None:
        # Target = pv + pmt*n  →  pmt = (target - pv)/n
        pmt = solve_pmt_for_target_fv(
            fv_target=Money(Decimal("2200"), TWD),
            pv=Money(Decimal("1000"), TWD),
            monthly_rate=Decimal("0"),
            months=12,
        )
        assert pmt == Money(Decimal("100"), TWD)
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_annuity.py::TestSolvePmtForTargetFv -v`
Expected: All fail (`solve_pmt_for_target_fv` does not exist).

- [ ] **Step 3: Extend `annuity.py`**

Update `__all__`:
```python
__all__ = ["fv_annuity", "fv_with_principal", "solve_pmt_for_target_fv"]
```

Append (end of file):
```python


_FACTOR_FLOOR = Decimal("1e-12")


def solve_pmt_for_target_fv(
    fv_target: Money,
    pv: Money,
    monthly_rate: Decimal,
    months: int,
    *,
    due: bool = False,
) -> Money:
    """Solve for the level monthly contribution that reaches ``fv_target``.

    Given starting principal ``pv`` and ``months`` periods of monthly rate
    ``monthly_rate``, returns the ``pmt`` such that
    ``fv_with_principal(pv, pmt, monthly_rate, months, due) == fv_target``.

    Args:
        fv_target: Desired future value.
        pv: Starting principal.
        monthly_rate: Effective monthly rate as Decimal fraction.
        months: Number of periods; must be > 0.
        due: If True, deposits at period start.

    Returns:
        Required monthly PMT as Money (same currency).

    Raises:
        ValueError: On currency mismatch, ``months <= 0``, or degenerate factor.
    """
    if fv_target.currency != pv.currency:
        raise ValueError(
            f"currency mismatch: {fv_target.currency} vs {pv.currency}"
        )
    if months <= 0:
        raise ValueError("months must be > 0")
    i = monthly_rate
    n = months
    if i == _ZERO:
        factor = Decimal(n)
    else:
        factor = ((_ONE + i) ** n - _ONE) / i
        if due:
            factor *= _ONE + i
    if abs(factor) < _FACTOR_FLOOR:
        raise ValueError("factor too small to solve for pmt")
    numerator = fv_target.amount - pv.amount * ((_ONE + i) ** n)
    return Money(numerator / factor, fv_target.currency)
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_annuity.py -v`
Expected: 16 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/annuity.py tests/pkg/forecast/test_annuity.py
git commit -m "feat(pkg/forecast): port solve_pmt_for_target_fv to Money/Decimal

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 15: `annuity.simulate_growth` (TDD)

**Files:**
- Modify: `tests/pkg/forecast/test_annuity.py` (append)
- Modify: `pkg/forecast/annuity.py`

- [ ] **Step 1: Append failing tests**

Append to `tests/pkg/forecast/test_annuity.py`:
```python


from pkg.forecast.annuity import simulate_growth  # noqa: E402


class TestSimulateGrowth:
    def test_zero_months_returns_pv_only(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        assert simulate_growth(
            pv=pv,
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=0,
        ) == [pv]

    def test_length_is_months_plus_one(self) -> None:
        paths = simulate_growth(
            pv=Money(Decimal("1000"), TWD),
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=12,
        )
        assert len(paths) == 13

    def test_first_element_is_pv(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        paths = simulate_growth(
            pv=pv, pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"), months=12,
        )
        assert paths[0] == pv

    def test_last_element_matches_fv_with_principal(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        pmt = Money(Decimal("100"), TWD)
        i = Decimal("0.005")
        n = 12
        paths = simulate_growth(pv=pv, pmt=pmt, monthly_rate=i, months=n)
        closed = fv_with_principal(pv=pv, pmt=pmt, monthly_rate=i, months=n)
        assert abs(paths[-1].amount - closed.amount) < Decimal("0.01")

    def test_monotonic_non_decreasing_under_positive_rate(self) -> None:
        paths = simulate_growth(
            pv=Money(Decimal("1000"), TWD),
            pmt=Money(Decimal("100"), TWD),
            monthly_rate=Decimal("0.005"),
            months=24,
        )
        for prev, curr in zip(paths, paths[1:], strict=True):
            assert curr.amount >= prev.amount

    def test_annuity_due_vs_ordinary_diverges(self) -> None:
        pv = Money(Decimal("1000"), TWD)
        pmt = Money(Decimal("100"), TWD)
        i = Decimal("0.005")
        ordinary = simulate_growth(pv=pv, pmt=pmt, monthly_rate=i, months=24, due=False)
        due = simulate_growth(pv=pv, pmt=pmt, monthly_rate=i, months=24, due=True)
        # Annuity-due ends higher (deposit earns interest for one extra period)
        assert due[-1].amount > ordinary[-1].amount

    def test_currency_mismatch_raises(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            simulate_growth(
                pv=Money(Decimal("1000"), "TWD"),
                pmt=Money(Decimal("100"), "USD"),
                monthly_rate=Decimal("0.005"),
                months=12,
            )

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be >= 0"):
            simulate_growth(
                pv=Money(Decimal("1000"), TWD),
                pmt=Money(Decimal("100"), TWD),
                monthly_rate=Decimal("0.005"),
                months=-1,
            )
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_annuity.py::TestSimulateGrowth -v`
Expected: All fail (`simulate_growth` does not exist).

- [ ] **Step 3: Extend `annuity.py`**

Update `__all__`:
```python
__all__ = [
    "fv_annuity",
    "fv_with_principal",
    "solve_pmt_for_target_fv",
    "simulate_growth",
]
```

Append (end of file):
```python


def simulate_growth(
    pv: Money,
    pmt: Money,
    monthly_rate: Decimal,
    months: int,
    *,
    due: bool = False,
) -> list[Money]:
    """Simulate monthly balance path for a compounding annuity with principal.

    Returns a list of length ``months + 1`` where element ``k`` is the balance
    at the end of month ``k`` (element 0 is ``pv``).

    Args:
        pv: Starting principal.
        pmt: Monthly contribution (same currency as ``pv``).
        monthly_rate: Effective monthly rate as Decimal fraction.
        months: Number of simulation steps; must be >= 0.
        due: If True, contribution is added at the start of each month (grows that month).

    Returns:
        List of Money balances, length ``months + 1``.

    Raises:
        ValueError: On currency mismatch or ``months < 0``.
    """
    if pv.currency != pmt.currency:
        raise ValueError(
            f"currency mismatch: {pv.currency} vs {pmt.currency}"
        )
    if months < 0:
        raise ValueError("months must be >= 0")
    currency = pv.currency
    balance_raw = pv.amount
    pmt_raw = pmt.amount
    rate = monthly_rate
    balances: list[Money] = [pv]
    for _ in range(months):
        if due:
            balance_raw = (balance_raw + pmt_raw) * (_ONE + rate)
        else:
            balance_raw = balance_raw * (_ONE + rate) + pmt_raw
        balances.append(Money(balance_raw, currency))
    return balances
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_annuity.py -v`
Expected: 24 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/annuity.py tests/pkg/forecast/test_annuity.py
git commit -m "feat(pkg/forecast): port simulate_growth to Money/Decimal

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 16: `dividends` module (TDD, two functions)

**Files:**
- Create: `tests/pkg/forecast/test_dividends.py`
- Create: `pkg/forecast/dividends.py`

- [ ] **Step 1: Write failing tests**

File: `tests/pkg/forecast/test_dividends.py`
```python
"""Tests for pkg.forecast.dividends."""
from decimal import Decimal

import pytest

from pkg.finance.money import Money
from pkg.forecast.dividends import (
    monthly_dividend_income,
    required_principal_for_dividend,
)


TWD = "TWD"


class TestMonthlyDividendIncome:
    def test_known_value(self) -> None:
        # 1,000,000 * 4% / 12 = 3333.3333...
        result = monthly_dividend_income(
            principal=Money(Decimal("1000000"), TWD),
            annual_yield=Decimal("0.04"),
        )
        assert result == Money(Decimal("3333.3333"), TWD)

    def test_zero_yield_gives_zero(self) -> None:
        assert monthly_dividend_income(
            principal=Money(Decimal("1000000"), TWD),
            annual_yield=Decimal("0"),
        ) == Money(Decimal("0"), TWD)

    def test_rejects_float_yield(self) -> None:
        with pytest.raises(TypeError):
            monthly_dividend_income(
                principal=Money(Decimal("1000000"), TWD),
                annual_yield=0.04,  # type: ignore[arg-type]
            )


class TestRequiredPrincipalForDividend:
    def test_known_value(self) -> None:
        # 5000 * 12 / 0.04 = 1,500,000
        result = required_principal_for_dividend(
            target_monthly=Money(Decimal("5000"), TWD),
            annual_yield=Decimal("0.04"),
        )
        assert result == Money(Decimal("1500000"), TWD)

    def test_zero_yield_raises(self) -> None:
        with pytest.raises(ValueError, match="annual_yield must be > 0"):
            required_principal_for_dividend(
                target_monthly=Money(Decimal("5000"), TWD),
                annual_yield=Decimal("0"),
            )

    def test_negative_yield_raises(self) -> None:
        with pytest.raises(ValueError, match="annual_yield must be > 0"):
            required_principal_for_dividend(
                target_monthly=Money(Decimal("5000"), TWD),
                annual_yield=Decimal("-0.01"),
            )

    def test_rejects_float_yield(self) -> None:
        with pytest.raises(TypeError):
            required_principal_for_dividend(
                target_monthly=Money(Decimal("5000"), TWD),
                annual_yield=0.04,  # type: ignore[arg-type]
            )
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_dividends.py -v`
Expected: All fail with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `dividends.py`**

File: `pkg/forecast/dividends.py`
```python
"""Dividend-income calculations."""
from __future__ import annotations

from decimal import Decimal

from pkg.finance.money import Money

__all__ = [
    "monthly_dividend_income",
    "required_principal_for_dividend",
]

_TWELVE = Decimal(12)


def _require_decimal_rate(value: Decimal, name: str) -> None:
    if type(value) is not Decimal:
        raise TypeError(f"{name} must be Decimal, got {type(value).__name__}")


def monthly_dividend_income(principal: Money, annual_yield: Decimal) -> Money:
    """Estimate monthly dividend income from a principal and an annual yield.

    Args:
        principal: Invested principal.
        annual_yield: Annual yield as Decimal fraction (0.04 for 4%).

    Returns:
        Monthly income as Money.

    Raises:
        TypeError: If ``annual_yield`` is not a Decimal.
    """
    _require_decimal_rate(annual_yield, "annual_yield")
    return principal * (annual_yield / _TWELVE)


def required_principal_for_dividend(
    target_monthly: Money, annual_yield: Decimal
) -> Money:
    """Principal required to generate ``target_monthly`` from ``annual_yield``.

    Args:
        target_monthly: Desired monthly dividend income.
        annual_yield: Annual yield as Decimal fraction; must be > 0.

    Returns:
        Required principal as Money.

    Raises:
        TypeError: If ``annual_yield`` is not a Decimal.
        ValueError: If ``annual_yield <= 0``.
    """
    _require_decimal_rate(annual_yield, "annual_yield")
    if annual_yield <= Decimal(0):
        raise ValueError("annual_yield must be > 0")
    annual_target = target_monthly.amount * _TWELVE
    return Money(annual_target / annual_yield, target_monthly.currency)
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_dividends.py -v`
Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/dividends.py tests/pkg/forecast/test_dividends.py
git commit -m "feat(pkg/forecast): port dividend calculators to Money/Decimal

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 17: `retirement.monthly_withdraw_for_years` and `swr_monthly` (TDD)

**Files:**
- Create: `tests/pkg/forecast/test_retirement.py`
- Create: `pkg/forecast/retirement.py`

- [ ] **Step 1: Write failing tests**

File: `tests/pkg/forecast/test_retirement.py`
```python
"""Tests for pkg.forecast.retirement."""
from decimal import Decimal

import pytest

from pkg.finance.money import Money
from pkg.forecast.retirement import monthly_withdraw_for_years, swr_monthly


TWD = "TWD"


class TestMonthlyWithdrawForYears:
    def test_known_value(self) -> None:
        # corpus=1M, 4% annual, 30 years -> ~4732.97 monthly
        result = monthly_withdraw_for_years(
            corpus=Money(Decimal("1000000"), TWD),
            annual_rate=Decimal("0.04"),
            years=30,
        )
        # Allow some tolerance for Decimal ln/exp vs float
        assert abs(result.amount - Decimal("4732.97")) < Decimal("0.05")

    def test_zero_rate_equals_corpus_over_months(self) -> None:
        # corpus / months (10 years = 120 months)
        result = monthly_withdraw_for_years(
            corpus=Money(Decimal("120000"), TWD),
            annual_rate=Decimal("0"),
            years=10,
        )
        assert result == Money(Decimal("1000"), TWD)

    def test_zero_years_raises(self) -> None:
        with pytest.raises(ValueError, match="years must be > 0"):
            monthly_withdraw_for_years(
                corpus=Money(Decimal("1000000"), TWD),
                annual_rate=Decimal("0.04"),
                years=0,
            )

    def test_negative_years_raises(self) -> None:
        with pytest.raises(ValueError, match="years must be > 0"):
            monthly_withdraw_for_years(
                corpus=Money(Decimal("1000000"), TWD),
                annual_rate=Decimal("0.04"),
                years=-5,
            )


class TestSwrMonthly:
    def test_four_percent_swr(self) -> None:
        # 1M * 4% / 12 = 3333.33
        result = swr_monthly(
            corpus=Money(Decimal("1000000"), TWD),
            swr_rate=Decimal("0.04"),
        )
        assert result == Money(Decimal("3333.3333"), TWD)

    def test_zero_swr_gives_zero(self) -> None:
        assert swr_monthly(
            corpus=Money(Decimal("1000000"), TWD),
            swr_rate=Decimal("0"),
        ) == Money(Decimal("0"), TWD)

    def test_rejects_float_swr(self) -> None:
        with pytest.raises(TypeError):
            swr_monthly(
                corpus=Money(Decimal("1000000"), TWD),
                swr_rate=0.04,  # type: ignore[arg-type]
            )
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_retirement.py -v`
Expected: All fail with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `retirement.py` (partial — two functions)**

File: `pkg/forecast/retirement.py`
```python
"""Retirement drawdown and safe-withdrawal calculations."""
from __future__ import annotations

from decimal import Decimal

from pkg.finance.money import Money
from pkg.forecast.compounding import annual_to_monthly_rate

__all__ = [
    "monthly_withdraw_for_years",
    "swr_monthly",
]

_ZERO = Decimal(0)
_ONE = Decimal(1)
_TWELVE = Decimal(12)


def _require_decimal_rate(value: Decimal, name: str) -> None:
    if type(value) is not Decimal:
        raise TypeError(f"{name} must be Decimal, got {type(value).__name__}")


def monthly_withdraw_for_years(
    corpus: Money, annual_rate: Decimal, years: int
) -> Money:
    """Fixed-term retirement withdrawal (ordinary annuity).

    Formula: ``monthly = corpus * j / (1 - (1+j)**-m)`` where ``j`` is the
    effective monthly rate and ``m = years * 12``. Degenerates to ``corpus / m``
    when ``j == 0``.

    Args:
        corpus: Retirement corpus.
        annual_rate: Annual rate as Decimal fraction.
        years: Number of retirement years; must be > 0.

    Returns:
        Monthly withdrawal as Money.

    Raises:
        TypeError: If ``annual_rate`` is not a Decimal.
        ValueError: If ``years <= 0``.
    """
    _require_decimal_rate(annual_rate, "annual_rate")
    if years <= 0:
        raise ValueError("years must be > 0")
    m = years * 12
    j = annual_to_monthly_rate(annual_rate)
    if j == _ZERO:
        return Money(corpus.amount / Decimal(m), corpus.currency)
    denom = _ONE - (_ONE + j) ** (-m)
    return Money(corpus.amount * j / denom, corpus.currency)


def swr_monthly(corpus: Money, swr_rate: Decimal) -> Money:
    """Safe-withdrawal rate (SWR) monthly income.

    Args:
        corpus: Retirement corpus.
        swr_rate: Annual SWR as Decimal fraction (e.g. 0.04 for 4%).

    Returns:
        Monthly withdrawal.

    Raises:
        TypeError: If ``swr_rate`` is not a Decimal.
    """
    _require_decimal_rate(swr_rate, "swr_rate")
    return corpus * (swr_rate / _TWELVE)
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_retirement.py -v`
Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/retirement.py tests/pkg/forecast/test_retirement.py
git commit -m "feat(pkg/forecast): port monthly_withdraw_for_years and swr_monthly

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 18: `retirement.simulate_drawdown` (TDD)

**Files:**
- Modify: `tests/pkg/forecast/test_retirement.py` (append)
- Modify: `pkg/forecast/retirement.py`

- [ ] **Step 1: Append failing tests**

Append to `tests/pkg/forecast/test_retirement.py`:
```python


from pkg.forecast.retirement import simulate_drawdown  # noqa: E402


class TestSimulateDrawdown:
    def test_zero_months_returns_corpus_only(self) -> None:
        corpus = Money(Decimal("1000000"), TWD)
        assert simulate_drawdown(
            corpus=corpus,
            monthly_withdraw=Money(Decimal("4000"), TWD),
            annual_rate=Decimal("0.04"),
            months=0,
        ) == [corpus]

    def test_length_matches_months_plus_one_when_not_depleted(self) -> None:
        paths = simulate_drawdown(
            corpus=Money(Decimal("1000000"), TWD),
            monthly_withdraw=Money(Decimal("1000"), TWD),
            annual_rate=Decimal("0.04"),
            months=24,
        )
        assert len(paths) == 25

    def test_stops_at_depletion(self) -> None:
        # Corpus depletes quickly under heavy withdraw & zero return
        paths = simulate_drawdown(
            corpus=Money(Decimal("10000"), TWD),
            monthly_withdraw=Money(Decimal("2000"), TWD),
            annual_rate=Decimal("0"),
            months=100,
        )
        # Balance hits 0 around month 5 (10000 / 2000)
        assert paths[-1].amount == Decimal("0")
        assert len(paths) < 100  # stopped early

    def test_currency_mismatch_raises(self) -> None:
        with pytest.raises(ValueError, match="currency mismatch"):
            simulate_drawdown(
                corpus=Money(Decimal("1000000"), "TWD"),
                monthly_withdraw=Money(Decimal("1000"), "USD"),
                annual_rate=Decimal("0.04"),
                months=24,
            )

    def test_negative_months_raises(self) -> None:
        with pytest.raises(ValueError, match="months must be >= 0"):
            simulate_drawdown(
                corpus=Money(Decimal("1000000"), TWD),
                monthly_withdraw=Money(Decimal("1000"), TWD),
                annual_rate=Decimal("0.04"),
                months=-1,
            )

    def test_monotonic_when_withdrawal_exceeds_growth(self) -> None:
        paths = simulate_drawdown(
            corpus=Money(Decimal("100000"), TWD),
            monthly_withdraw=Money(Decimal("5000"), TWD),
            annual_rate=Decimal("0.01"),
            months=24,
        )
        # Balance non-increasing month-over-month
        for prev, curr in zip(paths, paths[1:], strict=True):
            assert curr.amount <= prev.amount
```

- [ ] **Step 2: Run to verify tests fail**

Run: `uv run pytest tests/pkg/forecast/test_retirement.py::TestSimulateDrawdown -v`
Expected: All fail (`simulate_drawdown` does not exist).

- [ ] **Step 3: Extend `retirement.py`**

Update `__all__`:
```python
__all__ = [
    "monthly_withdraw_for_years",
    "swr_monthly",
    "simulate_drawdown",
]
```

Append (end of file):
```python


def simulate_drawdown(
    corpus: Money,
    monthly_withdraw: Money,
    annual_rate: Decimal,
    months: int,
) -> list[Money]:
    """Simulate balance path during retirement withdrawals.

    Each month: corpus grows at the monthly rate derived from ``annual_rate``,
    then ``monthly_withdraw`` is subtracted. If the balance hits or crosses zero,
    a final Money(0) is recorded and iteration stops early.

    Args:
        corpus: Starting corpus.
        monthly_withdraw: Level monthly withdrawal (same currency as corpus).
        annual_rate: Annual return rate as Decimal fraction.
        months: Number of months to simulate; must be >= 0.

    Returns:
        List of Money balances. Length is ``months + 1`` unless depletion
        occurred, in which case it is shorter and the final entry is ``Money(0)``.

    Raises:
        TypeError: If ``annual_rate`` is not a Decimal.
        ValueError: On currency mismatch or ``months < 0``.
    """
    _require_decimal_rate(annual_rate, "annual_rate")
    if corpus.currency != monthly_withdraw.currency:
        raise ValueError(
            f"currency mismatch: {corpus.currency} vs {monthly_withdraw.currency}"
        )
    if months < 0:
        raise ValueError("months must be >= 0")
    currency = corpus.currency
    j = annual_to_monthly_rate(annual_rate)
    balance_raw = corpus.amount
    withdraw_raw = monthly_withdraw.amount
    balances: list[Money] = [corpus]
    for _ in range(months):
        balance_raw = balance_raw * (_ONE + j) - withdraw_raw
        if balance_raw <= _ZERO:
            balances.append(Money(_ZERO, currency))
            break
        balances.append(Money(balance_raw, currency))
    return balances
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/pkg/forecast/test_retirement.py -v`
Expected: 13 passed.

- [ ] **Step 5: Commit**

```bash
git add pkg/forecast/retirement.py tests/pkg/forecast/test_retirement.py
git commit -m "feat(pkg/forecast): port simulate_drawdown with depletion stop

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 19: `/healthz` endpoint — real implementation (TDD)

**Files:**
- Create: `tests/apps/health/test_healthz.py`
- Modify: `apps/health/views.py`

- [ ] **Step 1: Write failing tests**

File: `tests/apps/health/test_healthz.py`
```python
"""Tests for the /healthz endpoint."""
from unittest.mock import patch

import pytest


@pytest.mark.django_db
def test_healthz_returns_200_when_db_up(client):  # type: ignore[no-untyped-def]
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_healthz_returns_503_when_db_down(client):  # type: ignore[no-untyped-def]
    with patch("apps.health.views.connection") as mock_conn:
        mock_conn.cursor.side_effect = Exception("db down")
        response = client.get("/healthz")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "down"}
```

- [ ] **Step 2: Run to verify first test passes-by-accident (stub returns `db: unknown`) so it actually fails**

Run: `uv run pytest tests/apps/health/test_healthz.py -v`
Expected: Both tests fail (first: `db` key is `unknown` not `ok`; second: same).

- [ ] **Step 3: Implement real `/healthz` view**

Overwrite `apps/health/views.py`:
```python
"""Health-check endpoints."""
from django.db import connection
from django.http import JsonResponse


def healthz(request):  # type: ignore[no-untyped-def]
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({"status": "ok", "db": "ok"}, status=200)
    except Exception:
        return JsonResponse({"status": "degraded", "db": "down"}, status=503)
```

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run pytest tests/apps/health/test_healthz.py -v`
Expected: 2 passed.

- [ ] **Step 5: Full test-suite smoke**

Run: `uv run pytest -v`
Expected: All tests pass (79 total — Money × 17, power × 7, compounding × 6, annuity × 24, dividends × 7, retirement × 13, healthz × 2, architecture × 3).

- [ ] **Step 6: Commit**

```bash
git add apps/health/views.py tests/apps/health/test_healthz.py
git commit -m "feat(apps/health): implement /healthz with db probe

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 20: Coverage gate script

**Files:**
- Create: `scripts/coverage_gate.sh`

- [ ] **Step 1: Write the gate script**

File: `scripts/coverage_gate.sh`
```bash
#!/usr/bin/env bash
# Enforce constitution Quality Gates:
#   total coverage >= 85%
#   patch coverage (new/modified files vs COVERAGE_BASE) >= 90%
#
# Prereqs: `coverage.xml` produced by a prior pytest run.
# Env:
#   COVERAGE_BASE  base git ref for diff (default: origin/main)
set -euo pipefail

TOTAL_MIN=85
PATCH_MIN=90
BASE="${COVERAGE_BASE:-origin/main}"

if [[ ! -f coverage.xml ]]; then
    echo "coverage.xml missing — run 'uv run pytest' first" >&2
    exit 2
fi

TOTAL=$(uv run python -c "
import xml.etree.ElementTree as ET
root = ET.parse('coverage.xml').getroot()
print(f\"{float(root.attrib['line-rate']) * 100:.2f}\")
")

echo "TOTAL coverage: ${TOTAL}% (min ${TOTAL_MIN}%)"
awk -v v="$TOTAL" -v m="$TOTAL_MIN" 'BEGIN{ if (v+0 < m+0) exit 1 }'

echo "Running diff-cover against ${BASE}..."
uv run diff-cover coverage.xml --compare-branch="$BASE" --fail-under="$PATCH_MIN"
```

- [ ] **Step 2: Make executable**

Run: `chmod +x scripts/coverage_gate.sh`

- [ ] **Step 3: Run it locally**

Run: `uv run pytest && bash scripts/coverage_gate.sh`
Expected: TOTAL ≥ 85%; diff-cover may say "no lines with coverage information" on the first run against origin/main since we're in a fresh branch with no remote base — that's OK locally. Will matter in CI where the PR branch has a real diff vs origin/main.

- [ ] **Step 4: Commit**

```bash
git add scripts/coverage_gate.sh
git commit -m "chore: add coverage gate enforcing >=85% total and >=90% patch

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 21: `Dockerfile` and `.dockerignore`

**Files:**
- Create: `Dockerfile`
- Create: `.dockerignore`

- [ ] **Step 1: Write `Dockerfile`**

File: `Dockerfile`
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
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod
COPY --chown=appuser:appuser . .
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8000/healthz || exit 1
CMD ["python", "-m", "gunicorn", "config.wsgi:application", "--workers=3", "--bind=0.0.0.0:8000"]
```

Note: `gunicorn` is not yet in dependencies. Add it in the next step.

- [ ] **Step 2: Add `gunicorn` to runtime dependencies**

Run: `uv add gunicorn`
Expected: `pyproject.toml` and `uv.lock` updated, `gunicorn` added to `[project.dependencies]`.

- [ ] **Step 3: Write `.dockerignore`**

File: `.dockerignore`
```
.git/
.gitignore
.venv/
.env
.env.*
!.env.example
__pycache__/
*.pyc
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
coverage.xml
htmlcov/
docs/
doc/
tests/
.github/
```

- [ ] **Step 4: Verify image builds (optional — skip if docker not available locally)**

Run: `docker build -t ssc:dev . 2>&1 | tail -20 || echo "docker not available, skipping"`
Expected: Successful build, or a skip message.

- [ ] **Step 5: Commit**

```bash
git add Dockerfile .dockerignore pyproject.toml uv.lock
git commit -m "chore: add multi-stage Dockerfile and gunicorn dependency

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 22: `docker-compose.yml` + dev override

**Files:**
- Create: `docker-compose.yml`
- Create: `docker-compose.override.yml`
- Create: `.env.example`

- [ ] **Step 1: Write `docker-compose.yml`**

File: `docker-compose.yml`
```yaml
services:
  app:
    build: .
    env_file: .env
    environment:
      DJANGO_SETTINGS_MODULE: config.settings.prod
      DATABASE_URL: postgres://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
    depends_on:
      db:
        condition: service_healthy
    networks: [internal]

  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks: [internal]

networks:
  internal:
    driver: bridge

volumes:
  pgdata:
```

- [ ] **Step 2: Write `docker-compose.override.yml` (dev profile, auto-loaded)**

File: `docker-compose.override.yml`
```yaml
services:
  app:
    environment:
      DJANGO_SETTINGS_MODULE: config.settings.dev
    command: ["python", "manage.py", "runserver", "0.0.0.0:8000"]
    ports:
      - "8000:8000"
    volumes:
      - .:/app
```

- [ ] **Step 3: Write `.env.example`**

File: `.env.example`
```
# Copy to .env and fill in. Never commit .env.
SECRET_KEY=replace-me-with-a-random-50-char-string
ALLOWED_HOSTS=localhost,127.0.0.1

POSTGRES_USER=app
POSTGRES_PASSWORD=app
POSTGRES_DB=app_dev

# Sub-project #5 (production ingress):
# TUNNEL_TOKEN=
# SENTRY_DSN=
```

- [ ] **Step 4: Smoke test compose (optional)**

Run: `docker compose config 2>&1 | head -30 || echo "docker not available, skipping"`
Expected: YAML parsed OK, or skip message.

- [ ] **Step 5: Commit**

```bash
git add docker-compose.yml docker-compose.override.yml .env.example
git commit -m "chore: add docker-compose dev profile (app + postgres 16)

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 23: GitHub Actions CI workflow

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Write the workflow**

File: `.github/workflows/ci.yml`
```yaml
name: ci

on:
  pull_request:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      db:
        image: postgres:16-alpine
        env:
          POSTGRES_USER: app
          POSTGRES_PASSWORD: app
          POSTGRES_DB: app_test
        options: >-
          --health-cmd "pg_isready -U app -d app_test"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports: ["5432:5432"]
    env:
      DATABASE_URL: postgres://app:app@localhost:5432/app_test
      DJANGO_SETTINGS_MODULE: config.settings.test
      SECRET_KEY: ci-secret-key
      CI: "true"
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - uses: astral-sh/setup-uv@v3
        with:
          enable-cache: true

      - name: Sync deps (frozen)
        run: uv sync --frozen

      - name: Ruff check
        run: uv run ruff check .

      - name: Ruff format --check
        run: uv run ruff format --check .

      - name: Mypy
        run: uv run mypy

      - name: Pytest
        run: uv run pytest

      - name: Coverage gate
        run: bash scripts/coverage_gate.sh
        env:
          COVERAGE_BASE: origin/${{ github.base_ref || 'main' }}

      - name: pip-audit
        run: uv run pip-audit --strict
```

- [ ] **Step 2: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: add github actions workflow with coverage gate and postgres 16

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 24: Retire legacy code; rewrite README

**Files:**
- Delete: `etf_saver_gui.py`
- Delete: `requirements.txt`
- Modify: `README.md`

- [ ] **Step 1: Capture legacy regression values before deletion (sanity)**

Before deleting, run the legacy script to verify our regression pins are correct:
```bash
uv run python -c "
import sys
sys.path.insert(0, '.')
# Create a minimal legacy-compatible shim by loading only the math portion
import ast, inspect
src = open('etf_saver_gui.py').read()
# Extract the math functions block (lines 82-173 per the spec)
# We only need numerical outputs; skip tkinter at import time.
# Easiest: read and exec math-only lines.
"
```

If the one-liner is fragile, skip it — the tests in Tasks 11–18 already pin the regression values with explicit tolerances. This step is defensive only.

- [ ] **Step 2: Delete legacy files**

Run: `rm etf_saver_gui.py requirements.txt`

- [ ] **Step 3: Rewrite `README.md`**

Overwrite `README.md`:
```markdown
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
```

- [ ] **Step 4: Run full suite to confirm nothing broke**

Run: `uv run pytest && uv run ruff check . && uv run mypy`
Expected: All pass.

- [ ] **Step 5: Commit**

```bash
git add -u README.md
git rm etf_saver_gui.py requirements.txt
git commit -m "chore: retire tkinter prototype; rewrite README for v0.1.0 scope

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 25: `CHANGELOG.md` and `docs/release-notes/0.1.0.md`

**Files:**
- Create: `CHANGELOG.md`
- Create: `docs/release-notes/0.1.0.md`

- [ ] **Step 1: Write `CHANGELOG.md`**

File: `CHANGELOG.md`
```markdown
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
```

- [ ] **Step 2: Write release notes**

Run: `mkdir -p docs/release-notes`

File: `docs/release-notes/0.1.0.md`
```markdown
# Release Notes — 0.1.0 (2026-04-19)

## Overview

First release under the v1.2.0 constitution. This is a **library-only** release:
the Django scaffold exists, the pure-math domain library is complete, CI gates
are wired, but there is no user-facing web application yet. That arrives in v0.2.0
(persistence + auth) and v0.3.0 (first forecast UI slice).

## What's included

- Django 5 + `uv` scaffold.
- `pkg/finance.Money` and the full ported forecast math library.
- `/healthz` endpoint.
- CI with coverage, type, lint, and audit gates against Postgres 16.

## What's not included (yet)

- Database models for holdings, transactions, forecast runs (sub-project #2).
- Authentication (sub-project #2).
- Any forecast UI (sub-project #3).
- Monte Carlo simulation (sub-project #4).
- Cloudflare Tunnel ingress, Sentry, backup automation (sub-project #5).

## Breaking changes

N/A — first release.

## Migration from the tkinter prototype

The tkinter calculator (`etf_saver_gui.py`) has been removed. Its math is
preserved in `pkg/forecast/` with the following signature changes:

- All money arguments and returns are `pkg.finance.money.Money`, not `float`.
- All rate arguments are `decimal.Decimal` **fractions** (0.07 for 7%), not
  percentages.
- `years` and `months` are `int`, not `float`.
- `simulate_drawdown` stops early at depletion (list length < `months + 1`).
- `solve_pmt_for_target_fv` with `months == 0` raises `ValueError` (previously
  silently returned meaningless output).

The UI replacement is a Django web application landing in v0.3.0.
```

- [ ] **Step 3: Commit**

```bash
git add CHANGELOG.md docs/release-notes/0.1.0.md
git commit -m "docs: add CHANGELOG and v0.1.0 release notes

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 26: Final verification — all quality gates green locally

**Files:** none modified

- [ ] **Step 1: Full local gate check**

Run each command in order:

```bash
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
bash scripts/coverage_gate.sh
uv run pip-audit --strict
```

Expected: every command exits 0. Any failure is a blocker; fix before marking the task complete.

- [ ] **Step 2: Push and verify CI passes**

Run: `git push -u origin claude/gallant-haibt-eae003`
Then open the PR in GitHub and wait for the `ci` workflow to finish green.

(If the branch name is different in your environment, adjust accordingly.)

- [ ] **Step 3: Acceptance checklist from spec §11**

Verify:

1. `uv sync --frozen` succeeds on a clean clone.
2. `uv run pytest` passes locally and in CI.
3. `bash scripts/coverage_gate.sh` passes.
4. Ruff + mypy + pip-audit all pass.
5. `docker compose up` starts `app` and `db`; `curl http://localhost:8000/healthz` returns 200.
6. `etf_saver_gui.py`, `requirements.txt`, matplotlib, and tkinter no longer appear.
7. `CHANGELOG.md` and `docs/release-notes/0.1.0.md` describe the 0.1.0 release.
8. Every function in the porting map exists at its new location with its new signature,
   has a NumPy-style docstring, and has happy/boundary/failure tests plus a known-value
   regression pin.

- [ ] **Step 4: No commit required**

This task is verification only. If everything passes, sub-project #1 is complete.

---

## Execution handoff

Plan complete and saved to `doc/design/plan/2026-04-19-scaffold-domain-kernel-plan.md`.

Two execution options:

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration.

**2. Inline Execution** — execute tasks in this session using `executing-plans`, batch execution with checkpoints.

Which approach?
