import math
import pytest
from pricer.products.base import MarketData
from pricer.products.elementary.vanilla_option import VanillaOption

MARKET = MarketData(spot=100.0, risk_free_rate=0.05, volatility=0.20)


def test_call_price_atm():
    opt = VanillaOption(strike=100.0, maturity=1.0, option_type="call")
    price = opt.price(MARKET)
    assert 8.0 < price < 12.0  # rough ATM sanity check


def test_put_call_parity():
    K, T = 100.0, 1.0
    call = VanillaOption(K, T, "call").price(MARKET)
    put = VanillaOption(K, T, "put").price(MARKET)
    fwd = MARKET.spot * math.exp(-0 * T) - K * math.exp(-MARKET.risk_free_rate * T)
    assert abs((call - put) - fwd) < 1e-6


def test_greeks_keys():
    opt = VanillaOption(100.0, 1.0, "call")
    g = opt.greeks(MARKET)
    assert {"price", "delta", "gamma", "vega", "theta", "rho"} == set(g.keys())


def test_delta_call_in_range():
    opt = VanillaOption(100.0, 1.0, "call")
    assert 0 < opt.greeks(MARKET)["delta"] < 1
