#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = [
#   "pandas",
#   "matplotlib",
#   "numpy",
#   "seaborn",
#   "yfinance",
#   "mibian",
#   "scipy",
#   "PyQt6"
# ]
# ///
import matplotlib
matplotlib.use("QtAgg")
import sys
import numpy as np
import pandas as pd
import mibian
import yfinance as yf
from PyQt6.QtCore import Qt, QThreadPool, QRunnable, QObject, pyqtSignal, QTimer
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QDoubleSpinBox,
    QPushButton,
    QGroupBox,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class _WorkerSignals(QObject):
    result = pyqtSignal(object)
    error = pyqtSignal(str)


class _ComputeWorker(QRunnable):
    def __init__(self, seq, params):
        super().__init__()
        self.seq = seq
        self.params = params
        self.signals = _WorkerSignals()

    def run(self):
        try:
            p = self.params
            underlying_prices = np.arange(0.92 * p["underlying_spot_near"], 1.1 * p["underlying_spot_far"], 1.0)
            near_call_values = []
            far_call_values = []
            for s in underlying_prices:
                near_val = mibian.BS(
                    [float(s), p["strike_price"], p["risk_free_rate_pct"], p["days_to_expiry_near_t1"]],
                    volatility=p["iv_near"],
                ).callPrice
                far_val = mibian.BS(
                    [float(s + p["far_basis_adjustment"]), p["strike_price"], p["risk_free_rate_pct"], p["days_to_expiry_far_t1"]],
                    volatility=p["iv_far"],
                ).callPrice
                near_call_values.append(near_val)
                far_call_values.append(far_val)

            near_t0 = mibian.BS(
                [p["underlying_spot_near"], p["strike_price"], p["risk_free_rate_pct"], p["days_to_expiry_near_t0"]],
                volatility=p["iv_near"],
            ).callPrice
            far_t0 = mibian.BS(
                [p["underlying_spot_far"], p["strike_price"], p["risk_free_rate_pct"], p["days_to_expiry_far_t0"]],
                volatility=p["iv_far"],
            ).callPrice
            setup_cost = far_t0 - near_t0

            payoff = np.array(far_call_values) - np.array(near_call_values) - setup_cost
            df = pd.DataFrame(
                {
                    "underlying_price": underlying_prices,
                    "near_call_value": near_call_values,
                    "far_call_value": far_call_values,
                    "payoff": payoff,
                }
            )

            breakevens = df[np.abs(df["payoff"]) < 1.0]
            max_row = df.loc[df["payoff"].idxmax()]
            negative = df[df["payoff"] < 0]
            first_neg = negative.iloc[0] if len(negative) > 0 else None
            losing_points = df[df["payoff"] < -setup_cost]
            first_loss = losing_points.iloc[0] if len(losing_points) > 0 else None

            metrics = []
            metrics.append(f"Setup Cost: {setup_cost:.2f}")
            metrics.append(f"Max Profit: {max_row['payoff']:.2f} at {max_row['underlying_price']:.2f}")
            if first_neg is not None:
                metrics.append(f"First Negative: {first_neg['payoff']:.2f} at {first_neg['underlying_price']:.2f}")
            if first_loss is not None:
                metrics.append(
                    f"Starts Losing < -setup: {first_loss['payoff']:.2f} at {first_loss['underlying_price']:.2f}"
                )
            if len(breakevens) > 0:
                be_str = ", ".join([f"{row['underlying_price']:.2f}" for _, row in breakevens.iterrows()])
                metrics.append(f"Breakevens ~ {be_str}")

            result = {
                "seq": self.seq,
                "underlying_prices": underlying_prices,
                "near_call_values": near_call_values,
                "far_call_values": far_call_values,
                "setup_cost": setup_cost,
                "payoff": payoff,
                "df": df,
                "metrics_text": " | ".join(metrics),
            }
            self.signals.result.emit(result)
        except Exception as e:
            self.signals.error.emit(str(e))


