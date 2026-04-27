"""Sanity tests for the equity exotic options."""
import math

import pytest

from pricer.products.base import MarketData
from pricer.products.elementary.vanilla_option import VanillaOption
from pricer.products.exotic.asian_option import AsianOption
from pricer.products.exotic.cliquet_option import CliquetOption
from pricer.products.exotic.digital_option import DigitalOption
from pricer.products.exotic.lookback_option import LookbackOption


@pytest.fixture
def market():
    return MarketData(spot=100, risk_free_rate=0.03, volatility=0.20, dividend_yield=0.0)


# ---------- Asian ----------
def test_asian_arithmetic_below_vanilla(market):
    """Asian (averaged) option < European vanilla on same strike."""
    K, T = 100.0, 1.0
    asian = AsianOption(K, T, "call", "arithmetic", n_fixings=12, n_paths=20_000).price(market)
    vanilla = VanillaOption(K, T, "call").price(market)
    assert 0 < asian < vanilla


def test_asian_geometric_closed_form_positive(market):
    p = AsianOption(100, 1.0, "call", "geometric", n_fixings=12).price(market)
    assert p > 0


def test_asian_arith_geq_geom(market):
    """Arithmetic mean >= geometric mean -> arith Asian call >= geom Asian call."""
    K, T = 100.0, 1.0
    arith = AsianOption(K, T, "call", "arithmetic", 12, n_paths=40_000).price(market)
    geom = AsianOption(K, T, "call", "geometric", 12).price(market)
    assert arith >= geom - 0.05  # MC noise tolerance


# ---------- Lookback ----------
def test_lookback_call_positive(market):
    p = LookbackOption(1.0, "call", "floating").price(market)
    assert p > 0


def test_lookback_call_above_vanilla(market):
    """Floating-strike lookback call >= vanilla ATM call (always exercised optimally)."""
    lb = LookbackOption(1.0, "call", "floating").price(market)
    vn = VanillaOption(100, 1.0, "call").price(market)
    assert lb >= vn


# ---------- Digital ----------
def test_digital_call_put_parity(market):
    """Cash digital call + cash digital put = exp(-rT) (with same K, Q=1)."""
    K, T = 100.0, 1.0
    c = DigitalOption(K, T, "call", 1.0, "cash").price(market)
    p = DigitalOption(K, T, "put", 1.0, "cash").price(market)
    assert abs(c + p - math.exp(-market.risk_free_rate * T)) < 1e-8


def test_digital_asset_call_below_spot(market):
    p = DigitalOption(100, 1.0, "call", 1.0, "asset").price(market)
    assert 0 < p < market.spot


# ---------- Cliquet ----------
def test_cliquet_global_floor_lower_bound(market):
    """Cliquet PV >= notional * global_floor * exp(-rT)."""
    N, T, gf = 1000.0, 5.0, 0.0
    p = CliquetOption(N, T, 5, 0.05, -0.05, gf, n_paths=20_000).price(market)
    lb = N * gf * math.exp(-market.risk_free_rate * T)
    assert p >= lb - 1.0
