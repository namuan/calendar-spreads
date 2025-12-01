**SPY Spread Modeler**

- Interactive desktop app for analyzing calendar and diagonal spreads on `SPY`.
- Select near/far expiries with the `Expiry Date Ruler`; tooltips show DTE.
- Enter strikes and DTE in `Spread Parameters`; rounded strikes auto-fill after load.
- Click `Fetch Data` to retrieve market/options data and compute payoff curves.
- Displays `T0`, `Near Expiry`, `Midway`, `25%`, `75%` payoff curves and marks current SPY.
- Shows progress messages and disables inputs during background operations.

![](assets/intro.png)

**Requirements**
- Python `>=3.12`
- `uv` (recommended runtime and dependency manager)

**Dependencies**
- `PyQt6`, `numpy`, `scipy`, `matplotlib`, `pandas`, `seaborn`, `yfinance`, `mibian`

**Setup**
- `make install` to create a virtual environment and install hooks
- or `uv sync` if you prefer manual setup

**Run**
- `make run`
- or `uv run spy-spread-modeler`
- or `uv run python -m src.main`
- or `./spy_spread_modeler.py` if executable

**Usage**
- Enter an underlying (default `SPY`) and press `Load` to refresh expiries and fetch price/VIX.
- Pick near and far expiries on the ruler; DTE is shown via tooltips.
- Adjust `Near DTE`, `Near Strike`, `Far DTE`, `Far Strike` in `Spread Parameters`.
- Press `Fetch Data` to update charts and the data panel.
- Use `Clear Messages` to clear the status panel.

**Notes**
- Market data uses `yfinance` and requires network access.
- Matplotlib runs with the Qt backend (`QtAgg`).

**Development**
- `make check` runs lint and strict type checks.
- `make test` runs the test suite.
- `make package` builds a desktop bundle; `make install-macosx` installs on macOS.
