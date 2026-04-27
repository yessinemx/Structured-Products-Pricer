"""Reverse convertible: short put + coupon bond.

Payoff at T = N * (1 + c*T) - max(N - N*S_T/K, 0)
            = ZCB-like coupon bond minus N/K times a vanilla put.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..base import MarketData, Product
from ..elementary.vanilla_option import VanillaOption


@dataclass
class ReverseConvertible(Product):
    notional: float
    strike: float
    coupon_rate: float
    maturity: float

    def price(self, market: MarketData) -> float:
        N, K, c, T = self.notional, self.strike, self.coupon_rate, self.maturity
        bond = N * (1 + c * T) * math.exp(-market.risk_free_rate * T)
        put = VanillaOption(K, T, "put").price(market)
        return bond - (N / K) * put
