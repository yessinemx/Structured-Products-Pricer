"""Capital protected note (long ZCB + participation in a vanilla call).

Payoff at T = N * max(protection, 1 + participation * (S_T/K - 1))
            = ZCB(N * protection) + (participation * N / K) * Call(K).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..base import MarketData, Product
from ..elementary.vanilla_option import VanillaOption


@dataclass
class CapitalProtectedNote(Product):
    notional: float
    strike: float
    maturity: float
    protection: float = 1.0       # 1.0 = 100% capital guaranteed at T
    participation: float = 0.5    # participation in upside
    cap: float | None = None      # optional cap on participation

    def price(self, market: MarketData) -> float:
        N, K, T = self.notional, self.strike, self.maturity
        zcb = N * self.protection * math.exp(-market.risk_free_rate * T)
        long_call = VanillaOption(K, T, "call").price(market)
        value = zcb + self.participation * (N / K) * long_call
        if self.cap is not None:
            short_call = VanillaOption(K * (1 + self.cap), T, "call").price(market)
            value -= self.participation * (N / K) * short_call
        return value
