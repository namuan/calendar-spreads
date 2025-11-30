from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.pricing.pricing_model import OptionPricingInput, PricingModel


class OptionsPricingEngine:
    def __init__(self, model: PricingModel) -> None:
        super().__init__()
        self._model = model

    def set_pricing_model(self, model: PricingModel) -> None:
        self._model = model

    def calculate_option_price(self, inputs: OptionPricingInput) -> float:
        return self._model.calculate_option_price(inputs)


__all__ = ["OptionsPricingEngine"]
