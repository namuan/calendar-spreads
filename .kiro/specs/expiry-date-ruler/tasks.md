# Implementation Plan

- [ ] 1. Implement data models for ruler components
  - Add MarkerState enum to src/models/data_models.py
  - Add DateMarker dataclass with date, position, rect, label, dte, and state fields
  - Add ExpirySelection dataclass with date, date_string, dte, and selection_type fields
  - _Requirements: 1.4, 1.5, 2.3, 3.1, 3.2_

- [ ] 2. Implement expiry date fetcher utility
  - Create src/data/expiry_date_fetcher.py
  - Implement ExpiryDateFetcher class with caching mechanism
  - Implement fetch_expiry_dates method to retrieve dates from yfinance
  - Implement _parse_dates to convert yfinance date strings to datetime objects
  - Implement _filter_dates to filter dates to at least 90 days in future
  - Add cache validation with 1-hour cache duration
  - Add error handling for yfinance connection failures
  - _Requirements: 1.2, 1.3, 6.1, 6.5_

- [ ]* 2.1 Write property test for minimum date range
  - **Property 1: Minimum date range coverage**
  - **Validates: Requirements 1.3**

- [ ] 3. Implement basic expiry date ruler widget structure
  - Create src/ui/expiry_date_ruler.py
  - Implement ExpiryDateRuler class inheriting from QWidget
  - Define signals: near_expiry_selected, far_expiry_selected, selection_error
  - Initialize state variables: expiry_dates, near_date, far_date, markers, hover_date
  - Define visual constants: MARKER_RADIUS, MARKER_SPACING, color constants
  - Implement __init__ method with parent parameter
  - _Requirements: 1.1, 3.1, 3.2_

- [ ] 4. Implement date fetching and marker calculation
  - Implement fetch_expiry_dates method using ExpiryDateFetcher
  - Implement calculate_dte method to compute days between current date and expiry
  - Implement calculate_marker_positions to compute marker positions based on widget width
  - Create DateMarker instances for each expiry date with position, rect, label, and dte
  - Store markers in dictionary keyed by date
  - _Requirements: 1.2, 1.3, 1.4, 2.3_

- [ ]* 4.1 Write property test for DTE calculation accuracy
  - **Property 6: DTE calculation accuracy**
  - **Validates: Requirements 2.3, 2.5**

- [ ]* 4.2 Write property test for all dates displayed
  - **Property 2: All fetched dates displayed**
  - **Validates: Requirements 1.4**

- [ ] 5. Implement custom painting for ruler and markers
  - Implement paintEvent method using QPainter
  - Draw horizontal ruler line across widget
  - Implement _draw_marker method to draw circles based on marker state
  - Use filled circles with appropriate colors for selected states (near=blue, far=orange)
  - Use outlined circles for unselected state (gray)
  - Implement _draw_label method to draw date labels below markers
  - Enable antialiasing for smooth rendering
  - _Requirements: 1.4, 1.5, 3.1, 3.2, 3.3, 3.4_

- [ ]* 5.1 Write property test for date label formatting
  - **Property 3: Date label formatting consistency**
  - **Validates: Requirements 1.5**

- [ ]* 5.2 Write property test for marker color reflects state
  - **Property 8: Marker color reflects selection state**
  - **Validates: Requirements 3.1, 3.2, 3.4**

- [ ] 6. Implement mouse interaction for date selection
  - Implement get_marker_at_position method for hit detection
  - Implement mousePressEvent to handle clicks on markers
  - Implement select_date method to update selection state
  - First click with no selections sets near_date
  - Second click with near_date set but no far_date sets far_date
  - Click on already selected marker deselects it
  - Update marker state and trigger repaint after selection changes
  - _Requirements: 2.1, 2.2, 3.5_

- [ ]* 6.1 Write property test for first click selects near
  - **Property 4: First click selects near dated expiry**
  - **Validates: Requirements 2.1**

- [ ]* 6.2 Write property test for second click selects far
  - **Property 5: Second click selects far dated expiry**
  - **Validates: Requirements 2.2**

- [ ]* 6.3 Write property test for toggle deselection
  - **Property 10: Toggle deselection**
  - **Validates: Requirements 3.5**

- [ ] 7. Implement selection validation
  - Implement validate_selection method to check far > near constraint
  - Check if far dated selection is less than or equal to near dated selection
  - Emit selection_error signal with descriptive message for invalid selections
  - Prevent invalid selection from completing
  - _Requirements: 4.1, 4.2, 4.3_

- [ ]* 7.1 Write property test for far date validation
  - **Property 12: Far date validation**
  - **Validates: Requirements 4.1, 4.2**

- [ ]* 7.2 Write property test for validation error display
  - **Property 13: Validation error display**
  - **Validates: Requirements 4.3**

- [ ] 8. Implement signal emission for selections
  - Emit near_expiry_selected signal with date string and DTE when near date is selected
  - Emit far_expiry_selected signal with date string and DTE when far date is selected
  - Format date string for display (e.g., "December 15, 2024")
  - Include calculated DTE value in signal
  - _Requirements: 2.4, 2.6_

- [ ]* 8.1 Write property test for DTE input field synchronization
  - **Property 7: DTE input field synchronization**
  - **Validates: Requirements 2.4, 2.6**

