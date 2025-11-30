# Implementation Plan

- [x] 1. Set up project structure and entry point
  - Create src directory with package structure (ui, workers, models, pricing, data)
  - Create entry point script spy_spread_modeler.py with uv dependencies
  - Create src/main.py for application initialization
  - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5_

- [x] 2. Implement data models
  - Create src/models/data_models.py with all dataclass definitions
  - Define SpreadParams, MarketData, OptionData, OptionsData, PayoffCurve, PayoffData
  - _Requirements: 1.1, 2.4, 3.4, 4.3, 4.4_

- [ ] 3. Implement status message panel UI component
  - Create src/ui/status_message_panel.py
  - Implement StatusMessagePanel with color-coded message display
  - Add methods for show_error, show_warning, show_info, show_success
  - Include timestamp formatting for messages
  - _Requirements: 2.3, 3.5_

- [ ] 4. Implement input panel UI component
  - Create src/ui/input_panel.py
  - Add QSpinBox for near_dte and far_dte inputs
  - Add QDoubleSpinBox for near_strike and far_strike inputs
  - Add QPushButton for fetch data action
  - Implement input validation with visual feedback (red/yellow borders)
  - Emit parameters_changed signal when inputs are valid
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [ ] 5. Implement data display panel UI component
  - Create src/ui/data_display_panel.py
  - Design layout for displaying SPY price, VIX value with labels
  - Design layout for displaying near and far option data (bid, ask, IV)
  - Implement update_market_data and update_options_data methods
  - Format numbers to two decimal places, IV as percentage
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

- [ ] 6. Implement chart display panel UI component
  - Create src/ui/chart_display_panel.py
  - Integrate matplotlib FigureCanvasQTAgg for PyQt6
  - Implement plot_payoffs method to render multiple curves
  - Add axis labels, legend, zero reference line, current price marker
  - Use distinct colors/styles for different time horizons
  - _Requirements: 5.4, 5.5, 6.5, 7.1, 7.2, 7.3, 7.4, 7.6_

- [ ] 7. Implement main window and layout
  - Create src/ui/main_window.py
  - Set up QMainWindow with layout containing all panels
  - Arrange InputPanel, DataDisplayPanel, ChartDisplayPanel, StatusMessagePanel
  - Implement validate_inputs method
  - Implement closeEvent for proper cleanup
  - _Requirements: 1.1, 1.5_

- [ ] 8. Implement market data fetcher
  - Create src/data/market_data_fetcher.py
  - Implement fetch_spy_price using yfinance
  - Implement fetch_vix_value using yfinance
  - Implement fetch_options_chain for given expiry
  - Implement find_closest_expiry to match target DTE
  - Implement extract_option_for_strike to find closest strike
  - Add error handling for connection failures and missing data
  - _Requirements: 2.1, 2.2, 3.1, 3.2, 3.3, 3.4_

- [ ] 9. Implement data worker for background operations
  - Create src/workers/data_worker.py
  - Implement DataWorker as QObject with signals (data_ready, error_occurred, progress_update)
  - Implement run method to fetch market data and options data
  - Use market_data_fetcher functions on background thread
  - Emit progress messages during operations
  - Handle exceptions and emit error signals
  - _Requirements: 2.5, 3.6_

- [ ] 10. Implement pluggable pricing model interface
  - Create src/pricing/pricing_model.py
  - Define PricingModel abstract base class with calculate_option_price method
  - Define get_model_name abstract method
  - _Requirements: 6.2, 6.3_

- [ ] 11. Implement Black-Scholes pricing model
  - Create src/pricing/black_scholes.py
  - Implement BlackScholesPricingModel class inheriting from PricingModel
  - Implement Black-Scholes formula for calls and puts
  - Use scipy.stats.norm for cumulative normal distribution
  - Calculate d1 and d2 parameters correctly
  - _Requirements: 6.2, 6.3_

- [ ] 12. Implement options pricing engine
  - Create src/pricing/pricing_engine.py
  - Implement OptionsPricingEngine class with pluggable PricingModel
  - Add set_pricing_model method to allow runtime model switching
  - Delegate calculate_option_price to the current pricing model
  - _Requirements: 6.2, 6.3_

- [ ] 13. Implement payoff calculator
  - Create src/pricing/payoff_calculator.py
  - Implement calculate_payoff_at_t0 using actual option prices
  - Implement calculate_payoff_at_near_expiry with intrinsic value for near option
  - Use pricing engine for far option value at near expiry
  - Generate profit/loss arrays across price range
  - _Requirements: 5.1, 5.2, 5.3, 6.1, 6.2, 6.3, 6.4_

- [ ] 14. Implement spread calculator
  - Create src/pricing/spread_calculator.py
  - Implement SpreadCalculator with pricing engine dependency
  - Implement generate_price_range method (20% below to 20% above)
  - Implement calculate_all_payoffs to coordinate T0 and near expiry calculations
  - Return PayoffData with both curves and current price
  - _Requirements: 5.3, 6.4_

- [ ] 15. Wire up main window with worker threads
  - Connect InputPanel signals to main window
  - Implement on_fetch_data_clicked to create and start DataWorker
  - Use QThread with moveToThread pattern for worker
  - Connect worker signals to UI update methods
  - Connect data_ready signal to on_data_received handler
  - Connect error_occurred signal to status panel
  - Connect progress_update signal to status panel
  - _Requirements: 2.5, 3.6_

- [ ] 16. Implement data received handler and payoff calculation
  - Implement on_data_received method in main window
  - Update DataDisplayPanel with received market and options data
  - Create SpreadCalculator with BlackScholesPricingModel
  - Calculate payoffs using spread calculator
  - Update ChartDisplayPanel with payoff data
  - Display success message in status panel
  - _Requirements: 2.4, 4.1, 4.2, 4.3, 4.4, 5.1, 5.2, 5.3, 5.4, 5.5, 6.1, 6.2, 6.3, 6.4, 6.5_

- [ ] 17. Implement error handling throughout application
  - Add error handling in input validation with status panel messages
  - Add error handling in data fetcher with descriptive messages
  - Add error handling in worker with error signal emission
  - Add error handling in pricing calculations
  - Ensure all errors display in status panel, not dialogs
  - _Requirements: 2.3, 3.5_

- [ ] 18. Final integration and cleanup
  - Ensure proper thread cleanup in closeEvent
  - Test complete workflow from input to chart display
  - Verify all UI components update correctly
  - Verify error messages display properly in status panel
  - Verify loading indicators and button states
  - _Requirements: All_
