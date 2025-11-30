# Design Document

## Overview

The SPY Spread Modeler is a PyQt6-based desktop application that enables traders to analyze calendar and diagonal option spreads on the SPY ETF. The application retrieves real-time market data using yfinance, calculates theoretical option prices using the Black-Scholes model, and visualizes payoff diagrams at multiple time horizons.

The system follows a Model-View-Controller (MVC) architecture with clear separation between data retrieval, business logic, and presentation layers. Background worker threads handle all network I/O to maintain UI responsiveness, while matplotlib provides integrated charting capabilities within the PyQt6 framework.

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Main Window (UI Layer)                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Input Panel  │  │ Data Display │  │  Chart Display   │  │
│  │              │  │    Panel     │  │     Panel        │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         Status Message Panel (Errors/Warnings)        │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   Controller Layer                           │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         Spread Calculator & Coordinator              │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            │
                ┌───────────┴───────────┐
                ▼                       ▼
┌──────────────────────────┐  ┌──────────────────────────┐
│   Data Worker Thread     │  │  Options Pricing Engine  │
│  ┌────────────────────┐  │  │  ┌────────────────────┐  │
│  │ Market Data Fetch  │  │  │  │ Black-Scholes      │  │
│  │ Options Chain Fetch│  │  │  │ Payoff Calculator  │  │
│  └────────────────────┘  │  │  └────────────────────┘  │
└──────────────────────────┘  └──────────────────────────┘
                │
                ▼
┌──────────────────────────┐
│   yfinance Library       │
│  (External Data Source)  │
└──────────────────────────┘
```

### Component Interaction Flow

1. User enters spread parameters in the Input Panel
2. Main Window validates inputs and creates a Data Worker on a background thread
3. Data Worker fetches SPY/VIX prices and options chains from yfinance
4. Worker emits signals with retrieved data back to the Main Window
5. Main Window updates Data Display Panel with market data
6. Spread Calculator uses Options Pricing Engine to compute payoffs
7. Chart Display Panel renders payoff diagrams using matplotlib

## Components and Interfaces

### 1. Main Window (SpreadModelerWindow)

**Responsibilities:**
- Manage overall application layout and UI components
- Coordinate between input, display, and chart panels
- Handle user interactions and trigger data retrieval
- Manage worker thread lifecycle

**Key Methods:**
```python
class SpreadModelerWindow(QMainWindow):
    def __init__(self)
    def setup_ui(self)
    def validate_inputs(self) -> bool
    def on_fetch_data_clicked(self)
    def on_data_received(self, market_data: MarketData, options_data: OptionsData)
    def on_data_error(self, error_message: str)
    def calculate_and_display_payoffs(self)
    def closeEvent(self, event)
```

### 2. Input Panel (InputPanel)

**Responsibilities:**
- Provide input fields for spread parameters
- Validate user input in real-time
- Emit signals when valid parameters are ready

**Key Attributes:**
- near_dte_input: QSpinBox
- near_strike_input: QDoubleSpinBox
- far_dte_input: QSpinBox
- far_strike_input: QDoubleSpinBox
- fetch_button: QPushButton

**Signals:**
```python
parameters_changed = pyqtSignal(dict)  # Emits validated parameters
```

### 3. Data Display Panel (DataDisplayPanel)

**Responsibilities:**
- Display retrieved market data in a structured format
- Show SPY price, VIX value, and options data
- Format numerical values appropriately

**Key Methods:**
```python
class DataDisplayPanel(QWidget):
    def update_market_data(self, spy_price: float, vix_value: float)
    def update_options_data(self, near_option: OptionData, far_option: OptionData)
    def clear_display(self)
```

### 3a. Status Message Panel (StatusMessagePanel)

**Responsibilities:**
- Display error, warning, info, and success messages
- Color-code messages by severity
- Maintain a scrollable log of messages
- Auto-scroll to latest message

**Key Methods:**
```python
class StatusMessagePanel(QWidget):
    def show_error(self, message: str)
    def show_warning(self, message: str)
    def show_info(self, message: str)
    def show_success(self, message: str)
    def clear_messages(self)
