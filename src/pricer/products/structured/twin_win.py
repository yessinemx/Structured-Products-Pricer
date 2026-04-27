"""Twin-Win certificate.

Profits in both directions if barrier never breached:
  payoff(S_T) = N * (1 + part_up * (S_T/K - 1))                if S_T >= K, no breach
              = N * (1 + part_dn * (1 - S_T/K))                if S_T <  K, no breach
              = N * S_T / K                                    if barrier breached.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..base import MarketData, Product


@dataclass
class TwinWin(Product):
    notional: float
    strike: float
    barrier: float = 0.70                # fraction of strike (down barrier)
    participation_up: float = 1.0
    participation_down: float = 1.0
    maturity: float = 2.0
    n_steps: int = 252
    n_paths: int = 50_000
    seed: int = 42

    def price(self, market: MarketData) -> float:
        rng = np.random.default_rng(self.seed)
        S0, r, q, sigma, T = (market.spot, market.risk_free_rate,
                              market.dividend_yield, market.volatility, self.maturity)
        K, B = self.strike, self.barrier * self.strike
        n = self.n_steps
        dt = T / n
        z = rng.standard_normal((self.n_paths, n))
        log_inc = (r - q - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * z
        log_paths = np.cumsum(log_inc, axis=1)
        S = S0 * np.exp(log_paths)

        hit = (S.min(axis=1) <= B)
        S_T = S[:, -1]
        ret = S_T / K - 1
        good = np.where(
            ret >= 0,
            1 + self.participation_up * ret,
            1 + self.participation_down * (-ret),
        )
        bad = S_T / K
        payoff = np.where(hit, bad, good)
        return float(self.notional * math.exp(-r * T) * payoff.mean())
