import math
import numpy as np
from dataclasses import dataclass
from scipy.optimize import minimize


@dataclass
class VasicekModel:
    """Vasicek short-rate model: dr = kappa*(theta - r)*dt + sigma*dW."""

    kappa: float = 0.3
    theta: float = 0.04
    sigma: float = 0.01
    r0: float = 0.02

    def spot_rate(self, T: float) -> float:
        if T <= 0:
            return self.r0
        b = (1 - math.exp(-self.kappa * T)) / self.kappa
        a = (self.theta - self.sigma**2 / (2 * self.kappa**2)) * (b - T) - self.sigma**2 * b**2 / 4
        return (-a + b * self.r0) / T if T > 0 else self.r0

    def discount_factor(self, T: float) -> float:
        return math.exp(-self.spot_rate(T) * T)

    def fit(self, maturities: np.ndarray, market_rates: np.ndarray) -> "VasicekModel":
        def loss(params: np.ndarray) -> float:
            m = VasicekModel(*params, r0=self.r0)
            fitted = np.array([m.spot_rate(T) for T in maturities])
            return float(np.sum((fitted - market_rates) ** 2))

        x0 = [self.kappa, self.theta, self.sigma]
        bounds = [(1e-4, 10), (1e-4, 0.3), (1e-6, 0.2)]
        result = minimize(loss, x0, bounds=bounds, method="L-BFGS-B")
        self.kappa, self.theta, self.sigma = result.x
        return self
