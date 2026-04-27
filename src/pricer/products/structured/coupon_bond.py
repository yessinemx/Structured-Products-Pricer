import math
from dataclasses import dataclass, field
from ..base import Product, MarketData


@dataclass
class CouponBond(Product):
    """Fixed-rate coupon bond as a strip of ZCBs."""

    face_value: float
    coupon_rate: float       # annual coupon rate
    maturity: float          # years
    frequency: int = 2       # coupons per year (2 = semi-annual)
    cash_flows: list[tuple[float, float]] = field(default_factory=list)  # (time, amount)

    def __post_init__(self) -> None:
        if not self.cash_flows:
            coupon = self.face_value * self.coupon_rate / self.frequency
            times = [i / self.frequency for i in range(1, int(self.maturity * self.frequency) + 1)]
            self.cash_flows = [(t, coupon) for t in times]
            self.cash_flows[-1] = (self.cash_flows[-1][0], self.cash_flows[-1][1] + self.face_value)

    def price(self, market: MarketData) -> float:
        return sum(cf * math.exp(-market.risk_free_rate * t) for t, cf in self.cash_flows)

    def duration(self, market: MarketData) -> float:
        p = self.price(market)
        return sum(t * cf * math.exp(-market.risk_free_rate * t) for t, cf in self.cash_flows) / p

    def convexity(self, market: MarketData) -> float:
        p = self.price(market)
        return sum(t**2 * cf * math.exp(-market.risk_free_rate * t) for t, cf in self.cash_flows) / p

    def greeks(self, market: MarketData, bump: float = 1e-4) -> dict:
        p = self.price(market)
        rate_up = MarketData(**{**market.__dict__, "risk_free_rate": market.risk_free_rate + bump})
        dv01 = (self.price(rate_up) - p) / bump
        return {"price": p, "dv01": dv01, "duration": self.duration(market), "convexity": self.convexity(market)}
