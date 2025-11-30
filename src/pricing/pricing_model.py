from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class OptionPricingInput:
    spot_price: float
    strike: float
    time_to_maturity: float
    risk_free_rate: float
    volatility: float
    option_type: Literal["call", "put"]


class PricingModel(ABC):
    @abstractmethod
    def get_model_name(self) -> str: ...

    @abstractmethod
    def calculate_option_price(self, inputs: OptionPricingInput) -> float: ...


__all__ = ["OptionPricingInput", "PricingModel"]
