"""Generate offline sample data so the dashboard runs without API keys.

Produces:
  data/processed/yield_curve.csv     -- snapshot zero-rate curve
  data/processed/vol_panel.csv       -- option panel for vol surface calibration
  data/raw/stocks/AAPL.csv           -- synthetic stock history (GBM)
  data/portfolios/Inventaire.xlsx    -- 4 sample portfolios covering all products
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def write_yield_curve() -> None:
    out = DATA / "processed" / "yield_curve.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame({
        "maturity": [0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30],
        "rate": [0.0525, 0.0530, 0.0510, 0.0470, 0.0440, 0.0420, 0.0420, 0.0430, 0.0445, 0.0440],
    })
    df.to_csv(out, index=False)
    print(f"wrote {out}")


def write_vol_panel() -> None:
    """Synthetic option panel with a smile and a small term-structure slope."""
    S, r = 100.0, 0.03
    strikes = np.array([80, 90, 95, 100, 105, 110, 120], dtype=float)
    maturities = np.array([0.25, 0.5, 1.0, 2.0])
    rows = []
    for T in maturities:
        for K in strikes:
            moneyness = np.log(K / S)
            iv = 0.20 + 0.15 * moneyness ** 2 - 0.05 * moneyness + 0.02 * (T - 1.0)
            iv = max(iv, 0.05)
            d1 = (np.log(S / K) + (r + 0.5 * iv ** 2) * T) / (iv * np.sqrt(T))
            d2 = d1 - iv * np.sqrt(T)
            from scipy.stats import norm
            call = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
            rows.append({"strike": K, "maturity": T, "market_price": round(float(call), 4),
                         "option_type": "call"})
    out = DATA / "processed" / "vol_panel.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"wrote {out}")


def write_stock_history() -> None:
    rng = np.random.default_rng(42)
    n = 252 * 3
    dates = pd.bdate_range(end=pd.Timestamp.today(), periods=n)
    mu, sigma, S0 = 0.08, 0.22, 150.0
    dt = 1 / 252
    z = rng.standard_normal(n)
    rets = (mu - 0.5 * sigma ** 2) * dt + sigma * np.sqrt(dt) * z
    prices = S0 * np.exp(np.cumsum(rets))
    out = DATA / "raw" / "stocks" / "AAPL.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"date": dates, "close": prices}).to_csv(out, index=False)
    print(f"wrote {out}")


def write_inventory() -> None:
    out = DATA / "portfolios" / "Inventaire.xlsx"
    out.parent.mkdir(parents=True, exist_ok=True)

    pf1 = pd.DataFrame([
        {"product_type": "VanillaOption", "quantity": 100, "label": "ATM Call 1Y",
         "strike": 100, "maturity": 1.0, "option_type": "call"},
        {"product_type": "VanillaOption", "quantity": 100, "label": "OTM Put 6M",
         "strike": 90, "maturity": 0.5, "option_type": "put"},
        {"product_type": "ZeroCouponBond", "quantity": 10, "label": "ZCB 5Y",
         "face_value": 1000, "maturity": 5.0},
    ])
    pf2 = pd.DataFrame([
        {"product_type": "CouponBond", "quantity": 5, "label": "5Y 5% bond",
         "face_value": 1000, "coupon_rate": 0.05, "maturity": 5.0, "frequency": 2},
        {"product_type": "Swap", "quantity": 1, "label": "5Y payer swap",
         "notional": 1_000_000, "fixed_rate": 0.03, "maturity": 5.0, "frequency": 2,
         "payer": True},
        {"product_type": "Cap", "quantity": 1, "label": "5Y 4% cap",
         "notional": 1_000_000, "strike_rate": 0.04, "maturity": 5.0, "frequency": 2,
         "vol": 0.20},
    ])
    pf3 = pd.DataFrame([
        {"product_type": "CallSpread", "quantity": 50, "label": "100/110 1Y",
         "strike_low": 100, "strike_high": 110, "maturity": 1.0},
        {"product_type": "Butterfly", "quantity": 20, "label": "90/100/110 1Y",
         "strike_low": 90, "strike_mid": 100, "strike_high": 110, "maturity": 1.0},
        {"product_type": "BarrierOption", "quantity": 30, "label": "Down-and-Out call",
         "strike": 100, "barrier": 80, "maturity": 1.0,
         "barrier_type": "DO", "option_type": "call"},
        {"product_type": "AsianOption", "quantity": 20, "label": "Asian call 1Y",
         "strike": 100, "maturity": 1.0, "option_type": "call",
         "n_fixings": 12, "averaging": "arithmetic"},
        {"product_type": "DigitalOption", "quantity": 50, "label": "Cash digital 6M",
         "strike": 105, "maturity": 0.5, "option_type": "call",
         "cash_payoff": 1.0, "style": "cash"},
    ])
    pf4 = pd.DataFrame([
        {"product_type": "Autocallable", "quantity": 10, "label": "5Y autocall 100/70",
         "notional": 1000, "strike": 100, "autocall_barrier": 1.0,
         "protection_barrier": 0.7, "coupon": 0.08,
         "observation_dates": "1,2,3,4,5"},
        {"product_type": "PhoenixAutocallable", "quantity": 10, "label": "Phoenix 5Y",
         "notional": 1000, "strike": 100, "autocall_barrier": 1.0,
         "coupon_barrier": 0.7, "protection_barrier": 0.6, "coupon": 0.08,
         "observation_dates": "1,2,3,4,5", "memory": True},
        {"product_type": "ReverseConvertible", "quantity": 10, "label": "RC 1Y 8%",
         "notional": 1000, "strike": 100, "coupon_rate": 0.08, "maturity": 1.0},
        {"product_type": "CapitalProtectedNote", "quantity": 10, "label": "CPN 100% / 50% participation",
         "notional": 1000, "strike": 100, "maturity": 3.0,
         "protection": 1.0, "participation": 0.5},
        {"product_type": "BonusCertificate", "quantity": 10, "label": "Bonus 110 / 70",
         "notional": 1000, "strike": 100, "bonus_level": 1.10,
         "barrier": 0.70, "maturity": 2.0},
        {"product_type": "TwinWin", "quantity": 10, "label": "TwinWin 110 / 70",
         "notional": 1000, "strike": 100, "barrier": 0.70,
         "participation_up": 1.0, "participation_down": 1.0, "maturity": 2.0},
        {"product_type": "LookbackOption", "quantity": 10, "label": "FloatLB call 1Y",
         "maturity": 1.0, "option_type": "call", "style": "floating"},
        {"product_type": "Swaption", "quantity": 1, "label": "1Yx5Y payer swaption",
         "option_maturity": 1.0, "swap_tenor": 5.0, "fixed_rate": 0.03,
         "notional": 1_000_000, "vol": 0.20, "frequency": 2, "payer": True},
        {"product_type": "RangeAccrual", "quantity": 1, "label": "RA 5Y 2-5%",
         "notional": 1_000_000, "lower_rate": 0.02, "upper_rate": 0.05,
         "coupon": 0.05, "maturity": 5.0, "frequency": 4, "vol": 0.20},
    ])

    with pd.ExcelWriter(out, engine="openpyxl") as xl:
        pf1.to_excel(xl, sheet_name="Portfolio_Vanilla", index=False)
        pf2.to_excel(xl, sheet_name="Portfolio_Rates", index=False)
        pf3.to_excel(xl, sheet_name="Portfolio_Strategies", index=False)
        pf4.to_excel(xl, sheet_name="Portfolio_Structured", index=False)
    print(f"wrote {out}")


if __name__ == "__main__":
    write_yield_curve()
    write_vol_panel()
    write_stock_history()
    write_inventory()
    print("\nSample data generated.")
