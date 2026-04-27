"""Bonus certificate.

Pays N * max(bonus_level * K, S_T) if the down-and-in barrier was never hit,
else N * S_T / K. Replicated as long underlying + long DI put @ bonus_level*K.
Priced by Monte Carlo to keep barrier monitoring discrete.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..base import MarketData, Product


@dataclass
class BonusCertificate(Product):
    notional: float
    strike: float
    bonus_level: float = 1.10        # bonus payoff = bonus_level * strike
    barrier: float = 0.70            # fraction of strike (down-and-out for the bonus)
    maturity: float = 2.0
    n_steps: int = 252
    n_paths: int = 50_000
    seed: int = 42

    def price(self, market: MarketData) -> float:
        rng = np.random.default_rng(self.seed)
        S0, r, q, sigma, T = (market.spot, market.risk_free_rate,
                              market.dividend_yield, market.volatility, self.maturity)
        K, B = self.strike, self.barrier * self.strike
        bonus = self.bonus_level * self.strike
        n = self.n_steps
        dt = T / n
        z = rng.standard_normal((self.n_paths, n))
        log_inc = (r - q - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * z
        log_paths = np.cumsum(log_inc, axis=1)
        S = S0 * np.exp(log_paths)

        hit = (S.min(axis=1) <= B)
        S_T = S[:, -1]
        payoff = np.where(hit, S_T, np.maximum(bonus, S_T))
        return float(self.notional / K * math.exp(-r * T) * payoff.mean())
