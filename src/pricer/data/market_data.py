import os
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path(__file__).resolve().parents[3] / "data"


class MarketDataFetcher:
    """Fetch and cache market data from FRED, yfinance, and Alpha Vantage.

    All methods fall back to a local CSV cache in `data/raw/` if the API call fails
    or no API key is configured, so the dashboard remains usable offline.
    """

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else DATA_DIR

    # ---------- Rates ----------
    def fetch_rates(self, series_id: str = "DGS10", start: str = "2020-01-01") -> pd.DataFrame:
        cache = self.data_dir / "raw" / "rates" / f"{series_id}.csv"
        try:
            from fredapi import Fred
            api_key = os.environ.get("FRED_API_KEY")
            if not api_key:
                raise RuntimeError("FRED_API_KEY not set")
            fred = Fred(api_key=api_key)
            series = fred.get_series(series_id, start).dropna()
            df = series.reset_index()
            df.columns = ["date", "rate"]
            df["rate"] = df["rate"].astype(float) / 100
            cache.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(cache, index=False)
            return df
        except Exception as e:
            print(f"[FRED] {series_id}: {e} -- falling back to cache")
            if cache.exists():
                return pd.read_csv(cache, parse_dates=["date"])
            return pd.DataFrame(columns=["date", "rate"])

    def fetch_yield_curve(
        self,
        series_ids: dict[float, str] | None = None,
        as_of: str | None = None,
    ) -> pd.DataFrame:
        """Build a snapshot yield curve (maturity in years -> rate) from FRED series.

        If `as_of` is None, takes the most recent available point per tenor.
        """
        if series_ids is None:
            series_ids = {
                0.25: "DGS3MO", 0.5: "DGS6MO", 1.0: "DGS1", 2.0: "DGS2",
                3.0: "DGS3", 5.0: "DGS5", 7.0: "DGS7", 10.0: "DGS10",
                20.0: "DGS20", 30.0: "DGS30",
            }
        rows = []
        for tenor, series in series_ids.items():
            df = self.fetch_rates(series)
            if df.empty:
                continue
            df["date"] = pd.to_datetime(df["date"])
            if as_of:
                snap = df[df["date"] <= pd.to_datetime(as_of)].tail(1)
            else:
                snap = df.tail(1)
            if not snap.empty:
                rows.append({"maturity": tenor, "rate": float(snap["rate"].iloc[0]),
                             "series": series, "date": snap["date"].iloc[0]})
        out = pd.DataFrame(rows).sort_values("maturity").reset_index(drop=True)
        cache = self.data_dir / "processed" / "yield_curve.csv"
        cache.parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(cache, index=False)
        return out

    # ---------- Stocks ----------
    def fetch_stock(self, ticker: str, start: str = "2020-01-01") -> pd.DataFrame:
        cache = self.data_dir / "raw" / "stocks" / f"{ticker}.csv"
        try:
            import yfinance as yf
            data = yf.download(ticker, start=start, auto_adjust=True, progress=False)
            if data.empty:
                raise RuntimeError(f"no data for {ticker}")
            df = data["Close"].reset_index()
            df.columns = ["date", "close"]
            cache.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(cache, index=False)
            return df
        except Exception as e:
            print(f"[yfinance] {ticker}: {e} -- falling back to cache")
            if cache.exists():
                return pd.read_csv(cache, parse_dates=["date"])
            return pd.DataFrame(columns=["date", "close"])

    def historical_volatility(self, ticker: str, window: int = 252) -> float:
        """Realised log-return volatility (annualised) of the last `window` days."""
        import numpy as np
        df = self.fetch_stock(ticker)
        if df.empty or len(df) < 2:
            return float("nan")
        prices = df["close"].astype(float).tail(window + 1)
        rets = np.log(prices / prices.shift(1)).dropna()
        return float(rets.std() * (252 ** 0.5))

    # ---------- Options panel ----------
    def fetch_options(self, ticker: str) -> pd.DataFrame:
        """Download options panel from Alpha Vantage and normalise the schema."""
        import requests
        cache = self.data_dir / "raw" / "options" / f"{ticker}_options.csv"
        api_key = os.environ.get("ALPHAVANTAGE_API_KEY", "")
        try:
            if not api_key:
                raise RuntimeError("ALPHAVANTAGE_API_KEY not set")
            url = (
                "https://www.alphavantage.co/query?function=HISTORICAL_OPTIONS"
                f"&symbol={ticker}&apikey={api_key}"
            )
            data = requests.get(url, timeout=30).json()
            df = pd.DataFrame(data.get("data", []))
            if df.empty:
                raise RuntimeError(f"empty payload for {ticker}")
            cache.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(cache, index=False)
            return df
        except Exception as e:
            print(f"[AlphaVantage] {ticker}: {e} -- falling back to cache")
            if cache.exists():
                return pd.read_csv(cache)
            return pd.DataFrame()

    def options_to_calibration_panel(self, ticker: str, spot: float) -> pd.DataFrame:
        """Convert Alpha Vantage options panel to columns the calibrator expects:
        strike, maturity (years), market_price (mid), option_type, implied_vol (if any).
        """
        df = self.fetch_options(ticker)
        if df.empty:
            return pd.DataFrame(columns=["strike", "maturity", "market_price", "option_type"])

        df = df.copy()
        df["expiration"] = pd.to_datetime(df.get("expiration"), errors="coerce")
        df["date"] = pd.to_datetime(df.get("date"), errors="coerce")
        df["maturity"] = (df["expiration"] - df["date"]).dt.days / 365.25
        for col in ("strike", "bid", "ask", "last", "implied_volatility"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        bid = df.get("bid", pd.Series(dtype=float))
        ask = df.get("ask", pd.Series(dtype=float))
        mid = (bid + ask) / 2
        last = df.get("last", pd.Series(dtype=float))
        df["market_price"] = mid.where(mid > 0, last)
        df["option_type"] = df.get("type", "call").astype(str).str.lower()

        keep = ["strike", "maturity", "market_price", "option_type"]
        if "implied_volatility" in df.columns:
            keep.append("implied_volatility")
        out = df[keep].dropna(subset=["strike", "maturity", "market_price"])
        out = out[(out["maturity"] > 1 / 365) & (out["market_price"] > 0)]
        return out.reset_index(drop=True)
