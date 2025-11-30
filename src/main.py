"""
Application initialization and entry point for SPY Spread Modeler.

This module initializes the PyQt6 application and creates the main window.
"""

import logging
import sys

from PyQt6.QtWidgets import QApplication

from src.ui.main_window import SpreadModelerWindow

# Configure logging for debugging expiry date loading
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)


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
