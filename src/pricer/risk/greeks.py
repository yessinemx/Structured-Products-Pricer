import pandas as pd
import numpy as np
from ..products.base import Product, MarketData


class RiskEngine:
    """Compute risk metrics across a maturity × strike grid."""

    def __init__(self, market: MarketData) -> None:
        self.market = market

    def risk_matrix(
        self,
        product_factory,   # callable(strike, maturity) -> Product
        strikes: list[float],
        maturities: list[float],
    ) -> pd.DataFrame:
        """Return a DataFrame of Greeks for each (maturity, strike) combination."""
        rows = []
        for T in maturities:
            for K in strikes:
                product = product_factory(K, T)
                g = product.greeks(self.market)
                rows.append({"maturity": T, "strike": K, **g})
        return pd.DataFrame(rows)

    def bump_and_reprice(self, product: Product, bump_pct: float = 0.01) -> dict[str, float]:
        """Scenario analysis: bump each market parameter and report P&L."""
        base = product.price(self.market)
        results = {"base_price": base}

        for param in ["spot", "volatility", "risk_free_rate"]:
            original = getattr(self.market, param)
            bumped = MarketData(**{**self.market.__dict__, param: original * (1 + bump_pct)})
            results[f"pnl_{param}_+{int(bump_pct*100)}pct"] = product.price(bumped) - base
            bumped_dn = MarketData(**{**self.market.__dict__, param: original * (1 - bump_pct)})
            results[f"pnl_{param}_-{int(bump_pct*100)}pct"] = product.price(bumped_dn) - base

        return results
