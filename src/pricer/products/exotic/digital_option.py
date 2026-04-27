"""European digital (binary) option, Black-Scholes closed form.

* Cash-or-nothing call:  pays Q if S_T > K, else 0
* Cash-or-nothing put:   pays Q if S_T < K, else 0
* Asset-or-nothing call: pays S_T if S_T > K, else 0
* Asset-or-nothing put:  pays S_T if S_T < K, else 0
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.stats import norm

from ..base import MarketData, Product


@dataclass
class DigitalOption(Product):
    strike: float
    maturity: float
    option_type: str = "call"      # "call" | "put"
    cash_payoff: float = 1.0
    style: str = "cash"            # "cash" | "asset"

    def price(self, market: MarketData) -> float:
        S, K, T = market.spot, self.strike, self.maturity
        r, q, sigma = market.risk_free_rate, market.dividend_yield, market.volatility
        d1 = (math.log(S / K) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        sign = 1 if self.option_type == "call" else -1
        if self.style == "cash":
            return self.cash_payoff * math.exp(-r * T) * norm.cdf(sign * d2)
        return S * math.exp(-q * T) * norm.cdf(sign * d1)
