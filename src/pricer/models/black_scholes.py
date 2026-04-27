import math
from dataclasses import dataclass
from scipy.stats import norm


@dataclass
class BlackScholesModel:
    """Black-Scholes analytical formulae and implied-vol inversion."""

    @staticmethod
    def call_price(S: float, K: float, T: float, r: float, sigma: float, q: float = 0.0) -> float:
        d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        return S * math.exp(-q * T) * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)

    @staticmethod
    def put_price(S: float, K: float, T: float, r: float, sigma: float, q: float = 0.0) -> float:
        d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        return K * math.exp(-r * T) * norm.cdf(-d2) - S * math.exp(-q * T) * norm.cdf(-d1)

    @classmethod
    def implied_vol(
        cls,
        market_price: float,
        S: float,
        K: float,
        T: float,
        r: float,
        option_type: str = "call",
        q: float = 0.0,
        tol: float = 1e-6,
        max_iter: int = 200,
    ) -> float:
        """Brent-bisection implied volatility solver."""
        from scipy.optimize import brentq

        pricer = cls.call_price if option_type == "call" else cls.put_price

        def objective(sigma: float) -> float:
            return pricer(S, K, T, r, sigma, q) - market_price

        try:
            return brentq(objective, 1e-6, 10.0, xtol=tol, maxiter=max_iter)
        except ValueError:
            return float("nan")
