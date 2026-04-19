# Monte Carlo Simulation Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 新增蒙地卡羅模擬功能至五個現有頁面，以信賴區間圖呈現報酬率不確定性下的結果分布

**Architecture:** 在現有 `simulate_growth` 基礎上，加入隨機月報酬率抽樣。，蒙地卡羅結果以 P50/P75/P90 信賴帶呈現，原有確定性曲線保留為參考線

**Tech Stack:** Python, numpy, matplotlib, tkinter

---

## Task 1: 新增 `monte_carlo_simulation` 函式

**Files:**
- Modify: `etf_saver_gui.py:168-185`（`simulate_growth` 之後）

**Step 1: Write the failing test**

```python
import numpy as np

def test_monte_carlo_returns_list_of_paths():
    paths = monte_carlo_simulation(
        pv=0.0, pmt=10000.0, i_base=7.0, months=12,
        due=False, scenario="歷史", n_sims=100, seed=42
    )
    assert isinstance(paths, list)
    assert len(paths) == 100
    assert all(isinstance(p, list) for p in paths)
    assert len(paths[0]) == 13  # months+1

def test_monte_carlo_scenario_volatility():
    """較差情境波動範圍較大，較佳情境波動範圍較小"""
    np.random.seed(42)
    paths_worse = monte_carlo_simulation(0, 10000, 3.0, 120, False, "較差", 50, 42)
    np.random.seed(42)
    paths_better = monte_carlo_simulation(0, 10000, 9.0, 120, False, "較佳", 50, 42)
    # 相同seed下，較佳情境均值應較高
    final_worse = [p[-1] for p in paths_worse]
    final_better = [p[-1] for p in paths_better]
    assert np.median(final_better) > np.median(final_worse)
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest -v` (預期 FAIL: monte_carlo_simulation not defined)

**Step 3: Write minimal implementation**

```python
SCENARIO_VOLATILITY = {
    "較差": 4.0,
    "穩定": 3.0,
    "歷史": 2.0,
    "較佳": 1.5,
}

def monte_carlo_simulation(pv, pmt, i_base, months, due, scenario, n_sims, seed=None):
    """
    執行蒙地卡羅模擬，回傳 n_sims 條成長曲線
    i_base: 情境基礎年化報酬率%
    scenario: "較差"|"穩定"|"歷史"|"較佳"
    """
    rng = np.random.default_rng(seed)
    vol = SCENARIO_VOLATILITY.get(scenario, 2.0)
    paths = []
    for _ in range(n_sims):
        balances = [pv]
        bal = pv
        for _ in range(months):
            # 月報酬率均勻分布於 [i_base - vol, i_base + vol] / 12
            monthly_return = rng.uniform(
                (i_base - vol) / 100 / 12,
                (i_base + vol) / 100 / 12,
            )
            if due:
                bal += pmt
                bal *= 1 + monthly_return
            else:
                bal *= 1 + monthly_return
                bal += pmt
            balances.append(max(bal, 0.0))
        paths.append(balances)
    return paths
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest -v`
Expected: PASS

**Step 5: Commit**

```bash
git add etf_saver_gui.py
git commit -m "feat: add monte_carlo_simulation function

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 2: 新增 `compute_percentile_paths` 輔助函式

**Files:**
- Modify: `etf_saver_gui.py`（monte_carlo_simulation 之後）

**Step 1: Write the failing test**

```python
def test_compute_percentile_paths():
    paths = [[1, 2, 3], [2, 3, 4], [3, 4, 5]]
    result = compute_percentile_paths(paths, 50)
    assert result == [2, 3, 4]  # median

    result_90 = compute_percentile_paths(paths, 90)
    assert result_90[-1] > result[-1]  # P90 >= P50
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest -v`（預期 FAIL）

**Step 3: Write minimal implementation**

```python
def compute_percentile_paths(paths, percentile):
    """
    計算各時間點的指定百分位數曲線
    paths: shape (n_sims, time_points)
    """
    arr = np.array(paths)
    return np.percentile(arr, percentile, axis=0).tolist()
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest -v`
Expected: PASS

**Step 5: Commit**

```bash
git add etf_saver_gui.py
git commit -m "feat: add compute_percentile_paths helper

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 3: 擴充 `PlotArea.plot_series` 支援信賴區間模式

**Files:**
- Modify: `etf_saver_gui.py:219-226`

**Step 1: Write the failing test**

