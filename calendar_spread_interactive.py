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
            sT = np.arange(0.92 * p["nifty_jul_fut"], 1.1 * p["nifty_aug_fut"], 1.0)
            jul_prices = []
            aug_prices = []
            for s in sT:
                jul_p = mibian.BS(
                    [float(s), p["strike_price"], p["interest_rate"], p["short_days_t1"]],
                    volatility=p["short_iv"],
                ).callPrice
                aug_p = mibian.BS(
                    [float(s + p["long_basis"]), p["strike_price"], p["interest_rate"], p["long_days_t1"]],
                    volatility=p["long_iv"],
                ).callPrice
                jul_prices.append(jul_p)
                aug_prices.append(aug_p)

            jul_t0 = mibian.BS(
                [p["nifty_jul_fut"], p["strike_price"], p["interest_rate"], p["short_days_t0"]],
                volatility=p["short_iv"],
            ).callPrice
            aug_t0 = mibian.BS(
                [p["nifty_aug_fut"], p["strike_price"], p["interest_rate"], p["long_days_t0"]],
                volatility=p["long_iv"],
            ).callPrice
            setup_cost = aug_t0 - jul_t0

            payoff = np.array(aug_prices) - np.array(jul_prices) - setup_cost
            df = pd.DataFrame(
                {
                    "nifty_price": sT,
                    "jul_call_price": jul_prices,
                    "aug_call_price": aug_prices,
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
            metrics.append(f"Max Profit: {max_row['payoff']:.2f} at {max_row['nifty_price']:.2f}")
            if first_neg is not None:
                metrics.append(f"First Negative: {first_neg['payoff']:.2f} at {first_neg['nifty_price']:.2f}")
            if first_loss is not None:
                metrics.append(
                    f"Starts Losing < -setup: {first_loss['payoff']:.2f} at {first_loss['nifty_price']:.2f}"
                )
            if len(breakevens) > 0:
                be_str = ", ".join([f"{row['nifty_price']:.2f}" for _, row in breakevens.iterrows()])
                metrics.append(f"Breakevens ~ {be_str}")

            result = {
                "seq": self.seq,
                "sT": sT,
                "jul_prices": jul_prices,
                "aug_prices": aug_prices,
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
        self.nifty_jul_fut = 5000.0
        self.nifty_aug_fut = 5000.0
        self.short_days_t0 = 30.0
        self.long_days_t0 = 60.0
        self.short_days_t1 = 0.001
        self.long_days_t1 = self.long_days_t0 - self.short_days_t1
        self.interest_rate = 0.0
        self.long_basis = 0.0
        self.short_iv = 20.0
        self.long_iv = 20.0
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

        self.short_iv_spin = QDoubleSpinBox()
        self.short_iv_spin.setRange(1.0, 200.0)
        self.short_iv_spin.setDecimals(2)
        self.short_iv_spin.setSingleStep(0.1)
        self.short_iv_spin.setValue(self.short_iv)
        controls_layout.addWidget(QLabel("short_IV (%)"))
        controls_layout.addWidget(self.short_iv_spin)

        self.long_iv_spin = QDoubleSpinBox()
        self.long_iv_spin.setRange(1.0, 200.0)
        self.long_iv_spin.setDecimals(2)
        self.long_iv_spin.setSingleStep(0.1)
        self.long_iv_spin.setValue(self.long_iv)
        controls_layout.addWidget(QLabel("long_IV (%)"))
        controls_layout.addWidget(self.long_iv_spin)

        self.strike_spin = QDoubleSpinBox()
        self.strike_spin.setRange(1.0, 100000.0)
        self.strike_spin.setDecimals(2)
        self.strike_spin.setSingleStep(1.0)
        self.strike_spin.setValue(self.strike_price)
        controls_layout.addWidget(QLabel("strike"))
        controls_layout.addWidget(self.strike_spin)

        self.jul_fut_spin = QDoubleSpinBox()
        self.jul_fut_spin.setRange(1.0, 100000.0)
        self.jul_fut_spin.setDecimals(2)
        self.jul_fut_spin.setSingleStep(1.0)
        self.jul_fut_spin.setValue(self.nifty_jul_fut)
        controls_layout.addWidget(QLabel("SPX spot"))
        controls_layout.addWidget(self.jul_fut_spin)

        self.aug_fut_spin = QDoubleSpinBox()
        self.aug_fut_spin.setRange(1.0, 100000.0)
        self.aug_fut_spin.setDecimals(2)
        self.aug_fut_spin.setSingleStep(1.0)
        self.aug_fut_spin.setValue(self.nifty_aug_fut)
        controls_layout.addWidget(QLabel("far_price"))
        controls_layout.addWidget(self.aug_fut_spin)

        self.short_days_spin = QDoubleSpinBox()
        self.short_days_spin.setRange(0.001, 365.0)
        self.short_days_spin.setDecimals(3)
        self.short_days_spin.setSingleStep(0.5)
        self.short_days_spin.setValue(self.short_days_t0)
        controls_layout.addWidget(QLabel("short_days"))
        controls_layout.addWidget(self.short_days_spin)

        self.long_days_spin = QDoubleSpinBox()
        self.long_days_spin.setRange(0.001, 365.0)
        self.long_days_spin.setDecimals(3)
        self.long_days_spin.setSingleStep(0.5)
        self.long_days_spin.setValue(self.long_days_t0)
        controls_layout.addWidget(QLabel("long_days"))
        controls_layout.addWidget(self.long_days_spin)

        self.rate_spin = QDoubleSpinBox()
        self.rate_spin.setRange(-100.0, 100.0)
        self.rate_spin.setDecimals(2)
        self.rate_spin.setSingleStep(0.1)
        self.rate_spin.setValue(self.interest_rate)
        controls_layout.addWidget(QLabel("rate (%)"))
        controls_layout.addWidget(self.rate_spin)

        self.long_basis_spin = QDoubleSpinBox()
        self.long_basis_spin.setRange(-1000.0, 1000.0)
        self.long_basis_spin.setDecimals(2)
        self.long_basis_spin.setSingleStep(1.0)
        self.long_basis_spin.setValue(self.long_basis)
        controls_layout.addWidget(QLabel("long_basis"))
        controls_layout.addWidget(self.long_basis_spin)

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

        self.short_iv_spin.valueChanged.connect(self._on_change)
        self.long_iv_spin.valueChanged.connect(self._on_change)
        self.strike_spin.valueChanged.connect(self._on_change)
        self.jul_fut_spin.valueChanged.connect(self._on_change)
        self.aug_fut_spin.valueChanged.connect(self._on_change)
        self.short_days_spin.valueChanged.connect(self._on_change)
        self.long_days_spin.valueChanged.connect(self._on_change)
        self.rate_spin.valueChanged.connect(self._on_change)
        self.long_basis_spin.valueChanged.connect(self._on_change)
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
            self.nifty_jul_fut = float(spx)
            self.nifty_aug_fut = float(spx)
            self.strike_price = float(round(spx / 5) * 5)
        if vix is not None and vix > 0:
            self.short_iv = float(vix)
            self.long_iv = float(vix)

    def _refresh_market(self):
        self._init_market_defaults()
        self.jul_fut_spin.setValue(self.nifty_jul_fut)
        self.aug_fut_spin.setValue(self.nifty_aug_fut)
        self.strike_spin.setValue(self.strike_price)
        self.short_iv_spin.setValue(self.short_iv)
        self.long_iv_spin.setValue(self.long_iv)
        self._schedule_compute()

    def _on_change(self):
        self.short_iv = self.short_iv_spin.value()
        self.long_iv = self.long_iv_spin.value()
        self.strike_price = self.strike_spin.value()
        self.nifty_jul_fut = self.jul_fut_spin.value()
        self.nifty_aug_fut = self.aug_fut_spin.value()
        self.short_days_t0 = self.short_days_spin.value()
        self.long_days_t0 = self.long_days_spin.value()
        self.short_days_t1 = 0.001
        self.long_days_t1 = max(self.long_days_t0 - self.short_days_t1, 0.001)
        self.interest_rate = self.rate_spin.value()
        self.long_basis = self.long_basis_spin.value()
        self._schedule_compute()

    def _reset(self):
        self.short_iv_spin.setValue(20.0)
        self.long_iv_spin.setValue(20.0)
        self.strike_spin.setValue(self.strike_price)
        self.jul_fut_spin.setValue(self.nifty_jul_fut)
        self.aug_fut_spin.setValue(self.nifty_aug_fut)
        self.short_days_spin.setValue(30.0)
        self.long_days_spin.setValue(60.0)
        self.rate_spin.setValue(0.0)
        self.long_basis_spin.setValue(0.0)

    def _save_png(self):
        self.figure.savefig("calendar_spread_interactive.png", dpi=300, bbox_inches="tight")

    def _export_csv(self):
        if hasattr(self, "df"):
            self.df.to_csv("calendar_spread_interactive_data.csv", index=False)

    def _compute_setup_cost(self):
        jul_t0 = mibian.BS(
            [self.nifty_jul_fut, self.strike_price, self.interest_rate, self.short_days_t0],
            volatility=self.short_iv,
        ).callPrice
        aug_t0 = mibian.BS(
            [self.nifty_aug_fut, self.strike_price, self.interest_rate, self.long_days_t0],
            volatility=self.long_iv,
        ).callPrice
        return aug_t0 - jul_t0

    def _schedule_compute(self):
        self._compute_seq += 1
        self._debounce.start()

    def _start_compute(self):
        params = {
            "short_iv": self.short_iv,
            "long_iv": self.long_iv,
            "strike_price": self.strike_price,
            "nifty_jul_fut": self.nifty_jul_fut,
            "nifty_aug_fut": self.nifty_aug_fut,
            "short_days_t0": self.short_days_t0,
            "long_days_t0": self.long_days_t0,
            "short_days_t1": self.short_days_t1,
            "long_days_t1": self.long_days_t1,
            "interest_rate": self.interest_rate,
            "long_basis": self.long_basis,
        }
        worker = _ComputeWorker(self._compute_seq, params)
        worker.signals.result.connect(self._handle_result)
        self.thread_pool.start(worker)

    def _handle_result(self, result):
        if result.get("seq") != self._compute_seq:
            return
        self.df = result["df"]
        self.metrics_label.setText(result["metrics_text"])
        self.figure.clear()
        ax1 = self.figure.add_subplot(2, 1, 1)
        ax1.axhline(y=0, color="black", linestyle="--", alpha=0.5)
        ax1.axhline(y=-result["setup_cost"], color="red", linestyle="--", alpha=0.7)
        ax1.plot(result["sT"], result["payoff"], linewidth=2, label="Calendar Payoff")
        ax1.set_ylabel("Payoff")
        ax1.set_xlabel("Nifty Price")
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        ax2 = self.figure.add_subplot(2, 1, 2)
        ax2.plot(result["sT"], result["aug_prices"], label="Long Call Value", linewidth=2)
        ax2.plot(result["sT"], result["jul_prices"], label="Short Call Value", linewidth=2)
        ax2.set_ylabel("Option Value")
        ax2.set_xlabel("Nifty Price")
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
