"""Status message panel for displaying color-coded messages with timestamps."""

from datetime import datetime

from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QTextEdit, QVBoxLayout, QWidget


class StatusMessagePanel(QWidget):
    """Panel for displaying status messages with color coding and timestamps.
    
    Displays error, warning, info, and success messages with appropriate
    color coding and automatic timestamps. Messages are displayed in a
    scrollable text area that auto-scrolls to show the latest message.
    """
    
    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the status message panel.
        
        Args:
            parent: Parent widget (optional)
        """
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Set up the user interface components."""
        layout = QVBoxLayout(self)
        
        # Create text display area
        self.text_display = QTextEdit()
        self.text_display.setReadOnly(True)
        self.text_display.setMaximumHeight(150)
        self.text_display.setMinimumHeight(100)
        
        # Create button layout
        button_layout = QHBoxLayout()
        
        # Add clear button
        self.clear_button = QPushButton("Clear Messages")
        self.clear_button.clicked.connect(self.clear_messages)  # type: ignore[reportUnknownMemberType]
        button_layout.addStretch()
        button_layout.addWidget(self.clear_button)
        
        # Add widgets to main layout
        layout.addWidget(self.text_display)
        layout.addLayout(button_layout)
        
        layout.setContentsMargins(0, 0, 0, 0)
    
    @staticmethod
    def _format_timestamp() -> str:
        """Format the current timestamp for message display.
        
        Returns:
            Formatted timestamp string in HH:MM:SS format
        """
        return datetime.now().strftime("%H:%M:%S")
    
    def _append_message(self, message: str, color: str, prefix: str) -> None:
        """Append a formatted message to the display.
        
        Args:
            message: The message text to display
            color: HTML color code for the message
            prefix: Message type prefix (ERROR, WARNING, INFO, SUCCESS)
        """
        timestamp = self._format_timestamp()
        formatted_message = f'<span style="color: {color};">[{timestamp}] [{prefix}] {message}</span>'
        
        self.text_display.append(formatted_message)
        
        # Auto-scroll to the bottom to show latest message
        cursor = self.text_display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.text_display.setTextCursor(cursor)
    
    def show_error(self, message: str) -> None:
        """Display an error message in red.
        
        Args:
            message: The error message to display
        """
        self._append_message(message, "#DC143C", "ERROR")
    
    def show_warning(self, message: str) -> None:
        """Display a warning message in orange/yellow.
        
        Args:
            message: The warning message to display
        """
        self._append_message(message, "#FF8C00", "WARNING")
    
    def show_info(self, message: str) -> None:
        """Display an info message in blue.
        
        Args:
            message: The info message to display
        """
        self._append_message(message, "#1E90FF", "INFO")
    
    def show_success(self, message: str) -> None:
        """Display a success message in green.
        
        Args:
            message: The success message to display
        """
        self._append_message(message, "#32CD32", "SUCCESS")
    
    def clear_messages(self) -> None:
        """Clear all messages from the display."""
        self.text_display.clear()
