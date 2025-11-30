from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from src.models.data_models import PayoffCurve, PayoffData
from src.pricing.payoff_calculator import (
    calculate_payoff_at_near_expiry,
    calculate_payoff_at_t0,
)

if TYPE_CHECKING:
    from src.models.data_models import MarketData, OptionsData, SpreadParams
    from src.pricing.pricing_engine import OptionsPricingEngine


class SpreadCalculator:
    """Orchestrates payoff computations for SPY calendar/diagonal spreads.

    Depends on an options pricing engine to value the far-dated option and
    coordinates building both T0 and near-expiry payoff curves.
    """

    def __init__(self, engine: OptionsPricingEngine) -> None:
        super().__init__()
        self._engine = engine

    @staticmethod
    def generate_price_range(
        center: float, band_pct: float = 0.2, num_points: int = 201
    ) -> np.ndarray:
        """Generate SPY price range centered at `center`.

        Returns an array spanning ±`band_pct` around `center` with `num_points`
        samples. The lower bound is clamped to a small positive value.
        """
        lo = max(center * (1.0 - band_pct), 0.01)
        hi = center * (1.0 + band_pct)
        return np.linspace(lo, hi, num_points, dtype=float)

    def calculate_all_payoffs(
        self,
        market: MarketData,
        params: SpreadParams,
        options: OptionsData,
        *,
        risk_free_rate: float = 0.0,
    ) -> PayoffData:
        """Compute T0 and near-expiry payoff curves and return `PayoffData`.

        Coordinates the constant T0 payoff with the priced far-dated leg at
        near expiry using the injected pricing engine.
        """
        center = float(market.spy_price)
        spy_prices = self.generate_price_range(center)

        t0_const = calculate_payoff_at_t0(options)
        t0_curve = PayoffCurve(
            spy_prices=spy_prices,
            profit_loss=np.full_like(spy_prices, t0_const, dtype=float),
            label="T0",
        )

        near_vals = calculate_payoff_at_near_expiry(
            spy_prices,
            params,
            options,
            self._engine,
            risk_free_rate=risk_free_rate,
        )
        near_curve = PayoffCurve(
            spy_prices=spy_prices,
            profit_loss=near_vals,
            label="Near Expiry",
        )

        return PayoffData(
            t0_payoff=t0_curve,
            near_expiry_payoff=near_curve,
            current_spy_price=center,
        )


__all__ = ["SpreadCalculator"]
