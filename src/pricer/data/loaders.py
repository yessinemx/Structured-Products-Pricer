"""Loaders for portfolio inventories and processed market data."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

from ..portfolio.portfolio import Portfolio
from ..products.elementary.vanilla_option import VanillaOption
from ..products.elementary.zero_coupon_bond import ZeroCouponBond
from ..products.structured.autocallable import Autocallable
from ..products.structured.barrier_option import BarrierOption
from ..products.structured.coupon_bond import CouponBond
from ..products.structured.option_strategies import Butterfly, CallSpread, PutSpread
from ..products.structured.swap import Swap

try:  # exotics & rates exotics may be added incrementally
    from ..products.exotic.asian_option import AsianOption
    from ..products.exotic.lookback_option import LookbackOption
    from ..products.exotic.digital_option import DigitalOption
    from ..products.exotic.cliquet_option import CliquetOption
    from ..products.structured.reverse_convertible import ReverseConvertible
    from ..products.structured.capital_protected_note import CapitalProtectedNote
    from ..products.structured.bonus_certificate import BonusCertificate
    from ..products.structured.phoenix_autocallable import PhoenixAutocallable
    from ..products.structured.twin_win import TwinWin
    from ..products.rates_exotic.cap_floor import Cap, Floor
    from ..products.rates_exotic.swaption import Swaption
    from ..products.rates_exotic.range_accrual import RangeAccrual
    _EXTRA = {
        "AsianOption": AsianOption,
        "LookbackOption": LookbackOption,
        "DigitalOption": DigitalOption,
        "CliquetOption": CliquetOption,
        "ReverseConvertible": ReverseConvertible,
        "CapitalProtectedNote": CapitalProtectedNote,
        "BonusCertificate": BonusCertificate,
        "PhoenixAutocallable": PhoenixAutocallable,
        "TwinWin": TwinWin,
        "Cap": Cap,
        "Floor": Floor,
        "Swaption": Swaption,
        "RangeAccrual": RangeAccrual,
    }
except Exception:
    _EXTRA = {}

DATA_DIR = Path(__file__).resolve().parents[3] / "data"

_PRODUCT_MAP: dict = {
    "VanillaOption": VanillaOption,
    "ZeroCouponBond": ZeroCouponBond,
    "CouponBond": CouponBond,
    "Swap": Swap,
    "CallSpread": CallSpread,
    "PutSpread": PutSpread,
    "Butterfly": Butterfly,
    "BarrierOption": BarrierOption,
    "Autocallable": Autocallable,
    **_EXTRA,
}


def _coerce_row(cls, row: pd.Series) -> dict:
    """Drop NaNs, columns not in the dataclass, coerce list-strings & types."""
    import dataclasses

    if dataclasses.is_dataclass(cls):
        fields_by_name = {f.name: f.type for f in dataclasses.fields(cls)}
    else:
        fields_by_name = {}

    params: dict = {}
    for k, v in row.items():
        if k in ("product_type", "quantity", "label"):
            continue
        if fields_by_name and k not in fields_by_name:
            continue
        if v is None or (isinstance(v, float) and math.isnan(v)):
            continue
        if isinstance(v, str) and "," in v and (k.endswith("dates") or k.endswith("times")):
            params[k] = [float(x.strip()) for x in v.split(",") if x.strip()]
            continue

        # type coercion based on the annotation string
        ann = str(fields_by_name.get(k, ""))
        if "int" in ann and "float" not in ann:
            try:
                params[k] = int(v)
                continue
            except (TypeError, ValueError):
                pass
        if "bool" in ann:
            if isinstance(v, str):
                params[k] = v.strip().lower() in ("1", "true", "yes", "y")
            else:
                params[k] = bool(v)
            continue
        params[k] = v
    return params


def load_portfolio_from_excel(path: str | Path) -> list[Portfolio]:
    """Load N portfolio inventories from an Excel file (one sheet per portfolio)."""
    xl = pd.ExcelFile(path)
    portfolios: list[Portfolio] = []
    for sheet in xl.sheet_names:
        df = xl.parse(sheet)
        pf = Portfolio(name=sheet)
        for _, row in df.iterrows():
            cls = _PRODUCT_MAP.get(str(row.get("product_type", "")).strip())
            if cls is None:
                continue
            params = _coerce_row(cls, row)
            try:
                product = cls(**params)
            except TypeError as e:
                print(f"[loader] skip {row.get('product_type')} on {sheet}: {e}")
                continue
            pf.add_position(product, float(row.get("quantity", 1.0)),
                            str(row.get("label", "") or ""))
        portfolios.append(pf)
    return portfolios


def load_yield_curve(path: str | Path | None = None) -> pd.DataFrame:
    """Load a snapshot yield curve from CSV (columns: maturity, rate)."""
    p = Path(path) if path else DATA_DIR / "processed" / "yield_curve.csv"
    if p.exists():
        df = pd.read_csv(p)
    else:
        df = pd.DataFrame({
            "maturity": [0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30],
            "rate": [0.0525, 0.0530, 0.0510, 0.0470, 0.0440, 0.0420, 0.0420, 0.0430, 0.0445, 0.0440],
        })
    return df.sort_values("maturity").reset_index(drop=True)


def load_stock_history(ticker: str, path: str | Path | None = None) -> pd.DataFrame:
    """Load cached stock history; return columns: date, close."""
    p = Path(path) if path else DATA_DIR / "raw" / "stocks" / f"{ticker}.csv"
    if not p.exists():
        return pd.DataFrame(columns=["date", "close"])
    df = pd.read_csv(p, parse_dates=["date"]).dropna()
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    return df.dropna().reset_index(drop=True)


def load_vol_panel(path: str | Path) -> pd.DataFrame:
    """Load a vol surface panel (CSV with strike, maturity, market_price, option_type)."""
    df = pd.read_csv(path)
    needed = {"strike", "maturity", "market_price", "option_type"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"vol panel missing columns: {missing}")
    return df


def realised_volatility(prices: pd.Series, window: int = 252) -> float:
    """Annualised vol from log returns of a price series."""
    s = pd.to_numeric(prices, errors="coerce").dropna().tail(window + 1)
    if len(s) < 2:
        return float("nan")
    rets = np.log(s / s.shift(1)).dropna()
    return float(rets.std() * (252 ** 0.5))