```

**Message Format:**
- ERROR: Red text with timestamp
- WARNING: Yellow/orange text with timestamp
- INFO: Blue text with timestamp
- SUCCESS: Green text with timestamp

### 4. Chart Display Panel (ChartDisplayPanel)

**Responsibilities:**
- Render payoff diagrams using matplotlib
- Display multiple payoff curves (T0 and near expiry)
- Provide interactive chart features (zoom, pan)

**Key Methods:**
```python
class ChartDisplayPanel(QWidget):
    def __init__(self)
    def plot_payoffs(self, payoff_data: PayoffData)
    def clear_charts(self)
```

### 5. Data Worker (DataWorker)

**Responsibilities:**
- Fetch market data from yfinance on background thread
- Retrieve options chains for specified expiries
- Extract relevant option data for specified strikes
- Handle errors and emit appropriate signals

**Key Methods:**
```python
class DataWorker(QObject):
    # Signals
    data_ready = pyqtSignal(object, object)  # market_data, options_data
    error_occurred = pyqtSignal(str)
    progress_update = pyqtSignal(str)
    
    def __init__(self, near_dte: int, near_strike: float, far_dte: int, far_strike: float)
    def run(self)
    def fetch_market_data(self) -> MarketData
    def fetch_options_data(self) -> OptionsData
    def find_closest_expiry(self, ticker, target_dte: int) -> str
    def extract_option_for_strike(self, chain, strike: float) -> OptionData
```

### 6. Options Pricing Engine (Abstract Interface)

**Responsibilities:**
- Define interface for pluggable pricing models
- Calculate theoretical option prices using various models
- Support Black-Scholes, Merton Jump Diffusion, Heston, and future models

**Key Interface:**
```python
from abc import ABC, abstractmethod

class PricingModel(ABC):
    @abstractmethod
    def calculate_option_price(self, S: float, K: float, T: float, 
                              r: float, sigma: float, 
                              option_type: str) -> float:
        """Calculate theoretical option price"""
        pass
    
    @abstractmethod
    def get_model_name(self) -> str:
        """Return the name of the pricing model"""
        pass

class BlackScholesPricingModel(PricingModel):
    def calculate_option_price(self, S: float, K: float, T: float, 
                              r: float, sigma: float, 
                              option_type: str) -> float:
        # Black-Scholes implementation
        pass
    
    def get_model_name(self) -> str:
        return "Black-Scholes"

class OptionsPricingEngine:
    def __init__(self, pricing_model: PricingModel):
        self.pricing_model = pricing_model
    
    def set_pricing_model(self, pricing_model: PricingModel):
        """Allow switching pricing models at runtime"""
        self.pricing_model = pricing_model
    
    def calculate_option_price(self, S: float, K: float, T: float, 
                              r: float, sigma: float, 
                              option_type: str) -> float:
        return self.pricing_model.calculate_option_price(S, K, T, r, sigma, option_type)
```

### 7. Spread Calculator (SpreadCalculator)

**Responsibilities:**
- Coordinate payoff calculations for all time horizons
- Generate price ranges for payoff diagrams
- Aggregate results for display
- Use pluggable pricing engine for flexibility

**Key Methods:**
```python
class SpreadCalculator:
    def __init__(self, pricing_engine: OptionsPricingEngine):
        self.pricing_engine = pricing_engine
    
    def set_pricing_model(self, pricing_model: PricingModel):
        """Allow changing the pricing model used for calculations"""
        self.pricing_engine.set_pricing_model(pricing_model)
    
    def calculate_all_payoffs(self, spread_params: SpreadParams,
                             market_data: MarketData,
                             options_data: OptionsData) -> PayoffData
    
    def generate_price_range(self, current_price: float, 
                            range_percent: float = 0.20) -> np.ndarray
