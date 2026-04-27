import math
from dataclasses import dataclass
from ..base import Product, MarketData


@dataclass
class ZeroCouponBond(Product):
    """Zero-Coupon Bond: pays face value at maturity."""

    face_value: float
    maturity: float  # years

    def price(self, market: MarketData) -> float:
        return self.face_value * math.exp(-market.risk_free_rate * self.maturity)

    def duration(self, market: MarketData) -> float:
        return self.maturity

    def convexity(self, market: MarketData) -> float:
        return self.maturity**2

    def greeks(self, market: MarketData, bump: float = 1e-4) -> dict:
        p = self.price(market)
        rate_up = MarketData(**{**market.__dict__, "risk_free_rate": market.risk_free_rate + bump})
        dv01 = (self.price(rate_up) - p) / bump
        return {"price": p, "dv01": dv01, "duration": self.duration(market), "convexity": self.convexity(market)}
