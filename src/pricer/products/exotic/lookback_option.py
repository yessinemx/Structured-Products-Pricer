"""Lookback options (continuous monitoring).

Floating strike: pays max - S_T (call) or S_T - min (put).
Fixed strike:    pays max(S_max - K, 0) (call) or max(K - S_min, 0) (put).
Closed-form Black-Scholes formulas (Goldman, Sosin, Gatto / Conze, Viswanathan).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy.stats import norm

from ..base import MarketData, Product


@dataclass
class LookbackOption(Product):
    maturity: float
    option_type: str = "call"          # "call" | "put"
    style: str = "floating"            # "floating" | "fixed"
    strike: float | None = None        # required if style == "fixed"
    s_min: float | None = None         # running min/max so far (defaults to spot)
    s_max: float | None = None

    def price(self, market: MarketData) -> float:
        S, T = market.spot, self.maturity
        r, q, sigma = market.risk_free_rate, market.dividend_yield, market.volatility
        sqT = sigma * math.sqrt(T)
        b = r - q

        s_min = self.s_min if self.s_min is not None else S
        s_max = self.s_max if self.s_max is not None else S

        if self.style == "floating":
            if self.option_type == "call":
                M = s_min
                a1 = (math.log(S / M) + (b + 0.5 * sigma ** 2) * T) / sqT
                a2 = a1 - sqT
                term1 = S * math.exp(-q * T) * norm.cdf(a1)
                term2 = M * math.exp(-r * T) * norm.cdf(a2)
                if abs(b) < 1e-10:
                    term3 = S * math.exp(-r * T) * sqT * (norm.pdf(a1) + a1 * (norm.cdf(a1) - 1))
                else:
                    term3 = (S * math.exp(-r * T) * (sigma ** 2) / (2 * b)) * (
                        -((S / M) ** (-2 * b / sigma ** 2)) * norm.cdf(a1 - 2 * b / sigma * math.sqrt(T))
                        + math.exp(b * T) * norm.cdf(a1)
                    )
                return term1 - term2 + term3
            else:  # floating put
                M = s_max
                b1 = (math.log(S / M) + (b + 0.5 * sigma ** 2) * T) / sqT
                b2 = b1 - sqT
                term1 = M * math.exp(-r * T) * norm.cdf(-b2)
                term2 = S * math.exp(-q * T) * norm.cdf(-b1)
                if abs(b) < 1e-10:
                    term3 = S * math.exp(-r * T) * sqT * (norm.pdf(b1) + b1 * norm.cdf(b1))
                else:
                    term3 = (S * math.exp(-r * T) * (sigma ** 2) / (2 * b)) * (
                        ((S / M) ** (-2 * b / sigma ** 2)) * norm.cdf(-b1 + 2 * b / sigma * math.sqrt(T))
                        - math.exp(b * T) * norm.cdf(-b1)
                    )
                return term1 - term2 + term3

        # Fixed-strike lookback (Conze-Viswanathan)
        if self.strike is None:
            raise ValueError("fixed-strike lookback requires `strike`")
        K = float(self.strike)
        if self.option_type == "call":
            M = max(s_max, K)
            d1 = (math.log(S / M) + (b + 0.5 * sigma ** 2) * T) / sqT
            d2 = d1 - sqT
            intrinsic = max(s_max - K, 0.0) * math.exp(-r * T)
            base = S * math.exp(-q * T) * norm.cdf(d1) - M * math.exp(-r * T) * norm.cdf(d2)
            if abs(b) < 1e-10:
                tail = S * math.exp(-r * T) * sqT * (norm.pdf(d1) + d1 * norm.cdf(d1))
            else:
                tail = (S * math.exp(-r * T) * (sigma ** 2) / (2 * b)) * (
                    -((S / M) ** (-2 * b / sigma ** 2)) * norm.cdf(d1 - 2 * b / sigma * math.sqrt(T))
                    + math.exp(b * T) * norm.cdf(d1)
                )
            return intrinsic + base + tail
        else:  # fixed-strike put
            M = min(s_min, K)
            e1 = (math.log(S / M) + (b + 0.5 * sigma ** 2) * T) / sqT
            e2 = e1 - sqT
            intrinsic = max(K - s_min, 0.0) * math.exp(-r * T)
            base = M * math.exp(-r * T) * norm.cdf(-e2) - S * math.exp(-q * T) * norm.cdf(-e1)
            if abs(b) < 1e-10:
                tail = S * math.exp(-r * T) * sqT * (norm.pdf(e1) + e1 * norm.cdf(e1))
            else:
                tail = (S * math.exp(-r * T) * (sigma ** 2) / (2 * b)) * (
                    ((S / M) ** (-2 * b / sigma ** 2)) * norm.cdf(-e1 + 2 * b / sigma * math.sqrt(T))
                    - math.exp(b * T) * norm.cdf(-e1)
                )
            return intrinsic + base + tail
