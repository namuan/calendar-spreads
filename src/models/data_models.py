"""
Data models for the SPY Spread Modeler application.

This module defines all dataclass structures used throughout the application
for representing spread parameters, market data, options data, and payoff curves.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

import numpy as np
from PyQt6.QtCore import QPoint, QRect


@dataclass
class SpreadParams:
    """Parameters defining a calendar or diagonal spread position.

    Attributes:
        near_dte: Days to expiry for the near dated (short) option
        near_strike: Strike price for the near dated option
        far_dte: Days to expiry for the far dated (long) option
        far_strike: Strike price for the far dated option
    """

    near_dte: int
    near_strike: float
    far_dte: int
    far_strike: float


@dataclass
class MarketData:
    """Current market data for SPY and VIX.

    Attributes:
        spy_price: Current price of SPY ETF
        vix_value: Current value of VIX volatility index
        timestamp: Time when the data was retrieved
    """

    spy_price: float
    vix_value: float
    timestamp: datetime


@dataclass
class OptionData:
    """Data for a single option contract.

    Attributes:
        strike: Strike price of the option
        expiry_date: Expiration date string (YYYY-MM-DD format)
        bid: Current bid price
        ask: Current ask price
        last: Last traded price
        implied_volatility: Implied volatility (as decimal, e.g., 0.20 for 20%)
        option_type: Type of option ('call' or 'put')
    """

    strike: float
    expiry_date: str
    bid: float
    ask: float
    last: float
    implied_volatility: float
    option_type: str


@dataclass
class OptionsData:
    """Container for near and far dated options data.

    Attributes:
        near_option: Option data for the near dated (short) leg
        far_option: Option data for the far dated (long) leg
    """

    near_option: OptionData
    far_option: OptionData


@dataclass
class PayoffCurve:
    """A single payoff curve representing profit/loss across price range.

    Attributes:
        spy_prices: Array of SPY prices for the x-axis
        profit_loss: Array of profit/loss values for the y-axis
        label: Descriptive label for the curve (e.g., "T0", "Near Expiry")
    """

    spy_prices: np.ndarray
    profit_loss: np.ndarray
    label: str


@dataclass
class PayoffData:
    """Complete payoff data for all time horizons.

    Attributes:
        t0_payoff: Payoff curve at trade inception (T0)
        near_expiry_payoff: Payoff curve at near dated option expiry
        midway_payoff: Payoff curve halfway to near expiry
        quarter_payoff: Payoff curve at 25% to near expiry
        three_quarters_payoff: Payoff curve at 75% to near expiry
        current_spy_price: Current SPY price for reference marker
    """

    t0_payoff: PayoffCurve
    near_expiry_payoff: PayoffCurve
    midway_payoff: PayoffCurve
    quarter_payoff: PayoffCurve
    three_quarters_payoff: PayoffCurve
    current_spy_price: float


class MarkerState(Enum):
    UNSELECTED = "unselected"
    NEAR_SELECTED = "near_selected"
    FAR_SELECTED = "far_selected"
    HOVER = "hover"


@dataclass
class DateMarker:
    date: datetime
    position: QPoint
    rect: QRect
    label: str
    dte: int
    state: MarkerState


@dataclass
class ExpirySelection:
    date: datetime
    date_string: str
    dte: int
    selection_type: str
