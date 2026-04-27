"""European swaption priced with the Black-76 model on the par swap rate.

Payer swaption: option to enter a payer swap (pay fixed K, receive floating).
Receiver swaption: opposite side. Premium expressed in currency units.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.stats import norm

from ..base import MarketData, Product


@dataclass
class Swaption(Product):
    notional: float
    fixed_rate: float            # strike rate K
    option_maturity: float       # T_o (years)
    swap_tenor: float            # length of the underlying swap
    frequency: int = 2           # payments / year on the swap
    vol: float = 0.20            # Black vol of the forward swap rate
    payer: bool = True

    def _annuity_and_par(self, market: MarketData) -> tuple[float, float]:
        dt = 1 / self.frequency
        n = int(round(self.swap_tenor * self.frequency))
        df_start = market.discount(self.option_maturity)
        df_end = market.discount(self.option_maturity + self.swap_tenor)
        # annuity (level) = dt * sum_{i=1..n} P(0, T_o + i*dt)
        annuity = dt * sum(market.discount(self.option_maturity + i * dt) for i in range(1, n + 1))
        if annuity <= 0:
            return 0.0, 0.0
        par = (df_start - df_end) / annuity
        return annuity, par

    def price(self, market: MarketData) -> float:
        T = self.option_maturity
        annuity, F = self._annuity_and_par(market)
        if annuity <= 0 or F <= 0:
            return 0.0
        K = self.fixed_rate
        if self.vol <= 0 or T <= 0:
            intrinsic = max(F - K, 0.0) if self.payer else max(K - F, 0.0)
            return self.notional * annuity * intrinsic
        sqT = self.vol * math.sqrt(T)
        d1 = (math.log(F / K) + 0.5 * self.vol ** 2 * T) / sqT
        d2 = d1 - sqT
        if self.payer:
            value = annuity * (F * norm.cdf(d1) - K * norm.cdf(d2))
        else:
            value = annuity * (K * norm.cdf(-d2) - F * norm.cdf(-d1))
        return self.notional * value