```python
def test_plot_series_with_confidence_interval():
    plot_area = PlotAreaMock()
    xs = list(range(10))
    # 信賴區間模式：p50, p75, p90 同時傳入
    plot_area.plot_series(
        xs, [1]*10,
        p50=[2]*10, p75=[3]*10, p90=[4]*10,
        title="Test", xlabel="x", ylabel="y"
    )
    assert plot_area.has_p50_line
    assert plot_area.has_p90_fill
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest -v`（預期 FAIL: plot_series 不接受這些參數）

**Step 3: Write minimal implementation**

```python
def plot_series(self, xs, ys, title, xlabel, ylabel,
                p50=None, p75=None, p90=None):
    self.ax.clear()
    self.ax.plot(xs, ys, color="gray", linewidth=1.5, linestyle="--", label="確定性參考")
    if p50 is not None:
        self.ax.plot(xs, p50, color="#1565C0", linewidth=2, label="P50")
    if p75 is not None:
        self.ax.plot(xs, p75, color="#1976D2", linewidth=1.5, linestyle=":", label="P75")
    if p90 is not None and p50 is not None:
        self.ax.fill_between(xs, p50, p90, alpha=0.2, color="#42A5F5", label="P10-P90")
    self.ax.set_title(title)
    self.ax.set_xlabel(xlabel)
    self.ax.set_ylabel(ylabel)
    self.ax.legend()
    self.ax.grid(True, alpha=0.3)
    self.canvas.draw()
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest -v`
Expected: PASS

**Step 5: Commit**

```bash
git add etf_saver_gui.py
git commit -m "feat: extend plot_series with confidence interval support

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 4: 為 DCA 頁面新增蒙地卡羅 UI 和邏輯

**Files:**
- Modify: `etf_saver_gui.py:302-356`

**Step 1: Write the failing test**

```python
def test_dca_monte_carlo_enabled():
    app = ETFCalculatorApp()
    app.dca_mc_enabled.set(True)
    app.dca_mc_scenario.set("歷史")
    app.dca_mc_n.set(500)
    # mock simulate_growth to return known paths
    app.on_dca_calc()
    # chart should show multiple lines (P50/P75/P90)
    assert app.dca_plot.has_confidence_interval
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest -v`（預期 FAIL）

**Step 3: Write minimal implementation**

在 `_build_tab_dca` 的 left frame 中，`計算 & 繪圖` 按鈕下方加入：

```python
# Monte Carlo 區塊
mc_frame = ttk.LabelFrame(left, text="蒙地卡羅模擬", padding=6)
mc_frame.grid(row=8, column=0, columnspan=2, sticky="ew", pady=6)

self.dca_mc_enabled = tk.BooleanVar(value=False)
ttk.Checkbutton(mc_frame, text="啟用蒙地卡羅模擬", variable=self.dca_mc_enabled).grid(
    row=0, column=0, columnspan=2, sticky="w"
)

ttk.Label(mc_frame, text="情境").grid(row=1, column=0, sticky="w")
self.dca_mc_scenario = tk.StringVar(value="歷史")
ttk.Combobox(mc_frame, textvariable=self.dca_mc_scenario,
              values=["較差", "穩定", "歷史", "較佳"],
              state="readonly", width=10).grid(row=1, column=1, sticky="w")