```

## Data Models

### SpreadParams
```python
@dataclass
class SpreadParams:
    near_dte: int
    near_strike: float
    far_dte: int
    far_strike: float
```

### MarketData
```python
@dataclass
class MarketData:
    spy_price: float
    vix_value: float
    timestamp: datetime
```

### OptionData
```python
@dataclass
class OptionData:
    strike: float
    expiry_date: str
    bid: float
    ask: float
    last: float
    implied_volatility: float
    option_type: str  # 'call' or 'put'
```

### OptionsData
```python
@dataclass
class OptionsData:
    near_option: OptionData
    far_option: OptionData
```

### PayoffCurve
```python
@dataclass
class PayoffCurve:
    spy_prices: np.ndarray
    profit_loss: np.ndarray
    label: str
```

### PayoffData
```python
@dataclass
class PayoffData:
    t0_payoff: PayoffCurve
    near_expiry_payoff: PayoffCurve
    current_spy_price: float
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: Positive integer validation for DTE
*For any* integer input value, the near dated DTE validation should accept only positive integers and reject zero, negative values, and non-integer values.
**Validates: Requirements 1.2**

### Property 2: Far DTE greater than near DTE validation
*For any* pair of DTE values, the validation should accept the far dated DTE only when it is strictly greater than the near dated DTE.
**Validates: Requirements 1.3**

### Property 3: Strike price format validation
*For any* numerical input, the strike price validation should accept only positive numbers and enforce a maximum of two decimal places.
**Validates: Requirements 1.4**

### Property 4: Complete parameters enable action
*For any* combination of input states, the data retrieval action should be enabled if and only if all four parameters (near DTE, near strike, far DTE, far strike) are valid and provided.
**Validates: Requirements 1.5**

### Property 5: Error messages for data retrieval failures
*For any* data retrieval failure (market data or options data), the system should display an error message that identifies which specific data source or operation failed.
**Validates: Requirements 2.3, 3.5**

### Property 6: Market data display completeness
*For any* successfully retrieved market data, the UI should display both the SPY price and VIX value with their respective labels and data source indicators.
**Validates: Requirements 4.1, 4.2**

### Property 7: Options data display completeness
*For any* successfully retrieved options data, the UI should display bid price, ask price, and implied volatility for both near dated and far dated options.
**Validates: Requirements 4.3, 4.4**

### Property 8: Number formatting consistency
*For any* displayed numerical values, prices should be formatted to exactly two decimal places and implied volatility should be formatted as a percentage with two decimal places.
**Validates: Requirements 4.5**

### Property 9: Strike matching accuracy
*For any* user-specified strike price and retrieved options chain, the system should identify and return the option with the strike price closest to the specified value.
**Validates: Requirements 3.3**

### Property 10: Options data extraction completeness
*For any* valid option in the retrieved chain, the extracted data should include all required fields: bid price, ask price, last price, and implied volatility.
**Validates: Requirements 3.4**

### Property 11: Payoff price range calculation
*For any* current SPY price, the payoff calculations should generate a price range from 80% to 120% of the current price (20% below to 20% above).
**Validates: Requirements 5.3, 6.4**

### Property 12: T0 payoff uses actual option prices
*For any* set of retrieved option prices, the T0 payoff calculation should use the actual bid/ask prices to determine the initial position cost, not theoretical prices.
**Validates: Requirements 5.2**

### Property 13: Near expiry models zero time value for near option
*For any* SPY price at near dated expiry, the near dated option value should equal its intrinsic value (max(0, S-K) for calls, max(0, K-S) for puts) with zero time value.
**Validates: Requirements 6.2**

### Property 14: Near expiry uses Black-Scholes for far option
*For any* SPY price at near dated expiry, the far dated option value should be calculated using the Black-Scholes formula with the remaining time to expiration (far DTE - near DTE).
**Validates: Requirements 6.3**

