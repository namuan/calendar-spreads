from __future__ import annotations

from typing import TYPE_CHECKING, override

from PyQt6.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from src.models.data_models import SpreadParams
from src.ui.chart_display_panel import ChartDisplayPanel
from src.ui.data_display_panel import DataDisplayPanel
from src.ui.input_panel import InputPanel
from src.ui.status_message_panel import StatusMessagePanel

if TYPE_CHECKING:
    from PyQt6.QtCore import QThread
    from PyQt6.QtGui import QCloseEvent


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

        central = QWidget(self)
        main_layout = QVBoxLayout(central)

        content_layout = QHBoxLayout()
        left_layout = QVBoxLayout()
        left_layout.addWidget(self.input_panel)
        left_layout.addWidget(self.data_panel)
        content_layout.addLayout(left_layout, stretch=0)
        content_layout.addWidget(self.chart_panel, stretch=1)

        main_layout.addLayout(content_layout)
        main_layout.addWidget(self.status_panel)

        central.setLayout(main_layout)
        self.setCentralWidget(central)

        self._connect_signals()

    def _connect_signals(self) -> None:
        self.input_panel.parameters_changed.connect(self._on_parameters_changed)  # type: ignore[reportUnknownMemberType]
        self.input_panel.fetch_requested.connect(self._on_fetch_requested)  # type: ignore[reportUnknownMemberType]

    def validate_inputs(self) -> bool:
        params = self.input_panel.get_parameters()
        near_dte = int(params["near_dte"])
        far_dte = int(params["far_dte"])
        near_strike = float(params["near_strike"])
        far_strike = float(params["far_strike"])

        valid_near_dte = near_dte > 0
        valid_far_dte = far_dte > near_dte
        valid_near_strike = near_strike > 0.0
        valid_far_strike = far_strike > 0.0

        if not valid_near_dte:
            self.status_panel.show_error("Days to expiry must be a positive integer")
        if not valid_far_dte:
            self.status_panel.show_error(
                "Far dated expiry must be greater than near dated expiry",
            )
        if not valid_near_strike:
            self.status_panel.show_error(
                "Strike price must be a positive number with up to 2 decimal places",
            )
        if not valid_far_strike:
            self.status_panel.show_error(
                "Strike price must be a positive number with up to 2 decimal places",
            )

        all_valid = (
            valid_near_dte and valid_far_dte and valid_near_strike and valid_far_strike
        )

        if all_valid:
            self._current_params = SpreadParams(
                near_dte=near_dte,
                near_strike=near_strike,
                far_dte=far_dte,
                far_strike=far_strike,
            )
        else:
            self._current_params = None

        return all_valid

    def _on_parameters_changed(self, _params: dict[str, int | float]) -> None:
        self.validate_inputs()

    def _on_fetch_requested(self, _params: dict[str, int | float]) -> None:
        if not self.validate_inputs():
            return
        self.status_panel.show_info("Fetching SPY/VIX and options data...")
        self.input_panel.set_enabled(enabled=False)
        self.status_panel.show_warning("Background data retrieval not yet implemented")
        self.input_panel.set_enabled(enabled=True)

    @override
    def closeEvent(self, a0: QCloseEvent | None) -> None:
        for t in self._threads:
            t.quit()
            t.wait()
        self._threads.clear()
        super().closeEvent(a0)
