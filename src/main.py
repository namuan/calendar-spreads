"""
Application initialization and entry point for SPY Spread Modeler.

This module initializes the PyQt6 application and creates the main window.
"""

import sys

from PyQt6.QtWidgets import QApplication

from src.ui.main_window import SpreadModelerWindow


def main() -> None:
    """
    Initialize and run the SPY Spread Modeler application.
    
    Creates the QApplication instance, initializes the main window,
    and starts the event loop.
    """
    app = QApplication(sys.argv)
    app.setApplicationName("SPY Spread Modeler")
    app.setOrganizationName("SPY Spread Modeler")
    
    window = SpreadModelerWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
