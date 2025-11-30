from __future__ import annotations

from typing import TYPE_CHECKING, Literal, cast

import numpy as np

from src.models.data_models import (
    PayoffCurve,
    PayoffData,
)
from src.pricing.pricing_model import OptionPricingInput


class PricingError(RuntimeError):
    pass


if TYPE_CHECKING:
    from src.models.data_models import MarketData, OptionsData, SpreadParams
    from src.pricing.pricing_engine import OptionsPricingEngine


def _mid_price(bid: float, ask: float) -> float:
    return (float(bid) + float(ask)) * 0.5


def _intrinsic(spot: float, strike: float, option_type: str) -> float:
    if option_type == "call":
        return max(spot - strike, 0.0)
    if option_type == "put":
        return max(strike - spot, 0.0)
    raise ValueError("option_type must be 'call' or 'put'")


def calculate_payoff_at_t0(options: OptionsData) -> float:
    near_mid = _mid_price(options.near_option.bid, options.near_option.ask)
    far_mid = _mid_price(options.far_option.bid, options.far_option.ask)
    net_debit = far_mid - near_mid
    return -net_debit


def calculate_payoff_at_near_expiry(
    spy_prices: np.ndarray,
    params: SpreadParams,
    options: OptionsData,
    engine: OptionsPricingEngine,
    *,
    risk_free_rate: float = 0.0,
) -> np.ndarray:
    try:
        tau_years = max((params.far_dte - params.near_dte) / 365.0, 0.0)

        far_vol = float(options.far_option.implied_volatility)
        far_type = options.far_option.option_type
        far_strike = float(options.far_option.strike)

        near_type = options.near_option.option_type
        near_strike = float(options.near_option.strike)

        net_debit = _mid_price(
            options.far_option.bid, options.far_option.ask
        ) - _mid_price(options.near_option.bid, options.near_option.ask)

        pl = np.empty_like(spy_prices, dtype=float)
        spy_list: list[float] = cast("list[float]", spy_prices.astype(float).tolist())
        far_type_lit = cast("Literal['call','put']", far_type)
        for i, s in enumerate(spy_list):
            far_inputs = OptionPricingInput(
                spot_price=s,
                strike=far_strike,
                time_to_maturity=tau_years,
                risk_free_rate=float(risk_free_rate),
                volatility=far_vol,
                option_type=far_type_lit,
            )
            far_val = engine.calculate_option_price(far_inputs)
            near_intr = _intrinsic(s, near_strike, near_type)
            pl[i] = far_val - near_intr - net_debit

        return pl
    except Exception as exc:
        raise PricingError("Failed to compute near-expiry payoff") from exc


def calculate_payoff_at_intermediate_time(
    spy_prices: np.ndarray,
    params: SpreadParams,
    options: OptionsData,
    engine: OptionsPricingEngine,
    *,
    risk_free_rate: float = 0.0,
) -> np.ndarray:
    try:
        t = float(params.near_dte) * 0.5
        t = max(min(t, float(params.near_dte)), 0.0)

        far_tau_years = max((float(params.far_dte) - t) / 365.0, 0.0)
        near_tau_years = max((float(params.near_dte) - t) / 365.0, 0.0)

        far_vol = float(options.far_option.implied_volatility)
        near_vol = float(options.near_option.implied_volatility)
        far_type = options.far_option.option_type
        near_type = options.near_option.option_type
        far_strike = float(options.far_option.strike)
        near_strike = float(options.near_option.strike)

        net_debit = _mid_price(
            options.far_option.bid, options.far_option.ask
        ) - _mid_price(options.near_option.bid, options.near_option.ask)

        pl = np.empty_like(spy_prices, dtype=float)
        spy_list: list[float] = cast("list[float]", spy_prices.astype(float).tolist())
        for i, s in enumerate(spy_list):
            pl[i] = (
                engine.calculate_option_price(
                    OptionPricingInput(
                        spot_price=s,
                        strike=far_strike,
                        time_to_maturity=far_tau_years,
                        risk_free_rate=float(risk_free_rate),
                        volatility=far_vol,
                        option_type=cast("Literal['call','put']", far_type),
                    )
                )
                - engine.calculate_option_price(
                    OptionPricingInput(
                        spot_price=s,
                        strike=near_strike,
                        time_to_maturity=near_tau_years,
                        risk_free_rate=float(risk_free_rate),
                        volatility=near_vol,
                        option_type=cast("Literal['call','put']", near_type),
                    )
                )
                - net_debit
            )

        return pl
    except Exception as exc:
        raise PricingError("Failed to compute intermediate-time payoff") from exc


