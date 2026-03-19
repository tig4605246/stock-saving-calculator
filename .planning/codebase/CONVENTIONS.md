# CONVENTIONS.md

## Coding Conventions

**Project:** `etf_saver_gui.py` - Single-file Python Tkinter application

---

## Code Style

- **Language:** Python 3
- **Style:** No enforced style guide (no Black, Ruff, Flake8 configured)
- **Indentation:** Standard 4 spaces
- **Line length:** Not enforced (720-line file with some long lines)

---

## Naming Conventions

| Type | Convention | Example |
|------|------------|---------|
| Functions | `snake_case` | `annual_to_monthly_rate` |
| Classes | `PascalCase` | `ETFCalculatorApp` |
| Variables | `snake_case` | `annual_rate`, `monthly_pmt` |
| Constants | Not defined | N/A |

---

## Error Handling Patterns

### Financial Validation
```python
def calculate_fire_value(inputs):
    if invalid_condition:
        raise ValueError("中文错误信息")
```

### GUI Callbacks
```python
def gui_callback(event):
    try:
        do_action()
    except Exception as e:
        messagebox.showerror("错误标题", str(e))
```

---

## Decimal/Float Approach

**Current:** Uses `float` (IEEE 754) for all financial calculations.

**Implications:**
- `annual_to_monthly_rate()` uses power calculation: `(1 + rate) ** (1/12) - 1`
- `solve_pmt_for_target_fv()` uses `1e-12` threshold for convergence
- No `decimal.Decimal` for financial precision
- Long time horizons (20-30 years) may accumulate rounding errors

---

## Edge Case Handling

| Edge Case | Current Handling |
|-----------|-----------------|
| Zero interest rate | Accepted, returns 0 or principal only |
| Negative rates | Accepted (mathematically valid) |
| Early corpus depletion | Balance capped at 0, loop terminates |
| Zero balance comparison | Exact `balance > 0` (not tolerance-based) |
| Invalid inputs | Raises `ValueError` with Chinese message |

---

## Code Organization

```
etf_saver_gui.py
├── Financial Functions (82-174)     # Pure functions
├── PlotArea Class (178-216)         # Visualization
└── ETFCalculatorApp Class (218-714) # UI orchestration
```

---

## Missing Conventions

- No type hints
- No docstrings on public functions
- No unit tests
- No linting/formatting config
- No constant definitions (magic numbers in code)

---

## Recommended Improvements

1. Add `decimal.Decimal` for financial precision
2. Add type hints to financial functions
3. Add docstrings with formula references
4. Extract financial logic into separate module for testability
