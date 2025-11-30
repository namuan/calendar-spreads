# Requirements Document

## Introduction

The Expiry Date Ruler is an interactive UI component for the SPY Spread Modeler application that provides a visual timeline for selecting option expiration dates. The ruler displays available expiration dates as a horizontal timeline at the top of the application, allowing traders to quickly select near and far dated expiries through direct interaction rather than manual DTE entry.

## Glossary

- **Expiry Date Ruler**: A horizontal timeline widget displaying available option expiration dates as a visual ruler with selectable markers
- **Near Dated Expiry**: The option expiration date with the shorter time to expiration in a spread, displayed as the first selected marker on the ruler
- **Far Dated Expiry**: The option expiration date with the longer time to expiration in a spread, displayed as the second selected marker on the ruler
- **Days to Expiry (DTE)**: The number of calendar days remaining until an option contract expires, calculated from the current date to the selected expiration date
- **Date Marker**: A visual indicator on the ruler representing a specific option expiration date
- **System**: The SPY Spread Modeler application
- **yfinance**: A Python library for retrieving financial market data including available option expiration dates
- **SPY**: SPDR S&P 500 ETF Trust, the underlying security for which option expiration dates are displayed

## Requirements

### Requirement 1

**User Story:** As a trader, I want to see available option expiration dates displayed as a visual ruler at the top of the application, so that I can understand the timeline of available expiries at a glance.

#### Acceptance Criteria

1. WHEN the application starts THEN the System SHALL display an expiry date ruler widget at the top of the main window interface
2. WHEN the expiry date ruler initializes THEN the System SHALL fetch available expiration dates from yfinance for SPY options
3. WHEN fetching expiration dates THEN the System SHALL retrieve dates spanning at least 90 days from the current date
4. WHEN expiration dates are retrieved THEN the System SHALL display each date as a marker on the horizontal ruler
5. WHEN displaying date markers THEN the System SHALL show the date label in a readable format such as "Dec 01" or "Jan 15"

### Requirement 2

**User Story:** As a trader, I want to select near and far dated expiries by clicking on the ruler, so that I can quickly adjust expiration dates without manually calculating or entering DTE values.

#### Acceptance Criteria

1. WHEN a user clicks on a date marker on the ruler THEN the System SHALL select that date as the near dated expiry if no near dated expiry is currently selected
2. WHEN a user clicks on a date marker on the ruler and a near dated expiry is already selected THEN the System SHALL select that date as the far dated expiry
3. WHEN a near dated expiry is selected THEN the System SHALL calculate the days to expiry from the current date to the selected date
4. WHEN a near dated expiry is selected THEN the System SHALL update the near dated DTE input field with the calculated value
5. WHEN a far dated expiry is selected THEN the System SHALL calculate the days to expiry from the current date to the selected date
6. WHEN a far dated expiry is selected THEN the System SHALL update the far dated DTE input field with the calculated value

### Requirement 3

**User Story:** As a trader, I want to see which dates I have selected on the ruler, so that I can visually confirm my near and far dated expiry selections.

#### Acceptance Criteria

1. WHEN a near dated expiry is selected THEN the System SHALL fill the corresponding date marker with a distinct color to indicate near dated selection
2. WHEN a far dated expiry is selected THEN the System SHALL fill the corresponding date marker with a different distinct color to indicate far dated selection
3. WHEN both near and far dated expiries are selected THEN the System SHALL display both markers with their respective filled colors simultaneously
4. WHEN displaying unselected date markers THEN the System SHALL show them with an unfilled or neutral appearance
5. WHEN a user clicks on an already selected date marker THEN the System SHALL deselect that date and restore the marker to its unfilled appearance
6. WHEN a date is deselected THEN the System SHALL clear the corresponding DTE input field

### Requirement 4

**User Story:** As a trader, I want the ruler to prevent invalid selections, so that I cannot accidentally select a far dated expiry that is earlier than or equal to the near dated expiry.

#### Acceptance Criteria

1. WHEN a user attempts to select a far dated expiry that is earlier than the near dated expiry THEN the System SHALL prevent the selection and display a validation error message
2. WHEN a user attempts to select a far dated expiry that is equal to the near dated expiry THEN the System SHALL prevent the selection and display a validation error message
3. WHEN a validation error occurs THEN the System SHALL display the error message in the status message panel
4. WHEN a user selects a valid far dated expiry after a validation error THEN the System SHALL clear the error message and complete the selection

### Requirement 5

**User Story:** As a trader, I want to see additional information when hovering over date markers, so that I can understand the exact date and DTE value before making a selection.

#### Acceptance Criteria

1. WHEN a user hovers the mouse over a date marker THEN the System SHALL display a tooltip showing the full expiration date
2. WHEN displaying the tooltip THEN the System SHALL show the date in a complete format such as "December 01, 2024"
3. WHEN displaying the tooltip THEN the System SHALL show the calculated DTE value from the current date
4. WHEN the user moves the mouse away from the date marker THEN the System SHALL hide the tooltip
5. WHEN the tooltip is displayed THEN the System SHALL position it near the date marker without obscuring other markers

### Requirement 6

**User Story:** As a trader, I want the ruler to update when expiration dates change, so that I always see current and accurate expiration date options.

#### Acceptance Criteria

1. WHEN the application fetches new market data THEN the System SHALL refresh the available expiration dates on the ruler
2. WHEN expiration dates are refreshed THEN the System SHALL maintain the current near and far dated selections if those dates are still available
3. WHEN a previously selected date is no longer available after refresh THEN the System SHALL deselect that date and clear the corresponding DTE input field
4. WHEN the ruler is refreshed THEN the System SHALL display a loading indicator during the fetch operation
5. WHEN the ruler refresh fails THEN the System SHALL display an error message and retain the previous expiration dates
