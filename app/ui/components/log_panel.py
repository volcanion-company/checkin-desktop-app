"""
Log Panel - Displays system logs with color coding
"""
from PySide6.QtWidgets import QTextEdit
from PySide6.QtGui import QTextCursor, QColor
from PySide6.QtCore import Qt
from datetime import datetime


class LogPanel(QTextEdit):
    """Enhanced log panel with color-coded messages"""

    LOG_COLORS = {
        "debug": "#808080",      # Gray
        "info": "#000000",       # Black
        "success": "#00AA00",    # Green
        "warning": "#FF8C00",    # Orange
        "error": "#FF0000",      # Red
        "critical": "#8B0000",   # Dark Red
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setReadOnly(True)
        self.setMaximumBlockCount(1000)  # Limit log entries
        
        # Styling
        self.setStyleSheet("""
            QTextEdit {
                background-color: #F5F5F5;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10pt;
            }
        """)

    def add_log(self, message: str, level: str = "info"):
        """Add log entry with timestamp and color"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        color = self.LOG_COLORS.get(level, "#000000")
        
        # Format message
        formatted_message = f"[{timestamp}] [{level.upper()}] {message}"
        
        # Set color and append
        self.setTextColor(QColor(color))
        self.append(formatted_message)
        
        # Auto-scroll to bottom
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.setTextCursor(cursor)

    def clear_logs(self):
        """Clear all logs"""
        self.clear()
        self.add_log("Logs cleared", "info")
