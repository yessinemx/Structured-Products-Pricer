from dataclasses import dataclass, field
from ..products.base import Product, MarketData


@dataclass
class Position:
    product: Product
    quantity: float
    label: str = ""


@dataclass
class Portfolio:
    name: str
    positions: list[Position] = field(default_factory=list)

    def add_position(self, product: Product, quantity: float, label: str = "") -> None:
        self.positions.append(Position(product, quantity, label))

    def nav(self, market: MarketData) -> float:
        return sum(pos.quantity * pos.product.price(market) for pos in self.positions)

    def greeks(self, market: MarketData) -> dict[str, float]:
        aggregated: dict[str, float] = {}
        for pos in self.positions:
            g = pos.product.greeks(market)
            for key, val in g.items():
                aggregated[key] = aggregated.get(key, 0.0) + pos.quantity * val
        return aggregated

    def summary(self, market: MarketData) -> dict:
        return {
            "portfolio": self.name,
            "n_positions": len(self.positions),
            "nav": self.nav(market),
            **self.greeks(market),
        }