### Property 15: Chart axes and structure
*For any* payoff diagram, the chart should have SPY price on the x-axis, profit/loss on the y-axis, and include a horizontal reference line at zero profit/loss.
**Validates: Requirements 5.4, 6.5, 7.4**

### Property 16: Current price marker visibility
*For any* T0 payoff diagram, the chart should include a visible marker (vertical line or point) at the current SPY price position.
**Validates: Requirements 5.5**

### Property 17: Visual distinction between time horizons
*For any* payoff diagram displaying multiple time horizons, each curve should have a distinct color or line style to differentiate between T0 and near expiry payoffs.
**Validates: Requirements 7.1**

### Property 18: Chart legend completeness
*For any* payoff diagram with multiple curves, the legend should identify each curve with a label indicating its time horizon (T0, near expiry).
**Validates: Requirements 7.3**

## Error Handling

All errors and warnings are displayed in a dedicated status/message panel in the UI rather than using modal dialogs. This provides a non-intrusive user experience and maintains a log of messages.

### Status Message Panel

**Component:**
- A QTextEdit or QLabel widget at the bottom of the main window
- Color-coded messages: red for errors, yellow for warnings, blue for info
- Auto-scrolls to show the latest message
- Includes timestamp for each message

### Input Validation Errors

**Invalid DTE Values:**
- Display inline error message in status panel: "[ERROR] Days to expiry must be a positive integer"
- Highlight the invalid input field with red border
- Disable the fetch data button until corrected
- Clear error when input is corrected

**Invalid Strike Prices:**
- Display inline error message in status panel: "[ERROR] Strike price must be a positive number with up to 2 decimal places"
- Highlight the invalid input field with red border
- Disable the fetch data button until corrected
- Clear error when input is corrected

**Far DTE Not Greater Than Near DTE:**
- Display inline error message in status panel: "[ERROR] Far dated expiry must be greater than near dated expiry"
- Highlight both DTE fields with yellow border
- Disable the fetch data button until corrected
- Clear error when inputs are corrected

### Data Retrieval Errors

**yfinance Connection Failures:**
- Display error in status panel: "[ERROR] Failed to connect to market data service. Please check your internet connection and try again."
- Log the full error details for debugging
- Re-enable the fetch button to allow retry
- Show retry suggestion in status panel

**Missing Options Data:**
- Display error in status panel: "[ERROR] No options data available for the specified expiry date. Please try a different date."
- If available, suggest nearest expiry dates in status panel
- Re-enable the fetch button to allow retry

**Strike Not Found:**
- Display warning in status panel: "[WARNING] Exact strike not found. Using closest available strike: $XXX.XX"
- Proceed with the closest strike
- Display the actual strike used in the options data panel with an asterisk

### Calculation Errors

**Pricing Model Calculation Failures:**
- Display error in status panel: "[ERROR] Unable to calculate theoretical option prices using {model_name}. Please verify the input parameters."
- Log the specific calculation error
- Prevent chart display until resolved
- Show which pricing model failed

**Invalid Implied Volatility:**
- Display warning in status panel: "[WARNING] Implied volatility data unavailable or invalid. Using VIX-based estimate."
- Fall back to VIX/100 as a volatility estimate
- Mark the estimate in the data display panel with an asterisk
- Continue with calculations

### Thread Management Errors

**Worker Thread Timeout:**
- Display error in status panel: "[ERROR] Data retrieval timed out after 30 seconds. Please try again."
- Terminate the worker thread gracefully
- Re-enable the fetch button
- Clear loading indicator

**Worker Thread Crash:**
- Display error in status panel: "[ERROR] An unexpected error occurred during data retrieval. Check logs for details."
- Log the full exception details to console/file
- Clean up the worker thread
- Re-enable the fetch button
- Clear loading indicator

### Progress Messages

