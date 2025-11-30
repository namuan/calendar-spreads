from __future__ import annotations

import importlib
from math import exp, log, sqrt
from typing import TYPE_CHECKING, Protocol, cast, override

from src.pricing.pricing_model import PricingModel

if TYPE_CHECKING:
    from src.pricing.pricing_model import OptionPricingInput


class _Norm(Protocol):
    def cdf(self, x: float) -> float: ...


_stats = importlib.import_module("scipy.stats")
_norm = cast("_Norm", _stats.norm)


class BlackScholesPricingModel(PricingModel):
    @override
    def get_model_name(self) -> str:
        return "Black-Scholes"

    @override
    def calculate_option_price(self, inputs: OptionPricingInput) -> float:
        spot = inputs.spot_price
        strike = inputs.strike
        tau = inputs.time_to_maturity
        r = inputs.risk_free_rate
        sigma = inputs.volatility

        if tau <= 0.0 or sigma <= 0.0:
            disc_strike = strike * exp(-r * max(tau, 0.0))
            if inputs.option_type == "call":
                return max(spot - disc_strike, 0.0)
            return max(disc_strike - spot, 0.0)

        vol_sqrt_t = sigma * sqrt(tau)
        d1 = (log(spot / strike) + (r + 0.5 * sigma * sigma) * tau) / vol_sqrt_t
        d2 = d1 - vol_sqrt_t
        disc = exp(-r * tau)

        if inputs.option_type == "call":
            return spot * _norm.cdf(d1) - strike * disc * _norm.cdf(d2)
        return strike * disc * _norm.cdf(-d2) - spot * _norm.cdf(-d1)


__all__ = ["BlackScholesPricingModel"]
