# Requirements Document

## Introduction

The SPY Spread Modeler is a desktop application for analyzing and visualizing calendar and diagonal option spreads on the SPY ETF. The system enables traders to model spread positions by retrieving real-time market data, calculating theoretical payoffs, and displaying interactive payoff diagrams at multiple time horizons. The application provides a comprehensive view of spread behavior from trade inception through expiration.

## Glossary

- **SPY**: SPDR S&P 500 ETF Trust, an exchange-traded fund that tracks the S&P 500 index
- **VIX**: CBOE Volatility Index, a measure of market volatility expectations
- **Calendar Spread**: An options strategy involving buying and selling options with the same strike price but different expiration dates
- **Diagonal Spread**: An options strategy involving buying and selling options with different strike prices and different expiration dates
- **Near Dated Option**: The option with the shorter time to expiration in a spread
- **Far Dated Option**: The option with the longer time to expiration in a spread
- **Days to Expiry (DTE)**: The number of calendar days remaining until an option contract expires
- **Strike Price**: The predetermined price at which an option can be exercised
- **Implied Volatility (IV)**: The market's forecast of a likely movement in an option's underlying security
- **Payoff Diagram**: A graphical representation showing profit/loss of an options position across different underlying prices
- **T0**: The current time or trade inception date
- **System**: The SPY Spread Modeler application
- **yfinance**: A Python library for retrieving financial market data including stock prices, volatility indices, and options chains from Yahoo Finance

## Requirements

### Requirement 1

**User Story:** As a trader, I want to specify the parameters of my spread position, so that I can model specific calendar or diagonal spreads.

#### Acceptance Criteria

1. WHEN the application starts THEN the System SHALL display input fields for near dated days to expiry, near dated strike price, far dated days to expiry, and far dated strike price
2. WHEN a user enters a near dated days to expiry value THEN the System SHALL validate that the value is a positive integer
3. WHEN a user enters a far dated days to expiry value THEN the System SHALL validate that the value is greater than the near dated days to expiry
4. WHEN a user enters strike price values THEN the System SHALL validate that the values are positive numbers with up to two decimal places
5. WHEN all required parameters are provided THEN the System SHALL enable the data retrieval action

### Requirement 2

**User Story:** As a trader, I want the system to retrieve current market data for SPY and VIX, so that I can model spreads using real-time market conditions.

#### Acceptance Criteria

1. WHEN a user initiates data retrieval THEN the System SHALL fetch the current price of SPY using the yfinance library
2. WHEN a user initiates data retrieval THEN the System SHALL fetch the current value of VIX using the yfinance library
3. WHEN market data retrieval fails THEN the System SHALL display an error message indicating the specific data source that failed
4. WHEN market data is successfully retrieved THEN the System SHALL display the SPY current price and VIX current value in the user interface
5. WHEN retrieving market data THEN the System SHALL execute the network operations on a background worker thread to prevent UI blocking

### Requirement 3

**User Story:** As a trader, I want the system to retrieve option prices and implied volatility from yfinance, so that I can model spreads with accurate options pricing data.

#### Acceptance Criteria

1. WHEN a user initiates data retrieval THEN the System SHALL request option chain data from yfinance for the near dated expiry
2. WHEN a user initiates data retrieval THEN the System SHALL request option chain data from yfinance for the far dated expiry
3. WHEN requesting option data THEN the System SHALL identify the specific strike prices matching the user-specified near dated and far dated strikes
4. WHEN option data is retrieved THEN the System SHALL extract the bid price, ask price, last price, and implied volatility for each specified option
5. WHEN yfinance data retrieval fails THEN the System SHALL display an error message with a description of the failure
6. WHEN retrieving option data THEN the System SHALL execute the data requests on a background worker thread to prevent UI blocking

### Requirement 4

**User Story:** As a trader, I want to view all retrieved market data in a structured format, so that I can verify the inputs to my spread model.

#### Acceptance Criteria

1. WHEN market data retrieval completes successfully THEN the System SHALL display the SPY current price with a label indicating the data source
2. WHEN market data retrieval completes successfully THEN the System SHALL display the VIX current value with a label indicating the data source
3. WHEN option data retrieval completes successfully THEN the System SHALL display the near dated option bid price, ask price, and implied volatility
4. WHEN option data retrieval completes successfully THEN the System SHALL display the far dated option bid price, ask price, and implied volatility
5. WHEN displaying retrieved data THEN the System SHALL format prices to two decimal places and implied volatility as a percentage with two decimal places

### Requirement 5

**User Story:** As a trader, I want to see a payoff diagram at T0, so that I can understand the immediate profit/loss profile of my spread position.

#### Acceptance Criteria

1. WHEN all required data is retrieved THEN the System SHALL calculate the payoff values across a range of SPY prices at T0
2. WHEN calculating T0 payoff THEN the System SHALL use the retrieved option prices to determine the initial position cost
3. WHEN calculating T0 payoff THEN the System SHALL compute profit/loss for SPY prices ranging from 20% below to 20% above the current SPY price
4. WHEN T0 payoff calculation completes THEN the System SHALL display a line chart with SPY price on the x-axis and profit/loss on the y-axis
5. WHEN displaying the T0 payoff diagram THEN the System SHALL mark the current SPY price with a vertical line or marker

### Requirement 6

**User Story:** As a trader, I want to see a payoff diagram at the near dated expiry, so that I can understand how my spread will perform when the short option expires.

#### Acceptance Criteria

1. WHEN all required data is retrieved THEN the System SHALL calculate the theoretical payoff values at the near dated expiry date
2. WHEN calculating payoff at near dated expiry THEN the System SHALL model the near dated option as having zero time value
3. WHEN calculating payoff at near dated expiry THEN the System SHALL model the far dated option using Black-Scholes pricing with remaining time to expiration
4. WHEN calculating payoff at near dated expiry THEN the System SHALL compute profit/loss for SPY prices ranging from 20% below to 20% above the current SPY price
5. WHEN payoff calculation at near dated expiry completes THEN the System SHALL display a line chart with SPY price on the x-axis and profit/loss on the y-axis

### Requirement 7

**User Story:** As a trader, I want the payoff diagrams to be visually clear and informative, so that I can quickly interpret the spread's risk/reward characteristics.

#### Acceptance Criteria

1. WHEN displaying payoff diagrams THEN the System SHALL use distinct colors or line styles for each time horizon
2. WHEN displaying payoff diagrams THEN the System SHALL include axis labels indicating "SPY Price" and "Profit/Loss"
3. WHEN displaying payoff diagrams THEN the System SHALL include a legend identifying each payoff curve
4. WHEN displaying payoff diagrams THEN the System SHALL include a horizontal line at zero profit/loss for reference
5. WHEN displaying payoff diagrams THEN the System SHALL use a plotting library compatible with PyQt6 for chart rendering
6. WHEN displaying payoff diagrams THEN the System SHALL present both time horizons (T0 and near dated expiry) in a clear layout
