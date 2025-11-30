#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = [
#   "yfinance",
#   "PyQt6",
#   "numpy",
#   "scipy",
#   "matplotlib"
# ]
# ///

"""
SPY Spread Modeler - Entry Point

A desktop application for analyzing and visualizing calendar and diagonal 
option spreads on the SPY ETF.
"""

from src.main import main

if __name__ == "__main__":
    main()
