# Design Document

## Overview

The Expiry Date Ruler is a custom PyQt6 widget that provides an interactive timeline interface for selecting option expiration dates. The component integrates with the existing SPY Spread Modeler application, positioned at the top of the main window to provide immediate visual access to available expiration dates.

The ruler fetches expiration dates from yfinance, displays them as clickable markers on a horizontal timeline, and synchronizes selections with the existing DTE input fields. The design emphasizes visual clarity through color-coded filled markers for near and far dated selections, with tooltips providing detailed information on hover.

## Architecture

### High-Level Component Structure

```
┌─────────────────────────────────────────────────────────────┐
│                     Main Window                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │         Expiry Date Ruler Widget (NEW)                │  │
│  │  [○] [●] [○] [○] [●] [○] [○] [○] [○] [○] [○]        │  │
│  │   Dec  Jan  Feb  Mar  Apr  May  Jun  Jul  Aug  Sep  Oct  │
│  └───────────────────────────────────────────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Input Panel  │  │ Data Display │  │  Chart Display   │  │
│  │ (Updated)    │  │    Panel     │  │     Panel        │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Component Interaction Flow

1. **Initialization**: ExpiryDateRuler fetches available expiration dates from yfinance
2. **Display**: Ruler renders date markers along a horizontal timeline
3. **User Interaction**: User clicks on a date marker
4. **Selection Logic**: Ruler determines if selection is near or far dated based on current state
5. **Validation**: Ruler validates that far dated > near dated
6. **DTE Calculation**: Ruler calculates days to expiry from current date
7. **Signal Emission**: Ruler emits signal with selected date and DTE value
8. **Input Panel Update**: Main window receives signal and updates DTE input fields
9. **Visual Feedback**: Ruler updates marker appearance with filled color

## Components and Interfaces

### 1. ExpiryDateRuler (Custom QWidget)

**Responsibilities:**
- Fetch and cache available expiration dates from yfinance
- Render horizontal timeline with date markers
- Handle mouse events for selection and hover
- Validate selections (far > near)
- Calculate DTE values
- Emit signals when selections change
- Display tooltips on hover

**Key Attributes:**
```python
class ExpiryDateRuler(QWidget):
    # Signals
    near_expiry_selected = pyqtSignal(str, int)  # date_string, dte
    far_expiry_selected = pyqtSignal(str, int)   # date_string, dte
    selection_error = pyqtSignal(str)            # error_message

    # State
    expiry_dates: List[datetime]  # Available expiration dates
    near_date: Optional[datetime]  # Currently selected near dated expiry
    far_date: Optional[datetime]   # Currently selected far dated expiry
    marker_positions: Dict[datetime, QRect]  # Date to marker rectangle mapping

    # Visual constants
    MARKER_RADIUS = 8
    MARKER_SPACING = 60
    NEAR_COLOR = QColor(100, 150, 255)  # Blue for near dated
    FAR_COLOR = QColor(255, 150, 100)   # Orange for far dated
    UNSELECTED_COLOR = QColor(200, 200, 200)  # Gray for unselected
    HOVER_COLOR = QColor(150, 150, 150)  # Darker gray for hover
```

**Key Methods:**
```python
def __init__(self, parent=None)
def fetch_expiry_dates(self) -> None
def paintEvent(self, event: QPaintEvent) -> None
def mousePressEvent(self, event: QMouseEvent) -> None
def mouseMoveEvent(self, event: QMouseEvent) -> None
def leaveEvent(self, event: QEvent) -> None
def calculate_dte(self, expiry_date: datetime) -> int
def get_marker_at_position(self, pos: QPoint) -> Optional[datetime]
def select_date(self, date: datetime) -> None
def deselect_date(self, date: datetime) -> None
def validate_selection(self, date: datetime, is_far: bool) -> bool
def refresh_dates(self) -> None
def clear_selections(self) -> None
```

### 2. ExpiryDateFetcher (Utility Class)

**Responsibilities:**
- Encapsulate yfinance API calls for expiration dates
- Handle errors and retries
- Cache results to minimize API calls
- Filter dates to relevant range (90+ days)

**Key Methods:**
```python
class ExpiryDateFetcher:
    def __init__(self, symbol: str = "SPY"):
        self.symbol = symbol
        self.cache: Optional[List[datetime]] = None
        self.cache_timestamp: Optional[datetime] = None
        self.cache_duration = timedelta(hours=1)

    def fetch_expiry_dates(self, min_days: int = 90) -> List[datetime]:
        """Fetch expiration dates, using cache if valid"""
        pass

    def _fetch_from_yfinance(self) -> List[str]:
        """Internal method to call yfinance API"""
        pass

    def _parse_dates(self, date_strings: List[str]) -> List[datetime]:
        """Parse yfinance date strings to datetime objects"""
        pass

    def _filter_dates(self, dates: List[datetime], min_days: int) -> List[datetime]:
        """Filter dates to those at least min_days in the future"""
        pass

    def clear_cache(self) -> None:
        """Force cache invalidation"""
        pass
