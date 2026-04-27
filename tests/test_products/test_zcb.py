import math
from pricer.products.base import MarketData
from pricer.products.elementary.zero_coupon_bond import ZeroCouponBond

MARKET = MarketData(spot=100.0, risk_free_rate=0.05, volatility=0.20)


def test_zcb_price():
    zcb = ZeroCouponBond(face_value=1000.0, maturity=5.0)
    expected = 1000.0 * math.exp(-0.05 * 5)
    assert abs(zcb.price(MARKET) - expected) < 1e-8


def test_zcb_duration_equals_maturity():
    zcb = ZeroCouponBond(1000.0, 7.0)
    assert zcb.duration(MARKET) == 7.0
