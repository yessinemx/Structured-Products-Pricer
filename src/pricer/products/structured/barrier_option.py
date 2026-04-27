import math
import numpy as np
from dataclasses import dataclass
from scipy.stats import norm
from ..base import Product, MarketData


@dataclass
class BarrierOption(Product):
    """European barrier option (Knock-Out or Knock-In, Up or Down).

    barrier_type: "UO" | "UI" | "DO" | "DI"
    """

    strike: float
    barrier: float
    maturity: float
    barrier_type: str = "DO"   # Down-and-Out by default
    option_type: str = "call"

    def price(self, market: MarketData) -> float:
        S = market.spot
        K = self.strike
        H = self.barrier
        T = self.maturity
        r = market.risk_free_rate
        q = market.dividend_yield
        sigma = market.volatility

        mu = (r - q - 0.5 * sigma**2) / sigma**2
        lam = math.sqrt(mu**2 + 2 * r / sigma**2)

        def _d(x: float, y: float) -> float:
            return (math.log(x / y) + (r - q + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))

        def _e(x: float, y: float) -> float:
            return (math.log(x / y) + (r - q - 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))

        phi = 1 if self.option_type == "call" else -1
        eta = -1 if self.barrier_type.startswith("D") else 1

        x1 = _d(S, K)
        x2 = _d(S, H)
        y1 = _d(H**2 / S, K)
        y2 = _d(H, S)

        A = phi * (S * math.exp(-q * T) * norm.cdf(phi * x1) - K * math.exp(-r * T) * norm.cdf(phi * (x1 - sigma * math.sqrt(T))))
        B = phi * (S * math.exp(-q * T) * norm.cdf(phi * x2) - K * math.exp(-r * T) * norm.cdf(phi * (x2 - sigma * math.sqrt(T))))
        C = phi * ((H / S) ** (2 * (mu + 1)) * S * math.exp(-q * T) * norm.cdf(eta * y1) - K * math.exp(-r * T) * (H / S) ** (2 * mu) * norm.cdf(eta * (y1 - sigma * math.sqrt(T))))
        D = phi * ((H / S) ** (2 * (mu + 1)) * S * math.exp(-q * T) * norm.cdf(eta * y2) - K * math.exp(-r * T) * (H / S) ** (2 * mu) * norm.cdf(eta * (y2 - sigma * math.sqrt(T))))

        bt = self.barrier_type
        if bt == "DO":
            return A - B + C - D if S > H else 0.0
        elif bt == "DI":
            return B - C + D if S > H else A
        elif bt == "UO":
            return A - B + C - D if S < H else 0.0
        else:  # UI
            return B - C + D if S < H else A
