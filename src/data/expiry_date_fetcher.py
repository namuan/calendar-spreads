from __future__ import annotations

from contextlib import suppress
from datetime import datetime, timedelta
import importlib
from typing import no_type_check

from src.data.market_data_fetcher import DataFetchError


class ExpiryDateFetcher:
    def __init__(self, symbol: str = "SPY") -> None:
        super().__init__()
        self.symbol = symbol
        self._cache: list[datetime] | None = None
        self._cache_timestamp: datetime | None = None
        self.cache_duration = timedelta(hours=1)

    @no_type_check
    def fetch_expiry_dates(self, min_days: int = 90) -> list[datetime]:
        if self._is_cache_valid():
            return self._cache or []
        try:
            dates = self._generate_weekday_expiries(int(min_days))
            self._cache = dates
            self._cache_timestamp = datetime.utcnow()
            return dates
        except DataFetchError:
            if self._cache:
                return self._cache
            raise
        except Exception as exc:
            if self._cache:
                return self._cache
            raise DataFetchError(
                f"Failed to fetch expiration dates for {self.symbol}"
            ) from exc

    @no_type_check
    def _fetch_from_yfinance(self) -> list[str]:
        try:
            yf = importlib.import_module("yfinance")
        except Exception as exc:
            raise DataFetchError("yfinance is not available") from exc

        try:
            ticker = yf.Ticker(self.symbol)
            opts = list(ticker.options)
            if not opts:
                raise DataFetchError(f"No expiries available for {self.symbol}")
            return opts
        except DataFetchError:
            raise
        except Exception as exc:
            raise DataFetchError(
                f"Failed to retrieve expiries from yfinance for {self.symbol}"
            ) from exc

    @staticmethod
    @no_type_check
    def _parse_dates(date_strings: list[str]) -> list[datetime]:
        out: list[datetime] = []
        for s in date_strings:
            with suppress(ValueError):
                out.append(datetime.strptime(s, "%Y-%m-%d"))
        if not out:
            raise DataFetchError("Unable to parse any expiry dates from yfinance")
        out.sort()
        return out

    @staticmethod
    @no_type_check
    def _filter_dates(dates: list[datetime], min_days: int) -> list[datetime]:
        today = datetime.now().date()
        filtered = [d for d in dates if (d.date() - today).days >= int(min_days)]
        filtered.sort()
        return filtered

    @staticmethod
    @no_type_check
    def _compute_next_spy_daily_expiry() -> datetime:
        today = datetime.now().date()
        allowed = {0, 2, 4}
        for i in range(1, 8):
            d = today + timedelta(days=i)
            if d.weekday() in allowed:
                return datetime(d.year, d.month, d.day)
        d2 = today + timedelta(days=1)
        return datetime(d2.year, d2.month, d2.day)

    @staticmethod
    @no_type_check
    def _generate_weekday_expiries(horizon_days: int) -> list[datetime]:
        today = datetime.now().date()
        out: list[datetime] = []
        allowed_weekdays = {0, 1, 2, 3, 4}
        for i in range(1, max(0, int(horizon_days)) + 1):
            d = today + timedelta(days=i)
            if d.weekday() in allowed_weekdays:
                out.append(datetime(d.year, d.month, d.day))
        return out

    def clear_cache(self) -> None:
        self._cache = None
        self._cache_timestamp = None

    def _is_cache_valid(self) -> bool:
        if self._cache is None or self._cache_timestamp is None:
            return False
        return (datetime.utcnow() - self._cache_timestamp) < self.cache_duration


__all__ = ["ExpiryDateFetcher"]
