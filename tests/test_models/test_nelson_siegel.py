import numpy as np
from pricer.models.rate_models.nelson_siegel import NelsonSiegelModel


def test_spot_rate_shape():
    model = NelsonSiegelModel(beta0=0.04, beta1=-0.02, beta2=0.01, tau=2.0)
    maturities = [0.25, 1, 2, 5, 10, 30]
    rates = [model.spot_rate(T) for T in maturities]
    assert all(r > 0 for r in rates)


def test_calibration_reduces_error():
    np.random.seed(0)
    true = NelsonSiegelModel(beta0=0.04, beta1=-0.015, beta2=0.01, tau=2.5)
    mats = np.array([0.5, 1, 2, 3, 5, 7, 10, 20])
    market_rates = np.array([true.spot_rate(T) for T in mats])

    fitted = NelsonSiegelModel().fit(mats, market_rates)
    residuals = np.array([fitted.spot_rate(T) for T in mats]) - market_rates
    assert np.max(np.abs(residuals)) < 1e-4
