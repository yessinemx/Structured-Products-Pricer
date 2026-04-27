from dataclasses import dataclass
from ..base import Product, MarketData
from ..elementary.vanilla_option import VanillaOption


@dataclass
class CallSpread(Product):
    """Long call at K1, short call at K2 (K1 < K2)."""

    strike_low: float
    strike_high: float
    maturity: float

    def price(self, market: MarketData) -> float:
        long = VanillaOption(self.strike_low, self.maturity, "call").price(market)
        short = VanillaOption(self.strike_high, self.maturity, "call").price(market)
        return long - short


@dataclass
class PutSpread(Product):
    """Long put at K2, short put at K1 (K1 < K2)."""

    strike_low: float
    strike_high: float
    maturity: float

    def price(self, market: MarketData) -> float:
        long = VanillaOption(self.strike_high, self.maturity, "put").price(market)
        short = VanillaOption(self.strike_low, self.maturity, "put").price(market)
        return long - short


@dataclass
class Butterfly(Product):
    """Long call at K1, short 2 calls at K2, long call at K3 (K1 < K2 < K3)."""

    strike_low: float
    strike_mid: float
    strike_high: float
    maturity: float

    def price(self, market: MarketData) -> float:
        c1 = VanillaOption(self.strike_low, self.maturity, "call").price(market)
        c2 = VanillaOption(self.strike_mid, self.maturity, "call").price(market)
        c3 = VanillaOption(self.strike_high, self.maturity, "call").price(market)
        return c1 - 2 * c2 + c3
