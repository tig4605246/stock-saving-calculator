# STRUCTURE.md

## Codebase Structure

**Project:** `etf_saver_gui.py` - Single-file Python application (720 lines)

---

## File Overview

| Component | Lines | Purpose |
|-----------|-------|---------|
| Financial Functions | 82-174 | Pure FIRE calculation math |
| PlotArea Class | 178-216 | Matplotlib visualization |
| ETFCalculatorApp Class | 218-714 | Full GUI application |

---

## Financial Functions (lines 82-174)

### Accumulation Phase
| Function | Lines | Signature |
|----------|-------|-----------|
| `annual_to_monthly_rate()` | 84-88 | `(annual_rate: float) -> float` |
| `fv_annuity()` | 90-100 | `(rate, n_periods, pmt, pv, due) -> float` |
| `fv_with_principal()` | 102-104 | `(principal, rate, n_periods, monthly_pmt) -> float` |
| `solve_pmt_for_target_fv()` | 106-115 | `(target_fv, rate, n_periods, principal) -> float` |

### Income/Withdrawal Phase
| Function | Lines | Signature |
|----------|-------|-----------|
| `monthly_dividend_income()` | 117-120 | `(principal, annual_rate) -> float` |
| `required_principal_for_dividend()` | 122-127 | `(monthly_income, annual_rate) -> float` |
| `monthly_withdraw_for_years()` | 129-137 | `(corpus, annual_rate, years) -> float` |
| `swr_monthly()` | 140-142 | `(corpus, swr_rate) -> float` |

### Simulation
| Function | Lines | Signature |
|----------|-------|-----------|
| `simulate_growth()` | 144-159 | `(principal, monthly_pmt, annual_rate, years) -> np.ndarray` |
| `simulate_drawdown()` | 161-173 | `(corpus, monthly_withdraw, annual_rate) -> np.ndarray` |

---

## GUI Structure (ETFCalculatorApp)

### Tabs
| Tab | Purpose |
|-----|---------|
| Life Cycle (Tab 0) | Main FIRE calculator with accumulation + retirement |
| ETF Portfolio (Tab 1) | ETF holdings management |

### Tab 0 - Life Cycle Calculator
- **Input Fields (lines ~250-350):**
  - Initial investment, Monthly savings, Annual return %
  - Years to retirement, Annual withdrawal, Retirement years
  - Safe withdrawal rate %

- **Action Buttons (lines ~360-380):**
  - Calculate button → triggers `on_calculate_click()`

- **Results Display (lines ~390-450):**
  - Years to FIRE, Final corpus, Monthly withdrawal amount
  - Retirement trajectory chart (matplotlib)

### Tab 1 - ETF Portfolio
- ETF holdings table (symbol, shares, purchase price, current price)
- Add/Delete/Save ETF buttons
- Total value calculation
- Monthly dividend projection

---

## Naming Conventions

| Pattern | Example | Usage |
|---------|---------|-------|
| `snake_case` | `annual_to_monthly_rate` | All function names |
| `PascalCase` | `ETFCalculatorApp`, `PlotArea` | Class names |
| `SCREAMING_SNAKE` | N/A | Constants (none defined) |
| Chinese strings | `"请输入有效的数字"` | Error messages in UI |

---

## Where to Add New Code

### New FIRE Calculation Function
Add to lines 82-174 (Financial Functions section):
```python
def new_calculation(inputs):
    """Docstring explaining formula."""
    # implementation
    return result
```

### New GUI Tab
Add to `ETFCalculatorApp.__init__()` around line 220:
```python
self.notebook.add(self.new_tab_frame, text="New Tab")
```

### New Plot Type
Add method to `PlotArea` class around line 178:
```python
def plot_new_type(self, data):
    # matplotlib commands
    pass
```

---

## Key File Locations

| What | Line |
|------|------|
| Financial function definitions | 82-174 |
| PlotArea class | 178-216 |
| ETFCalculatorApp class | 218-714 |
| on_calculate_click() | ~400 |
| simulate_growth() | 144-159 |
| simulate_drawdown() | 161-173 |
| ETF save_to_file() | ~620 |
| ETF load_from_file() | ~640 |
