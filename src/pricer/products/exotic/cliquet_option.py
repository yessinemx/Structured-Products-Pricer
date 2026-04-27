"""Cliquet (ratchet) option: sum of capped/floored periodic returns.

Payoff at maturity = N * max(global_floor,
        sum_i max(local_floor, min(local_cap, S_{t_i}/S_{t_{i-1}} - 1))).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from ..base import MarketData, Product


@dataclass
class CliquetOption(Product):
    notional: float = 1000.0
    maturity: float = 5.0
    n_resets: int = 5
    local_cap: float = 0.05
    local_floor: float = -0.05
    global_floor: float = 0.0
    global_cap: float | None = None
    n_paths: int = 50_000
    seed: int = 42
    reset_dates: list[float] = field(default_factory=list)

    def price(self, market: MarketData) -> float:
        rng = np.random.default_rng(self.seed)
        S0, r, q, sigma, T = (market.spot, market.risk_free_rate,
                              market.dividend_yield, market.volatility, self.maturity)

        if self.reset_dates:
            dates = sorted(self.reset_dates)
            dts = [dates[0]] + [dates[i] - dates[i - 1] for i in range(1, len(dates))]
        else:
            dts = [T / self.n_resets] * self.n_resets

        rets = np.zeros(self.n_paths)
        for dt in dts:
            z = rng.standard_normal(self.n_paths)
            period_ret = np.exp((r - q - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * z) - 1
            capped = np.clip(period_ret, self.local_floor, self.local_cap)
            rets += capped

        payoff = np.maximum(rets, self.global_floor)
        if self.global_cap is not None:
            payoff = np.minimum(payoff, self.global_cap)
        return float(self.notional * math.exp(-r * T) * payoff.mean())
