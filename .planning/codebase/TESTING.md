# TESTING.md

## Testing Overview

**Project:** `etf_saver_gui.py` - Single-file Python application

**Current State:** No test framework or test files exist.

---

## Testable Functions

The financial functions (lines 82-174) are **pure functions** with no side effects - ideal for unit testing:

| Function | Pure? | Testable Inputs |
|----------|-------|-----------------|
| `annual_to_monthly_rate()` | Yes | 0, 0.05, 0.10, 0.15, negative values |
| `fv_annuity()` | Yes | rate=0, rate>0, n_periods=0, due/ordinary |
| `fv_with_principal()` | Yes | Various rate/period combinations |
| `solve_pmt_for_target_fv()` | Yes | convergence cases, edge cases |
| `monthly_dividend_income()` | Yes | principal=0, various rates |
| `required_principal_for_dividend()` | Yes | income=0, various rates |
| `monthly_withdraw_for_years()` | Yes | **Negative result cases** |
| `swr_monthly()` | Yes | various corpus/swr combinations |
| `simulate_growth()` | Yes | array output validation |
| `simulate_drawdown()` | Yes | early depletion cases |

---

## Recommended Test Framework

**pytest** - lightweight, standard for Python

---

## Test Structure

```
tests/
├── __init__.py
├── test_financial_functions.py    # Pure function tests
├── test_integration.py            # GUI + calc integration
└── conftest.py                    # Shared fixtures
```

---

## Priority Test Cases

### High Priority (Known Bugs)

1. **`monthly_withdraw_for_years()` - negative balance**
   - Input: corpus=100000, rate=0.07, years=50
   - Expected: Should warn or error
   - Current: Returns negative value silently

2. **`simulate_drawdown()` - zero balance termination**
   - Input: small corpus, high withdrawal
   - Expected: Graceful handling
   - Current: Uses exact `balance > 0` comparison

### Medium Priority (Edge Cases)

3. **`annual_to_monthly_rate()` - precision**
   - Rate=0.07, verify monthly ≈ 0.005654 (5.65%)
   - Tolerance: 1e-10

4. **`solve_pmt_for_target_fv()` - convergence**
   - Test with various target_fv, rate, n_periods
   - Verify `1e-12` threshold is appropriate

5. **`simulate_growth()` - output shape**
   - Input: years=30
   - Expected: 30-element array (or 31 with year 0)

### Low Priority (Nice to Have)

6. Negative interest rates
7. Very large inputs (overflow)
8. Decimal precision vs float precision comparison

---

## Mocking Patterns

```python
# GUI tests would mock tkinter
import pytest
from unittest.mock import Mock, patch

@pytest.fixture
def mock_tk():
    with patch('tkinter.Tk') as mock:
        yield mock

@pytest.fixture
def mock_messagebox():
    with patch('tkinter.messagebox') as mock:
        yield mock
```

---

## Recommended Coverage Targets

| Component | Target |
|-----------|--------|
| Financial functions | 90%+ |
| PlotArea | 70%+ |
| ETFCalculatorApp | 50%+ (critical paths) |

---

## Running Tests

```bash
pytest tests/ -v
pytest tests/test_financial_functions.py -v
```

---

## Current Barriers to Testing

1. **Monolithic file** - Can't import financial functions without loading full GUI
2. **GUI state coupling** - Financial functions depend on no GUI state (already decoupled)
3. **No conftest.py** - No shared fixtures
4. **No requirements.txt** - No pytest declared as dependency

---

## Recommended First Step

Extract financial functions to `calculations.py` for testability:

```python
# calculations.py
def annual_to_monthly_rate(annual_rate):
    ...

def fv_annuity(...):
    ...
```

Then `etf_saver_gui.py` imports from `calculations.py`.
