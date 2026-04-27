import math
import pytest
from pricer.models.black_scholes import BlackScholesModel


def test_call_price_known_value():
    price = BlackScholesModel.call_price(S=100, K=100, T=1, r=0.05, sigma=0.2)
    assert abs(price - 10.4506) < 0.01


def test_put_call_parity():
    S, K, T, r, sigma = 100, 95, 0.5, 0.04, 0.25
    call = BlackScholesModel.call_price(S, K, T, r, sigma)
    put = BlackScholesModel.put_price(S, K, T, r, sigma)
    assert abs(call - put - (S - K * math.exp(-r * T))) < 1e-6


def test_implied_vol_roundtrip():
    S, K, T, r, sigma = 100, 100, 1.0, 0.05, 0.20
    price = BlackScholesModel.call_price(S, K, T, r, sigma)
    iv = BlackScholesModel.implied_vol(price, S, K, T, r, "call")
    assert abs(iv - sigma) < 1e-5
