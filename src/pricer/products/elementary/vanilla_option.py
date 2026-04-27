import math
from dataclasses import dataclass
from scipy.stats import norm
from ..base import Product, MarketData


@dataclass
class VanillaOption(Product):
    """European vanilla Call or Put priced with Black-Scholes."""

    strike: float
    maturity: float  # years
    option_type: str = "call"  # "call" or "put"

    def _d1_d2(self, market: MarketData) -> tuple[float, float]:
        S, K, T = market.spot, self.strike, self.maturity
        r, q, sigma = market.risk_free_rate, market.dividend_yield, market.volatility
        d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        return d1, d2

    def price(self, market: MarketData) -> float:
        S, K, T = market.spot, self.strike, self.maturity
        r, q = market.risk_free_rate, market.dividend_yield
        d1, d2 = self._d1_d2(market)
        if self.option_type == "call":
            return S * math.exp(-q * T) * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
        return K * math.exp(-r * T) * norm.cdf(-d2) - S * math.exp(-q * T) * norm.cdf(-d1)

    def greeks(self, market: MarketData, bump: float = 1e-4) -> dict:
        S, T = market.spot, self.maturity
        r, q, sigma = market.risk_free_rate, market.dividend_yield, market.volatility
        d1, d2 = self._d1_d2(market)
        sign = 1 if self.option_type == "call" else -1

        delta = sign * math.exp(-q * T) * norm.cdf(sign * d1)
        gamma = math.exp(-q * T) * norm.pdf(d1) / (S * sigma * math.sqrt(T))
        vega = S * math.exp(-q * T) * norm.pdf(d1) * math.sqrt(T) / 100
        theta_call = (
            -S * math.exp(-q * T) * norm.pdf(d1) * sigma / (2 * math.sqrt(T))
            - r * self.strike * math.exp(-r * T) * norm.cdf(sign * d2)
            + q * S * math.exp(-q * T) * norm.cdf(sign * d1)
        )
        theta = sign * theta_call / 365
        rho = sign * self.strike * T * math.exp(-r * T) * norm.cdf(sign * d2) / 100

        return {
            "price": self.price(market),
            "delta": delta,
            "gamma": gamma,
            "vega": vega,
            "theta": theta,
            "rho": rho,
        }
