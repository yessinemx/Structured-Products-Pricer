# Documentation Fonctionnelle

## Objectif

Application scalable de pricing multi-produits pour le Master 272 (Paris Dauphine, 2026).  
Architecture orientée objet : l'ajout d'un nouveau produit ou d'un nouveau modèle se fait en héritant d'une classe abstraite, sans modifier le code existant.

## Modules

### Pricing (`dashboard → Pricing`)
- Sélection du produit dans un menu déroulant
- Saisie des paramètres marché dans la barre latérale (S, r, σ, q)
- Calcul du prix et des grecs en un clic
- Produits disponibles : ZCB, Vanilla, Coupon Bond, Swap, Call/Put Spread, Butterfly, Barrier (KO/KI), Autocallable

### Risque (`dashboard → Risk`)
- Grille de grecs sur une matrice maturité × strike
- Heatmap interactive (Plotly)
- Export du tableau de données

### Portefeuille (`dashboard → Portfolio`)
- Chargement d'un inventaire Excel (4 portefeuilles, un par feuille)
- Calcul de la NAV et des grecs agrégés par portefeuille et en total
- Graphique en barres NAV par portefeuille

### Calibration (`dashboard → Calibration`)
- **Courbe de taux** : ajustement Nelson-Siegel ou Vasicek à des taux de marché saisis manuellement ou importés
- **Surface de vol** : calcul des volatilités implicites BS sur un panel d'options, visualisation en heatmap

## Données d'entrée

| Source | Données | API |
|--------|---------|-----|
| FRED | Courbe de taux US (DGS3MO → DGS30) | `fredapi` |
| Yahoo Finance | Historique de prix d'actions | `yfinance` |
| Alpha Vantage | Panel d'options | REST |
| Excel | Inventaire des 4 portefeuilles | `openpyxl` |

Les clés API sont stockées dans `.env` (non versionné).

## Lancement

```bash
poetry install
cp .env.example .env   # remplir les clés API
poetry run python scripts/fetch_data.py
poetry run streamlit run dashboard/app.py
```
