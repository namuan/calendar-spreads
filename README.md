**Calendar Spread Interactive**

- Visualizes calendar spread payoff with baseline and scenario plots.
- Provides manual recompute via `Compute` button; no auto-recompute on changes.
- Shows a busy indicator and a subtle blue tint while computing.
- Fetches latest SPX/VIX via `Refresh SPX/VIX` and resets parameters via `Reset`.

**Dependencies**
- `pandas`, `matplotlib`, `numpy`, `seaborn`, `yfinance`, `mibian`, `scipy`, `PyQt6`

**Install**
- Using pip: `python3 -m pip install pandas matplotlib numpy seaborn yfinance mibian scipy PyQt6`
- Using uv: `uv run calendar_spread_interactive.py`

**Run**
- `python3 calendar_spread_interactive.py`
- or `./calendar_spread_interactive.py` if executable

**Usage**
- Adjust parameters (IV, strikes, days, rate, far basis) as needed.
- Press `Compute` to update plots; watch for the busy bar and blue-tinted canvas.
- Press `Refresh SPX/VIX` to load current market values; then press `Compute`.
- Press `Reset` to restore defaults; then press `Compute`.

**Notes**
- SPX/VIX fetching uses `yfinance` and requires network access.
- If the UI does not render, ensure a Qt-compatible backend is available (uses `QtAgg`).
