# Architecture Technique

## Vue d'ensemble

```
structured-products-pricer/
├── src/pricer/          # Package Python principal
│   ├── products/        # Produits financiers (hiérarchie OOP)
│   │   ├── base.py      # Classe abstraite Product + MarketData
│   │   ├── elementary/  # ZCB, Vanilla Option (BS analytique)
│   │   └── structured/  # CouponBond, Swap, Spreads, Barrier, Autocallable
│   ├── models/          # Modèles de pricing
│   │   ├── black_scholes.py   # Prix BS + IV implicite (Brent)
│   │   ├── heston.py          # Modèle de Heston (intégrale de Fourier)
│   │   └── rate_models/
│   │       ├── nelson_siegel.py  # Calibration courbe de taux
│   │       └── vasicek.py        # Modèle de taux court
│   ├── calibration/     # Calibration des modèles
│   │   ├── vol_calibration.py   # Surface IV + calibration Heston
│   │   └── rate_calibration.py  # Ajustement courbe de taux
│   ├── risk/
│   │   └── greeks.py    # Grille risque maturité × strike (FD ou analytique)
│   ├── portfolio/
│   │   ├── portfolio.py    # Portefeuille = liste de positions
│   │   └── aggregator.py  # NAV et grecs agrégés multi-portefeuilles
│   └── data/
│       ├── market_data.py  # Fetchers FRED / yfinance / AlphaVantage
│       └── loaders.py      # Chargement inventaire Excel → Portfolio
├── dashboard/           # Application Streamlit
│   ├── app.py           # Point d'entrée + routage
│   └── pages/
│       ├── pricing.py      # Interface pricing produit par produit
│       ├── risk.py         # Heatmap grecs sur grille K × T
│       ├── portfolio.py    # Dashboard agrégé + graphique NAV
│       └── calibration.py  # Calibration interactive courbe / surface vol
├── scripts/
│   └── fetch_data.py    # Téléchargement données marché
└── tests/               # Tests unitaires pytest
```

## Principe d'extensibilité

Pour ajouter un nouveau produit :
1. Créer une classe dans `src/pricer/products/` héritant de `Product`
2. Implémenter `price(market: MarketData) -> float`
3. (Optionnel) Override `greeks()` pour version analytique
4. Enregistrer dans `src/pricer/products/__init__.py`

Pour ajouter un nouveau modèle :
1. Créer une classe dans `src/pricer/models/`
2. Exposer au moins `price()` ou les méthodes de calibration
3. Brancher dans `VolSurfaceCalibrator` ou `RateCurveCalibrator`

## Flux de données

```
FRED / yfinance / AlphaVantage
        ↓
  MarketDataFetcher   →   data/raw/
        ↓
  RateCurveCalibrator / VolSurfaceCalibrator
        ↓
  MarketData (spot, r, σ, q)
        ↓
  Product.price() / Product.greeks()
        ↓
  Portfolio.nav() / PortfolioAggregator
        ↓
  Streamlit Dashboard
```
