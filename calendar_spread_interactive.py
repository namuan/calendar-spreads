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
            near_vals = [
                mibian.BS(
                    [float(s), p["strike_price_near"], p["risk_free_rate_pct"], p["days_to_expiry_near_t1"]],
                    volatility=p["iv_near"],
                ).callPrice
                for s in underlying_prices
            ]
            far_vals = [
                mibian.BS(
                    [float(s + p["far_basis_adjustment"]), p["strike_price_far"], p["risk_free_rate_pct"], p["days_to_expiry_far_t1"]],
                    volatility=p["iv_far"],
                ).callPrice
                for s in underlying_prices
            ]

            near_t0 = mibian.BS(
                [p["underlying_spot_near"], p["strike_price_near"], p["risk_free_rate_pct"], p["days_to_expiry_near_t0"]],
                volatility=p["iv_near"],
            ).callPrice
            far_t0 = mibian.BS(
                [p["underlying_spot_far"], p["strike_price_far"], p["risk_free_rate_pct"], p["days_to_expiry_far_t0"]],
                volatility=p["iv_far"],
            ).callPrice
            setup_cost = far_t0 - near_t0

            payoff = np.array(far_vals) - np.array(near_vals) - setup_cost
            df = pd.DataFrame(
                {
                    "underlying_price": underlying_prices,
                    "payoff": payoff,
                }
            )

            idx_max = int(np.argmax(payoff))
            max_payoff = float(payoff[idx_max])
            max_price = float(underlying_prices[idx_max])
            neg_idx = np.where(payoff < 0)[0]
            first_neg = int(neg_idx[0]) if neg_idx.size > 0 else None
            loss_idx = np.where(payoff < -setup_cost)[0]
            first_loss = int(loss_idx[0]) if loss_idx.size > 0 else None
            be_mask = np.abs(payoff) < 1.0
            be_prices = underlying_prices[be_mask]

            metrics = []
            metrics.append(f"Setup Cost: {setup_cost:.2f}")
            metrics.append(f"Max Profit: {max_payoff:.2f} at {max_price:.2f}")
            if first_neg is not None:
                metrics.append(
                    f"First Negative: {payoff[first_neg]:.2f} at {underlying_prices[first_neg]:.2f}"
                )
            if first_loss is not None:
                metrics.append(
                    f"Starts Losing < -setup: {payoff[first_loss]:.2f} at {underlying_prices[first_loss]:.2f}"
                )
            if be_prices.size > 0:
                be_str = ", ".join([f"{float(x):.2f}" for x in be_prices])
                metrics.append(f"Breakevens ~ {be_str}")

            def _breakevens(xs, ys):
                xs = np.asarray(xs, dtype=float)
                ys = np.asarray(ys, dtype=float)
                out = []
                for i in range(1, len(xs)):
                    y0 = ys[i - 1]
                    y1 = ys[i]
                    if y0 == 0:
                        out.append(float(xs[i - 1]))
                    elif y1 == 0:
                        out.append(float(xs[i]))
                    elif (y0 > 0 and y1 < 0) or (y0 < 0 and y1 > 0):
                        x0 = xs[i - 1]
                        x1 = xs[i]
                        xb = x0 + (0 - y0) * (x1 - x0) / (y1 - y0)
                        out.append(float(xb))
                if not out:
                    return []
                uniq = []
                for v in sorted(out):
                    if not uniq or abs(v - uniq[-1]) > 1e-6:
                        uniq.append(v)
                return uniq

            result = {
                "seq": self.seq,
                "underlying_prices": underlying_prices,
                "setup_cost": setup_cost,
                "payoff": payoff,
                "df": df,
                "metrics_text": " | ".join(metrics),
            }

            spot_up_near = float(p["underlying_spot_near"] * 1.01)
            spot_up_far = float(p["underlying_spot_far"] * 1.01)
            spot_down_near = float(p["underlying_spot_near"] * 0.99)
            spot_down_far = float(p["underlying_spot_far"] * 0.99)

            ivn_up = max(float(p["iv_near"] - 3.0), 1.0)
            ivf_up = max(float(p["iv_far"] - 3.0), 1.0)
            ivn_down = float(p["iv_near"] + 3.0)
            ivf_down = float(p["iv_far"] + 3.0)

            up_prices = np.arange(0.92 * spot_up_near, 1.1 * spot_up_far, 1.0)
            down_prices = np.arange(0.92 * spot_down_near, 1.1 * spot_down_far, 1.0)

            near_vals_up = [
                mibian.BS(
                    [float(s), p["strike_price_near"], p["risk_free_rate_pct"], p["days_to_expiry_near_t1"]],
                    volatility=ivn_up,
                ).callPrice
                for s in up_prices
            ]
            far_vals_up = [
                mibian.BS(
                    [float(s + p["far_basis_adjustment"]), p["strike_price_far"], p["risk_free_rate_pct"], p["days_to_expiry_far_t1"]],
                    volatility=ivf_up,
                ).callPrice
                for s in up_prices
            ]

            near_vals_down = [
                mibian.BS(
                    [float(s), p["strike_price_near"], p["risk_free_rate_pct"], p["days_to_expiry_near_t1"]],
                    volatility=ivn_down,
                ).callPrice
                for s in down_prices
            ]
            far_vals_down = [
                mibian.BS(
                    [float(s + p["far_basis_adjustment"]), p["strike_price_far"], p["risk_free_rate_pct"], p["days_to_expiry_far_t1"]],
                    volatility=ivf_down,
                ).callPrice
                for s in down_prices
            ]

            payoff_up = np.array(far_vals_up) - np.array(near_vals_up) - setup_cost
            payoff_down = np.array(far_vals_down) - np.array(near_vals_down) - setup_cost

            result["scenario_up_prices"] = up_prices
            result["scenario_up_payoff"] = payoff_up
            result["scenario_up_spot"] = spot_up_near
            result["scenario_down_prices"] = down_prices
            result["scenario_down_payoff"] = payoff_down
            result["scenario_down_spot"] = spot_down_near
            result["be_prices_baseline"] = _breakevens(underlying_prices, payoff)
            result["be_prices_up"] = _breakevens(up_prices, payoff_up)
            result["be_prices_down"] = _breakevens(down_prices, payoff_down)
            self.signals.result.emit(result)
        except Exception as e:
            self.signals.error.emit(str(e))


