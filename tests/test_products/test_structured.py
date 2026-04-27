"""Sanity tests for structured equity products."""
import math

import pytest

from pricer.products.base import MarketData
from pricer.products.elementary.vanilla_option import VanillaOption
from pricer.products.structured.bonus_certificate import BonusCertificate
from pricer.products.structured.capital_protected_note import CapitalProtectedNote
from pricer.products.structured.phoenix_autocallable import PhoenixAutocallable
from pricer.products.structured.reverse_convertible import ReverseConvertible
from pricer.products.structured.twin_win import TwinWin


@pytest.fixture
def market():
    return MarketData(spot=100, risk_free_rate=0.03, volatility=0.20)


def test_reverse_convertible_decomposition(market):
    """RC = bond(1+cT) - (N/K) * Put(K)."""
    N, K, c, T = 1000.0, 100.0, 0.08, 1.0
    rc = ReverseConvertible(N, K, c, T).price(market)
    bond = N * (1 + c * T) * math.exp(-market.risk_free_rate * T)
    put = VanillaOption(K, T, "put").price(market)
    assert abs(rc - (bond - (N / K) * put)) < 1e-6


def test_capital_protected_note_floor(market):
    """CPN >= protection * notional * DF (zero-vol limit price = floor)."""
    N, K, T, prot = 1000.0, 100.0, 3.0, 1.0
    cpn = CapitalProtectedNote(N, K, T, prot, 0.5).price(market)
    floor = N * prot * math.exp(-market.risk_free_rate * T)
    assert cpn >= floor


def test_bonus_certificate_above_zero(market):
    bc = BonusCertificate(1000, 100, 1.10, 0.70, 2.0, n_paths=10_000).price(market)
    assert bc > 0


def test_twin_win_above_barrier(market):
    """At-the-money TwinWin should price above zero and below 2*notional."""
    tw = TwinWin(1000, 100, 0.7, 1.0, 1.0, 2.0, n_paths=10_000).price(market)
    assert 0 < tw < 2000


def test_phoenix_above_zero(market):
    p = PhoenixAutocallable(
        1000, 100, 1.0, 0.7, 0.6, 0.08, [1.0, 2.0, 3.0, 4.0, 5.0], True,
        n_paths=10_000,
    ).price(market)
    assert p > 0