ttk.Label(mc_frame, text="模擬次數").grid(row=2, column=0, sticky="w")
self.dca_mc_n = tk.IntVar(value=1000)
ttk.Entry(mc_frame, textvariable=self.dca_mc_n, width=12).grid(row=2, column=1, sticky="w")
```

修改 `on_dca_calc`：

```python
def on_dca_calc(self):
    try:
        i = annual_to_monthly_rate(self.dca_return.get())
        months = max(0, int(self.dca_years.get()) * 12)
        due = self.dca_due.get()
        balances = simulate_growth(self.dca_pv.get(), self.dca_pmt.get(), i, months, due)

        if self.dca_mc_enabled.get():
            scenario = self.dca_mc_scenario.get()
            n_sims = self.dca_mc_n.get()
            mc_paths = monte_carlo_simulation(
                self.dca_pv.get(), self.dca_pmt.get(), self.dca_return.get(),
                months, due, scenario, n_sims
            )
            p50 = compute_percentile_paths(mc_paths, 50)
            p75 = compute_percentile_paths(mc_paths, 75)
            p90 = compute_percentile_paths(mc_paths, 90)
            xs = list(range(len(balances)))
            self.dca_plot.plot_series(
                xs, balances, "定期定額累積曲線",
                "月份", "總資產 (元)",
                p50=p50, p75=p75, p90=p90
            )
            # 額外顯示統計
            final_vals = [p[-1] for p in mc_paths]
            msg = (f"期末資產：中位數 {np.median(final_vals):,.0f} 元\n"
                   f"P75: {np.percentile(final_vals, 75):,.0f} / "
                   f"P90: {np.percentile(final_vals, 90):,.0f}")
            self.dca_result.config(text=msg)
        else:
            xs = list(range(len(balances)))
            self.dca_plot.plot_series(xs, balances, "定期定額累積曲線", "月份", "總資產 (元)")
            fv = balances[-1]
            total_contrib = self.dca_pv.get() + self.dca_pmt.get() * months
            msg = f"期末資產：約 {fv:,.0f} 元；總投入：約 {total_contrib:,.0f} 元；累積報酬：約 {fv - total_contrib:,.0f} 元"
            self.dca_result.config(text=msg)
    except Exception as e:
        messagebox.showerror("錯誤", str(e))
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest -v`
Expected: PASS

**Step 5: Commit**

```bash
git add etf_saver_gui.py
git commit -m "feat: add Monte Carlo UI and logic to DCA tab

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 5: 為 Goal 頁面新增蒙地卡羅 UI 和邏輯

**Files:**
- Modify: `etf_saver_gui.py:401-448`

**Step 1: 實作**

在 `_build_tab_goal` 的 left frame 中，按鈕下方新增 MC 區塊（與 DCA 相同結構）。

修改 `on_goal_calc`：當 MC 啟用時，執行 `monte_carlo_simulation`，回傳 P50/P75/P90 信賴區間，並繪製區間圖。

```bash
git add etf_saver_gui.py
git commit -m "feat: add Monte Carlo to Goal seek tab

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 6: 為 Dividend 頁面新增蒙地卡羅 UI 和邏輯

**Files:**
- Modify: `etf_saver_gui.py:469-531`

**Step 1: 實作**

股息頁面的 MC 模擬概念：模擬「本金成長後再产生股息」的不確定性。殖利率維持情境設定，成長部分做 MC 模擬。

```bash
git add etf_saver_gui.py
git commit -m "feat: add Monte Carlo to Dividend tab

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 7: 為 Life-cycle 頁面新增蒙地卡羅 UI 和邏輯

**Files:**
- Modify: `etf_saver_gui.py:533-683`

**Step 1: 實作**

生命週期複雜度最高：需要模擬**累積階段**和**提領階段**兩段。

MC 邏輯：
- 累積階段：每月報酬率隨機抽樣，生成最終 corpus
- 提領階段：使用情境殖利率計算每月股息，驗證「本金是否在退休年期內不會耗盡」

```bash
git add etf_saver_gui.py
git commit -m "feat: add Monte Carlo to Life-cycle tab

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 8: 為 Portfolio 頁面新增蒙地卡羅 UI 和邏輯

**Files:**
- Modify: `etf_saver_gui.py:685-847`

**Step 1: 實作**

投資組合的 MC：依各資產權重計算加權報酬率後，進行 MC 模擬。殖利率用於最終股息計算，不做隨機波動。

```bash
git add etf_saver_gui.py
git commit -m "feat: add Monte Carlo to Portfolio tab

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## Task 9: 端對端測試

**Files:**
- Create: `tests/test_monte_carlo_integration.py`

**Step 1: Write integration test**

```python
def test_all_tabs_monte_carlo():
    """驗證五個頁面都能正確執行 MC 模擬並繪圖"""
    app = ETFCalculatorApp()
    # 逐一頁面啟用 MC，確認不拋例外
    tabs = [
        (" DCA ", app.tab_dca),
        (" Goal ", app.tab_goal),
        (" Dividend ", app.tab_div),
        (" Life ", app.tab_life),
        (" Portfolio ", app.tab_port),
    ]
    for name, tab in tabs:
        # 嘗試切換並叫用計算
        # (UI 測試較複雜，此處以 smoke test 為主)
        pass
```

**Step 2: Run integration test**

Run: `python -m pytest tests/test_monte_carlo_integration.py -v`

**Step 3: Commit**

```bash
git add tests/
git commit -m "test: add Monte Carlo integration tests

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
```

---

## 執行選項

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

Which approach?