- [ ] 9. Implement tooltip display on hover
  - Implement mouseMoveEvent to detect hover over markers
  - Use get_marker_at_position to find hovered marker
  - Display QToolTip with full date format and DTE value
  - Update hover_date state and trigger repaint for hover visual feedback
  - Implement leaveEvent to hide tooltip when mouse leaves widget
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_

- [ ]* 9.1 Write property test for tooltip display
  - **Property 15: Tooltip display on hover**
  - **Validates: Requirements 5.1, 5.2, 5.3**

- [ ]* 9.2 Write property test for tooltip hiding
  - **Property 16: Tooltip hiding on mouse leave**
  - **Validates: Requirements 5.4**

- [ ] 10. Implement ruler refresh functionality
  - Implement refresh_dates method to re-fetch expiration dates
  - Display loading indicator during fetch operation
  - Maintain current selections if dates are still available after refresh
  - Deselect and clear input fields for dates no longer available
  - Handle refresh errors by retaining previous dates and displaying error message
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

- [ ]* 10.1 Write property test for selection persistence
  - **Property 19: Selection persistence after refresh**
  - **Validates: Requirements 6.2**

- [ ]* 10.2 Write property test for deselection of removed dates
  - **Property 20: Deselection of removed dates**
  - **Validates: Requirements 6.3**

- [ ] 11. Implement deselection and clear functionality
  - Implement deselect_date method to remove selection
  - Update marker state to UNSELECTED
  - Emit signal to clear corresponding DTE input field
  - Implement clear_selections method to reset all selections
  - Trigger repaint after deselection
  - _Requirements: 3.5, 3.6_

- [ ]* 11.1 Write property test for deselection clears input
  - **Property 11: Deselection clears input field**
  - **Validates: Requirements 3.6**

- [ ] 12. Update input panel with setter methods
  - Modify src/ui/input_panel.py
  - Add set_near_dte method to programmatically set near DTE value
  - Add set_far_dte method to programmatically set far DTE value
  - Add clear_near_dte method to clear near DTE input field
  - Add clear_far_dte method to clear far DTE input field
  - _Requirements: 2.4, 2.6, 3.6_

- [ ] 13. Integrate ruler into main window
  - Modify src/ui/main_window.py
  - Create ExpiryDateRuler instance in setup_ui method
  - Add ruler to main layout at position 0 (top of window)
  - Connect near_expiry_selected signal to on_near_expiry_selected handler
  - Connect far_expiry_selected signal to on_far_expiry_selected handler
  - Connect selection_error signal to on_ruler_error handler
  - _Requirements: 1.1_

- [ ] 14. Implement main window signal handlers
  - Implement on_near_expiry_selected handler in main window
  - Call input_panel.set_near_dte with DTE value
  - Display info message in status panel with selected date and DTE
  - Implement on_far_expiry_selected handler in main window
  - Call input_panel.set_far_dte with DTE value
  - Display info message in status panel with selected date and DTE
  - Implement on_ruler_error handler to display validation errors in status panel
  - _Requirements: 2.4, 2.6, 4.3_

- [ ]* 14.1 Write property test for error recovery
  - **Property 14: Error recovery on valid selection**
  - **Validates: Requirements 4.4**

- [ ] 15. Implement ruler refresh on market data fetch
  - Modify main window's on_fetch_data_clicked or data retrieval completion handler
  - Call expiry_ruler.refresh_dates() when market data is fetched
  - Ensure refresh happens on background thread to avoid UI blocking
  - _Requirements: 6.1_

- [ ]* 15.1 Write property test for ruler refresh trigger
  - **Property 18: Ruler refresh on market data fetch**
  - **Validates: Requirements 6.1**

- [ ] 16. Add error handling and edge cases
  - Handle empty expiry dates list gracefully
  - Handle widget resize events by recalculating marker positions
  - Add debouncing for rapid clicks
  - Handle case where yfinance returns no dates
  - Display appropriate error messages for all error conditions
  - _Requirements: 1.2, 6.5_

- [ ]* 16.1 Write unit tests for error conditions
  - Test yfinance connection failure handling
  - Test empty date list handling
  - Test invalid date parsing
  - Test rapid click debouncing
  - _Requirements: 1.2, 6.5_

- [ ] 17. Implement responsive layout and visual polish
  - Implement resizeEvent to recalculate marker positions on window resize
  - Ensure minimum and maximum marker spacing constraints
  - Add smooth hover effects
  - Ensure tooltip positioning doesn't obscure other markers
  - Add visual feedback for loading state during date fetch
  - _Requirements: 5.5, 6.4_

- [ ]* 17.1 Write property test for tooltip positioning
  - **Property 17: Tooltip positioning**
  - **Validates: Requirements 5.5**

- [ ]* 17.2 Write property test for loading indicator
  - **Property 21: Loading indicator during refresh**
  - **Validates: Requirements 6.4**

- [ ] 18. Final integration testing and polish
  - Test complete workflow: app start → ruler display → date selection → DTE update
  - Test validation: attempt invalid far date selection → error displayed
  - Test deselection: click selected marker → marker unselected → input cleared
  - Test hover: hover over markers → tooltips display correctly
  - Test refresh: fetch market data → ruler refreshes → selections maintained
  - Verify all visual elements render correctly at different window sizes
  - _Requirements: All_
