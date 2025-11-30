from __future__ import annotations

from typing import TYPE_CHECKING, Literal, cast

import numpy as np

from src.models.data_models import PayoffCurve, PayoffData
from src.pricing.payoff_calculator import (
    calculate_payoff_at_intermediate_time,
    calculate_payoff_at_near_expiry,
    calculate_payoff_at_t0,
)
from src.pricing.pricing_model import OptionPricingInput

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
        """Compute T0, midway, and near-expiry payoff curves and return `PayoffData`.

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

        mid_vals = calculate_payoff_at_intermediate_time(
            spy_prices,
            params,
            options,
            self._engine,
            risk_free_rate=risk_free_rate,
        )
        mid_curve = PayoffCurve(
            spy_prices=spy_prices,
            profit_loss=mid_vals,
            label="Midway",
        )

        def _compute_fraction(f: float) -> np.ndarray:
            t = float(params.near_dte) * f
            far_tau_years = max((float(params.far_dte) - t) / 365.0, 0.0)
            near_tau_years = max((float(params.near_dte) - t) / 365.0, 0.0)
            far_vol = float(options.far_option.implied_volatility)
            near_vol = float(options.near_option.implied_volatility)
            far_strike = float(options.far_option.strike)
            near_strike = float(options.near_option.strike)
            net_debit = (
                float(options.far_option.bid) + float(options.far_option.ask)
            ) * 0.5 - (
                float(options.near_option.bid) + float(options.near_option.ask)
            ) * 0.5
            pl = np.empty_like(spy_prices, dtype=float)
            spy_list: list[float] = spy_prices.astype(float).tolist()  # type: ignore[assignment]
            far_type_lit = cast("Literal['call','put']", options.far_option.option_type)
            near_type_lit = cast(
                "Literal['call','put']", options.near_option.option_type
            )
            for i, s in enumerate(spy_list):
                pl[i] = (
                    self._engine.calculate_option_price(
                        OptionPricingInput(
                            spot_price=float(s),
                            strike=far_strike,
                            time_to_maturity=far_tau_years,
                            risk_free_rate=float(risk_free_rate),
                            volatility=far_vol,
                            option_type=far_type_lit,
                        )
                    )
                    - self._engine.calculate_option_price(
                        OptionPricingInput(
                            spot_price=float(s),
                            strike=near_strike,
                            time_to_maturity=near_tau_years,
                            risk_free_rate=float(risk_free_rate),
                            volatility=near_vol,
                            option_type=near_type_lit,
                        )
                    )
                    - net_debit
                )
            return pl

        q25_vals = _compute_fraction(0.25)
        q75_vals = _compute_fraction(0.75)
        q25_curve = PayoffCurve(
            spy_prices=spy_prices,
            profit_loss=q25_vals,
            label="25%",
        )
        q75_curve = PayoffCurve(
            spy_prices=spy_prices,
            profit_loss=q75_vals,
            label="75%",
        )

        return PayoffData(
            t0_payoff=t0_curve,
            near_expiry_payoff=near_curve,
            midway_payoff=mid_curve,
            quarter_payoff=q25_curve,
            three_quarters_payoff=q75_curve,
            current_spy_price=center,
        )


__all__ = ["SpreadCalculator"]
