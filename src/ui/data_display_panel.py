"""Data display panel for showing market data and options information."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from src.models.data_models import MarketData, OptionsData


class DataDisplayPanel(QWidget):
    """Panel for displaying retrieved market data and options data.
    
    Displays SPY price, VIX value, and detailed options data for both
    near and far dated options including bid, ask, and implied volatility.
    All values are formatted according to requirements (2 decimal places,
    IV as percentage).
    """
    
    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the data display panel.
        
        Args:
            parent: Parent widget (optional)
        """
        super().__init__(parent)
        self.spy_price_label = QLabel("--")
        self.vix_value_label = QLabel("--")
        self.near_strike_label = QLabel("--")
        self.near_expiry_label = QLabel("--")
        self.near_bid_label = QLabel("--")
        self.near_ask_label = QLabel("--")
        self.near_iv_label = QLabel("--")
        self.far_strike_label = QLabel("--")
        self.far_expiry_label = QLabel("--")
        self.far_bid_label = QLabel("--")
        self.far_ask_label = QLabel("--")
        self.far_iv_label = QLabel("--")
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Set up the user interface components."""
        layout = QVBoxLayout(self)
        layout.addWidget(self._build_market_group())
        layout.addWidget(self._build_near_group())
        layout.addWidget(self._build_far_group())
        layout.addStretch()

    def _build_market_group(self) -> QGroupBox:
        group = QGroupBox("Market Data")
        form = QFormLayout()
        self.spy_price_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("SPY Price:", self.spy_price_label)
        self.vix_value_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("VIX Value:", self.vix_value_label)
        group.setLayout(form)
        return group

    def _build_near_group(self) -> QGroupBox:
        group = QGroupBox("Near Dated Option")
        form = QFormLayout()
        self.near_strike_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Strike:", self.near_strike_label)
        self.near_expiry_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Expiry:", self.near_expiry_label)
        self.near_bid_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Bid:", self.near_bid_label)
        self.near_ask_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Ask:", self.near_ask_label)
        self.near_iv_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Implied Volatility:", self.near_iv_label)
        group.setLayout(form)
        return group

    def _build_far_group(self) -> QGroupBox:
        group = QGroupBox("Far Dated Option")
        form = QFormLayout()
        self.far_strike_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Strike:", self.far_strike_label)
        self.far_expiry_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Expiry:", self.far_expiry_label)
        self.far_bid_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Bid:", self.far_bid_label)
        self.far_ask_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Ask:", self.far_ask_label)
        self.far_iv_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow("Implied Volatility:", self.far_iv_label)
        group.setLayout(form)
        return group
    
    def update_market_data(self, market_data: MarketData) -> None:
        """Update the display with market data.
        
        Args:
            market_data: MarketData object containing SPY price and VIX value
        """
        # Format SPY price to 2 decimal places with data source indicator
        self.spy_price_label.setText(f"${market_data.spy_price:.2f} (yfinance)")
        
        # Format VIX value to 2 decimal places with data source indicator
        self.vix_value_label.setText(f"{market_data.vix_value:.2f} (yfinance)")
    
    def update_options_data(self, options_data: OptionsData) -> None:
        """Update the display with options data.
        
        Args:
            options_data: OptionsData object containing near and far option data
        """
        # Update near option data
        near = options_data.near_option
        self.near_strike_label.setText(f"${near.strike:.2f}")
        self.near_expiry_label.setText(near.expiry_date)
        self.near_bid_label.setText(f"${near.bid:.2f}")
        self.near_ask_label.setText(f"${near.ask:.2f}")
        # Format IV as percentage with 2 decimal places
        self.near_iv_label.setText(f"{near.implied_volatility * 100:.2f}%")
        
        # Update far option data
        far = options_data.far_option
        self.far_strike_label.setText(f"${far.strike:.2f}")
        self.far_expiry_label.setText(far.expiry_date)
        self.far_bid_label.setText(f"${far.bid:.2f}")
        self.far_ask_label.setText(f"${far.ask:.2f}")
        # Format IV as percentage with 2 decimal places
        self.far_iv_label.setText(f"{far.implied_volatility * 100:.2f}%")
    
    def clear_display(self) -> None:
        """Clear all displayed data, resetting to default '--' values."""
        # Clear market data
        self.spy_price_label.setText("--")
        self.vix_value_label.setText("--")
        
        # Clear near option data
        self.near_strike_label.setText("--")
        self.near_expiry_label.setText("--")
        self.near_bid_label.setText("--")
        self.near_ask_label.setText("--")
        self.near_iv_label.setText("--")
        
        # Clear far option data
        self.far_strike_label.setText("--")
        self.far_expiry_label.setText("--")
        self.far_bid_label.setText("--")
        self.far_ask_label.setText("--")
        self.far_iv_label.setText("--")
