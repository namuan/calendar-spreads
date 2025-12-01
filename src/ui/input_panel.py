"""
Input panel UI component for spread parameter entry.

This module provides the InputPanel widget that allows users to specify
the parameters of their calendar or diagonal spread position.
"""

from typing import no_type_check

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class InputPanel(QWidget):
    """Panel for entering spread parameters with validation.

    This widget provides input fields for near/far DTE and strike prices,
    validates the inputs in real-time, and emits signals when valid
    parameters are ready for data retrieval.

    Signals:
        parameters_changed: Emitted with validated parameters dict when all inputs are valid
        fetch_requested: Emitted when the fetch button is clicked with valid parameters
    """

    parameters_changed = pyqtSignal(dict)
    fetch_requested = pyqtSignal(dict)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the input panel with all input widgets."""
        super().__init__(parent)
        self.near_dte_input = QSpinBox()
        self.near_strike_input = QDoubleSpinBox()
        self.far_dte_input = QSpinBox()
        self.far_strike_input = QDoubleSpinBox()
        self.fetch_button = QPushButton()
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Create and arrange all UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(self._build_group_box())
        self.fetch_button = QPushButton("Fetch Data")
        self.fetch_button.setToolTip("Retrieve market data and options chains")
        layout.addWidget(self.fetch_button)
        self._validate_inputs()

    def _build_group_box(self) -> QGroupBox:
        group_box = QGroupBox("Spread Parameters")
        group_layout = QVBoxLayout()
        group_layout.setContentsMargins(8, 8, 8, 8)
        group_layout.addLayout(self._build_near_layout())
        group_layout.addLayout(self._build_far_layout())
        group_box.setLayout(group_layout)
        return group_box

    def _build_near_layout(self) -> QHBoxLayout:
        near_layout = QHBoxLayout()
        near_layout.setContentsMargins(4, 4, 4, 4)
        near_layout.addWidget(QLabel("Near DTE:"))
        self.near_dte_input.setMinimum(0)
        self.near_dte_input.setSpecialValueText("")
        self.near_dte_input.setMaximum(365)
        self.near_dte_input.setValue(30)
        self.near_dte_input.setToolTip(
            "Days to expiry for near dated option (must be positive)"
        )
        near_layout.addWidget(self.near_dte_input)
        near_layout.addWidget(QLabel("Near Strike:"))
        self.near_strike_input.setMinimum(0.01)
        self.near_strike_input.setMaximum(10000.00)
        self.near_strike_input.setDecimals(2)
        self.near_strike_input.setValue(450.00)
        self.near_strike_input.setSingleStep(1.00)
        self.near_strike_input.setToolTip(
            "Strike price for near dated option (positive, 2 decimals)"
        )
        near_layout.addWidget(self.near_strike_input)
        return near_layout

    def _build_far_layout(self) -> QHBoxLayout:
        far_layout = QHBoxLayout()
        far_layout.setContentsMargins(4, 4, 4, 4)
        far_layout.addWidget(QLabel("Far DTE:"))
        self.far_dte_input.setMinimum(0)
        self.far_dte_input.setSpecialValueText("")
        self.far_dte_input.setMaximum(730)
        self.far_dte_input.setValue(60)
        self.far_dte_input.setToolTip(
            "Days to expiry for far dated option (must be > near DTE)"
        )
        far_layout.addWidget(self.far_dte_input)
        far_layout.addWidget(QLabel("Far Strike:"))
        self.far_strike_input.setMinimum(0.01)
        self.far_strike_input.setMaximum(10000.00)
        self.far_strike_input.setDecimals(2)
        self.far_strike_input.setValue(450.00)
        self.far_strike_input.setSingleStep(1.00)
        self.far_strike_input.setToolTip(
            "Strike price for far dated option (positive, 2 decimals)"
        )
        far_layout.addWidget(self.far_strike_input)
        return far_layout

    @no_type_check
    def _connect_signals(self) -> None:
        """Connect input widget signals to validation."""
        self.near_dte_input.valueChanged.connect(self._on_int_input_changed)
        self.near_strike_input.valueChanged.connect(self._on_float_input_changed)
        self.far_dte_input.valueChanged.connect(self._on_int_input_changed)
        self.far_strike_input.valueChanged.connect(self._on_float_input_changed)
        self.fetch_button.clicked.connect(self._on_fetch_clicked)

    def _validate_inputs(self) -> None:
        """Validate all inputs and provide visual feedback.

        Validates:
        - Near DTE is positive integer (enforced by QSpinBox minimum)
        - Far DTE is greater than near DTE
        - Strike prices are positive with max 2 decimals (enforced by QDoubleSpinBox)

        Updates widget borders to indicate validation state:
        - Red border: Invalid input
        - Yellow border: Warning (e.g., far DTE not greater than near DTE)
        - Normal border: Valid input
        """
        near_dte = self.near_dte_input.value()
        far_dte = self.far_dte_input.value()
        near_strike = self.near_strike_input.value()
        far_strike = self.far_strike_input.value()

        # Validate near DTE (positive integer - enforced by QSpinBox)
        near_dte_valid = near_dte > 0

        # Validate far DTE (must be greater than near DTE)
        far_dte_valid = far_dte > near_dte

        # Validate strike prices (positive with 2 decimals - enforced by QDoubleSpinBox)
        near_strike_valid = near_strike > 0
        far_strike_valid = far_strike > 0

        # Apply visual feedback
        self._set_input_style(self.near_dte_input, is_valid=near_dte_valid)
        self._set_input_style(self.near_strike_input, is_valid=near_strike_valid)
        self._set_input_style(self.far_strike_input, is_valid=far_strike_valid)

        # Special handling for far DTE - yellow if not greater than near DTE
        if not far_dte_valid:
            self.far_dte_input.setStyleSheet(
                "border: 2px solid #FFA500;"
            )  # Orange/yellow
            self.near_dte_input.setStyleSheet("border: 2px solid #FFA500;")
        else:
            self._set_input_style(self.far_dte_input, is_valid=True)
            if near_dte_valid:
                self._set_input_style(self.near_dte_input, is_valid=True)

        # Enable/disable fetch button based on all validations
        all_valid = (
            near_dte_valid and far_dte_valid and near_strike_valid and far_strike_valid
        )
        self.fetch_button.setEnabled(all_valid)

        # Emit parameters_changed signal if all valid
        if all_valid:
            params = {
                "near_dte": near_dte,
                "near_strike": near_strike,
                "far_dte": far_dte,
                "far_strike": far_strike,
            }
            self.parameters_changed.emit(params)

    @staticmethod
    def _set_input_style(widget: QWidget, *, is_valid: bool) -> None:
        """Set the border style of an input widget based on validation state.

        Args:
            widget: The input widget to style
            is_valid: True if input is valid, False otherwise
        """
        if is_valid:
            widget.setStyleSheet("")  # Reset to default style
        else:
            widget.setStyleSheet("border: 2px solid red;")

    def _on_fetch_clicked(self, _checked: object) -> None:
        """Handle fetch button click by emitting parameters if valid."""
        if self.fetch_button.isEnabled():
            params = {
                "near_dte": self.near_dte_input.value(),
                "near_strike": self.near_strike_input.value(),
                "far_dte": self.far_dte_input.value(),
                "far_strike": self.far_strike_input.value(),
            }
            self.fetch_requested.emit(params)

    def _on_int_input_changed(self, _value: int) -> None:
        self._validate_inputs()

    def _on_float_input_changed(self, _value: float) -> None:
        self._validate_inputs()

    def get_parameters(self) -> dict[str, int | float]:
        """Get current parameter values as a dictionary.

        Returns:
            dict: Dictionary containing near_dte, near_strike, far_dte, far_strike
        """
        return {
            "near_dte": self.near_dte_input.value(),
            "near_strike": self.near_strike_input.value(),
            "far_dte": self.far_dte_input.value(),
            "far_strike": self.far_strike_input.value(),
        }

    def set_enabled(self, *, enabled: bool) -> None:
        """Enable or disable all input widgets and the fetch button.

        Args:
            enabled: True to enable inputs, False to disable
        """
        self.near_dte_input.setEnabled(enabled)
        self.near_strike_input.setEnabled(enabled)
        self.far_dte_input.setEnabled(enabled)
        self.far_strike_input.setEnabled(enabled)
        if enabled:
            self._validate_inputs()  # Re-validate to set correct button state
        else:
            self.fetch_button.setEnabled(False)

    def set_near_dte(self, dte: int) -> None:
        self.near_dte_input.setValue(int(dte))
        self._validate_inputs()

    def set_far_dte(self, dte: int) -> None:
        self.far_dte_input.setValue(int(dte))
        self._validate_inputs()

    def clear_near_dte(self) -> None:
        self.near_dte_input.setValue(0)
        self._validate_inputs()

    def clear_far_dte(self) -> None:
        self.far_dte_input.setValue(0)
        self._validate_inputs()

    def set_near_strike(self, strike: float) -> None:
        self.near_strike_input.setValue(float(strike))
        self._validate_inputs()

    def set_far_strike(self, strike: float) -> None:
        self.far_strike_input.setValue(float(strike))
        self._validate_inputs()
