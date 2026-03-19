# CONCERNS.md

## Technical Debt, Bugs, and Areas of Concern

**Focus:** FIRE (Financial Independence, Retire Early) plan calculation in `etf_saver_gui.py`

---

## Formula Bugs

### 1. Fixed-term withdrawal can produce negative results
- **File:** `etf_saver_gui.py:137`
- **Issue:** The fixed-term withdrawal formula can mathematically produce negative balances when withdrawal amounts exceed growth,却没有向用户显示错误
- **Severity:** High - silently shows impossible scenarios as valid

### 2. Floating-point precision in `annual_to_monthly_rate()`
- **File:** `etf_saver_gui.py:87`
- **Issue:** `(1 + annual_rate) ** (1/12) - 1` accumulates rounding errors over long time horizons (20-30 years of retirement)
- **Severity:** Medium - causes small but systematic discrepancies in FIRE calculations

### 3. Zero-balance termination uses exact comparison
- **File:** `etf_saver_gui.py:171`
- **Issue:** `while balance > 0` instead of tolerance-based comparison (e.g., `while balance > 0.01`), causing off-by-one iteration issues
- **Severity:** Medium - edge case inconsistency

---

## Missing Features Critical for FIRE Planning

| Missing Feature | Impact on FIRE Accuracy |
|-----------------|------------------------|
| **Inflation adjustment** | Real vs nominal returns not distinguished; overestimates sustainable withdrawal |
| **Monte Carlo / scenario analysis** | No distribution of outcomes; no probability of failure |
| **Tax modeling** | Post-tax returns differ significantly from pre-tax; affects corpus needed |
| **Social Security / pension integration** | Many FIRE seekers plan around SS income; current calc assumes full reliance on portfolio |
| **Withdrawal sequence optimization** | No guidance on Roth vs Traditional vs taxable order |
| **Sequence of returns risk** | No early-retirement bear market stress testing |

---

## Structural Issues

### Monolithic Single File
- **File:** `etf_saver_gui.py` (720 lines)
- **Issue:** All business logic (FIRE calculations, GUI, plotting) in one file makes testing and reuse difficult
- **Impact:** No unit tests possible without refactoring

### No Test Coverage
- **Issue:** Zero automated tests exist for FIRE calculation functions
- **Impact:** Formula bugs go undetected; regression risk on any change

### Input Validation Gaps
- **File:** `etf_saver_gui.py:100-120` (input fields)
- **Issue:** No bounds checking on numeric inputs (negative values allowed, unrealistic天文数字 allowed)
- **Impact:** Invalid inputs cause crashes or garbage outputs

### Deliberate No-Op Delete Button
- **File:** `etf_saver_gui.py:631-636`
- **Issue:** Delete/sell button is implemented as no-op placeholder - doesn't actually remove ETFs from portfolio
- **Impact:** Portfolio state becomes inconsistent; manual workaround required

---

## Fragile Areas

### Financial Formula Inconsistencies
- Different calculation functions use different precision handling
- `calculate_fixed_term()` and `calculate_perpetual()` have divergent edge-case behavior
- No single "financial calculation engine" - ad-hoc formulas scattered throughout

### Scenario Application Modifying Global State
- **File:** `etf_saver_gui.py:Scenario.apply()`
- **Issue:** Applying a scenario modifies global state rather than returning calculated results
- **Impact:** Hard to compose scenarios; testing requires full GUI initialization

### Matplotlib Canvas Manager Hack
- **File:** `etf_saver_gui.py:512-518`
- **Issue:** `plt.switch_backend('TkAgg')` and `FignumManager` patching - fragile, non-portable
- **Impact:** Plotting may fail on different matplotlib versions or headless environments

### Input Sanitization
- User inputs directly interpolated into calculation without sanitization
- While not a security issue for local-only app, indicates overall defensive programming posture

---

## Summary

| Category | Count | Highest Priority |
|----------|-------|------------------|
| Formula bugs | 3 | Fixed-term negative balance |
| Missing FIRE features | 5 | Inflation adjustment, Monte Carlo |
| Structural issues | 4 | No tests, monolithic file |
| Fragile areas | 4 | Scenario global state, matplotlib hack |

**Recommended Priority:**
1. Add inflation adjustment (most impactful for FIRE accuracy)
2. Fix fixed-term withdrawal negative balance bug
3. Add tolerance-based zero comparison
4. Implement actual delete functionality
5. Add input validation layer
6. Extract calculation logic from GUI for testability