def generate_payoff_data(
    market: MarketData,
    params: SpreadParams,
    options: OptionsData,
    engine: OptionsPricingEngine,
    *,
    risk_free_rate: float = 0.0,
) -> PayoffData:
    center = float(market.spy_price)
    band_pct = 0.2
    num_points = 201
    lo = max(center * (1.0 - band_pct), 0.01)
    hi = center * (1.0 + band_pct)
    spy_prices = np.linspace(lo, hi, num_points, dtype=float)

    t0_const = calculate_payoff_at_t0(options)
    t0_curve = PayoffCurve(
        spy_prices=spy_prices,
        profit_loss=np.full_like(spy_prices, t0_const, dtype=float),
        label="T0",
    )

    near_curve_vals = calculate_payoff_at_near_expiry(
        spy_prices, params, options, engine, risk_free_rate=risk_free_rate
    )
    near_curve = PayoffCurve(
        spy_prices=spy_prices,
        profit_loss=near_curve_vals,
        label="Near Expiry",
    )

    mid_curve_vals = calculate_payoff_at_intermediate_time(
        spy_prices,
        params,
        options,
        engine,
        risk_free_rate=risk_free_rate,
    )
    mid_curve = PayoffCurve(
        spy_prices=spy_prices,
        profit_loss=mid_curve_vals,
        label="Midway",
    )

    def _compute_fraction(f: float) -> np.ndarray:
        t = float(params.near_dte) * f
        far_tau_years = max((float(params.far_dte) - t) / 365.0, 0.0)
        near_tau_years = max((float(params.near_dte) - t) / 365.0, 0.0)
        far_vol = float(options.far_option.implied_volatility)
        near_vol = float(options.near_option.implied_volatility)
        far_type = options.far_option.option_type
        near_type = options.near_option.option_type
        far_strike = float(options.far_option.strike)
        near_strike = float(options.near_option.strike)
        net_debit = _mid_price(
            options.far_option.bid, options.far_option.ask
        ) - _mid_price(options.near_option.bid, options.near_option.ask)
        pl = np.empty_like(spy_prices, dtype=float)
        spy_list: list[float] = spy_prices.astype(float).tolist()  # type: ignore[assignment]
        for i, s in enumerate(spy_list):
            far_price = engine.calculate_option_price(
                OptionPricingInput(
                    spot_price=float(s),
                    strike=far_strike,
                    time_to_maturity=far_tau_years,
                    risk_free_rate=float(risk_free_rate),
                    volatility=far_vol,
                    option_type=far_type,  # type: ignore[arg-type]
                )
            )
            near_price = engine.calculate_option_price(
                OptionPricingInput(
                    spot_price=float(s),
                    strike=near_strike,
                    time_to_maturity=near_tau_years,
                    risk_free_rate=float(risk_free_rate),
                    volatility=near_vol,
                    option_type=near_type,  # type: ignore[arg-type]
                )
            )
            pl[i] = far_price - near_price - net_debit
        return pl

    q25_curve = PayoffCurve(
        spy_prices=spy_prices,
        profit_loss=_compute_fraction(0.25),
        label="25%",
    )
    q75_curve = PayoffCurve(
        spy_prices=spy_prices,
        profit_loss=_compute_fraction(0.75),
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


__all__ = [
    "PricingError",
    "calculate_payoff_at_intermediate_time",
    "calculate_payoff_at_near_expiry",
    "calculate_payoff_at_t0",
    "generate_payoff_data",
]
