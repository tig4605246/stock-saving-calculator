# ARCHITECTURE.md

## Architecture Overview

**Project:** `etf_saver_gui.py` - Single-file Python Tkinter application for ETF/FIRE planning

**Architecture Pattern:** Monolithic single-file with implicit layered structure

---

## Layers

### Layer 1: Financial Math (lines 82-174)
Pure functions with no side effects - easily testable.

| Function | Line | Purpose |
|---------|------|---------|
| `annual_to_monthly_rate()` | 84 | Convert annual % to monthly compounding rate |
| `fv_annuity()` | 90 | Future value of annuity (ordinary/annuity-due) |
| `fv_with_principal()` | 102 | FV of principal + recurring deposits |
| `solve_pmt_for_target_fv()` | 106 | Reverse calc: required monthly deposit |
| `monthly_dividend_income()` | 117 | Monthly dividend from principal |
| `required_principal_for_dividend()` | 122 | Principal needed for target dividend |
| `monthly_withdraw_for_years()` | 129 | Fixed-term retirement withdrawal |
| `swr_monthly()` | 140 | Safe Withdrawal Rate monthly amount |
| `simulate_growth()` | 144 | Accumulation phase balance path |
| `simulate_drawdown()` | 161 | Retirement drawdown balance path |

### Layer 2: Visualization (lines 178-216)
`PlotArea` class - wraps matplotlib plotting.

### Layer 3: UI (lines 218-714)
`ETFCalculatorApp` class - Tkinter-based GUI.

---

## FIRE Calculation Flow (Life Cycle Tab)

```
1. User inputs: initial corpus, monthly savings, growth rate, years to retirement
       ↓
2. simulate_growth() → calculates accumulation phase balance path
       ↓
3. Result becomes "corpus" for retirement phase
       ↓
4a. monthly_withdraw_for_years() → Fixed-term withdrawal (annuity approach)
    OR
4b. swr_monthly() → Safe Withdrawal Rate approach
       ↓
5. simulate_drawdown() → retirement trajectory with year-by-year balance
```

---

## Data Flow

```
User Input (UI) → ETFCalculatorApp.on_calculate_click() → Financial Functions → NumPy Array → PlotArea.plot() → Matplotlib → GUI Canvas
```

---

## Key Abstractions

| Abstraction | Location | Responsibility |
|-------------|----------|----------------|
| Financial Calculator | lines 82-174 | Pure math functions |
| Plot Area | lines 178-216 | Matplotlib integration |
| ETF Calculator App | lines 218-714 | UI, event handling, orchestration |

---

## Entry Points

- **GUI Entry:** `ETFCalculatorApp()` class instantiation → `root.mainloop()`
- **Calculation Entry:** `ETFCalculatorApp.on_calculate_click()` (line ~400)
- **Plot Entry:** `PlotArea.plot()` (line ~200)

---

## Error Handling Strategy

| Context | Pattern |
|---------|---------|
| Financial validation | `ValueError` with Chinese error messages |
| GUI callbacks | `try/except Exception` + `messagebox.showerror` |
| Calculation edge cases | Return 0 or cap at 0 (e.g., early corpus depletion) |

---

## Strengths

- Financial functions are pure and separated from GUI
- Clear mathematical intent in function names
- Accumulation and drawdown phases clearly separated

## Weaknesses

- Single 720-line file violates separation of concerns
- No abstraction for "FIRE calculation engine"
- matplotlib integration via global `plt` state
- No dependency injection possible
