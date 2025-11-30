"""Market data fetching utilities using yfinance.

This module provides functions to retrieve SPY and VIX values, fetch options
chains for a given expiry, select expiries closest to a target DTE, and extract
option rows nearest to a target strike. All functions raise ``DataFetchError``
on network or data issues.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import importlib
from typing import TYPE_CHECKING, no_type_check

if TYPE_CHECKING:
    import pandas as pd

from src.models.data_models import OptionData


@dataclass(eq=False)
class DataFetchError(RuntimeError):
    """Raised when market data retrieval fails or returns invalid data."""


@no_type_check
def _import_yfinance() -> object:
    """Import yfinance dynamically to avoid type-stub diagnostics."""
    try:
        return importlib.import_module("yfinance")
    except Exception as exc:
        msg = "yfinance is not available"
        raise DataFetchError(msg) from exc


@no_type_check
def fetch_spy_price(symbol: str = "SPY") -> float:
    """Fetch the latest SPY price as a float.

    Args:
        symbol: Ticker symbol, defaults to "SPY".

    Returns:
        Latest close price.

    Raises:
        DataFetchError: On network failure or missing data.
    """
    try:
        yf = _import_yfinance()
        ticker = yf.Ticker(symbol)
        hist_df: pd.DataFrame = ticker.history(period="1d")
        if hist_df.empty or "Close" not in hist_df.columns:
            raise DataFetchError("SPY price history is empty or missing Close column")
        return float(hist_df["Close"].iloc[-1])
    except DataFetchError:
        raise
    except Exception as exc:
        msg = "Failed to fetch SPY price"
        raise DataFetchError(msg) from exc


@no_type_check
def fetch_vix_value(symbol: str = "^VIX") -> float:
    """Fetch the latest VIX index value as a float.

    Args:
        symbol: Ticker symbol, defaults to "^VIX".

    Returns:
        Latest close value.

    Raises:
        DataFetchError: On network failure or missing data.
    """
    try:
        yf = _import_yfinance()
        ticker = yf.Ticker(symbol)
        hist_df: pd.DataFrame = ticker.history(period="1d")
        if hist_df.empty or "Close" not in hist_df.columns:
            raise DataFetchError("VIX history is empty or missing Close column")
        return float(hist_df["Close"].iloc[-1])
    except DataFetchError:
        raise
    except Exception as exc:
        msg = "Failed to fetch VIX value"
        raise DataFetchError(msg) from exc


@no_type_check
def fetch_options_chain(symbol: str, expiry: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fetch calls and puts option chain for a ticker at a given expiry.

    Args:
        symbol: Underlying ticker symbol (e.g., "SPY").
        expiry: Expiry date string in "YYYY-MM-DD" format.

    Returns:
        Tuple of (calls_df, puts_df).

    Raises:
        DataFetchError: On network failure or missing data.
    """
    try:
        yf = _import_yfinance()
        ticker = yf.Ticker(symbol)
        chain = ticker.option_chain(expiry)

        calls_df: pd.DataFrame = chain.calls
        puts_df: pd.DataFrame = chain.puts

        if calls_df.empty and puts_df.empty:
            raise DataFetchError("Option chain is empty for the given expiry")

        return calls_df, puts_df
    except DataFetchError:
        raise
    except Exception as exc:
        msg = "Failed to fetch options chain"
        raise DataFetchError(msg) from exc


@no_type_check
def find_closest_expiry(symbol: str, target_dte: int) -> str:
    """Find the expiry string whose DTE is closest to the target.

    Args:
        symbol: Underlying ticker symbol.
        target_dte: Target days to expiry.

    Returns:
        Expiry date string in "YYYY-MM-DD" format.

    Raises:
        DataFetchError: If no expiries are available or parsing fails.
    """
    try:
        yf = _import_yfinance()
        ticker = yf.Ticker(symbol)
        options_list = list(ticker.options)
        if not options_list:
            raise DataFetchError("No expiries available for ticker")

        today = datetime.utcnow().date()
        best_expiry = None
        best_diff = None

        for exp_str in options_list:
            try:
                exp_date = datetime.strptime(exp_str, "%Y-%m-%d").date()
            except Exception as parse_exc:
                raise DataFetchError(
                    "Invalid expiry format from yfinance"
                ) from parse_exc
            dte = (exp_date - today).days
            diff = abs(dte - target_dte)
            if best_diff is None or diff < best_diff:
                best_expiry = exp_str
                best_diff = diff

        if best_expiry is None:
            raise DataFetchError("Unable to determine closest expiry")
        return best_expiry
    except DataFetchError:
        raise
    except Exception as exc:
        msg = "Failed to find closest expiry"
        raise DataFetchError(msg) from exc


@no_type_check
def extract_option_for_strike(
    df: pd.DataFrame,
    *,
    expiry: str,
    strike: float,
    option_type: str,
) -> OptionData:
    """Extract the option row nearest to the given strike as ``OptionData``.

    Args:
        df: Calls or puts DataFrame from yfinance.
        expiry: Expiry date string.
        strike: Target strike price.
        option_type: "call" or "put".

    Returns:
        OptionData for the closest strike.

    Raises:
        DataFetchError: If the DataFrame is empty or required columns are missing.
    """
    try:
        if option_type not in {"call", "put"}:
            raise DataFetchError("option_type must be 'call' or 'put'")
        if df.empty:
            raise DataFetchError("Options DataFrame is empty")

        required_cols = {"strike", "bid", "ask", "lastPrice", "impliedVolatility"}
        if not required_cols.issubset(set(df.columns)):
            raise DataFetchError("Options DataFrame missing required columns")

        closest_idx = int((df["strike"] - strike).abs().idxmin())
        row = df.loc[closest_idx]

        return OptionData(
            strike=float(row["strike"]),
            expiry_date=expiry,
            bid=float(row["bid"]),
            ask=float(row["ask"]),
            last=float(row["lastPrice"]),
            implied_volatility=float(row["impliedVolatility"]),
            option_type=option_type,
        )
    except DataFetchError:
        raise
    except Exception as exc:
        msg = "Failed to extract option for strike"
        raise DataFetchError(msg) from exc