**Data Retrieval Progress:**
- Display info messages in status panel during operations:
  - "[INFO] Fetching SPY and VIX market data..."
  - "[INFO] Retrieving options chain for near dated expiry..."
  - "[INFO] Retrieving options chain for far dated expiry..."
  - "[INFO] Calculating payoff diagrams..."
  - "[SUCCESS] Data retrieval and calculations complete."

## Project Structure

The application follows a modular architecture with all source code organized in the `src` folder. The top-level script serves only as an entry point.

```
spy-spread-modeler/
├── spy_spread_modeler.py          # Entry point script (uv script format)
├── src/
│   ├── __init__.py
│   ├── main.py                    # Application initialization
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── main_window.py         # SpreadModelerWindow
│   │   ├── input_panel.py         # InputPanel widget
│   │   ├── data_display_panel.py  # DataDisplayPanel widget
│   │   ├── status_message_panel.py # StatusMessagePanel widget
│   │   └── chart_display_panel.py # ChartDisplayPanel widget
│   ├── workers/
│   │   ├── __init__.py
│   │   └── data_worker.py         # DataWorker for background operations
│   ├── models/
│   │   ├── __init__.py
│   │   └── data_models.py         # All dataclass definitions
│   ├── pricing/
│   │   ├── __init__.py
│   │   ├── pricing_model.py       # PricingModel abstract interface
│   │   ├── black_scholes.py       # BlackScholesPricingModel implementation
│   │   ├── pricing_engine.py      # OptionsPricingEngine (uses PricingModel)
│   │   ├── payoff_calculator.py   # Payoff calculation logic
│   │   └── spread_calculator.py   # SpreadCalculator
│   └── data/
│       ├── __init__.py
│       └── market_data_fetcher.py # yfinance integration
└── tests/
    ├── __init__.py
    ├── test_validation.py
    ├── test_pricing.py
    ├── test_calculations.py
    └── test_properties.py         # Property-based tests
```

**Entry Point (spy_spread_modeler.py):**
```python
#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = [
#   "yfinance",
#   "PyQt6",
#   "numpy",
#   "scipy",
#   "matplotlib"
# ]
# ///

from src.main import main

if __name__ == "__main__":
    main()
```

**Application Initialization (src/main.py):**
```python
import sys
from PyQt6.QtWidgets import QApplication
from src.ui.main_window import SpreadModelerWindow

def main():
    app = QApplication(sys.argv)
    window = SpreadModelerWindow()
    window.show()
    sys.exit(app.exec())
```

## Implementation Notes

### Pluggable Pricing Model Architecture

The pricing engine uses a strategy pattern to support multiple pricing models:

**Design Benefits:**
- Easy to add new pricing models (Merton Jump Diffusion, Heston, etc.)
- Can switch models at runtime without changing other components
- Each model is isolated and testable independently
- Future models can be added without modifying existing code

**Adding New Models:**
To add a new pricing model (e.g., Merton Jump Diffusion):
1. Create a new class that inherits from `PricingModel`
2. Implement `calculate_option_price()` with the model's formula
3. Implement `get_model_name()` to return the model name
4. Instantiate and pass to `OptionsPricingEngine`

**Example:**
```python
class MertonJumpDiffusionModel(PricingModel):
    def __init__(self, lambda_jump: float, mu_jump: float, sigma_jump: float):
        self.lambda_jump = lambda_jump
        self.mu_jump = mu_jump
        self.sigma_jump = sigma_jump
    
    def calculate_option_price(self, S: float, K: float, T: float, 
                              r: float, sigma: float, 
                              option_type: str) -> float:
        # Merton Jump Diffusion implementation
        pass
    
    def get_model_name(self) -> str:
        return "Merton Jump Diffusion"

# Usage:
merton_model = MertonJumpDiffusionModel(lambda_jump=0.1, mu_jump=-0.05, sigma_jump=0.15)
pricing_engine = OptionsPricingEngine(merton_model)
spread_calculator = SpreadCalculator(pricing_engine)
```

