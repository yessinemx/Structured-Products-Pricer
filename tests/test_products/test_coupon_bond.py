from pricer.products.base import MarketData
from pricer.products.elementary.zero_coupon_bond import ZeroCouponBond
from pricer.products.structured.coupon_bond import CouponBond

MARKET = MarketData(spot=100.0, risk_free_rate=0.05, volatility=0.20)


def test_coupon_bond_at_par_when_rate_equals_coupon():
    """A par bond priced at the coupon rate should be worth face value."""
    bond = CouponBond(face_value=1000.0, coupon_rate=0.05, maturity=5.0, frequency=1)
    price = bond.price(MARKET)
    assert abs(price - 1000.0) < 1e-4


def test_duration_less_than_maturity():
    bond = CouponBond(1000.0, 0.05, 10.0, 2)
    assert bond.duration(MARKET) < 10.0
