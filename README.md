# Structured Products Pricer

Multi-product financial pricer — Master 272 Ingénierie Économique et Financière, Paris Dauphine (2026).

## Products covered

| Category | Products |
|---|---|
| Elementary | Zero-Coupon Bond, Vanilla European Call/Put |
| Static / Dynamic replication | Coupon Bond, IR Swap, Call Spread, Put Spread, Butterfly |
| Path-dependent | Barrier (KO/KI), Asian (arithmetic & geometric), Lookback (fixed / floating strike), Cliquet |
| Digital | Cash-or-nothing, Asset-or-nothing |
| Structured equity | Autocallable, Phoenix Autocallable, Reverse Convertible, Capital Protected Note, Bonus Certificate, Twin-Win |
| Rates exotics | Cap, Floor, Caplet, Floorlet, Swaption, **Range Accrual** (extra rates exotic) |

## Architecture

```
src/pricer/
├── products/
│   ├── elementary/      # ZCB, vanilla options
│   ├── structured/      # Coupon bond, swap, strategies, barrier, autocall,
│   │                    # phoenix, reverse-convertible, CPN, bonus, twin-win
│   ├── exotic/          # Asian, Lookback, Digital, Cliquet
│   └── rates_exotic/    # Cap, Floor, Swaption, Range Accrual
├── models/              # Black-Scholes, Heston, Nelson-Siegel, Vasicek
├── calibration/         # Vol surface (BS-IV / Heston) + rate curve (NS / Vasicek)
├── risk/                # Greeks & maturity × strike grid
├── portfolio/           # Inventory + aggregator (4 portfolios)
└── data/                # Market data loaders (FRED, yfinance, alphavantage)
dashboard/               # Streamlit dashboard (Pricing, Risk, Portfolio, Calibration, Data)
scripts/
├── fetch_data.py             # pull live data via APIs
└── generate_sample_data.py   # offline sample data + 4 portfolios
```

## Setup

```bash
# Install Poetry (if not already installed)
pip install poetry

# Install dependencies
poetry install

# Copy and fill in API keys
cp .env.example .env

# Generate offline sample data (works without API keys)
poetry run python scripts/generate_sample_data.py

# OR fetch live market data (needs FRED + Alpha Vantage keys)
poetry run python scripts/fetch_data.py

# Launch dashboard
poetry run streamlit run dashboard/app.py
```

## Data sources

- **Rates**: FRED API (`fredapi`)
- **Stocks**: Yahoo Finance (`yfinance`)
- **Options panel**: Alpha Vantage (`alphavantage`)
- **Portfolios**: `data/portfolios/`

## Running tests

```bash
poetry run pytest
```