class CalendarSpreadInteractive(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calendar Spread Interactive")
        self.strike_price = 5000.0
        self.strike_price_near = self.strike_price
        self.strike_price_far = self.strike_price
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
        controls_layout_v = QVBoxLayout()
        controls_row1 = QHBoxLayout()
        controls_row2 = QHBoxLayout()

        self.near_iv_spin = QDoubleSpinBox()
        self.near_iv_spin.setRange(1.0, 200.0)
        self.near_iv_spin.setDecimals(2)
        self.near_iv_spin.setSingleStep(0.1)
        self.near_iv_spin.setValue(self.iv_near)
        controls_row1.addWidget(QLabel("Near Month IV (%)"))
        controls_row1.addWidget(self.near_iv_spin)

        self.far_iv_spin = QDoubleSpinBox()
        self.far_iv_spin.setRange(1.0, 200.0)
        self.far_iv_spin.setDecimals(2)
        self.far_iv_spin.setSingleStep(0.1)
        self.far_iv_spin.setValue(self.iv_far)
        controls_row1.addWidget(QLabel("Far Month IV (%)"))
        controls_row1.addWidget(self.far_iv_spin)

        self.strike_near_spin = QDoubleSpinBox()
        self.strike_near_spin.setRange(1.0, 100000.0)
        self.strike_near_spin.setDecimals(2)
        self.strike_near_spin.setSingleStep(1.0)
        self.strike_near_spin.setValue(self.strike_price_near)
        controls_row2.addWidget(QLabel("Near Month Strike"))
        controls_row2.addWidget(self.strike_near_spin)

        self.strike_far_spin = QDoubleSpinBox()
        self.strike_far_spin.setRange(1.0, 100000.0)
        self.strike_far_spin.setDecimals(2)
        self.strike_far_spin.setSingleStep(1.0)
        self.strike_far_spin.setValue(self.strike_price_far)
        controls_row2.addWidget(QLabel("Far Month Strike"))
        controls_row2.addWidget(self.strike_far_spin)

        self.spot_near_label = QLabel(f"{self.underlying_spot_near:.2f}")
        controls_row2.addWidget(QLabel("Underlying Price (SPX)"))
        controls_row2.addWidget(self.spot_near_label)

        

        self.near_days_spin = QDoubleSpinBox()
        self.near_days_spin.setRange(0.001, 365.0)
        self.near_days_spin.setDecimals(3)
        self.near_days_spin.setSingleStep(0.5)
        self.near_days_spin.setValue(self.days_to_expiry_near_t0)
        controls_row1.addWidget(QLabel("Near Month Days"))
        controls_row1.addWidget(self.near_days_spin)

        self.far_days_spin = QDoubleSpinBox()
        self.far_days_spin.setRange(0.001, 365.0)
        self.far_days_spin.setDecimals(3)
        self.far_days_spin.setSingleStep(0.5)
        self.far_days_spin.setValue(self.days_to_expiry_far_t0)
        controls_row1.addWidget(QLabel("Far Month Days"))
        controls_row1.addWidget(self.far_days_spin)

        self.rate_spin = QDoubleSpinBox()
        self.rate_spin.setRange(-100.0, 100.0)
        self.rate_spin.setDecimals(2)
        self.rate_spin.setSingleStep(0.1)
        self.rate_spin.setValue(self.risk_free_rate_pct)
        controls_row1.addWidget(QLabel("Risk-free Rate (%)"))
        controls_row1.addWidget(self.rate_spin)

        self.far_basis_spin = QDoubleSpinBox()
        self.far_basis_spin.setRange(-1000.0, 1000.0)
        self.far_basis_spin.setDecimals(2)
        self.far_basis_spin.setSingleStep(1.0)
        self.far_basis_spin.setValue(self.far_basis_adjustment)
        controls_row1.addWidget(QLabel("Far Month Basis"))
        controls_row1.addWidget(self.far_basis_spin)

        self.refresh_btn = QPushButton("Refresh SPX/VIX")
        controls_row1.addWidget(self.refresh_btn)

        self.reset_btn = QPushButton("Reset")
        controls_row1.addWidget(self.reset_btn)

        controls_layout_v.addLayout(controls_row1)
        controls_layout_v.addLayout(controls_row2)
        controls.setLayout(controls_layout_v)
        layout.addWidget(controls)
        layout.addWidget(self.canvas)
        layout.addWidget(self.metrics_label)
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.near_iv_spin.valueChanged.connect(self._on_change)
        self.far_iv_spin.valueChanged.connect(self._on_change)
        self.strike_near_spin.valueChanged.connect(self._on_change)
        self.strike_far_spin.valueChanged.connect(self._on_change)
        
        self.near_days_spin.valueChanged.connect(self._on_change)
        self.far_days_spin.valueChanged.connect(self._on_change)
        self.rate_spin.valueChanged.connect(self._on_change)
        self.far_basis_spin.valueChanged.connect(self._on_change)
        self.refresh_btn.clicked.connect(self._refresh_market)
        self.reset_btn.clicked.connect(self._reset)
        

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
            self.strike_price_near = self.strike_price
            self.strike_price_far = self.strike_price
        if vix is not None and vix > 0:
            self.iv_near = float(vix)
            self.iv_far = float(vix)

    def _refresh_market(self):
        self._init_market_defaults()
        self.spot_near_label.setText(f"{self.underlying_spot_near:.2f}")
        self.strike_near_spin.setValue(self.strike_price_near)
        self.strike_far_spin.setValue(self.strike_price_far)
        self.near_iv_spin.setValue(self.iv_near)
        self.far_iv_spin.setValue(self.iv_far)
        self._schedule_compute()

    def _on_change(self):
        self.iv_near = self.near_iv_spin.value()
        self.iv_far = self.far_iv_spin.value()
        self.strike_price_near = self.strike_near_spin.value()
        self.strike_price_far = self.strike_far_spin.value()
        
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
        self.strike_near_spin.setValue(self.strike_price_near)
        self.strike_far_spin.setValue(self.strike_price_far)
        self.spot_near_label.setText(f"{self.underlying_spot_near:.2f}")
        self.underlying_spot_far = self.underlying_spot_near
        self.near_days_spin.setValue(30.0)
        self.far_days_spin.setValue(60.0)
        self.rate_spin.setValue(0.0)
        self.far_basis_spin.setValue(0.0)

    

    def _compute_setup_cost(self):
        near_t0 = mibian.BS(
            [self.underlying_spot_near, self.strike_price_near, self.risk_free_rate_pct, self.days_to_expiry_near_t0],
            volatility=self.iv_near,
        ).callPrice
        far_t0 = mibian.BS(
            [self.underlying_spot_far, self.strike_price_far, self.risk_free_rate_pct, self.days_to_expiry_far_t0],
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
            "strike_price_near": self.strike_price_near,
            "strike_price_far": self.strike_price_far,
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
        ax1 = self.figure.add_subplot(3, 1, 1)
        ax1.axhline(y=0, color="black", linestyle="--", alpha=0.5)
        ax1.axhline(y=-result["setup_cost"], color="red", linestyle="--", alpha=0.7)
        ax1.plot(result["underlying_prices"], result["payoff"], linewidth=2, label="Calendar Payoff")
        ax1.axvline(x=self.underlying_spot_near, color="blue", linestyle=":", alpha=0.7, label="Spot")
        ax1.axvline(x=self.strike_price_near, color="green", linestyle="--", alpha=0.6, label="Near Strike")
        ax1.axvline(x=self.strike_price_far, color="purple", linestyle="--", alpha=0.6, label="Far Strike")
        ax1.set_title("Baseline")
        ax1.set_ylabel("Payoff")
        ax1.set_xlabel("Underlying Price")
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        ymin1, ymax1 = ax1.get_ylim()
        rng1 = ymax1 - ymin1
        ytext1 = 0 + 0.06 * rng1
        for bp in result.get("be_prices_baseline", []):
            ax1.axvline(x=bp, color="#ff9800", linestyle=":", alpha=0.7)
            ax1.scatter([bp], [0], color="#ff9800", s=25, zorder=5)
            ax1.annotate(f"{bp:.2f}", xy=(bp, 0), xytext=(bp, ytext1), ha="center", va="bottom", bbox=dict(boxstyle="square,pad=0.2", fc="#fff6cc", ec="#c8a600", lw=0.8))

        ax2 = self.figure.add_subplot(3, 1, 2)
        ax2.axhline(y=0, color="black", linestyle="--", alpha=0.5)
        ax2.axhline(y=-result["setup_cost"], color="red", linestyle="--", alpha=0.7)
        ax2.plot(result.get("scenario_up_prices", []), result.get("scenario_up_payoff", []), linewidth=2, label="Calendar Payoff")
        ax2.axvline(x=result.get("scenario_up_spot", self.underlying_spot_near), color="blue", linestyle=":", alpha=0.7, label="Spot")
        ax2.axvline(x=self.strike_price_near, color="green", linestyle="--", alpha=0.6, label="Near Strike")
        ax2.axvline(x=self.strike_price_far, color="purple", linestyle="--", alpha=0.6, label="Far Strike")
        ax2.set_title("Up 1% | VIX -3% (near & far)")
        ax2.set_ylabel("Payoff")
        ax2.set_xlabel("Underlying Price")
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        ymin2, ymax2 = ax2.get_ylim()
        rng2 = ymax2 - ymin2
        ytext2 = 0 + 0.06 * rng2
        for bp in result.get("be_prices_up", []):
            ax2.axvline(x=bp, color="#ff9800", linestyle=":", alpha=0.7)
            ax2.scatter([bp], [0], color="#ff9800", s=25, zorder=5)
            ax2.annotate(f"{bp:.2f}", xy=(bp, 0), xytext=(bp, ytext2), ha="center", va="bottom", bbox=dict(boxstyle="square,pad=0.2", fc="#fff6cc", ec="#c8a600", lw=0.8))

        ax3 = self.figure.add_subplot(3, 1, 3)
        ax3.axhline(y=0, color="black", linestyle="--", alpha=0.5)
        ax3.axhline(y=-result["setup_cost"], color="red", linestyle="--", alpha=0.7)
        ax3.plot(result.get("scenario_down_prices", []), result.get("scenario_down_payoff", []), linewidth=2, label="Calendar Payoff")
        ax3.axvline(x=result.get("scenario_down_spot", self.underlying_spot_near), color="blue", linestyle=":", alpha=0.7, label="Spot")
        ax3.axvline(x=self.strike_price_near, color="green", linestyle="--", alpha=0.6, label="Near Strike")
        ax3.axvline(x=self.strike_price_far, color="purple", linestyle="--", alpha=0.6, label="Far Strike")
        ax3.set_title("Down 1% | VIX +3% (near & far)")
        ax3.set_ylabel("Payoff")
        ax3.set_xlabel("Underlying Price")
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        ymin3, ymax3 = ax3.get_ylim()
        rng3 = ymax3 - ymin3
        ytext3 = 0 + 0.06 * rng3
        for bp in result.get("be_prices_down", []):
            ax3.axvline(x=bp, color="#ff9800", linestyle=":", alpha=0.7)
            ax3.scatter([bp], [0], color="#ff9800", s=25, zorder=5)
            ax3.annotate(f"{bp:.2f}", xy=(bp, 0), xytext=(bp, ytext3), ha="center", va="bottom", bbox=dict(boxstyle="square,pad=0.2", fc="#fff6cc", ec="#c8a600", lw=0.8))
        self.figure.tight_layout()
        self.canvas.draw_idle()


def main():
    app = QApplication(sys.argv)
    w = CalendarSpreadInteractive()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
