from __future__ import annotations

from datetime import datetime
import importlib
from typing import no_type_check

from PyQt6.QtCore import QObject, pyqtSignal

from src.data.market_data_fetcher import DataFetchError
from src.models.data_models import MarketData, OptionsData


class DataWorker(QObject):
    """Background worker that retrieves market and options data.

    Signals:
        data_ready: Emitted with ``MarketData`` and ``OptionsData`` when retrieval succeeds
        error_occurred: Emitted with an error message when retrieval fails
        progress_update: Emitted with human-readable progress messages during work
    """

    data_ready = pyqtSignal(object, object)
    error_occurred = pyqtSignal(str)
    progress_update = pyqtSignal(str)

    def __init__(
        self,
        *,
        symbol: str = "SPY",
        near_dte: int,
        near_strike: float,
        far_dte: int,
        far_strike: float,
    ) -> None:
        super().__init__()
        self._symbol = symbol
        self._near_dte = int(near_dte)
        self._near_strike = float(near_strike)
        self._far_dte = int(far_dte)
        self._far_strike = float(far_strike)

    @no_type_check
    def run(self) -> None:
        """Execute data retrieval steps on a background thread.

        Fetches SPY price, VIX value, determines near/far expiries closest to
        requested DTEs, retrieves option chains, and extracts options nearest to
        requested strikes. Emits progress messages throughout and returns results
        via ``data_ready``.
        """
        try:
            self.progress_update.emit(f"Fetching latest price for {self._symbol}...")
            mdf = importlib.import_module("src.data.market_data_fetcher")
            spy_price = mdf.fetch_spy_price(self._symbol)

            self.progress_update.emit("Fetching latest VIX value...")
            vix_value = mdf.fetch_vix_value()

            market = MarketData(
                spy_price=float(spy_price),
                vix_value=float(vix_value),
                timestamp=datetime.now(),
            )

            self.progress_update.emit(
                f"Selecting near expiry closest to {self._near_dte} DTE..."
            )
            near_expiry = mdf.find_closest_expiry(self._symbol, self._near_dte)

            self.progress_update.emit(
                f"Selecting far expiry closest to {self._far_dte} DTE..."
            )
            far_expiry = mdf.find_closest_expiry(self._symbol, self._far_dte)

            self.progress_update.emit(f"Fetching options chain for {near_expiry}...")
            near_calls, _near_puts = mdf.fetch_options_chain(self._symbol, near_expiry)

            self.progress_update.emit(
                f"Extracting near call nearest strike ${self._near_strike:.2f}..."
            )
            near_option = mdf.extract_option_for_strike(
                near_calls,
                expiry=near_expiry,
                strike=self._near_strike,
                option_type="call",
            )

            self.progress_update.emit(f"Fetching options chain for {far_expiry}...")
            far_calls, _far_puts = mdf.fetch_options_chain(self._symbol, far_expiry)

            self.progress_update.emit(
                f"Extracting far call nearest strike ${self._far_strike:.2f}..."
            )
            far_option = mdf.extract_option_for_strike(
                far_calls,
                expiry=far_expiry,
                strike=self._far_strike,
                option_type="call",
            )

            options = OptionsData(near_option=near_option, far_option=far_option)

            self.progress_update.emit("Data retrieval complete")
            self.data_ready.emit(market, options)
        except DataFetchError as exc:
            self.error_occurred.emit(str(exc))
        except Exception as exc:  # noqa: BLE001 - emit a clean error message
            self.error_occurred.emit(f"Unexpected error: {exc}")


__all__ = ["DataWorker"]