```

### 3. DateMarker (Internal Data Class)

**Responsibilities:**
- Represent a single date marker on the ruler
- Store position, state, and visual properties

**Structure:**
```python
@dataclass
class DateMarker:
    date: datetime
    position: QPoint  # Center position on ruler
    rect: QRect       # Bounding rectangle for hit detection
    label: str        # Formatted date label (e.g., "Dec 01")
    dte: int          # Days to expiry
    state: MarkerState  # UNSELECTED, NEAR_SELECTED, FAR_SELECTED, HOVER
```

### 4. Integration with Main Window

**Modifications to SpreadModelerWindow:**
```python
class SpreadModelerWindow(QMainWindow):
    def setup_ui(self):
        # Add expiry ruler at top
        self.expiry_ruler = ExpiryDateRuler(self)
        self.expiry_ruler.near_expiry_selected.connect(self.on_near_expiry_selected)
        self.expiry_ruler.far_expiry_selected.connect(self.on_far_expiry_selected)
        self.expiry_ruler.selection_error.connect(self.on_ruler_error)

        # Add to layout above existing panels
        main_layout.insertWidget(0, self.expiry_ruler)

    def on_near_expiry_selected(self, date_str: str, dte: int):
        """Update near DTE input field"""
        self.input_panel.set_near_dte(dte)
        self.status_panel.show_info(f"Near dated expiry selected: {date_str} ({dte} DTE)")

    def on_far_expiry_selected(self, date_str: str, dte: int):
        """Update far DTE input field"""
        self.input_panel.set_far_dte(dte)
        self.status_panel.show_info(f"Far dated expiry selected: {date_str} ({dte} DTE)")

    def on_ruler_error(self, error_msg: str):
        """Display validation errors"""
        self.status_panel.show_error(error_msg)
```

**Modifications to InputPanel:**
```python
class InputPanel(QWidget):
    def set_near_dte(self, dte: int):
        """Programmatically set near DTE value"""
        self.near_dte_input.setValue(dte)

    def set_far_dte(self, dte: int):
        """Programmatically set far DTE value"""
        self.far_dte_input.setValue(dte)
```

## Data Models

### MarkerState (Enum)
```python
from enum import Enum

class MarkerState(Enum):
    UNSELECTED = "unselected"
    NEAR_SELECTED = "near_selected"
    FAR_SELECTED = "far_selected"
    HOVER = "hover"
```

### ExpirySelection (Dataclass)
```python
@dataclass
class ExpirySelection:
    date: datetime
    date_string: str  # Formatted for display
    dte: int
    selection_type: str  # "near" or "far"
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: Minimum date range coverage
*For any* fetched list of expiration dates, the dates should span at least 90 days from the current date.
**Validates: Requirements 1.3**

### Property 2: All fetched dates displayed
*For any* set of expiration dates retrieved from yfinance, each date should have a corresponding marker displayed on the ruler.
**Validates: Requirements 1.4**

### Property 3: Date label formatting consistency
*For any* date marker displayed on the ruler, the label should be formatted in the short month-day format (e.g., "Dec 01", "Jan 15").
**Validates: Requirements 1.5**

### Property 4: First click selects near dated expiry
*For any* ruler state with no near dated selection, clicking on a date marker should result in that date being selected as the near dated expiry.
**Validates: Requirements 2.1**

### Property 5: Second click selects far dated expiry
*For any* ruler state with a near dated selection but no far dated selection, clicking on a different date marker should result in that date being selected as the far dated expiry.
**Validates: Requirements 2.2**

### Property 6: DTE calculation accuracy
*For any* selected expiration date (near or far), the calculated DTE value should equal the number of calendar days between the current date and the expiration date.
**Validates: Requirements 2.3, 2.5**

