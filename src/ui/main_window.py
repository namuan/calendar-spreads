from __future__ import annotations

from contextlib import suppress
import importlib
from typing import TYPE_CHECKING, cast, no_type_check, override

from PyQt6.QtCore import QObject, Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.data.market_data_fetcher import DataFetchError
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
        self.status_panel = StatusMessagePanel(self, show_clear_button=False)
        self.underlying_input = QLineEdit("SPY", self)
        self.load_button = QPushButton("Load", self)
        self.price_label = QLabel("Price: --", self)
        self.vix_label = QLabel("VIX: --", self)
        self.spread_cost_label = QLabel("Spread: --", self)
        self.expiry_ruler = ExpiryDateRuler(self)
        self.clear_messages_button: QPushButton | None = None

        self._threads: list[QThread] = []
        self._current_params: SpreadParams | None = None
        self._current_symbol: str = "SPY"
        self._header_price_done: bool = False
        self._header_expiry_done: bool = False

        self.setup_ui()
        self._connect_signals()

    def setup_ui(self) -> None:
        central = QWidget(self)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)

        header_widget = self._create_header_widget()
        top_container = self._create_top_container(header_widget)
        middle_container = self._create_middle_container()
        status_container = self._create_status_container()
        bottom_container = self._create_bottom_container()

        root_layout.addWidget(top_container)
        root_layout.addWidget(middle_container)
        root_layout.addWidget(status_container)
        root_layout.addWidget(bottom_container)
        root_layout.setStretch(0, 10)
        root_layout.setStretch(1, 50)
        root_layout.setStretch(2, 30)
        root_layout.setStretch(3, 10)
        central.setLayout(root_layout)
        self.setCentralWidget(central)

    def _create_header_widget(self) -> QWidget:
        header_widget = QWidget(self)
        header_layout = QHBoxLayout(header_widget)
        header_layout.setSpacing(8)
        header_layout.setContentsMargins(8, 8, 8, 8)
        self.underlying_input.setParent(header_widget)
        self.underlying_input.setMaxLength(10)
        fm = self.underlying_input.fontMetrics()
        approx_width = int(fm.averageCharWidth() * 10 + 24)
        min_width = int(fm.averageCharWidth() * 5 + 16)
        self.underlying_input.setFixedWidth(max(approx_width, min_width))
        self.load_button.setParent(header_widget)
        lb_fm = self.load_button.fontMetrics()
        self.load_button.setFixedWidth(int(lb_fm.horizontalAdvance("Load") + 16))
        self.price_label.setParent(header_widget)
        self.vix_label.setParent(header_widget)
        self.spread_cost_label.setParent(header_widget)
        header_layout.addWidget(self.underlying_input)
        header_layout.addWidget(self.load_button)
        header_layout.addWidget(self.price_label)
        header_layout.addWidget(self.vix_label)
        header_layout.addWidget(self.spread_cost_label)
        return header_widget

    def _create_top_container(self, header_widget: QWidget) -> QWidget:
        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(header_widget)
        layout.addWidget(self.expiry_ruler)
        return container

    def _create_middle_container(self) -> QWidget:
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(8, 8, 8, 8)
        left_layout = QVBoxLayout()
        left_layout.addWidget(self.input_panel)
        left_layout.addWidget(self.data_panel)
        content_layout.addLayout(left_layout, stretch=0)
        content_layout.addWidget(self.chart_panel, stretch=1)
        container = QWidget(self)
        container.setLayout(content_layout)
        return container

    def _create_status_container(self) -> QWidget:
        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.addWidget(self.status_panel)
        return container

    def _create_bottom_container(self) -> QWidget:
        container = QWidget(self)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.addStretch()
        self.clear_messages_button = QPushButton("Clear Messages", container)
        layout.addWidget(self.clear_messages_button)
        layout.addStretch()
        self.clear_messages_button.clicked.connect(self.status_panel.clear_messages)  # type: ignore[reportUnknownMemberType]
        return container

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

        self.load_button.clicked.connect(self._on_load_underlying)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.refresh_finished.connect(self._on_expiry_refresh_finished)  # type: ignore[reportUnknownMemberType]
        self.expiry_ruler.refresh_error.connect(self._on_expiry_refresh_error)  # type: ignore[reportUnknownMemberType]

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
        self.status_panel.show_info("Fetching market/options data...")
        self.input_panel.set_enabled(enabled=False)
        self.data_panel.clear_display()
        self.chart_panel.clear_charts()
        self.spread_cost_label.setText("Spread: --")

        if self._current_params is None:
            self.input_panel.set_enabled(enabled=True)
            return
        p = self._current_params

        thread = QThread(self)
        worker = DataWorker(
            symbol=self._current_symbol,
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

        far_mid = (float(o.far_option.bid) + float(o.far_option.ask)) * 0.5
        near_mid = (float(o.near_option.bid) + float(o.near_option.ask)) * 0.5
        net_debit = far_mid - near_mid
        if net_debit >= 0.0:
            self.spread_cost_label.setText(f"Spread: Debit ${net_debit:.2f}")
        else:
            self.spread_cost_label.setText(f"Spread: Credit ${abs(net_debit):.2f}")

        engine = OptionsPricingEngine(BlackScholesPricingModel())
        calc = SpreadCalculator(engine)
        if self._current_params is None:
            return
        try:
            payoff = calc.calculate_all_payoffs(m, self._current_params, o)
            self.chart_panel.plot_payoffs(payoff)
            self.status_panel.show_success("Data retrieval complete")

        except PricingError as exc:
            self.status_panel.show_error(str(exc))
            self.chart_panel.clear_charts()
        except (ValueError, ArithmeticError, RuntimeError) as exc:
            self.status_panel.show_error(f"Unexpected pricing error: {exc}")
            self.chart_panel.clear_charts()

    @no_type_check
    def _on_load_underlying(self) -> None:
        symbol = self.underlying_input.text().strip().upper() or "SPY"
        self._current_symbol = symbol
        self.underlying_input.setEnabled(False)
        self.load_button.setEnabled(False)
        self.price_label.setText("Price: --")
        self.vix_label.setText("VIX: --")
        self.spread_cost_label.setText("Spread: --")
        self._header_price_done = False
        self._header_expiry_done = False
        self.status_panel.show_info(f"Loading {symbol} data...")
        self.expiry_ruler.refresh_dates_for(symbol)

        class _PriceWorker(QObject):
            market_ready = pyqtSignal(float, float)
            error_occurred = pyqtSignal(str)
            progress_update = pyqtSignal(str)

            def __init__(self, *, symbol: str) -> None:
                super().__init__()
                self._symbol = symbol

            @no_type_check
            def run(self) -> None:
                try:
                    self.progress_update.emit("Fetching latest price and VIX...")
                    mdf = importlib.import_module("src.data.market_data_fetcher")
                    price = mdf.fetch_spy_price(self._symbol)
                    vix = mdf.fetch_vix_value()
                    self.market_ready.emit(float(price), float(vix))
                except DataFetchError as exc:
                    self.error_occurred.emit(str(exc))
                except ImportError as exc:
                    self.error_occurred.emit(f"Import error: {exc}")
                except RuntimeError as exc:
                    self.error_occurred.emit(str(exc))

        thread = QThread(self)
        worker = _PriceWorker(symbol=symbol)
        worker.moveToThread(thread)

        def on_price(price: float, vix: float) -> None:
            self.price_label.setText(f"Price: ${price:.2f}")
            self.vix_label.setText(f"VIX: {vix:.2f}")
            rounded_strike = float(round(price))
            self.input_panel.set_near_strike(rounded_strike)
            self.input_panel.set_far_strike(rounded_strike)
            self._header_price_done = True
            thread.quit()

        def on_price_error(msg: str) -> None:
            self.status_panel.show_error(msg)
            self._header_price_done = True
            thread.quit()

        def on_price_progress(msg: str) -> None:
            self.status_panel.show_info(msg)

        def on_price_finished() -> None:
            worker.deleteLater()
            thread.deleteLater()
            with suppress(ValueError):
                self._threads.remove(thread)
            self._maybe_enable_header()

        thread.started.connect(worker.run, Qt.ConnectionType.QueuedConnection)
        worker.market_ready.connect(on_price, Qt.ConnectionType.QueuedConnection)
        worker.error_occurred.connect(
            on_price_error, Qt.ConnectionType.QueuedConnection
        )
        worker.progress_update.connect(
            on_price_progress, Qt.ConnectionType.QueuedConnection
        )
        thread.finished.connect(on_price_finished)
        self._threads.append(thread)
        thread.start()

    def _on_expiry_refresh_finished(self, _msg: str) -> None:
        self._header_expiry_done = True
        self._maybe_enable_header()

    def _on_expiry_refresh_error(self, _msg: str) -> None:
        self._header_expiry_done = True
        self._maybe_enable_header()

    def _maybe_enable_header(self) -> None:
        if self._header_price_done and self._header_expiry_done:
            self.underlying_input.setEnabled(True)
            self.load_button.setEnabled(True)
