# SPY Spread Modeler Implementation Guidelines

See .kiro/specs/spy-spread-modeler/requirements.md and .kiro/specs/spy-spread-modeler/design.md for project guidelines.

## Running Project and Python

Always use `uv` to run python

- Eg. `uv run python`

Always run `make check` before finishing a task to resolve any outstanding issues.

## PyQt6 Best Practices

When implementing the SPY Spread Modeler application, follow these PyQt6 best practices:

### Background Worker Threads

- Execute all network operations (yfinance data retrieval) on QThread worker threads
- Never perform blocking I/O operations on the main UI thread
- Use QThread and QObject-based workers with moveToThread() pattern
- Emit signals from worker threads to update the UI on the main thread

### Signal-Slot Connections

- Use proper signal-slot connections between workers and UI components
- Connect worker signals to UI update slots using Qt.QueuedConnection for cross-thread communication
- Disconnect signals when workers are destroyed to prevent memory leaks

### User Feedback

- Display loading indicators or progress messages when background operations are in progress
- Disable input controls during data retrieval to prevent concurrent requests
- Re-enable controls and hide loading indicators when operations complete

### Resource Management

- Properly terminate all background threads when the application window is closed
- Call quit() and wait() on QThread objects during cleanup
- Release resources and clean up worker objects in closeEvent()

## Dependency Management with uv

When setting up the project, use uv for dependency management.

Eg. `uv add <dependency>` or `uv add --dev <dependency>`

## Code Organization

- Separate concerns: UI code, data retrieval, options pricing calculations
- Create dedicated classes for workers (DataWorker, OptionsWorker)
- Keep the main window class focused on UI layout and coordination
- Use type hints for better code clarity and IDE support
