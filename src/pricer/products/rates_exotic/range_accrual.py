"""Range accrual note (the project's *extra* rates exotic).

Pays a coupon proportional to the fraction of business days a reference rate
spends inside [lower_rate, upper_rate]. Each daily fixing is treated as a digital
range option on the forward rate, priced with the Black-76 model:
   P(L <= F_T <= U) = Phi(d2(L)) - Phi(d2(U))
which avoids any path simulation and is consistent with cap/floor pricing.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

from ..base import MarketData, Product


def _digital_in_range(F: float, L: float, U: float, T: float, sigma: float) -> float:
    """Risk-neutral prob that F_T (lognormal in Black-76) lies in [L, U]."""
    if T <= 0 or sigma <= 0:
        return 1.0 if (L <= F <= U) else 0.0
    sqT = sigma * math.sqrt(T)
    d2_L = (math.log(F / L) - 0.5 * sigma ** 2 * T) / sqT
    d2_U = (math.log(F / U) - 0.5 * sigma ** 2 * T) / sqT
    return float(norm.cdf(d2_L) - norm.cdf(d2_U))


@dataclass
class RangeAccrual(Product):
    notional: float
    lower_rate: float
    upper_rate: float
    coupon: float                # annualised coupon rate (paid pro-rata)
    maturity: float
    frequency: int = 4           # coupon periods per year
    vol: float = 0.20            # Black vol of the underlying forward rate
    n_fixings_per_period: int = 63   # ~ business days per quarter

    def price(self, market: MarketData) -> float:
        if self.lower_rate >= self.upper_rate:
            raise ValueError("lower_rate must be < upper_rate")
        dt = 1 / self.frequency
        n_periods = int(round(self.maturity * self.frequency))
        pv = 0.0
        for i in range(1, n_periods + 1):
            T_start = (i - 1) * dt
            T_end = i * dt
            df = market.discount(T_end)
            F = market.forward_rate(max(T_start, 1e-6), T_end)
            # average daily probability of being in range, sampled over the period
            taus = np.linspace(max(T_start, 1e-6), T_end, self.n_fixings_per_period)
            in_range = np.mean([
                _digital_in_range(F, self.lower_rate, self.upper_rate, t, self.vol)
                for t in taus
            ])
            pv += self.notional * self.coupon * dt * df * in_range
        # principal at maturity
        pv += self.notional * market.discount(self.maturity)
        return pv
