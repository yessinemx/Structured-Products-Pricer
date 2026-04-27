import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from scipy.optimize import minimize
from ..models.black_scholes import BlackScholesModel
from ..models.heston import HestonModel


@dataclass
class VolSurfaceCalibrator:
    """Calibrate implied volatility surface and Heston parameters."""

    S: float            # current spot
    r: float            # risk-free rate
    q: float = 0.0      # dividend yield

    implied_vols: pd.DataFrame = field(default_factory=pd.DataFrame)
    # columns: strike, maturity, market_price, option_type

    def build_implied_vol_surface(self, options_df: pd.DataFrame) -> pd.DataFrame:
        """Compute Black-Scholes implied vol for each option in the panel."""
        rows = []
        for _, row in options_df.iterrows():
            iv = BlackScholesModel.implied_vol(
                row["market_price"], self.S, row["strike"],
                row["maturity"], self.r, row["option_type"], self.q,
            )
            rows.append({**row.to_dict(), "implied_vol": iv})
        self.implied_vols = pd.DataFrame(rows)
        return self.implied_vols

    def calibrate_heston(self, options_df: pd.DataFrame) -> HestonModel:
        """Calibrate Heston parameters to option market prices."""
        def loss(params: np.ndarray) -> float:
            kappa, theta, xi, rho, v0 = params
            if not (kappa > 0 and theta > 0 and xi > 0 and -1 < rho < 1 and v0 > 0):
                return 1e10
            model = HestonModel(kappa, theta, xi, rho, v0)
            total = 0.0
            for _, row in options_df.iterrows():
                try:
                    price = model.call_price(self.S, row["strike"], row["maturity"], self.r)
                    total += (price - row["market_price"]) ** 2
                except Exception:
                    total += 1e6
            return total

        x0 = [1.0, 0.04, 0.3, -0.7, 0.04]
        bounds = [(1e-3, 10), (1e-4, 1), (1e-3, 5), (-0.999, 0.999), (1e-4, 1)]
        result = minimize(loss, x0, bounds=bounds, method="L-BFGS-B")
        kappa, theta, xi, rho, v0 = result.x
        return HestonModel(kappa, theta, xi, rho, v0)
