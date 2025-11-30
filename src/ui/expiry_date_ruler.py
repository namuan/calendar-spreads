"""Expiry Date Ruler widget.

A custom PyQt6 ``QWidget`` that will render a horizontal timeline of option
expiration dates for SPY and emit signals when the user selects near and far
dated expiries. This file currently provides the basic structure: signals,
state, visual constants, and constructor.
"""

from __future__ import annotations

from datetime import datetime as _dt
import logging
from time import monotonic
from typing import TYPE_CHECKING, Protocol, cast, no_type_check, override

from PyQt6.QtCore import QObject, QPoint, QRect, QSize, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen
from PyQt6.QtWidgets import QToolTip, QWidget

from src.data.expiry_date_fetcher import ExpiryDateFetcher
from src.data.market_data_fetcher import DataFetchError
from src.models.data_models import DateMarker, MarkerState

if TYPE_CHECKING:
    from datetime import datetime

    from PyQt6.QtCore import QEvent
    from PyQt6.QtGui import QMouseEvent, QPaintEvent, QResizeEvent, QWheelEvent

_log = logging.getLogger(__name__)


class _ExpiryFetcherProto(Protocol):
    def fetch_expiry_dates(self, min_days: int = 90) -> list[datetime]: ...


class ExpiryDateRuler(QWidget):
    """Interactive ruler for selecting SPY option expiration dates."""

    near_expiry_selected = pyqtSignal(str, int)
    far_expiry_selected = pyqtSignal(str, int)
    selection_error = pyqtSignal(str)
    refresh_error = pyqtSignal(str)
    refresh_started = pyqtSignal(str)
    refresh_finished = pyqtSignal(str)
    refresh_progress = pyqtSignal(str)
    near_expiry_cleared = pyqtSignal()
    far_expiry_cleared = pyqtSignal()

    MARKER_RADIUS: int = 12
    MARKER_SPACING: int = 40  # Fixed spacing between markers
    MARKER_SPACING_MAX: int = 120
    HOVER_ANIM_INTERVAL_MS: int = 16
    HOVER_ANIM_STEP: float = 0.15
    SCROLL_STEP: int = 40  # Pixels to scroll per wheel tick

    # Layout constants for two-row display
    MONTH_HEADER_HEIGHT: int = 24
    DAY_ROW_HEIGHT: int = 28
    MONTH_HEADER_Y: int = 4
    DAY_ROW_Y: int = 32

    NEAR_COLOR: QColor = QColor(100, 150, 255)
    FAR_COLOR: QColor = QColor(255, 150, 100)
    UNSELECTED_COLOR: QColor = QColor(200, 200, 200)
    HOVER_COLOR: QColor = QColor(150, 150, 150)
    ERROR_COLOR: QColor = QColor(180, 60, 60)
    MONTH_HEADER_BG: QColor = QColor(230, 230, 230)
    MONTH_HEADER_TEXT: QColor = QColor(80, 80, 80)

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
        self.setMinimumHeight(56)  # Two rows: month header + day numbers
        # Keep references to worker/thread to prevent garbage collection
        self._current_worker: ExpiryDateRuler._ExpiryDatesWorker | None = None
        self._current_thread: QThread | None = None
        # Horizontal scroll offset (positive = scrolled right, content moves left)
        self._scroll_offset: int = 0
        self._content_width: int = 0  # Total width of all markers
        self._symbol: str = "SPY"

    @override
    def sizeHint(self) -> QSize:
        return QSize(400, 56)

    @override
    def minimumSizeHint(self) -> QSize:
        return QSize(200, 56)

    class _ExpiryDatesWorker(QObject):
        dates_ready = pyqtSignal(object)
        error_occurred = pyqtSignal(str)
        progress_update = pyqtSignal(str)

        def __init__(self, *, symbol: str = "SPY", min_days: int = 0) -> None:
            super().__init__()
            self._symbol = symbol
            self._min_days = int(min_days)

        @no_type_check
        def run(self) -> None:
            _log.info(
                "[Worker] run() started, symbol=%s, min_days=%s",
                self._symbol,
                self._min_days,
            )
            try:
                self.progress_update.emit("Initializing expiry date fetch...")
                _log.info("[Worker] Creating ExpiryDateFetcher...")
                fetcher = ExpiryDateFetcher(self._symbol)

                # Define progress callback that emits signals
                def on_progress(msg: str) -> None:
                    _log.info("[Worker] Progress: %s", msg)
                    self.progress_update.emit(msg)

                _log.info(
                    "[Worker] Calling fetch_expiry_dates(min_days=%s)...",
                    self._min_days,
                )
                dates = fetcher.fetch_expiry_dates(
                    min_days=self._min_days,
                    progress_callback=on_progress,
                )
                _log.info(
                    "[Worker] fetch_expiry_dates returned %d dates",
                    len(dates) if dates else 0,
                )
                if not dates:
                    _log.warning("[Worker] No dates returned, raising DataFetchError")
                    raise DataFetchError(
                        f"No expiration dates available for {self._symbol}"
                    )
                self.progress_update.emit(f"Loaded {len(dates)} expiry dates")
                _log.info(
                    "[Worker] Emitting dates_ready signal with %d dates", len(dates)
                )
                self.dates_ready.emit(dates)
                _log.info("[Worker] dates_ready signal emitted successfully")
            except DataFetchError as exc:
                _log.error("[Worker] DataFetchError: %s", exc)
                self.error_occurred.emit(str(exc))
                _log.info("[Worker] error_occurred signal emitted")

    def _draw_marker(self, painter: QPainter, marker: DateMarker) -> None:
        """Draw selection background for the day number."""
        # Selection is now drawn as part of _draw_label

    def _draw_label(self, painter: QPainter, marker: DateMarker) -> None:
        """Draw just the day number with selection highlighting."""
        font = painter.font()
        font.setPointSize(10)
        font.setBold(False)
        painter.setFont(font)
        fm = painter.fontMetrics()

        # Show just the day number (e.g., "01", "15", "30")
        day_text = marker.label
        text_width = fm.horizontalAdvance(day_text)
        text_height = fm.height()

        # Calculate text position
        x = int(marker.position.x() - text_width // 2)
        y = int(self.DAY_ROW_Y + fm.ascent())

        # Draw selection background if selected
        if marker.state is MarkerState.NEAR_SELECTED:
            # Draw rounded rectangle background for near selection
            bg_rect = QRect(
                int(marker.position.x() - self.MARKER_RADIUS),
                int(self.DAY_ROW_Y - 2),
                int(self.MARKER_RADIUS * 2),
                int(text_height + 4),
            )
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            painter.setBrush(QBrush(self.NEAR_COLOR))
            painter.drawRoundedRect(bg_rect, 4, 4)
            painter.setPen(QPen(QColor(255, 255, 255)))  # White text on colored bg
        elif marker.state is MarkerState.FAR_SELECTED:
            # Draw rounded rectangle background for far selection
            bg_rect = QRect(
                int(marker.position.x() - self.MARKER_RADIUS),
                int(self.DAY_ROW_Y - 2),
                int(self.MARKER_RADIUS * 2),
                int(text_height + 4),
            )
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            painter.setBrush(QBrush(self.FAR_COLOR))
            painter.drawRoundedRect(bg_rect, 4, 4)
            painter.setPen(QPen(QColor(255, 255, 255)))  # White text on colored bg
        elif marker.state is MarkerState.HOVER:
            alpha = float(self._hover_alpha.get(marker.date, 0.0))
            if alpha > 0.0:
                bg_color = QColor(
                    self.HOVER_COLOR.red(),
                    self.HOVER_COLOR.green(),
                    self.HOVER_COLOR.blue(),
                    int(255 * max(0.0, min(alpha, 1.0))),
                )
                bg_rect = QRect(
                    int(marker.position.x() - self.MARKER_RADIUS),
                    int(self.DAY_ROW_Y - 2),
                    int(self.MARKER_RADIUS * 2),
                    int(text_height + 4),
                )
                painter.setPen(QPen(Qt.PenStyle.NoPen))
                painter.setBrush(QBrush(bg_color))
                painter.drawRoundedRect(bg_rect, 4, 4)
            painter.setPen(QPen(QColor(60, 60, 60)))
        else:
            painter.setPen(QPen(QColor(60, 60, 60)))

        painter.drawText(x, y, day_text)
        painter.drawText(x, y, day_text)

    def _draw_scroll_indicators(self, painter: QPainter) -> None:
        """Draw fade gradients and arrows to indicate scrollable content."""
        max_offset = max(0, self._content_width - self.width() + 40)
        h = self.height()

        # Left indicator (show if we can scroll left)
        if self._scroll_offset > 0:
            # Draw left arrow
            painter.setPen(QPen(QColor(100, 100, 100), 2))
            arrow_x = 10
            arrow_y = h // 2
            painter.drawLine(arrow_x + 6, arrow_y - 6, arrow_x, arrow_y)
            painter.drawLine(arrow_x, arrow_y, arrow_x + 6, arrow_y + 6)

        # Right indicator (show if we can scroll right)
        if self._scroll_offset < max_offset:
            # Draw right arrow
            painter.setPen(QPen(QColor(100, 100, 100), 2))
            arrow_x = self.width() - 10
            arrow_y = h // 2
            painter.drawLine(arrow_x - 6, arrow_y - 6, arrow_x, arrow_y)
            painter.drawLine(arrow_x, arrow_y, arrow_x - 6, arrow_y + 6)

    def _get_month_spans(self) -> list[tuple[str, int, int]]:
        """Calculate month header spans based on visible markers.

        Returns list of (month_name, start_x, end_x) tuples.
        """
        if not self.expiry_dates or not self.markers:
            return []

        month_spans: list[tuple[str, int, int]] = []
        current_month: str | None = None
        start_x: int = 0
        end_x: int = 0

        for date in self.expiry_dates:
            marker = self.markers.get(date)
            if not marker:
                continue

            month_name = date.strftime("%b")
            x = marker.position.x()

            if current_month is None:
                current_month = month_name
                start_x = x
                end_x = x
            elif month_name != current_month:
                # Save previous month span
                month_spans.append((current_month, start_x, end_x))
                # Start new month
                current_month = month_name
                start_x = x
                end_x = x
            else:
                end_x = x

        # Don't forget the last month
        if current_month is not None:
            month_spans.append((current_month, start_x, end_x))

        return month_spans

    def _draw_month_headers(self, painter: QPainter) -> None:
        """Draw month header row with rounded rectangles."""
        month_spans = self._get_month_spans()

        font = painter.font()
        font.setPointSize(10)
        painter.setFont(font)
        fm = painter.fontMetrics()

        padding = self.MARKER_SPACING // 2

        for month_name, start_x, end_x in month_spans:
            # Calculate header rectangle bounds
            rect_x = start_x - padding
            rect_width = (end_x - start_x) + padding * 2

            # Skip if completely outside visible area
            if rect_x + rect_width < 0 or rect_x > self.width():
                continue

            rect = QRect(
                int(rect_x),
                int(self.MONTH_HEADER_Y),
                int(rect_width),
                int(self.MONTH_HEADER_HEIGHT - 2),
            )

            # Draw rounded rectangle background
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            painter.setBrush(QBrush(self.MONTH_HEADER_BG))
            painter.drawRoundedRect(rect, 6, 6)

            # Draw month name centered in the rectangle
            text_width = fm.horizontalAdvance(month_name)
            text_x = rect.x() + (rect.width() - text_width) // 2
            text_y = rect.y() + (rect.height() + fm.ascent() - fm.descent()) // 2

            painter.setPen(QPen(self.MONTH_HEADER_TEXT))
            painter.drawText(int(text_x), int(text_y), month_name)

    @override
    def paintEvent(self, a0: QPaintEvent | None) -> None:
        super().paintEvent(a0)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, on=True)
        self.calculate_marker_positions()

        # Draw month headers first (background layer)
        if self.expiry_dates and not self._is_loading:
            self._draw_month_headers(painter)

        # Only draw markers that are visible (with some margin)
        margin = 50
        for d in self.expiry_dates:
            m = self.markers.get(d)
            if not m:
                continue
            # Skip markers outside visible area
            if m.position.x() < -margin or m.position.x() > self.width() + margin:
                continue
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

        # Draw scroll indicators if content is scrollable
        if self.expiry_dates and self._content_width > self.width():
            self._draw_scroll_indicators(painter)

    def fetch_expiry_dates(self) -> None:
        try:
            self.refresh_started.emit("Loading expiry dates...")
            fetcher_typed = cast("_ExpiryFetcherProto", ExpiryDateFetcher(self._symbol))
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
            if self.expiry_dates:
                self.refresh_finished.emit(
                    f"Expiry dates loaded ({len(self.expiry_dates)})"
                )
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
        _log.info("[refresh_dates] Called, _is_loading=%s", self._is_loading)
        if self._is_loading:
            _log.info("[refresh_dates] Already loading, returning early")
            return
        prev_near = self.near_date
        prev_far = self.far_date
        self._is_loading = True
        self._scroll_offset = 0  # Reset scroll position when refreshing
        self.refresh_started.emit("Initializing expiry date fetch...")
        self.update()
        thread = QThread(self)
        # Use min_days=0 to get all available expiry dates from yfinance
        worker = self._ExpiryDatesWorker(symbol=self._symbol, min_days=0)
        _log.info(
            "[refresh_dates] Created worker=%s, thread=%s", id(worker), id(thread)
        )
        worker.moveToThread(thread)
        _log.info("[refresh_dates] Worker moved to thread")

        def on_ready(dates_obj: object) -> None:
            _log.info("[on_ready] Received dates_obj type=%s", type(dates_obj))
            self._is_loading = False
            dates = (
                cast("list[datetime]", dates_obj) if isinstance(dates_obj, list) else []
            )
            _log.info("[on_ready] Parsed %d dates", len(dates))
            if dates:
                self.expiry_dates = dates
                self.calculate_marker_positions()
                self._restore_selections(prev_near, prev_far)
                self.update()
                self.refresh_finished.emit(f"Expiry dates loaded ({len(dates)})")
                _log.info("[on_ready] Successfully loaded %d dates", len(dates))
            else:
                self._set_error("No expiry dates available")
                self.refresh_error.emit("No expiry dates available")
                _log.warning("[on_ready] No expiry dates available")
            thread.quit()

        def on_error(msg: str) -> None:
            _log.error("[on_error] Received error: %s", msg)
            self._is_loading = False
            self._set_error(msg)
            self.refresh_error.emit(msg)
            self.update()
            thread.quit()

        thread.started.connect(worker.run, Qt.ConnectionType.QueuedConnection)  # type: ignore[reportUnknownMemberType,reportCallIssue]
        worker.dates_ready.connect(on_ready, Qt.ConnectionType.QueuedConnection)  # type: ignore[reportUnknownMemberType,reportCallIssue]
        worker.error_occurred.connect(on_error, Qt.ConnectionType.QueuedConnection)  # type: ignore[reportUnknownMemberType,reportCallIssue]
        worker.progress_update.connect(  # type: ignore[reportUnknownMemberType]
            self._on_worker_progress,
            Qt.ConnectionType.QueuedConnection,  # type: ignore[reportCallIssue]
        )
        _log.info("[refresh_dates] All signals connected, starting thread...")
        # Keep reference to worker to prevent garbage collection
        self._current_worker = worker
        self._current_thread = thread
        thread.start()
        _log.info("[refresh_dates] Thread started, isRunning=%s", thread.isRunning())

    def refresh_dates_for(self, symbol: str) -> None:
        self._symbol = symbol.strip().upper() or "SPY"
        self.refresh_dates()

    @staticmethod
    def calculate_dte(expiry_date: datetime) -> int:
        today = _dt.now().date()
        delta = expiry_date.date() - today
        return int(delta.days)

    def calculate_marker_positions(self) -> None:
        self.markers.clear()
        if not self.expiry_dates:
            self._content_width = 0
            return
        padding = 40  # Padding on left and right edges
        y = self.DAY_ROW_Y  # Position for day number row
        n = len(self.expiry_dates)

        # Use fixed spacing between markers
        spacing = self.MARKER_SPACING
        self._content_width = padding * 2 + (n - 1) * spacing if n > 1 else padding * 2

        # Calculate positions with scroll offset applied
        for i, date in enumerate(self.expiry_dates):
            # Base x position (before scroll)
            base_x = padding + i * spacing
            # Apply scroll offset
            x = base_x - self._scroll_offset

            pos = QPoint(int(x), int(y))
            r = int(self.MARKER_RADIUS)
            rect = QRect(pos.x() - r, pos.y() - r, r * 2, r * 2)
            # Use just day number as label (e.g., "01", "15", "30")
            label = date.strftime("%d")
            dte = self.calculate_dte(date)

            # Determine state based on current selections
            if date == self.near_date:
                state = MarkerState.NEAR_SELECTED
            elif date == self.far_date:
                state = MarkerState.FAR_SELECTED
            elif date == self.hover_date:
                state = MarkerState.HOVER
            else:
                state = MarkerState.UNSELECTED

            self.markers[date] = DateMarker(
                date=date,
                position=pos,
                rect=rect,
                label=label,
                dte=dte,
                state=state,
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
    def wheelEvent(self, a0: QWheelEvent | None) -> None:
        """Handle mouse wheel/trackpad scroll for horizontal navigation."""
        if a0 is None:
            return
        if self._is_loading or not self.expiry_dates:
            return

        # Get scroll delta - use horizontal if available, otherwise use vertical
        delta = a0.angleDelta()
        # Prefer horizontal scroll (from trackpad horizontal swipe)
        # but also support vertical scroll wheel converted to horizontal
        scroll_amount = delta.x() if delta.x() != 0 else delta.y()

        if scroll_amount == 0:
            return

        # Invert: positive delta should scroll left (decrease offset)
        # negative delta should scroll right (increase offset)
        pixels = -scroll_amount // 8  # Convert angle to pixels

        # Calculate max scroll offset
        max_offset = max(0, self._content_width - self.width() + 40)

        # Update scroll offset with bounds
        new_offset = self._scroll_offset + pixels
        new_offset = max(0, min(new_offset, max_offset))

        if new_offset != self._scroll_offset:
            self._scroll_offset = new_offset
            self.calculate_marker_positions()
            self.update()

        a0.accept()

    @override
    def resizeEvent(self, a0: QResizeEvent | None) -> None:
        # Recalculate and clamp scroll offset when widget is resized
        self.calculate_marker_positions()
        max_offset = max(0, self._content_width - self.width() + 40)
        self._scroll_offset = max(0, min(self._scroll_offset, max_offset))
        self.calculate_marker_positions()  # Recalculate with clamped offset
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

    def _on_worker_progress(self, msg: str) -> None:
        self.refresh_progress.emit(str(msg))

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
