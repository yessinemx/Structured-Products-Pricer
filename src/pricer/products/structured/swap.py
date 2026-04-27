import math
from dataclasses import dataclass
from ..base import Product, MarketData


@dataclass
class Swap(Product):
    """Plain-vanilla interest rate swap (fixed vs. floating, receiver convention)."""

    notional: float
    fixed_rate: float
    maturity: float          # years
    frequency: int = 2       # payment frequency per year
    payer: bool = True       # True = pay fixed, receive floating

    def _annuity(self, market: MarketData) -> float:
        dt = 1 / self.frequency
        n = int(self.maturity * self.frequency)
        return dt * sum(math.exp(-market.risk_free_rate * i * dt) for i in range(1, n + 1))

    def _par_rate(self, market: MarketData) -> float:
        zcb_maturity = math.exp(-market.risk_free_rate * self.maturity)
        return (1 - zcb_maturity) / self._annuity(market)

    def price(self, market: MarketData) -> float:
        annuity = self._annuity(market)
        par = self._par_rate(market)
        value = self.notional * annuity * (par - self.fixed_rate)
        return value if self.payer else -value

    def greeks(self, market: MarketData, bump: float = 1e-4) -> dict:
        p = self.price(market)
        rate_up = MarketData(**{**market.__dict__, "risk_free_rate": market.risk_free_rate + bump})
        dv01 = (self.price(rate_up) - p) / bump
        return {"price": p, "dv01": dv01, "par_rate": self._par_rate(market)}
