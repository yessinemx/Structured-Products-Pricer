import numpy as np
from dataclasses import dataclass
from scipy.integrate import quad


@dataclass
class HestonModel:
    """Heston stochastic volatility model.

    Parameters
    ----------
    kappa : mean-reversion speed of variance
    theta : long-run variance
    xi    : vol of vol
    rho   : correlation between asset and variance
    v0    : initial variance
    """

    kappa: float
    theta: float
    xi: float
    rho: float
    v0: float

    def _characteristic_fn(self, phi: complex, S: float, T: float, r: float) -> complex:
        kappa, theta, xi, rho, v0 = self.kappa, self.theta, self.xi, self.rho, self.v0
        i = complex(0, 1)
        x = np.log(S)
        d = np.sqrt((rho * xi * phi * i - kappa) ** 2 + xi**2 * (phi * i + phi**2))
        g = (kappa - rho * xi * phi * i - d) / (kappa - rho * xi * phi * i + d)
        C = r * phi * i * T + (kappa * theta / xi**2) * (
            (kappa - rho * xi * phi * i - d) * T - 2 * np.log((1 - g * np.exp(-d * T)) / (1 - g))
        )
        D = ((kappa - rho * xi * phi * i - d) / xi**2) * (1 - np.exp(-d * T)) / (1 - g * np.exp(-d * T))
        return np.exp(C + D * v0 + i * phi * x)

    def call_price(self, S: float, K: float, T: float, r: float) -> float:
        def integrand(phi: float, j: int) -> float:
            b = self.kappa - self.rho * self.xi if j == 1 else self.kappa
            u = 0.5 if j == 1 else -0.5
            char = self._characteristic_fn(phi - complex(0, j), S, T, r)
            result = np.real(np.exp(-complex(0, 1) * phi * np.log(K)) * char / (complex(0, 1) * phi))
            return result

        P1 = 0.5 + (1 / np.pi) * quad(lambda phi: integrand(phi, 1), 0, 500)[0]
        P2 = 0.5 + (1 / np.pi) * quad(lambda phi: integrand(phi, 2), 0, 500)[0]
        return S * P1 - K * np.exp(-r * T) * P2
