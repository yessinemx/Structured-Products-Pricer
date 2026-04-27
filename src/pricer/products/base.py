from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class MarketData:
    """Snapshot of market inputs needed by all pricers.

    `discount_curve(T)` is an optional callable returning the zero-coupon discount
    factor P(0, T). When None, a flat-rate curve `exp(-r*T)` is used.
    `forward_curve(T1, T2)` is the simply-compounded forward over [T1, T2]; when
    None it is derived from the discount curve.
    """

    spot: float = 100.0
    risk_free_rate: float = 0.03
    volatility: float = 0.20
    dividend_yield: float = 0.0
    discount_curve: Callable[[float], float] | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def discount(self, T: float) -> float:
        if self.discount_curve is not None:
            return float(self.discount_curve(T))
        return math.exp(-self.risk_free_rate * T)

    def zero_rate(self, T: float) -> float:
        if T <= 0:
            return self.risk_free_rate
        return -math.log(self.discount(T)) / T

    def forward_rate(self, T1: float, T2: float) -> float:
        if T2 <= T1:
            raise ValueError("T2 must be > T1")
        df1 = self.discount(T1)
        df2 = self.discount(T2)
        return (df1 / df2 - 1) / (T2 - T1)


class Product(ABC):
    """Abstract base class for all financial products."""

    @abstractmethod
    def price(self, market: MarketData) -> float:
        """Return the fair value of the product."""

    def greeks(self, market: MarketData, bump: float = 1e-4) -> dict[str, float]:
        """Finite-difference Greeks (override for analytic versions)."""
        base = self.price(market)

        spot_up = MarketData(**{**market.__dict__, "spot": market.spot * (1 + bump)})
        spot_dn = MarketData(**{**market.__dict__, "spot": market.spot * (1 - bump)})
        delta = (self.price(spot_up) - self.price(spot_dn)) / (2 * market.spot * bump)
        gamma = (self.price(spot_up) - 2 * base + self.price(spot_dn)) / (market.spot * bump) ** 2

        vol_up = MarketData(**{**market.__dict__, "volatility": market.volatility + bump})
        vega = (self.price(vol_up) - base) / bump

        rate_up = MarketData(**{**market.__dict__, "risk_free_rate": market.risk_free_rate + bump})
        rho = (self.price(rate_up) - base) / bump

        return {"price": base, "delta": delta, "gamma": gamma, "vega": vega, "rho": rho}