### Property 7: DTE input field synchronization
*For any* near or far dated expiry selection, the corresponding DTE input field should be updated with the calculated DTE value.
**Validates: Requirements 2.4, 2.6**

### Property 8: Marker color reflects selection state
*For any* date marker, its fill color should match its selection state: near color for near dated selection, far color for far dated selection, and neutral color for unselected.
**Validates: Requirements 3.1, 3.2, 3.4**

### Property 9: Simultaneous selection visibility
*For any* ruler state with both near and far dated selections, both markers should be displayed with their respective filled colors simultaneously.
**Validates: Requirements 3.3**

### Property 10: Toggle deselection
*For any* selected date marker (near or far), clicking on it again should deselect that date and restore the marker to its unfilled appearance.
**Validates: Requirements 3.5**

### Property 11: Deselection clears input field
*For any* deselected date (near or far), the corresponding DTE input field should be cleared.
**Validates: Requirements 3.6**

### Property 12: Far date validation
*For any* attempt to select a far dated expiry, if the selected date is less than or equal to the currently selected near dated expiry, the selection should be prevented and a validation error should be displayed.
**Validates: Requirements 4.1, 4.2**

### Property 13: Validation error display
*For any* validation error that occurs during date selection, an error message should be displayed in the status message panel.
**Validates: Requirements 4.3**

### Property 14: Error recovery on valid selection
*For any* valid far dated expiry selection made after a validation error, the error message should be cleared and the selection should complete successfully.
**Validates: Requirements 4.4**

### Property 15: Tooltip display on hover
*For any* date marker, when the mouse hovers over it, a tooltip should be displayed showing the full expiration date and calculated DTE value.
**Validates: Requirements 5.1, 5.2, 5.3**

### Property 16: Tooltip hiding on mouse leave
*For any* displayed tooltip, when the mouse moves away from the date marker, the tooltip should be hidden.
**Validates: Requirements 5.4**

### Property 17: Tooltip positioning
*For any* displayed tooltip, it should be positioned near its associated date marker.
**Validates: Requirements 5.5**

### Property 18: Ruler refresh on market data fetch
*For any* market data fetch operation, the expiry date ruler should refresh its available expiration dates.
**Validates: Requirements 6.1**

### Property 19: Selection persistence after refresh
*For any* ruler refresh operation, if the currently selected near and far dated expiries are still present in the new date list, those selections should be maintained.
**Validates: Requirements 6.2**

### Property 20: Deselection of removed dates
*For any* ruler refresh operation, if a previously selected date is no longer available in the new date list, that date should be deselected and the corresponding DTE input field should be cleared.
**Validates: Requirements 6.3**

### Property 21: Loading indicator during refresh
*For any* ruler refresh operation, a loading indicator should be displayed during the fetch operation.
**Validates: Requirements 6.4**

### Property 22: Error handling on refresh failure
*For any* failed ruler refresh operation, an error message should be displayed and the previous expiration dates should be retained.
**Validates: Requirements 6.5**

## Error Handling

All errors are displayed in the existing status message panel at the bottom of the main window, maintaining consistency with the application's error handling approach.

### Date Fetching Errors

**yfinance Connection Failures:**
- Display error: "[ERROR] Failed to fetch expiration dates. Please check your internet connection."
- Retain previously cached dates if available
- Show retry button or auto-retry after delay
- Log full error details for debugging

**No Expiration Dates Available:**
- Display error: "[ERROR] No expiration dates available for SPY options."
- Disable ruler interaction
- Suggest manual DTE entry as fallback

**Parsing Errors:**
- Display warning: "[WARNING] Some expiration dates could not be parsed and were skipped."
- Continue with successfully parsed dates
- Log problematic date strings

### Selection Validation Errors

**Far Date Not Greater Than Near Date:**
- Display error: "[ERROR] Far dated expiry must be later than near dated expiry."
- Highlight the invalid marker briefly with error color
- Prevent the selection from completing
- Keep previous far dated selection if any

**Date No Longer Available:**
- Display warning: "[WARNING] Selected expiration date is no longer available. Please select a new date."
- Clear the affected selection
- Update input field to empty

### UI Interaction Errors

**Click Outside Marker:**
- No error, simply ignore the click
- No visual feedback needed

