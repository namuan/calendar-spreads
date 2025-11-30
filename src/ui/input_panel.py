"""Input panel for spread parameters with validation and visual feedback."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.models.data_models import SpreadParams


class InputPanel(QWidget):
    """Panel for inputting spread parameters with validation.
    
    Provides input fields for near/far DTE and strike prices with
    real-time validation and visual feedback. Emits a signal when
    all parameters are valid.
    
    Signals:
        parameters_changed: Emitted with SpreadParams when all inputs are valid
        fetch_requested: Emitted when the fetch button is clicked with valid params
    """
    
    parameters_changed = pyqtSignal(SpreadParams)
    fetch_requested = pyqtSignal(SpreadParams)
    
    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the input panel.
        
        Args:
            parent: Parent widget (optional)
        """
        super().__init__(parent)
        self._setup_ui()
        self._connect_signals()
        self._validate_inputs()  # Initial validation
    
    def _setup_ui(self) -> None:
        """Set up the user interface components."""
        layout = QVBoxLayout(self)
        
        # Create group box for inputs
        input_group = QGroupBox("Spread Parameters")
        form_layout = QFormLayout()
        
        # Near DTE input (positive integers only)
        self.near_dte_input = QSpinBox()
        self.near_dte_input.setMinimum(1)
        self.near_dte_input.setMaximum(1000)
        self.near_dte_input.setValue(30)
        self.near_dte_input.setSuffix(" days")
        form_layout.addRow("Near DTE:", self.near_dte_input)
        
        # Near Strike input (positive numbers with 2 decimal places)
        self.near_strike_input = QDoubleSpinBox()
        self.near_strike_input.setMinimum(0.01)
        self.near_strike_input.setMaximum(10000.00)
        self.near_strike_input.setDecimals(2)
        self.near_strike_input.setValue(450.00)
        self.near_strike_input.setPrefix("$")
        form_layout.addRow("Near Strike:", self.near_strike_input)
        
        # Far DTE input (positive integers only)
        self.far_dte_input = QSpinBox()
        self.far_dte_input.setMinimum(1)
        self.far_dte_input.setMaximum(1000)
        self.far_dte_input.setValue(60)
        self.far_dte_input.setSuffix(" days")
        form_layout.addRow("Far DTE:", self.far_dte_input)
        
        # Far Strike input (positive numbers with 2 decimal places)
        self.far_strike_input = QDoubleSpinBox()
        self.far_strike_input.setMinimum(0.01)
        self.far_strike_input.setMaximum(10000.00)
        self.far_strike_input.setDecimals(2)
        self.far_strike_input.setValue(450.00)
        self.far_strike_input.setPrefix("$")
        form_layout.addRow("Far Strike:", self.far_strike_input)
        
        input_group.setLayout(form_layout)
        layout.addWidget(input_group)
        
        # Create button layout
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        # Fetch data button
        self.fetch_button = QPushButton("Fetch Data")
        self.fetch_button.setMinimumWidth(120)
        self.fetch_button.setEnabled(False)  # Disabled until inputs are valid
        button_layout.addWidget(self.fetch_button)
        
        layout.addLayout(button_layout)
        layout.addStretch()
    
    def _connect_signals(self) -> None:
        """Connect input signals to validation."""
        self.near_dte_input.valueChanged.connect(self._validate_inputs)  # type: ignore[reportUnknownMemberType]
        self.near_strike_input.valueChanged.connect(self._validate_inputs)  # type: ignore[reportUnknownMemberType]
        self.far_dte_input.valueChanged.connect(self._validate_inputs)  # type: ignore[reportUnknownMemberType]
        self.far_strike_input.valueChanged.connect(self._validate_inputs)  # type: ignore[reportUnknownMemberType]
        self.fetch_button.clicked.connect(self._on_fetch_clicked)  # type: ignore[reportUnknownMemberType]
    
    def _validate_inputs(self) -> None:
        """Validate all inputs and update visual feedback.
        
        Validates:
        - Near DTE is positive (enforced by QSpinBox minimum)
        - Far DTE is greater than near DTE
        - Strike prices are positive (enforced by QDoubleSpinBox minimum)
        - Strike prices have max 2 decimal places (enforced by QDoubleSpinBox)
        
        Updates border colors and enables/disables fetch button accordingly.
        """
        near_dte = self.near_dte_input.value()
        far_dte = self.far_dte_input.value()
        near_strike = self.near_strike_input.value()
        far_strike = self.far_strike_input.value()
        
        # Validate far DTE > near DTE
        far_dte_valid = far_dte > near_dte
        
        # All inputs are positive by QSpinBox/QDoubleSpinBox constraints
        # Decimal places are enforced by QDoubleSpinBox
        near_dte_valid = near_dte > 0
        near_strike_valid = near_strike > 0
        far_strike_valid = far_strike > 0
        
        # Update visual feedback for DTE fields
        if not far_dte_valid:
            # Yellow border when far DTE is not greater than near DTE
            self.near_dte_input.setStyleSheet("QSpinBox { border: 2px solid #FFD700; }")
            self.far_dte_input.setStyleSheet("QSpinBox { border: 2px solid #FFD700; }")
        else:
            # Clear styling when valid
            self.near_dte_input.setStyleSheet("")
            self.far_dte_input.setStyleSheet("")
        
        # Strike prices are always valid due to QDoubleSpinBox constraints
        # but we keep the validation logic for completeness
        if not near_strike_valid:
            self.near_strike_input.setStyleSheet("QDoubleSpinBox { border: 2px solid #DC143C; }")
        else:
            self.near_strike_input.setStyleSheet("")
        
        if not far_strike_valid:
            self.far_strike_input.setStyleSheet("QDoubleSpinBox { border: 2px solid #DC143C; }")
        else:
            self.far_strike_input.setStyleSheet("")
        
        # Enable fetch button only when all inputs are valid
        all_valid = near_dte_valid and near_strike_valid and far_dte_valid and far_strike_valid and far_dte_valid
        self.fetch_button.setEnabled(all_valid)
        
        # Emit parameters_changed signal when all inputs are valid
        if all_valid:
            params = SpreadParams(
                near_dte=near_dte,
                near_strike=near_strike,
                far_dte=far_dte,
                far_strike=far_strike
            )
            self.parameters_changed.emit(params)
    
    def _on_fetch_clicked(self) -> None:
        """Handle fetch button click.
        
        Emits fetch_requested signal with current parameters if valid.
        """
        if self.fetch_button.isEnabled():
            params = SpreadParams(
                near_dte=self.near_dte_input.value(),
                near_strike=self.near_strike_input.value(),
                far_dte=self.far_dte_input.value(),
                far_strike=self.far_strike_input.value()
            )
            self.fetch_requested.emit(params)
    
    def get_parameters(self) -> SpreadParams | None:
        """Get current parameters if all inputs are valid.
        
        Returns:
            SpreadParams if all inputs are valid, None otherwise
        """
        if not self.fetch_button.isEnabled():
            return None
        
        return SpreadParams(
            near_dte=self.near_dte_input.value(),
            near_strike=self.near_strike_input.value(),
            far_dte=self.far_dte_input.value(),
            far_strike=self.far_strike_input.value()
        )
    
    def set_enabled(self, *, enabled: bool) -> None:
        """Enable or disable all input controls.
        
        Args:
            enabled: True to enable inputs, False to disable
        """
        self.near_dte_input.setEnabled(enabled)
        self.near_strike_input.setEnabled(enabled)
        self.far_dte_input.setEnabled(enabled)
        self.far_strike_input.setEnabled(enabled)
        if enabled:
            self._validate_inputs()  # Re-validate when re-enabling
        else:
            self.fetch_button.setEnabled(False)
