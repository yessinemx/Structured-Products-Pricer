import numpy as np
from dataclasses import dataclass, field
from ..base import Product, MarketData


@dataclass
class Autocallable(Product):
    """Autocallable note priced by Monte Carlo simulation.

    The product is called early if the underlying crosses the autocall barrier
    on an observation date, paying the coupon. At maturity the capital is
    protected down to the protection barrier.
    """

    notional: float
    strike: float                        # initial fixing
    autocall_barrier: float              # fraction of strike (e.g. 1.0)
    protection_barrier: float            # fraction of strike (e.g. 0.7)
    coupon: float                        # paid on autocall (e.g. 0.08 per year)
    observation_dates: list[float] = field(default_factory=list)  # in years
    n_paths: int = 50_000
    seed: int = 42

    def price(self, market: MarketData) -> float:
        rng = np.random.default_rng(self.seed)
        S0, r, q, sigma = market.spot, market.risk_free_rate, market.dividend_yield, market.volatility

        obs = sorted(self.observation_dates)
        dt_steps = [obs[0]] + [obs[i] - obs[i - 1] for i in range(1, len(obs))]

        paths = np.ones(self.n_paths) * S0
        pv = np.zeros(self.n_paths)
        alive = np.ones(self.n_paths, dtype=bool)

        for step, (dt, T_obs) in enumerate(zip(dt_steps, obs)):
            z = rng.standard_normal(self.n_paths)
            paths = paths * np.exp((r - q - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * z)

            triggered = alive & (paths >= self.autocall_barrier * self.strike)
            pv[triggered] = self.notional * (1 + self.coupon * T_obs) * np.exp(-r * T_obs)
            alive[triggered] = False

        # Maturity payoff for surviving paths
        T_final = obs[-1]
        S_final = paths[alive]
        S_ref = self.strike
        payoff = np.where(
            S_final >= self.protection_barrier * S_ref,
            self.notional,
            self.notional * S_final / S_ref,
        )
        pv[alive] = payoff * np.exp(-r * T_final)

        return float(np.mean(pv))
