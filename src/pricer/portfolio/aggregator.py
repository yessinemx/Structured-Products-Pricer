import pandas as pd
from .portfolio import Portfolio
from ..products.base import MarketData


class PortfolioAggregator:
    """Aggregate risk metrics across multiple portfolios."""

    def __init__(self, portfolios: list[Portfolio]) -> None:
        self.portfolios = portfolios

    def aggregate(self, market: MarketData) -> pd.DataFrame:
        rows = [p.summary(market) for p in self.portfolios]
        df = pd.DataFrame(rows).set_index("portfolio")
        df.loc["TOTAL"] = df.sum(numeric_only=True)
        return df

    def nav_breakdown(self, market: MarketData) -> pd.Series:
        return pd.Series(
            {p.name: p.nav(market) for p in self.portfolios},
            name="NAV",
        )
