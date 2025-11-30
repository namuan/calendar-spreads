from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING, cast, no_type_check, override

from PyQt6.QtCore import Qt, QThread
from PyQt6.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from src.models.data_models import SpreadParams
from src.pricing.black_scholes import BlackScholesPricingModel
from src.pricing.payoff_calculator import PricingError
from src.pricing.pricing_engine import OptionsPricingEngine
from src.pricing.spread_calculator import SpreadCalculator
from src.ui.chart_display_panel import ChartDisplayPanel
from src.ui.data_display_panel import DataDisplayPanel
from src.ui.expiry_date_ruler import ExpiryDateRuler
from src.ui.input_panel import InputPanel
from src.ui.status_message_panel import StatusMessagePanel
from src.workers import DataWorker

if TYPE_CHECKING:
    from PyQt6.QtGui import QCloseEvent

    from src.models.data_models import MarketData, OptionsData


class SpreadModelerWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SPY Spread Modeler")
        self.setMinimumSize(1200, 800)

        self.input_panel = InputPanel(self)
        self.data_panel = DataDisplayPanel(self)
        self.chart_panel = ChartDisplayPanel(self)
        self.status_panel = StatusMessagePanel(self)

        self._threads: list[QThread] = []
        self._current_params: SpreadParams | None = None

        self.setup_ui()
        self._connect_signals()
        self.expiry_ruler.refresh_dates()

    def setup_ui(self) -> None:
        central = QWidget(self)
        main_layout = QVBoxLayout(central)

        self.expiry_ruler = ExpiryDateRuler(self)

        content_layout = QHBoxLayout()
        left_layout = QVBoxLayout()
        left_layout.addWidget(self.input_panel)
        left_layout.addWidget(self.data_panel)
        content_layout.addLayout(left_layout, stretch=0)
        content_layout.addWidget(self.chart_panel, stretch=1)

        main_layout.insertWidget(0, self.expiry_ruler)
        main_layout.addLayout(content_layout)
        main_layout.addWidget(self.status_panel)

        central.setLayout(main_layout)
        self.setCentralWidget(central)

    def _connect_signals(self) -> None:
        self.input_panel.parameters_changed.connect(self._on_parameters_changed)  # type: ignore[reportUnknownMemberType]
        self.input_panel.fetch_requested.connect(self._on_fetch_requested)  # type: ignore[reportUnknownMemberType]

        self.expiry_ruler.near_expiry_selected.connect(self.on_near_expiry_selected)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.far_expiry_selected.connect(self.on_far_expiry_selected)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.selection_error.connect(self.on_ruler_error)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.refresh_error.connect(self.status_panel.show_error)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.refresh_started.connect(self.status_panel.show_info)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.refresh_finished.connect(self.status_panel.show_success)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.refresh_progress.connect(self.status_panel.show_info)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.near_expiry_cleared.connect(self.input_panel.clear_near_dte)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.far_expiry_cleared.connect(self.input_panel.clear_far_dte)  # type: ignore[reportUnknownMemberType]

    def on_near_expiry_selected(self, date_str: str, dte: int) -> None:
        self.input_panel.set_near_dte(int(dte))
        self.status_panel.show_info(
            f"Near dated expiry selected: {date_str} ({int(dte)} DTE)"
        )

    def on_far_expiry_selected(self, date_str: str, dte: int) -> None:
        self.input_panel.set_far_dte(int(dte))
        self.status_panel.show_info(
            f"Far dated expiry selected: {date_str} ({int(dte)} DTE)"
        )

    def on_ruler_error(self, error_msg: str) -> None:
        self.status_panel.show_error(error_msg)

    def validate_inputs(self) -> bool:
        params = self.input_panel.get_parameters()
        near_dte = int(params["near_dte"])
        far_dte = int(params["far_dte"])
        near_strike = float(params["near_strike"])
        far_strike = float(params["far_strike"])

        if near_dte <= 0:
            self.status_panel.show_error("Near DTE must be a positive integer")
            self._current_params = None
            return False
        if far_dte <= near_dte:
            self.status_panel.show_error("Far DTE must be greater than Near DTE")
            self._current_params = None
            return False
        if near_strike <= 0.0:
            self.status_panel.show_error("Near strike must be a positive number")
            self._current_params = None
            return False
        if far_strike <= 0.0:
            self.status_panel.show_error("Far strike must be a positive number")
            self._current_params = None
            return False

        self._current_params = SpreadParams(
            near_dte=near_dte,
            near_strike=near_strike,
            far_dte=far_dte,
            far_strike=far_strike,
        )
        return True

    def _on_parameters_changed(self, _params: dict[str, int | float]) -> None:
        self.validate_inputs()

    @no_type_check
    def _on_fetch_requested(self, _params: dict[str, int | float]) -> None:
        if not self.validate_inputs():
            return
        self.status_panel.show_info("Fetching SPY/VIX and options data...")
        self.input_panel.set_enabled(enabled=False)
        self.data_panel.clear_display()
        self.chart_panel.clear_charts()

        if self._current_params is None:
            self.input_panel.set_enabled(enabled=True)
            return
        p = self._current_params

        thread = QThread(self)
        worker = DataWorker(
            symbol="SPY",
            near_dte=int(p.near_dte),
            near_strike=float(p.near_strike),
            far_dte=int(p.far_dte),
            far_strike=float(p.far_strike),
        )
        worker.moveToThread(thread)

        def on_ready(market: object, options: object) -> None:
            self._on_data_received(market, options)
            thread.quit()

        def on_error(msg: str) -> None:
            self.status_panel.show_error(msg)
            self.data_panel.clear_display()
            self.chart_panel.clear_charts()
            thread.quit()

        def on_progress(msg: str) -> None:
            self.status_panel.show_info(msg)

        thread.started.connect(
            worker.run,
            Qt.ConnectionType.QueuedConnection,
        )
        worker.data_ready.connect(
            on_ready,
            Qt.ConnectionType.QueuedConnection,
        )
        worker.error_occurred.connect(
            on_error,
            Qt.ConnectionType.QueuedConnection,
        )
        worker.progress_update.connect(
            on_progress,
            Qt.ConnectionType.QueuedConnection,
        )

        def on_finished() -> None:
            with suppress(Exception):
                worker.data_ready.disconnect(on_ready)  # type: ignore[reportUnknownMemberType]
                worker.error_occurred.disconnect(on_error)  # type: ignore[reportUnknownMemberType]
                worker.progress_update.disconnect(on_progress)  # type: ignore[reportUnknownMemberType]
            worker.deleteLater()
            thread.deleteLater()
            with suppress(ValueError):
                self._threads.remove(thread)
            self.input_panel.set_enabled(enabled=True)

        thread.finished.connect(on_finished)

        self._threads.append(thread)
        thread.start()

    @override
    def closeEvent(self, a0: QCloseEvent | None) -> None:
        for t in self._threads:
            t.quit()
            t.wait()
        self._threads.clear()
        super().closeEvent(a0)

    def _on_data_received(self, market: object, options: object) -> None:
        m = cast("MarketData", market)
        o = cast("OptionsData", options)
        self.data_panel.update_market_data(m)
        self.data_panel.update_options_data(o)

        engine = OptionsPricingEngine(BlackScholesPricingModel())
        calc = SpreadCalculator(engine)
        if self._current_params is None:
            return
        try:
            payoff = calc.calculate_all_payoffs(m, self._current_params, o)
            self.chart_panel.plot_payoffs(payoff)
            self.status_panel.show_success("Data retrieval complete")
            self.expiry_ruler.refresh_dates()
        except PricingError as exc:
            self.status_panel.show_error(str(exc))
            self.chart_panel.clear_charts()
        except (ValueError, ArithmeticError, RuntimeError) as exc:
            self.status_panel.show_error(f"Unexpected pricing error: {exc}")
            self.chart_panel.clear_charts()
