import numpy as np
from dataclasses import dataclass
from scipy.optimize import minimize


@dataclass
class NelsonSiegelModel:
    """Nelson-Siegel yield curve model.

    y(T) = beta0 + beta1 * (1-e^{-T/tau})/(T/tau)
           + beta2 * [(1-e^{-T/tau})/(T/tau) - e^{-T/tau}]
    """

    beta0: float = 0.03
    beta1: float = -0.02
    beta2: float = 0.01
    tau: float = 2.0

    def spot_rate(self, T: float) -> float:
        if T <= 0:
            return self.beta0 + self.beta1
        x = T / self.tau
        factor = (1 - np.exp(-x)) / x
        return self.beta0 + self.beta1 * factor + self.beta2 * (factor - np.exp(-x))

    def discount_factor(self, T: float) -> float:
        return np.exp(-self.spot_rate(T) * T)

    def fit(self, maturities: np.ndarray, market_rates: np.ndarray) -> "NelsonSiegelModel":
        def loss(params: np.ndarray) -> float:
            m = NelsonSiegelModel(*params)
            fitted = np.array([m.spot_rate(T) for T in maturities])
            return float(np.sum((fitted - market_rates) ** 2))

        x0 = [self.beta0, self.beta1, self.beta2, self.tau]
        bounds = [(-1, 1), (-1, 1), (-1, 1), (0.01, 30)]
        result = minimize(loss, x0, bounds=bounds, method="L-BFGS-B")
        self.beta0, self.beta1, self.beta2, self.tau = result.x
        return self