**Rapid Clicking:**
- Debounce clicks to prevent race conditions
- Process only the first click in rapid succession
- No error message needed

### Refresh Errors

**Refresh During Active Selection:**
- Complete current selection before refreshing
- Queue refresh to execute after selection completes
- No error message needed

**Cache Expiration:**
- Silently refresh in background
- Show loading indicator only if fetch takes > 500ms
- Fall back to cached data if refresh fails

## Visual Design

### Ruler Layout

```
┌────────────────────────────────────────────────────────────────┐
│  Expiry Date Ruler                                             │
│                                                                 │
│  ○     ●     ○     ○     ●     ○     ○     ○     ○     ○      │
│  │     │     │     │     │     │     │     │     │     │      │
│ Dec   Jan   Feb   Mar   Apr   May   Jun   Jul   Aug   Sep     │
│  01    15    19    15    18    17    21    19    16    20     │
│                                                                 │
│  Legend: ● Near (Blue)  ● Far (Orange)  ○ Unselected (Gray)   │
└────────────────────────────────────────────────────────────────┘
```

### Color Scheme

- **Near Dated Selection**: Blue (#6496FF) - Filled circle
- **Far Dated Selection**: Orange (#FF9664) - Filled circle
- **Unselected**: Light Gray (#C8C8C8) - Outlined circle
- **Hover**: Medium Gray (#969696) - Filled circle
- **Error Highlight**: Red (#FF6464) - Brief flash on invalid selection

### Marker Specifications

- **Radius**: 8 pixels
- **Spacing**: 60 pixels between markers (adjusts based on available width)
- **Border**: 2 pixels for unselected markers
- **Label Position**: Centered below marker, 4 pixels gap
- **Font**: System default, 9pt for date labels

### Tooltip Design

```
┌─────────────────────────┐
│ December 15, 2024       │
│ 45 DTE                  │
└─────────────────────────┘
```

- **Background**: Semi-transparent dark gray (#333333CC)
- **Text**: White (#FFFFFF)
- **Padding**: 8 pixels
- **Border Radius**: 4 pixels
- **Font**: System default, 10pt

## Implementation Notes

### PyQt6 Custom Widget Painting

The ruler uses custom painting with QPainter for precise control over marker appearance:

```python
def paintEvent(self, event: QPaintEvent):
    painter = QPainter(self)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Draw ruler line
    painter.setPen(QPen(QColor(200, 200, 200), 2))
    painter.drawLine(20, 30, self.width() - 20, 30)

    # Draw markers
    for date, marker in self.markers.items():
        self._draw_marker(painter, marker)
        self._draw_label(painter, marker)

def _draw_marker(self, painter: QPainter, marker: DateMarker):
    # Set color based on state
    if marker.state == MarkerState.NEAR_SELECTED:
        painter.setBrush(QBrush(self.NEAR_COLOR))
        painter.setPen(Qt.PenStyle.NoPen)
    elif marker.state == MarkerState.FAR_SELECTED:
        painter.setBrush(QBrush(self.FAR_COLOR))
        painter.setPen(Qt.PenStyle.NoPen)
    elif marker.state == MarkerState.HOVER:
        painter.setBrush(QBrush(self.HOVER_COLOR))
        painter.setPen(Qt.PenStyle.NoPen)
    else:  # UNSELECTED
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(self.UNSELECTED_COLOR, 2))

    # Draw circle
    painter.drawEllipse(marker.position, self.MARKER_RADIUS, self.MARKER_RADIUS)
```

### DTE Calculation

```python
def calculate_dte(self, expiry_date: datetime) -> int:
    """Calculate days to expiry from current date"""
    today = datetime.now().date()
    expiry = expiry_date.date()
    delta = expiry - today
    return delta.days
```

### Hit Detection

```python
def get_marker_at_position(self, pos: QPoint) -> Optional[datetime]:
    """Find which marker was clicked based on mouse position"""
    for date, marker in self.markers.items():
        # Check if click is within marker circle
        distance = (marker.position - pos).manhattanLength()
        if distance <= self.MARKER_RADIUS + 5:  # 5px tolerance
            return date
    return None
```

### Tooltip Implementation

```python
def mouseMoveEvent(self, event: QMouseEvent):
    """Show tooltip on hover"""
    date = self.get_marker_at_position(event.pos())

    if date:
        marker = self.markers[date]
        tooltip_text = f"{date.strftime('%B %d, %Y')}\n{marker.dte} DTE"
        QToolTip.showText(event.globalPosition().toPoint(), tooltip_text, self)

        # Update hover state
        if self.hover_date != date:
            self.hover_date = date
            self.update()  # Trigger repaint
    else:
        QToolTip.hideText()
        if self.hover_date:
            self.hover_date = None
            self.update()
```

### Date Fetching with Caching

```python
class ExpiryDateFetcher:
    def fetch_expiry_dates(self, min_days: int = 90) -> List[datetime]:
        # Check cache validity
        if self.cache and self.cache_timestamp:
            age = datetime.now() - self.cache_timestamp
            if age < self.cache_duration:
                return self._filter_dates(self.cache, min_days)

        # Fetch from yfinance
        try:
            spy = yf.Ticker("SPY")
            date_strings = spy.options  # Returns list of date strings
            dates = self._parse_dates(date_strings)

            # Update cache
            self.cache = dates
            self.cache_timestamp = datetime.now()

            return self._filter_dates(dates, min_days)
        except Exception as e:
            # Return cached data if available, otherwise raise
            if self.cache:
                return self._filter_dates(self.cache, min_days)
            raise
```

### Responsive Marker Spacing

```python
def calculate_marker_positions(self):
    """Calculate marker positions based on widget width"""
    if not self.expiry_dates:
        return

    available_width = self.width() - 40  # 20px margin on each side
    num_dates = len(self.expiry_dates)

    # Calculate spacing (minimum 40px, maximum 80px)
    spacing = min(80, max(40, available_width / (num_dates - 1)))

    # Center the markers
    total_width = spacing * (num_dates - 1)
    start_x = (self.width() - total_width) / 2

    for i, date in enumerate(self.expiry_dates):
        x = start_x + (i * spacing)
        y = 30  # Fixed y position

        marker = DateMarker(
            date=date,
            position=QPoint(int(x), y),
            rect=QRect(int(x - self.MARKER_RADIUS), y - self.MARKER_RADIUS,
                      self.MARKER_RADIUS * 2, self.MARKER_RADIUS * 2),
            label=date.strftime("%b\n%d"),
            dte=self.calculate_dte(date),
            state=MarkerState.UNSELECTED
        )

        self.markers[date] = marker
```

## Testing Strategy

### Unit Tests

Unit tests will verify specific behaviors and edge cases:

- **Initialization**: Ruler widget is created and visible
- **Date fetching**: yfinance API is called correctly
- **DTE calculation**: Specific date examples produce correct DTE values
- **Date formatting**: Specific dates format correctly (e.g., "Dec 01")
- **Selection state transitions**: Clicking progresses through states correctly
- **Validation**: Invalid selections are rejected
- **Tooltip content**: Tooltip shows correct date and DTE
- **Error handling**: Specific error conditions display correct messages

### Property-Based Tests

Property-based tests will verify universal properties across many inputs using the Hypothesis library for Python:

- **Property 1-22**: Each correctness property will be implemented as a property-based test
- **Test framework**: Hypothesis (Python property-based testing library)
- **Minimum iterations**: 100 runs per property test
- **Generators**: Custom generators for dates, ruler states, mouse positions
- **Tagging**: Each test tagged with format: `**Feature: expiry-date-ruler, Property N: [property text]**`

### Integration Tests

Integration tests will verify the ruler works correctly with the rest of the application:

- Ruler selections update input panel DTE fields
- Input panel changes reflect in ruler selections
- Status panel displays ruler errors correctly
- Market data refresh triggers ruler refresh
- Main window layout includes ruler correctly

## Project Structure Updates

```
src/
├── ui/
│   ├── expiry_date_ruler.py      # NEW: ExpiryDateRuler widget
│   ├── main_window.py             # MODIFIED: Add ruler to layout
│   └── input_panel.py             # MODIFIED: Add set_near_dte/set_far_dte methods
├── data/
│   └── expiry_date_fetcher.py     # NEW: ExpiryDateFetcher utility
└── models/
    └── data_models.py              # MODIFIED: Add MarkerState, DateMarker, ExpirySelection

tests/
├── test_expiry_ruler.py            # NEW: Unit tests for ruler
├── test_expiry_fetcher.py          # NEW: Unit tests for date fetcher
└── test_ruler_properties.py        # NEW: Property-based tests
```