### Black-Scholes Implementation

The Black-Scholes formula for European options (default model):

**Call Option:**
```
C = S * N(d1) - K * e^(-r*T) * N(d2)
```

**Put Option:**
```
P = K * e^(-r*T) * N(-d2) - S * N(-d1)
```

Where:
```
d1 = (ln(S/K) + (r + σ²/2) * T) / (σ * √T)
d2 = d1 - σ * √T
```

- S = Current stock price
- K = Strike price
- T = Time to expiration (in years)
- r = Risk-free rate (use 0.05 or fetch from treasury data)
- σ = Implied volatility
- N() = Cumulative standard normal distribution

### Spread Position Modeling

**Calendar Spread:**
- Buy far dated option at strike K
- Sell near dated option at strike K
- Initial cost = far option price - near option premium received

**Diagonal Spread:**
- Buy far dated option at strike K1
- Sell near dated option at strike K2
- Initial cost = far option price - near option premium received

**Payoff Calculation:**
- At T0: P/L = (current far value - current near value) - initial cost
- At near expiry: P/L = (far option value - near intrinsic value) - initial cost
- Far option value at near expiry uses Black-Scholes with remaining time

### yfinance Integration

**Fetching Market Data:**
```python
import yfinance as yf

spy = yf.Ticker("SPY")
spy_price = spy.history(period="1d")['Close'].iloc[-1]

vix = yf.Ticker("^VIX")
vix_value = vix.history(period="1d")['Close'].iloc[-1]
```

**Fetching Options Data:**
```python
spy = yf.Ticker("SPY")
expiry_dates = spy.options  # List of available expiry dates

# Get options chain for specific expiry
chain = spy.option_chain(expiry_dates[0])
calls = chain.calls  # DataFrame with call options
puts = chain.puts    # DataFrame with put options

# Extract data for specific strike
option_row = calls[calls['strike'] == strike_price].iloc[0]
bid = option_row['bid']
ask = option_row['ask']
iv = option_row['impliedVolatility']
```

### PyQt6 Worker Thread Pattern

```python
class DataWorker(QObject):
    finished = pyqtSignal()
    data_ready = pyqtSignal(object, object)
    error = pyqtSignal(str)
    
    def run(self):
        try:
            # Fetch data
            market_data = self.fetch_market_data()
            options_data = self.fetch_options_data()
            self.data_ready.emit(market_data, options_data)
        except Exception as e:
            self.error.emit(str(e))
        finally:
            self.finished.emit()

# In main window:
self.thread = QThread()
self.worker = DataWorker(params)
self.worker.moveToThread(self.thread)
self.thread.started.connect(self.worker.run)
self.worker.finished.connect(self.thread.quit)
self.worker.data_ready.connect(self.on_data_received)
self.thread.start()
```

### Matplotlib Integration with PyQt6

```python
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure

class ChartCanvas(FigureCanvasQTAgg):
    def __init__(self, parent=None):
        fig = Figure(figsize=(10, 6))
        self.axes = fig.add_subplot(111)
        super().__init__(fig)
        self.setParent(parent)
    
    def plot_payoffs(self, payoff_data):
        self.axes.clear()
        self.axes.plot(payoff_data.t0_payoff.spy_prices, 
                      payoff_data.t0_payoff.profit_loss, 
                      label='T0', color='blue')
        self.axes.plot(payoff_data.near_expiry_payoff.spy_prices,
                      payoff_data.near_expiry_payoff.profit_loss,
                      label='Near Expiry', color='red', linestyle='--')
        self.axes.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        self.axes.axvline(x=payoff_data.current_spy_price, 
                         color='green', linestyle=':', label='Current Price')
        self.axes.set_xlabel('SPY Price')
        self.axes.set_ylabel('Profit/Loss ($)')
        self.axes.legend()
        self.axes.grid(True, alpha=0.3)
        self.draw()
```
