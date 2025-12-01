"""Chart display panel for rendering payoff diagrams with matplotlib."""

from typing import TypedDict

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from src.models.data_models import PayoffCurve, PayoffData


class ChartDisplayPanel(QWidget):
    """Panel for displaying payoff diagrams in the UI.

    Integrates a matplotlib canvas with PyQt6 to render multiple payoff curves
    (e.g., T0 and Near Expiry). Provides axis labels, legend, a horizontal
    zero-profit reference line, and a vertical marker at the current SPY price.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the chart display panel.

        Args:
            parent: Parent widget (optional)
        """
        super().__init__(parent)
        self.figure = Figure(figsize=(6, 4), tight_layout=True)
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self._setup_ui()
        self._apply_base_style()

    def _setup_ui(self) -> None:
        """Set up the user interface components."""
        layout = QVBoxLayout(self)
        layout.addWidget(self.canvas)
        layout.setContentsMargins(8, 8, 8, 8)

    def _apply_base_style(self) -> None:
        """Apply base chart styling: axis labels and zero line."""
        self.ax.set_xlabel("SPY Price")  # type: ignore[reportUnknownMemberType]
        self.ax.set_ylabel("Profit/Loss")  # type: ignore[reportUnknownMemberType]
        self.ax.axhline(0.0, color="#808080", linewidth=1.0, linestyle="--", alpha=0.7)  # type: ignore[reportUnknownMemberType]
        self.canvas.draw_idle()

    def plot_payoffs(self, payoff_data: PayoffData) -> None:
        """Render payoff curves for multiple time horizons.

        Args:
            payoff_data: PayoffData containing T0 and near expiry payoff curves
                         and the current SPY price for the marker.
        """
        self.ax.clear()

        class CurveStyle(TypedDict):
            color: str
            linestyle: str
            linewidth: float

        styles: dict[str, CurveStyle] = {
            "T0": {"color": "#1f77b4", "linestyle": "-", "linewidth": 2.0},
            "Near Expiry": {"color": "#ff7f0e", "linestyle": "--", "linewidth": 2.0},
            "Midway": {"color": "#9467bd", "linestyle": "-.", "linewidth": 2.0},
            "25%": {"color": "#2ca02c", "linestyle": ":", "linewidth": 2.0},
            "75%": {"color": "#d62728", "linestyle": "-", "linewidth": 2.0},
        }

        def _plot_curve(curve: PayoffCurve) -> None:
            style: CurveStyle = styles.get(
                curve.label,
                {"color": "#2ca02c", "linestyle": "-.", "linewidth": 2.0},
            )
            self.ax.plot(  # type: ignore[reportUnknownMemberType]
                curve.spy_prices,
                curve.profit_loss,
                label=curve.label,
                color=str(style["color"]),
                linestyle=str(style["linestyle"]),
                linewidth=float(style["linewidth"]),
            )

        _plot_curve(payoff_data.t0_payoff)
        _plot_curve(payoff_data.midway_payoff)
        _plot_curve(payoff_data.quarter_payoff)
        _plot_curve(payoff_data.three_quarters_payoff)
        _plot_curve(payoff_data.near_expiry_payoff)

        self.ax.axvline(  # type: ignore[reportUnknownMemberType]
            float(payoff_data.current_spy_price),
            color="#000000",
            linewidth=1.0,
            linestyle=":",
            alpha=0.8,
            label="Current SPY",
        )

        self.ax.set_xlabel("SPY Price")  # type: ignore[reportUnknownMemberType]
        self.ax.set_ylabel("Profit/Loss")  # type: ignore[reportUnknownMemberType]
        self.ax.legend(loc="best")  # type: ignore[reportUnknownMemberType]
        self.ax.grid(visible=True, linestyle=":", alpha=0.2)  # type: ignore[reportUnknownMemberType]
        self.ax.axhline(0.0, color="#808080", linewidth=1.0, linestyle="--", alpha=0.7)  # type: ignore[reportUnknownMemberType]

        self.canvas.draw_idle()

    def clear_charts(self) -> None:
        """Clear all charts and reapply base styling."""
        self.ax.clear()
        self._apply_base_style()
        self.canvas.draw_idle()
