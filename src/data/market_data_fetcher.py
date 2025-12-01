"""Market data fetching utilities using yfinance.

This module provides functions to retrieve SPY and VIX values, fetch options
chains for a given expiry, select expiries closest to a target DTE, and extract
option rows nearest to a target strike. All functions raise ``DataFetchError``
on network or data issues.
"""

from __future__ import annotations

from datetime import datetime
import importlib
from typing import TYPE_CHECKING, no_type_check

if TYPE_CHECKING:
    import pandas as pd

from src.models.data_models import OptionData


class DataFetchError(RuntimeError):
    """Raised when market data retrieval fails or returns invalid data."""

    def __init__(self, msg: str = "") -> None:
        super().__init__(msg)


@no_type_check
def _import_yfinance() -> object:
    """Import yfinance dynamically to avoid type-stub diagnostics."""
    try:
        return importlib.import_module("yfinance")
    except Exception as exc:
        msg = "yfinance is not available"
        raise DataFetchError(msg) from exc


def normalize_yahoo_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if s in {"SPX", "^SPX"}:
        return "^SPX"
    if s in {"GSPC", "^GSPC"}:
        return "^GSPC"
    if s in {"VIX", "^VIX"}:
        return "^VIX"
    return s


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
        ticker = yf.Ticker(normalize_yahoo_symbol(symbol))
        hist_df: pd.DataFrame = ticker.history(period="1d")
        if hist_df.empty or "Close" not in hist_df.columns:
            raise DataFetchError(
                f"{symbol} price history is empty or missing Close column"
            )
        return float(hist_df["Close"].iloc[-1])
    except DataFetchError:
        raise
    except Exception as exc:
        msg = f"Failed to fetch {symbol} price"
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
        ticker = yf.Ticker(normalize_yahoo_symbol(symbol))
        hist_df: pd.DataFrame = ticker.history(period="1d")
        if hist_df.empty or "Close" not in hist_df.columns:
            raise DataFetchError(f"{symbol} history is empty or missing Close column")
        return float(hist_df["Close"].iloc[-1])
    except DataFetchError:
        raise
    except Exception as exc:
        msg = f"Failed to fetch {symbol} value"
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
        ticker = yf.Ticker(normalize_yahoo_symbol(symbol))
        chain = ticker.option_chain(expiry)

        calls_df: pd.DataFrame = chain.calls
        puts_df: pd.DataFrame = chain.puts

        if calls_df.empty and puts_df.empty:
            raise DataFetchError(f"Option chain is empty for {symbol} at {expiry}")

        return calls_df, puts_df
    except DataFetchError:
        raise
    except Exception as exc:
        msg = f"Failed to fetch options chain for {symbol} at {expiry}"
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
        ticker = yf.Ticker(normalize_yahoo_symbol(symbol))
        options_list = list(ticker.options)
        if not options_list:
            raise DataFetchError(f"No expiries available for {symbol}")

        today = datetime.utcnow().date()
        best_expiry = None
        best_diff = None

        for exp_str in options_list:
            try:
                exp_date = datetime.strptime(exp_str, "%Y-%m-%d").date()
            except Exception as parse_exc:
                raise DataFetchError(
                    f"Invalid expiry format '{exp_str}' from yfinance"
                ) from parse_exc
            dte = (exp_date - today).days
            diff = abs(dte - target_dte)
            if best_diff is None or diff < best_diff:
                best_expiry = exp_str
                best_diff = diff

        if best_expiry is None:
            raise DataFetchError(
                f"Unable to determine closest expiry to {target_dte} DTE for {symbol}"
            )
        return best_expiry
    except DataFetchError:
        raise
    except Exception as exc:
        msg = f"Failed to find closest expiry to {target_dte} DTE for {symbol}"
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
            raise DataFetchError(
                f"option_type must be 'call' or 'put', got '{option_type}'"
            )
        if df.empty:
            raise DataFetchError(f"Options DataFrame is empty for {expiry}")

        required_cols = {"strike", "bid", "ask", "lastPrice", "impliedVolatility"}
        if not required_cols.issubset(set(df.columns)):
            missing = sorted(required_cols.difference(set(df.columns)))
            raise DataFetchError(
                f"Options DataFrame missing required columns: {", ".join(missing)}"
            )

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
        msg = f"Failed to extract option for strike {strike:.2f} ({option_type}) at {expiry}"
        raise DataFetchError(msg) from exc
