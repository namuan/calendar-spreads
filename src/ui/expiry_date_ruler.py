"""Expiry Date Ruler widget.

A custom PyQt6 ``QWidget`` that will render a horizontal timeline of option
expiration dates for SPY and emit signals when the user selects near and far
dated expiries. This file currently provides the basic structure: signals,
state, visual constants, and constructor.
"""

from __future__ import annotations

from datetime import datetime as _dt
from typing import TYPE_CHECKING, Protocol, cast

from PyQt6.QtCore import QPoint, QRect, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QWidget

from src.data.expiry_date_fetcher import ExpiryDateFetcher
from src.models.data_models import DateMarker, MarkerState

if TYPE_CHECKING:
    from datetime import datetime


class _ExpiryFetcherProto(Protocol):
    def fetch_expiry_dates(self, min_days: int = 90) -> list[datetime]: ...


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
        self.markers: dict[datetime, DateMarker] = {}
        self.hover_date: datetime | None = None

    def fetch_expiry_dates(self) -> None:
        fetcher_typed = cast("_ExpiryFetcherProto", ExpiryDateFetcher("SPY"))
        dates = fetcher_typed.fetch_expiry_dates(min_days=90)
        self.expiry_dates = dates
        self.calculate_marker_positions()
        self.update()

    @staticmethod
    def calculate_dte(expiry_date: datetime) -> int:
        today = _dt.now().date()
        delta = expiry_date.date() - today
        return int(delta.days)

    def calculate_marker_positions(self) -> None:
        self.markers.clear()
        if not self.expiry_dates:
            return
        left = 20
        right = max(self.width() - 20, left)
        y = 30
        n = len(self.expiry_dates)
        if n == 1:
            xs = [left + (right - left) // 2]
        else:
            span = max(right - left, 0)
            spacing = max(self.MARKER_SPACING, span // (n - 1))
            max_span = spacing * (n - 1)
            start = left + max((span - max_span) // 2, 0)
            xs = [start + i * spacing for i in range(n)]
        for date, x in zip(self.expiry_dates, xs, strict=True):
            pos = QPoint(int(x), int(y))
            r = int(self.MARKER_RADIUS)
            rect = QRect(pos.x() - r, pos.y() - r, r * 2, r * 2)
            label = date.strftime("%b %d")
            dte = self.calculate_dte(date)
            self.markers[date] = DateMarker(
                date=date,
                position=pos,
                rect=rect,
                label=label,
                dte=dte,
                state=MarkerState.UNSELECTED,
            )
