"""Asian (average-price) option.

* Geometric average: closed-form Black-Scholes-like formula (Kemna-Vorst).
* Arithmetic average: Monte Carlo with the geometric option as a control variate.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

from ..base import MarketData, Product


@dataclass
class AsianOption(Product):
    strike: float
    maturity: float
    option_type: str = "call"          # "call" | "put"
    averaging: str = "arithmetic"      # "arithmetic" | "geometric"
    n_fixings: int = 12
    n_paths: int = 50_000
    seed: int = 42

    # ---------- Geometric closed-form ----------
    def _geometric_price(self, market: MarketData) -> float:
        S, K, T = market.spot, self.strike, self.maturity
        r, q, sigma = market.risk_free_rate, market.dividend_yield, market.volatility
        n = self.n_fixings
        sigma_g = sigma * math.sqrt((2 * n + 1) / (6 * (n + 1)))
        b = 0.5 * (r - q - 0.5 * sigma ** 2 + sigma_g ** 2)
        d1 = (math.log(S / K) + (b + 0.5 * sigma_g ** 2) * T) / (sigma_g * math.sqrt(T))
        d2 = d1 - sigma_g * math.sqrt(T)
        if self.option_type == "call":
            return (S * math.exp((b - r) * T) * norm.cdf(d1)
                    - K * math.exp(-r * T) * norm.cdf(d2))
        return (K * math.exp(-r * T) * norm.cdf(-d2)
                - S * math.exp((b - r) * T) * norm.cdf(-d1))

    # ---------- Monte Carlo ----------
    def _simulate_paths(self, market: MarketData) -> np.ndarray:
        rng = np.random.default_rng(self.seed)
        S0, r, q, sigma, T = (market.spot, market.risk_free_rate,
                              market.dividend_yield, market.volatility, self.maturity)
        n = self.n_fixings
        dt = T / n
        z = rng.standard_normal((self.n_paths, n))
        log_inc = (r - q - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * z
        log_paths = np.cumsum(log_inc, axis=1)
        return S0 * np.exp(log_paths)

    def price(self, market: MarketData) -> float:
        if self.averaging == "geometric":
            return self._geometric_price(market)

        S = self._simulate_paths(market)
        avg_arith = S.mean(axis=1)
        avg_geom = np.exp(np.log(S).mean(axis=1))
        K, r, T = self.strike, market.risk_free_rate, self.maturity
        sign = 1 if self.option_type == "call" else -1
        df = math.exp(-r * T)
        pay_arith = np.maximum(sign * (avg_arith - K), 0.0)
        pay_geom = np.maximum(sign * (avg_geom - K), 0.0)

        # control variate: E[geom payoff] is known analytically
        geom_analytic = self._geometric_price(market)
        mc_geom = df * pay_geom.mean()
        cov = np.cov(pay_arith, pay_geom)[0, 1]
        var = np.var(pay_geom)
        beta = cov / var if var > 0 else 0.0
        mc_arith = df * pay_arith.mean() - beta * (mc_geom - geom_analytic)
        return float(mc_arith)
