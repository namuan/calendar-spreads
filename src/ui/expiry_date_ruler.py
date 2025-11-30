"""Expiry Date Ruler widget.

A custom PyQt6 ``QWidget`` that will render a horizontal timeline of option
expiration dates for SPY and emit signals when the user selects near and far
dated expiries. This file currently provides the basic structure: signals,
state, visual constants, and constructor.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QWidget

if TYPE_CHECKING:
    from datetime import datetime

    from src.models.data_models import DateMarker


class ExpiryDateRuler(QWidget):
    """Interactive ruler for selecting SPY option expiration dates."""

    near_expiry_selected = pyqtSignal(str, int)
    far_expiry_selected = pyqtSignal(str, int)
    selection_error = pyqtSignal(str)

    MARKER_RADIUS: int = 8
    MARKER_SPACING: int = 60

    NEAR_COLOR: QColor = QColor(100, 150, 255)
    FAR_COLOR: QColor = QColor(255, 150, 100)
    UNSELECTED_COLOR: QColor = QColor(200, 200, 200)
    HOVER_COLOR: QColor = QColor(150, 150, 150)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.expiry_dates: list[datetime] = []
        self.near_date: datetime | None = None
        self.far_date: datetime | None = None
        self.markers: list[DateMarker] = []
        self.hover_date: datetime | None = None
