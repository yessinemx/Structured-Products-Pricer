"""Fetch and cache all market data required by the pricer.

Falls back gracefully to the bundled sample data if API keys / network are missing.
"""
from pricer.data.market_data import MarketDataFetcher

fetcher = MarketDataFetcher()

print("Fetching US treasury rates (FRED DGS series)...")
for series in ["DGS3MO", "DGS6MO", "DGS1", "DGS2", "DGS3", "DGS5", "DGS7", "DGS10", "DGS20", "DGS30"]:
    df = fetcher.fetch_rates(series)
    print(f"  {series}: {len(df)} rows")

print("\nBuilding snapshot yield curve...")
curve = fetcher.fetch_yield_curve()
print(curve)

print("\nFetching stock prices (yfinance)...")
for ticker in ["^GSPC", "AAPL", "MSFT", "SPY"]:
    df = fetcher.fetch_stock(ticker)
    print(f"  {ticker}: {len(df)} rows")

print("\nFetching options panel (Alpha Vantage)...")
for ticker in ["AAPL", "SPY"]:
    df = fetcher.fetch_options(ticker)
    print(f"  {ticker}: {len(df)} rows")

print("\nDone.")
