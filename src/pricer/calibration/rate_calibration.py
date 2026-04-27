import numpy as np
import pandas as pd
from dataclasses import dataclass
from ..models.rate_models.nelson_siegel import NelsonSiegelModel
from ..models.rate_models.vasicek import VasicekModel


@dataclass
class RateCurveCalibrator:
    """Fit rate curve models to market swap/treasury rates."""

    model_type: str = "nelson_siegel"  # "nelson_siegel" | "vasicek"

    def fit(self, curve_df: pd.DataFrame) -> NelsonSiegelModel | VasicekModel:
        """curve_df must have columns: maturity (years), rate (decimal)."""
        maturities = curve_df["maturity"].values.astype(float)
        rates = curve_df["rate"].values.astype(float)

        if self.model_type == "nelson_siegel":
            return NelsonSiegelModel().fit(maturities, rates)
        elif self.model_type == "vasicek":
            r0 = float(np.interp(0.25, maturities, rates))
            m = VasicekModel(r0=r0)
            return m.fit(maturities, rates)
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