class CalendarSpreadInteractive(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calendar Spread Interactive")
        self.strike_price = 5000.0
        self.underlying_spot_near = 5000.0
        self.underlying_spot_far = 5000.0
        self.days_to_expiry_near_t0 = 30.0
        self.days_to_expiry_far_t0 = 60.0
        self.days_to_expiry_near_t1 = 0.001
        self.days_to_expiry_far_t1 = self.days_to_expiry_far_t0 - self.days_to_expiry_near_t1
        self.risk_free_rate_pct = 0.0
        self.far_basis_adjustment = 0.0
        self.iv_near = 20.0
        self.iv_far = 20.0
        self.figure = Figure(figsize=(10, 7))
        self.canvas = FigureCanvas(self.figure)
        self.metrics_label = QLabel("")
        self.metrics_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.thread_pool = QThreadPool()
        self._compute_seq = 0
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(100)
        self._debounce.timeout.connect(self._start_compute)
        self._init_market_defaults()
        self._build_ui()
        self._schedule_compute()

    def _build_ui(self):
        central = QWidget()
        layout = QVBoxLayout()
        controls = QGroupBox("Parameters")
        controls_layout = QHBoxLayout()

        self.near_iv_spin = QDoubleSpinBox()
        self.near_iv_spin.setRange(1.0, 200.0)
        self.near_iv_spin.setDecimals(2)
        self.near_iv_spin.setSingleStep(0.1)
        self.near_iv_spin.setValue(self.iv_near)
        controls_layout.addWidget(QLabel("IV near (%)"))
        controls_layout.addWidget(self.near_iv_spin)

        self.far_iv_spin = QDoubleSpinBox()
        self.far_iv_spin.setRange(1.0, 200.0)
        self.far_iv_spin.setDecimals(2)
        self.far_iv_spin.setSingleStep(0.1)
        self.far_iv_spin.setValue(self.iv_far)
        controls_layout.addWidget(QLabel("IV far (%)"))
        controls_layout.addWidget(self.far_iv_spin)

        self.strike_spin = QDoubleSpinBox()
        self.strike_spin.setRange(1.0, 100000.0)
        self.strike_spin.setDecimals(2)
        self.strike_spin.setSingleStep(1.0)
        self.strike_spin.setValue(self.strike_price)
        controls_layout.addWidget(QLabel("strike"))
        controls_layout.addWidget(self.strike_spin)

        self.spot_near_spin = QDoubleSpinBox()
        self.spot_near_spin.setRange(1.0, 100000.0)
        self.spot_near_spin.setDecimals(2)
        self.spot_near_spin.setSingleStep(1.0)
        self.spot_near_spin.setValue(self.underlying_spot_near)
        controls_layout.addWidget(QLabel("Spot (near)"))
        controls_layout.addWidget(self.spot_near_spin)

        self.spot_far_spin = QDoubleSpinBox()
        self.spot_far_spin.setRange(1.0, 100000.0)
        self.spot_far_spin.setDecimals(2)
        self.spot_far_spin.setSingleStep(1.0)
        self.spot_far_spin.setValue(self.underlying_spot_far)
        controls_layout.addWidget(QLabel("Spot (far)"))
        controls_layout.addWidget(self.spot_far_spin)

        self.near_days_spin = QDoubleSpinBox()
        self.near_days_spin.setRange(0.001, 365.0)
        self.near_days_spin.setDecimals(3)
        self.near_days_spin.setSingleStep(0.5)
        self.near_days_spin.setValue(self.days_to_expiry_near_t0)
        controls_layout.addWidget(QLabel("days_near"))
        controls_layout.addWidget(self.near_days_spin)

        self.far_days_spin = QDoubleSpinBox()
        self.far_days_spin.setRange(0.001, 365.0)
        self.far_days_spin.setDecimals(3)
        self.far_days_spin.setSingleStep(0.5)
        self.far_days_spin.setValue(self.days_to_expiry_far_t0)
        controls_layout.addWidget(QLabel("days_far"))
        controls_layout.addWidget(self.far_days_spin)

        self.rate_spin = QDoubleSpinBox()
        self.rate_spin.setRange(-100.0, 100.0)
        self.rate_spin.setDecimals(2)
        self.rate_spin.setSingleStep(0.1)
        self.rate_spin.setValue(self.risk_free_rate_pct)
        controls_layout.addWidget(QLabel("rate (%)"))
        controls_layout.addWidget(self.rate_spin)

        self.far_basis_spin = QDoubleSpinBox()
        self.far_basis_spin.setRange(-1000.0, 1000.0)
        self.far_basis_spin.setDecimals(2)
        self.far_basis_spin.setSingleStep(1.0)
        self.far_basis_spin.setValue(self.far_basis_adjustment)
        controls_layout.addWidget(QLabel("far_basis"))
        controls_layout.addWidget(self.far_basis_spin)

        self.refresh_btn = QPushButton("Refresh SPX/VIX")
        controls_layout.addWidget(self.refresh_btn)

        self.reset_btn = QPushButton("Reset")
        controls_layout.addWidget(self.reset_btn)

        self.save_btn = QPushButton("Save PNG")
        controls_layout.addWidget(self.save_btn)

        self.export_btn = QPushButton("Export CSV")
        controls_layout.addWidget(self.export_btn)

        controls.setLayout(controls_layout)
        layout.addWidget(controls)
        layout.addWidget(self.canvas)
        layout.addWidget(self.metrics_label)
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.near_iv_spin.valueChanged.connect(self._on_change)
        self.far_iv_spin.valueChanged.connect(self._on_change)
        self.strike_spin.valueChanged.connect(self._on_change)
        self.spot_near_spin.valueChanged.connect(self._on_change)
        self.spot_far_spin.valueChanged.connect(self._on_change)
        self.near_days_spin.valueChanged.connect(self._on_change)
        self.far_days_spin.valueChanged.connect(self._on_change)
        self.rate_spin.valueChanged.connect(self._on_change)
        self.far_basis_spin.valueChanged.connect(self._on_change)
        self.refresh_btn.clicked.connect(self._refresh_market)
        self.reset_btn.clicked.connect(self._reset)
        self.save_btn.clicked.connect(self._save_png)
        self.export_btn.clicked.connect(self._export_csv)

    def _fetch_last(self, symbol):
        try:
            t = yf.Ticker(symbol)
            p = getattr(getattr(t, "fast_info", None), "last_price", None)
            if p is None:
                h = t.history(period="1d", interval="1m")
                p = float(h["Close"].dropna().iloc[-1]) if len(h) > 0 else None
            return float(p) if p is not None else None
        except Exception:
            return None

    def _init_market_defaults(self):
        spx = self._fetch_last("^GSPC")
        vix = self._fetch_last("^VIX")
        if spx is not None:
            self.underlying_spot_near = float(spx)
            self.underlying_spot_far = float(spx)
            self.strike_price = float(round(spx / 5) * 5)
        if vix is not None and vix > 0:
            self.iv_near = float(vix)
            self.iv_far = float(vix)

    def _refresh_market(self):
        self._init_market_defaults()
        self.spot_near_spin.setValue(self.underlying_spot_near)
        self.spot_far_spin.setValue(self.underlying_spot_far)
        self.strike_spin.setValue(self.strike_price)
        self.near_iv_spin.setValue(self.iv_near)
        self.far_iv_spin.setValue(self.iv_far)
        self._schedule_compute()

    def _on_change(self):
        self.iv_near = self.near_iv_spin.value()
        self.iv_far = self.far_iv_spin.value()
        self.strike_price = self.strike_spin.value()
        self.underlying_spot_near = self.spot_near_spin.value()
        self.underlying_spot_far = self.spot_far_spin.value()
        self.days_to_expiry_near_t0 = self.near_days_spin.value()
        self.days_to_expiry_far_t0 = self.far_days_spin.value()
        self.days_to_expiry_near_t1 = 0.001
        self.days_to_expiry_far_t1 = max(self.days_to_expiry_far_t0 - self.days_to_expiry_near_t1, 0.001)
        self.risk_free_rate_pct = self.rate_spin.value()
        self.far_basis_adjustment = self.far_basis_spin.value()
        self._schedule_compute()

    def _reset(self):
        self.near_iv_spin.setValue(20.0)
        self.far_iv_spin.setValue(20.0)
        self.strike_spin.setValue(self.strike_price)
        self.spot_near_spin.setValue(self.underlying_spot_near)
        self.spot_far_spin.setValue(self.underlying_spot_far)
        self.near_days_spin.setValue(30.0)
        self.far_days_spin.setValue(60.0)
        self.rate_spin.setValue(0.0)
        self.far_basis_spin.setValue(0.0)

    def _save_png(self):
        self.figure.savefig("calendar_spread_interactive.png", dpi=300, bbox_inches="tight")

    def _export_csv(self):
        if hasattr(self, "results_df"):
            self.results_df.to_csv("calendar_spread_interactive_data.csv", index=False)

    def _compute_setup_cost(self):
        near_t0 = mibian.BS(
            [self.underlying_spot_near, self.strike_price, self.risk_free_rate_pct, self.days_to_expiry_near_t0],
            volatility=self.iv_near,
        ).callPrice
        far_t0 = mibian.BS(
            [self.underlying_spot_far, self.strike_price, self.risk_free_rate_pct, self.days_to_expiry_far_t0],
            volatility=self.iv_far,
        ).callPrice
        return far_t0 - near_t0

    def _schedule_compute(self):
        self._compute_seq += 1
        self._debounce.start()

    def _start_compute(self):
        params = {
            "iv_near": self.iv_near,
            "iv_far": self.iv_far,
            "strike_price": self.strike_price,
            "underlying_spot_near": self.underlying_spot_near,
            "underlying_spot_far": self.underlying_spot_far,
            "days_to_expiry_near_t0": self.days_to_expiry_near_t0,
            "days_to_expiry_far_t0": self.days_to_expiry_far_t0,
            "days_to_expiry_near_t1": self.days_to_expiry_near_t1,
            "days_to_expiry_far_t1": self.days_to_expiry_far_t1,
            "risk_free_rate_pct": self.risk_free_rate_pct,
            "far_basis_adjustment": self.far_basis_adjustment,
        }
        worker = _ComputeWorker(self._compute_seq, params)
        worker.signals.result.connect(self._handle_result)
        self.thread_pool.start(worker)

    def _handle_result(self, result):
        if result.get("seq") != self._compute_seq:
            return
        self.results_df = result["df"]
        self.metrics_label.setText(result["metrics_text"])
        self.figure.clear()
        ax1 = self.figure.add_subplot(2, 1, 1)
        ax1.axhline(y=0, color="black", linestyle="--", alpha=0.5)
        ax1.axhline(y=-result["setup_cost"], color="red", linestyle="--", alpha=0.7)
        ax1.plot(result["underlying_prices"], result["payoff"], linewidth=2, label="Calendar Payoff")
        ax1.set_ylabel("Payoff")
        ax1.set_xlabel("Underlying Price")
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        ax2 = self.figure.add_subplot(2, 1, 2)
        ax2.plot(result["underlying_prices"], result["far_call_values"], label="Long Call Value", linewidth=2)
        ax2.plot(result["underlying_prices"], result["near_call_values"], label="Short Call Value", linewidth=2)
        ax2.set_ylabel("Option Value")
        ax2.set_xlabel("Underlying Price")
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        self.figure.tight_layout()
        self.canvas.draw_idle()


def main():
    app = QApplication(sys.argv)
    w = CalendarSpreadInteractive()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
