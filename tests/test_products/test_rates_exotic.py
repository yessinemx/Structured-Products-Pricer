"""Sanity tests for the rates exotics: Cap, Floor, Swaption, Range Accrual."""
import math

import pytest

from pricer.products.base import MarketData
from pricer.products.rates_exotic.cap_floor import Cap, Floor
from pricer.products.rates_exotic.range_accrual import RangeAccrual
from pricer.products.rates_exotic.swaption import Swaption
from pricer.products.structured.swap import Swap


@pytest.fixture
def market():
    return MarketData(spot=100, risk_free_rate=0.03, volatility=0.20)


def test_cap_floor_parity(market):
    """Cap(K) - Floor(K) = payer swap with fixed leg = K (same schedule)."""
    N, K, T, freq = 1_000_000.0, 0.03, 5.0, 2
    cap = Cap(N, K, T, freq, 0.20).price(market)
    floor = Floor(N, K, T, freq, 0.20).price(market)
    swap = Swap(N, K, T, freq, payer=True).price(market)
    # parity tolerance is tight because both use the same flat-rate discount
    assert abs((cap - floor) - swap) < N * 1e-3


def test_cap_positive_for_otm(market):
    """OTM cap (strike > forward) still has time value."""
    cap = Cap(1_000_000, 0.05, 5.0, 2, 0.20).price(market)
    assert cap > 0


def test_floor_positive(market):
    floor = Floor(1_000_000, 0.04, 5.0, 2, 0.20).price(market)
    assert floor > 0


def test_swaption_payer_above_zero(market):
    p = Swaption(1_000_000, 0.03, 1.0, 5.0, 2, 0.20, payer=True).price(market)
    assert p > 0


def test_swaption_put_call_parity(market):
    """Payer - Receiver swaption ≈ forward swap value (same K)."""
    N, K, To, Tn, freq = 1_000_000, 0.03, 1.0, 5.0, 2
    payer = Swaption(N, K, To, Tn, freq, 0.20, payer=True).price(market)
    receiver = Swaption(N, K, To, Tn, freq, 0.20, payer=False).price(market)
    # Forward swap = annuity * (par - K) ; payer - receiver = annuity * (par - K)
    dt = 1 / freq
    n = int(round(Tn * freq))
    annuity = dt * sum(market.discount(To + i * dt) for i in range(1, n + 1))
    df0, dfT = market.discount(To), market.discount(To + Tn)
    par = (df0 - dfT) / annuity
    fwd_swap = N * annuity * (par - K)
    assert abs((payer - receiver) - fwd_swap) < N * 1e-4


def test_range_accrual_within_bond_bounds(market):
    """RA pays principal + (something between 0 and full coupon stream)."""
    N, T = 1_000_000.0, 5.0
    ra = RangeAccrual(N, 0.02, 0.05, 0.05, T, 4, 0.20).price(market)
    principal = N * market.discount(T)
    # full coupon stream upper bound (always in range)
    full_coupons = sum(N * 0.05 * 0.25 * market.discount(i * 0.25)
                       for i in range(1, int(T * 4) + 1))
    assert principal <= ra <= principal + full_coupons + 1.0


def test_range_accrual_invalid_range():
    with pytest.raises(ValueError):
        RangeAccrual(1_000_000, 0.05, 0.02, 0.05, 5.0, 4, 0.20).price(
            MarketData(spot=100, risk_free_rate=0.03, volatility=0.20)
        )
