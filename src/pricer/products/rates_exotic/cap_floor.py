"""Interest rate Cap and Floor priced with the Black-76 model.

A cap is the sum of caplets paying tau * max(F - K, 0) at the end of each period,
where F is the simply-compounded forward rate over the period observed at the
period start. Each caplet is priced as a Black-76 call on the forward rate.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.stats import norm

from ..base import MarketData, Product


def _black_caplet(F: float, K: float, T: float, tau: float, df: float, sigma: float, is_cap: bool) -> float:
    """Black-76 caplet (cap=True) / floorlet (cap=False) on rate F."""
    if T <= 0 or sigma <= 0:
        intrinsic = max(F - K, 0.0) if is_cap else max(K - F, 0.0)
        return tau * df * intrinsic
    sqT = sigma * math.sqrt(T)
    d1 = (math.log(F / K) + 0.5 * sigma ** 2 * T) / sqT
    d2 = d1 - sqT
    if is_cap:
        return tau * df * (F * norm.cdf(d1) - K * norm.cdf(d2))
    return tau * df * (K * norm.cdf(-d2) - F * norm.cdf(-d1))


@dataclass
class Caplet(Product):
    notional: float
    strike_rate: float
    reset_time: float            # T_i (years from now)
    payment_time: float          # T_{i+1}
    vol: float = 0.20            # Black vol of the forward rate

    def price(self, market: MarketData) -> float:
        tau = self.payment_time - self.reset_time
        df = market.discount(self.payment_time)
        F = market.forward_rate(self.reset_time, self.payment_time)
        return self.notional * _black_caplet(
            F, self.strike_rate, self.reset_time, tau, df, self.vol, is_cap=True
        )


@dataclass
class Floorlet(Product):
    notional: float
    strike_rate: float
    reset_time: float
    payment_time: float
    vol: float = 0.20

    def price(self, market: MarketData) -> float:
        tau = self.payment_time - self.reset_time
        df = market.discount(self.payment_time)
        F = market.forward_rate(self.reset_time, self.payment_time)
        return self.notional * _black_caplet(
            F, self.strike_rate, self.reset_time, tau, df, self.vol, is_cap=False
        )


@dataclass
class Cap(Product):
    """Cap = sum of caplets over [0, maturity] at given frequency."""

    notional: float
    strike_rate: float
    maturity: float
    frequency: int = 2           # payments per year
    vol: float = 0.20

    def _schedule(self) -> list[tuple[float, float]]:
        dt = 1 / self.frequency
        n = int(round(self.maturity * self.frequency))
        return [(i * dt, (i + 1) * dt) for i in range(n)]

    def price(self, market: MarketData) -> float:
        total = 0.0
        for T_i, T_ip1 in self._schedule():
            if T_i <= 0:    # first period typically excluded (already fixed)
                continue
            tau = T_ip1 - T_i
            df = market.discount(T_ip1)
            F = market.forward_rate(T_i, T_ip1)
            total += _black_caplet(F, self.strike_rate, T_i, tau, df, self.vol, is_cap=True)
        return self.notional * total


@dataclass
class Floor(Product):
    notional: float
    strike_rate: float
    maturity: float
    frequency: int = 2
    vol: float = 0.20

    def price(self, market: MarketData) -> float:
        dt = 1 / self.frequency
        n = int(round(self.maturity * self.frequency))
        total = 0.0
        for i in range(n):
            T_i, T_ip1 = i * dt, (i + 1) * dt
            if T_i <= 0:
                continue
            tau = T_ip1 - T_i
            df = market.discount(T_ip1)
            F = market.forward_rate(T_i, T_ip1)
            total += _black_caplet(F, self.strike_rate, T_i, tau, df, self.vol, is_cap=False)
        return self.notional * total
