"""Expiry Date Ruler widget.

A custom PyQt6 ``QWidget`` that will render a horizontal timeline of option
expiration dates for SPY and emit signals when the user selects near and far
dated expiries. This file currently provides the basic structure: signals,
state, visual constants, and constructor.
"""

from __future__ import annotations

from datetime import datetime as _dt
from time import monotonic
from typing import TYPE_CHECKING, Protocol, cast, no_type_check, override

from PyQt6.QtCore import QObject, QPoint, QRect, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen
from PyQt6.QtWidgets import QToolTip, QWidget

from src.data.expiry_date_fetcher import ExpiryDateFetcher
from src.data.market_data_fetcher import DataFetchError
from src.models.data_models import DateMarker, MarkerState

if TYPE_CHECKING:
    from datetime import datetime

    from PyQt6.QtCore import QEvent
    from PyQt6.QtGui import QMouseEvent, QPaintEvent, QResizeEvent


class _ExpiryFetcherProto(Protocol):
    def fetch_expiry_dates(self, min_days: int = 90) -> list[datetime]: ...


class ExpiryDateRuler(QWidget):
    """Interactive ruler for selecting SPY option expiration dates."""

    near_expiry_selected = pyqtSignal(str, int)
    far_expiry_selected = pyqtSignal(str, int)
    selection_error = pyqtSignal(str)
    refresh_error = pyqtSignal(str)
    near_expiry_cleared = pyqtSignal()
    far_expiry_cleared = pyqtSignal()

    MARKER_RADIUS: int = 8
    MARKER_SPACING: int = 60
    MARKER_SPACING_MAX: int = 120
    HOVER_ANIM_INTERVAL_MS: int = 16
    HOVER_ANIM_STEP: float = 0.15

    NEAR_COLOR: QColor = QColor(100, 150, 255)
    FAR_COLOR: QColor = QColor(255, 150, 100)
    UNSELECTED_COLOR: QColor = QColor(200, 200, 200)
    HOVER_COLOR: QColor = QColor(150, 150, 150)
    ERROR_COLOR: QColor = QColor(180, 60, 60)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.expiry_dates: list[datetime] = []
        self.near_date: datetime | None = None
        self.far_date: datetime | None = None
        self.markers: dict[datetime, DateMarker] = {}
        self.hover_date: datetime | None = None
        self._is_loading: bool = False
        self._last_error_text: str | None = None
        self.CLICK_DEBOUNCE_MS: int = 150
        self._last_click_time: float = 0.0
        self.setMouseTracking(True)
        self._hover_alpha: dict[datetime, float] = {}
        self._hover_timer = QTimer(self)
        self._hover_timer.setInterval(int(self.HOVER_ANIM_INTERVAL_MS))
        self._hover_timer.timeout.connect(self._on_hover_tick)  # type: ignore[reportUnknownMemberType,reportCallIssue]

    class _ExpiryDatesWorker(QObject):
        dates_ready = pyqtSignal(object)
        error_occurred = pyqtSignal(str)

        def __init__(self, *, symbol: str = "SPY", min_days: int = 90) -> None:
            super().__init__()
            self._symbol = symbol
            self._min_days = int(min_days)

        @no_type_check
        def run(self) -> None:
            try:
                fetcher = ExpiryDateFetcher(self._symbol)
                dates = fetcher.fetch_expiry_dates(min_days=self._min_days)
                self.dates_ready.emit(dates)
            except DataFetchError as exc:
                self.error_occurred.emit(str(exc))

    def _draw_marker(self, painter: QPainter, marker: DateMarker) -> None:
        if marker.state is MarkerState.NEAR_SELECTED:
            color = self.NEAR_COLOR
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            painter.setBrush(QBrush(color))
            painter.drawEllipse(marker.rect)
            return
        if marker.state is MarkerState.FAR_SELECTED:
            color = self.FAR_COLOR
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            painter.setBrush(QBrush(color))
            painter.drawEllipse(marker.rect)
            return
        if marker.state is MarkerState.HOVER:
            alpha = float(self._hover_alpha.get(marker.date, 0.0))
            if alpha > 0.0:
                color = QColor(
                    self.HOVER_COLOR.red(),
                    self.HOVER_COLOR.green(),
                    self.HOVER_COLOR.blue(),
                    int(255 * max(0.0, min(alpha, 1.0))),
                )
                painter.setPen(QPen(Qt.PenStyle.NoPen))
                painter.setBrush(QBrush(color))
                painter.drawEllipse(marker.rect)
                return
        color = self.UNSELECTED_COLOR
        painter.setPen(QPen(color, 2))
        painter.setBrush(QBrush(Qt.BrushStyle.NoBrush))
        painter.drawEllipse(marker.rect)

    def _draw_label(self, painter: QPainter, marker: DateMarker) -> None:
        font = painter.font()
        font.setPointSize(9)
        painter.setFont(font)
        fm = painter.fontMetrics()
        text_width = fm.horizontalAdvance(marker.label)
        x = int(marker.position.x() - text_width // 2)
        y = int(marker.position.y() + self.MARKER_RADIUS + 4 + fm.ascent())
        painter.setPen(QPen(QColor(0, 0, 0)))
        painter.drawText(x, y, marker.label)

    @override
    def paintEvent(self, a0: QPaintEvent | None) -> None:
        super().paintEvent(a0)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, on=True)
        self.calculate_marker_positions()
        left = 20
        right = max(self.width() - 20, left)
        y = 30
        painter.setPen(QPen(self.UNSELECTED_COLOR, 1))
        painter.setBrush(QBrush(Qt.BrushStyle.NoBrush))
        painter.drawLine(left, y, right, y)
        for d in self.expiry_dates:
            m = self.markers.get(d)
            if not m:
                continue
            self._draw_marker(painter, m)
            self._draw_label(painter, m)

        if self._is_loading:
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            painter.setBrush(QBrush(QColor(240, 240, 240, 180)))
            painter.drawRect(0, 0, self.width(), self.height())
            painter.setPen(QPen(QColor(80, 80, 80)))
            font = painter.font()
            font.setPointSize(10)
            painter.setFont(font)
            fm = painter.fontMetrics()
            painter.drawText(
                max(
                    (self.width() - fm.horizontalAdvance("Loading expiry dates..."))
                    // 2,
                    0,
                ),
                max((self.height() + fm.height()) // 2, 0),
                "Loading expiry dates...",
            )
        elif not self.expiry_dates:
            painter.setPen(QPen(self.ERROR_COLOR))
            font2 = painter.font()
            font2.setPointSize(10)
            painter.setFont(font2)
            fm = painter.fontMetrics()
            painter.drawText(
                max(
                    (
                        self.width()
                        - fm.horizontalAdvance(
                            self._last_error_text or "No expiry dates available"
                        )
                    )
                    // 2,
                    0,
                ),
                max((self.height() + fm.height()) // 2, 0),
                self._last_error_text or "No expiry dates available",
            )

    def fetch_expiry_dates(self) -> None:
        try:
            fetcher_typed = cast("_ExpiryFetcherProto", ExpiryDateFetcher("SPY"))
            dates = fetcher_typed.fetch_expiry_dates(min_days=90)
            if not dates:
                self._set_error("No expiry dates available")
                self.refresh_error.emit("No expiry dates available")
                self.expiry_dates = []
            else:
                self._clear_error()
                self.expiry_dates = dates
            self.calculate_marker_positions()
            self.update()
        except DataFetchError as exc:
            self._set_error(str(exc))
            self.refresh_error.emit(str(exc))
            self.update()

    def _restore_selections(
        self,
        prev_near: datetime | None,
        prev_far: datetime | None,
    ) -> None:
        if prev_near and prev_near in self.expiry_dates:
            self.near_date = prev_near
            m = self.markers.get(prev_near)
            if m:
                m.state = MarkerState.NEAR_SELECTED
                self.near_expiry_selected.emit(
                    prev_near.strftime("%B %d, %Y"), int(m.dte)
                )
        elif self.near_date is not None:
            self.near_date = None
            self.near_expiry_cleared.emit()
        if prev_far and prev_far in self.expiry_dates:
            self.far_date = prev_far
            m2 = self.markers.get(prev_far)
            if m2:
                m2.state = MarkerState.FAR_SELECTED
                self.far_expiry_selected.emit(
                    prev_far.strftime("%B %d, %Y"), int(m2.dte)
                )
        elif self.far_date is not None:
            self.far_date = None
            self.far_expiry_cleared.emit()

    def refresh_dates(self) -> None:
        if self._is_loading:
            return
        prev_near = self.near_date
        prev_far = self.far_date
        self._is_loading = True
        self.update()
        thread = QThread(self)
        worker = self._ExpiryDatesWorker(symbol="SPY", min_days=90)
        worker.moveToThread(thread)

        def on_ready(dates_obj: object) -> None:
            self._is_loading = False
            dates = (
                cast("list[datetime]", dates_obj) if isinstance(dates_obj, list) else []
            )
            if dates:
                self.expiry_dates = dates
                self.calculate_marker_positions()
                self._restore_selections(prev_near, prev_far)
                self.update()
            else:
                self._set_error("No expiry dates available")
                self.refresh_error.emit("No expiry dates available")
            thread.quit()

        def on_error(msg: str) -> None:
            self._is_loading = False
            self._set_error(msg)
            self.refresh_error.emit(msg)
            self.update()
            thread.quit()

        thread.started.connect(worker.run, Qt.ConnectionType.QueuedConnection)  # type: ignore[reportUnknownMemberType,reportCallIssue]
        worker.dates_ready.connect(on_ready, Qt.ConnectionType.QueuedConnection)  # type: ignore[reportUnknownMemberType,reportCallIssue]
        worker.error_occurred.connect(on_error, Qt.ConnectionType.QueuedConnection)  # type: ignore[reportUnknownMemberType,reportCallIssue]
        thread.start()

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
            spacing = min(spacing, self.MARKER_SPACING_MAX)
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

    def get_marker_at_position(self, pos: QPoint) -> datetime | None:
        for date, marker in self.markers.items():
            if (marker.position - pos).manhattanLength() <= int(self.MARKER_RADIUS + 5):
                return date
        return None

    def validate_selection(self, *, date: datetime, is_far: bool) -> bool:
        if not is_far:
            return True
        nd = self.near_date
        if nd is None:
            return True
        if date <= nd:
            msg = "Far dated expiry must be later than near dated expiry"
            self._set_error(msg)
            self.selection_error.emit(msg)
            return False
        return True

    @override
    def mousePressEvent(self, a0: QMouseEvent | None) -> None:
        if self._is_loading:
            return
        if a0 is None:
            return
        if a0.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(a0)
            return
        now = monotonic()
        if (now - self._last_click_time) * 1000.0 < float(self.CLICK_DEBOUNCE_MS):
            return
        self._last_click_time = now
        pos = a0.position().toPoint()
        date = self.get_marker_at_position(pos)
        if date is None:
            super().mousePressEvent(a0)
            return
        self.select_date(date)

    def _clear_hover(self) -> bool:
        changed = False
        if self.hover_date is not None:
            prev = self.markers.get(self.hover_date)
            if prev and prev.state is MarkerState.HOVER:
                changed = True
            self.hover_date = None
        QToolTip.hideText()
        return changed

    def _show_tooltip(self, date: datetime) -> None:
        marker = self.markers.get(date)
        if marker is None:
            QToolTip.hideText()
            return
        full_date = date.strftime("%B %d, %Y")
        dte_val = self.calculate_dte(date)
        tip = f"{full_date}\nDTE: {int(dte_val)}"
        base = self.mapToGlobal(marker.position)
        fm = self.fontMetrics()
        tip_h = int(fm.height() * 2 + 8)
        top = self.mapToGlobal(QPoint(0, 0)).y()
        bottom = self.mapToGlobal(QPoint(0, self.height())).y()
        above_y = int(base.y() - self.MARKER_RADIUS - tip_h - 6)
        below_y = int(base.y() + self.MARKER_RADIUS + 6)
        y = above_y if above_y > top else min(below_y, bottom - tip_h)
        global_pos = QPoint(int(base.x() + 8), int(y))
        QToolTip.showText(global_pos, tip, self)

    def _apply_hover(self, date: datetime) -> bool:
        changed = False
        marker = self.markers.get(date)
        if marker and marker.state is MarkerState.UNSELECTED:
            marker.state = MarkerState.HOVER
            changed = True
        self.hover_date = date
        if date not in self._hover_alpha:
            self._hover_alpha[date] = 0.0
        if not self._hover_timer.isActive():
            self._hover_timer.start()
        return changed

    @override
    def mouseMoveEvent(self, a0: QMouseEvent | None) -> None:
        if self._is_loading:
            return
        if a0 is None:
            return
        pos = a0.position().toPoint()
        date = self.get_marker_at_position(pos)
        if date is None:
            if self._clear_hover():
                self.update()
            return
        self._show_tooltip(date)
        if self.hover_date != date:
            changed = self._clear_hover()
            changed |= self._apply_hover(date)
            if changed:
                self.update()

    @override
    def leaveEvent(self, a0: QEvent | None) -> None:
        if self._clear_hover():
            self.update()
        super().leaveEvent(a0)

    @override
    def resizeEvent(self, a0: QResizeEvent | None) -> None:
        self.calculate_marker_positions()
        self.update()
        super().resizeEvent(a0)

    def _on_hover_tick(self) -> None:
        changed = False
        current = self.hover_date
        for d, m in list(self.markers.items()):
            if m.state is MarkerState.HOVER:
                target = 1.0 if d == current else 0.0
                cur = float(self._hover_alpha.get(d, 0.0))
                if target > cur:
                    cur = min(1.0, cur + float(self.HOVER_ANIM_STEP))
                elif target < cur:
                    cur = max(0.0, cur - float(self.HOVER_ANIM_STEP))
                prev = self._hover_alpha.get(d)
                self._hover_alpha[d] = cur
                if prev != cur:
                    changed = True
                if cur <= 0.0 and d != current:
                    m.state = MarkerState.UNSELECTED
                    self._hover_alpha.pop(d, None)
                    changed = True
        if not current and not self._hover_alpha:
            self._hover_timer.stop()
        if changed:
            self.update()

    def deselect_date(self, date: datetime) -> None:
        marker = self.markers.get(date)
        if marker is None:
            return
        changed = False
        if self.near_date == date:
            self.near_date = None
            marker.state = MarkerState.UNSELECTED
            self.near_expiry_cleared.emit()
            changed = True
        elif self.far_date == date:
            self.far_date = None
            marker.state = MarkerState.UNSELECTED
            self.far_expiry_cleared.emit()
            changed = True
        if changed:
            self.update()

    def clear_selections(self) -> None:
        changed = False
        if self.near_date is not None:
            m = self.markers.get(self.near_date)
            if m:
                m.state = MarkerState.UNSELECTED
                changed = True
            self.near_date = None
            self.near_expiry_cleared.emit()
        if self.far_date is not None:
            m2 = self.markers.get(self.far_date)
            if m2:
                m2.state = MarkerState.UNSELECTED
                changed = True
            self.far_date = None
            self.far_expiry_cleared.emit()
        if self.hover_date is not None:
            prev = self.markers.get(self.hover_date)
            if prev and prev.state is MarkerState.HOVER:
                prev.state = MarkerState.UNSELECTED
                changed = True
            self.hover_date = None
            QToolTip.hideText()
        if changed:
            self.update()

    def select_date(self, date: datetime) -> None:
        marker = self.markers.get(date)
        if marker is None:
            return
        changed = False
        if self.near_date is None and self.far_date is None:
            self.near_date = date
            marker.state = MarkerState.NEAR_SELECTED
            self.near_expiry_selected.emit(date.strftime("%B %d, %Y"), int(marker.dte))
            changed = True
        elif self.near_date is not None and self.far_date is None:
            if date == self.near_date:
                self.deselect_date(date)
                return
            if not self.validate_selection(date=date, is_far=True):
                pass
            else:
                self.far_date = date
                marker.state = MarkerState.FAR_SELECTED
                self.far_expiry_selected.emit(
                    date.strftime("%B %d, %Y"), int(marker.dte)
                )
                changed = True
        elif date in {self.near_date, self.far_date}:
            self.deselect_date(date)
            return
        if changed:
            self.update()

    def _set_error(self, msg: str) -> None:
        self._last_error_text = str(msg) if msg else None

    def _clear_error(self) -> None:
        self._last_error_text = None
