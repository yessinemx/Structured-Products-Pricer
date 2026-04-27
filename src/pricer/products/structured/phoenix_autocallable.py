"""Phoenix autocallable.

Coupon paid on each observation date if S_t >= coupon_barrier (memory effect
optionally lets unpaid coupons accumulate). Early redemption (autocall) when
S_t >= autocall_barrier; final capital protected above protection_barrier.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from ..base import MarketData, Product


@dataclass
class PhoenixAutocallable(Product):
    notional: float
    strike: float
    autocall_barrier: float = 1.00
    coupon_barrier: float = 0.70
    protection_barrier: float = 0.60
    coupon: float = 0.08             # per observation period (not annualised)
    observation_dates: list[float] = field(default_factory=list)
    memory: bool = True
    n_paths: int = 50_000
    seed: int = 42

    def price(self, market: MarketData) -> float:
        rng = np.random.default_rng(self.seed)
        S0, r, q, sigma = (market.spot, market.risk_free_rate,
                           market.dividend_yield, market.volatility)
        obs = sorted(self.observation_dates)
        if not obs:
            raise ValueError("observation_dates required")
        dts = [obs[0]] + [obs[i] - obs[i - 1] for i in range(1, len(obs))]

        S = np.full(self.n_paths, S0, dtype=float)
        pv = np.zeros(self.n_paths)
        alive = np.ones(self.n_paths, dtype=bool)
        unpaid = np.zeros(self.n_paths)  # accumulated missed coupons

        K = self.strike
        for dt, T_obs in zip(dts, obs):
            z = rng.standard_normal(self.n_paths)
            S = S * np.exp((r - q - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * z)
            df = math.exp(-r * T_obs)

            # coupon (with optional memory)
            cpn_due = (S >= self.coupon_barrier * K) & alive
            paid = np.where(cpn_due,
                            self.notional * (self.coupon + (unpaid if self.memory else 0.0)),
                            0.0)
            pv += paid * df
            if self.memory:
                unpaid = np.where(cpn_due, 0.0, unpaid + self.coupon)

            # autocall
            triggered = alive & (S >= self.autocall_barrier * K)
            pv[triggered] += self.notional * df
            alive[triggered] = False

        # maturity
        T_final = obs[-1]
        df_T = math.exp(-r * T_final)
        S_final = S[alive]
        payoff = np.where(
            S_final >= self.protection_barrier * K,
            self.notional,
            self.notional * S_final / K,
        )
        pv[alive] += payoff * df_T
        return float(pv.mean())
