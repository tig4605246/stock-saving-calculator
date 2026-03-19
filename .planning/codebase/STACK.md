# Technology Stack

**Analysis Date:** 2026-03-19

## Languages

**Primary:**
- Python 3 - All application logic, GUI, and financial calculations

**Secondary:**
- None

## Runtime

**Environment:**
- Python 3 (built-in Tkinter GUI requires Python 3.x)
- No virtual environment configuration detected in codebase

**Package Manager:**
- pip (standard)
- Lockfile: None (single dependency project)

## Frameworks

**Core:**
- Tkinter - Built-in Python GUI framework for the desktop application
- Matplotlib >= 3.5 - Plotting and visualization (charts, graphs)

**Testing:**
- None detected

**Build/Dev:**
- None (standalone Python script, no build step required)

## Key Dependencies

**Critical:**
- matplotlib >= 3.5 - Required for all charting functionality (`FigureCanvasTkAgg`, `Figure`, `NavigationToolbar2Tk`)

**Infrastructure:**
- tkinter (built-in) - GUI framework
- math (built-in) - Mathematical calculations
- csv (built-in) - CSV export functionality
- dataclasses (built-in) - Data structures
- typing (built-in) - Type hints
- pathlib (built-in) - Path handling

## Configuration

**Environment:**
- Font configuration via `MPL_CJK_FONT` environment variable for Chinese character display
- No .env file or environment configuration files

**Build:**
- No build configuration files
- Single-file application: `etf_saver_gui.py`

## Platform Requirements

**Development:**
- Python 3 with Tkinter support (usually included in standard Python distributions)
- Matplotlib dependency via pip

**Production:**
- Standalone Python runtime
- Desktop environment with display for Tkinter GUI
- Can run on Windows, macOS, Linux with Python 3

---

*Stack analysis: 2026-03-19*
