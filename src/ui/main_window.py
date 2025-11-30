"""
Main window for the SPY Spread Modeler application.

This module will contain the SpreadModelerWindow class that manages
the overall application layout and UI components.
"""

from PyQt6.QtWidgets import QLabel, QMainWindow, QVBoxLayout, QWidget


class SpreadModelerWindow(QMainWindow):
    """
    Main window for the SPY Spread Modeler application.
    
    This is a placeholder implementation that will be expanded in later tasks.
    """
    
    def __init__(self) -> None:
        """Initialize the main window."""
        super().__init__()
        self.setWindowTitle("SPY Spread Modeler")
        self.setMinimumSize(1200, 800)
        
        # Create a placeholder central widget
        central_widget = QWidget()
        layout = QVBoxLayout()
        
        placeholder_label = QLabel("SPY Spread Modeler - Project Structure Initialized")
        placeholder_label.setStyleSheet("font-size: 18px; padding: 20px;")
        layout.addWidget(placeholder_label)
        
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)
