import sys
from pathlib import Path

# Make `dashboard.*` and `pricer.*` importable no matter how Streamlit was launched.
_ROOT = Path(__file__).resolve().parents[1]
for p in (_ROOT, _ROOT / "src"):
    sp = str(p)
    if sp not in sys.path:
        sys.path.insert(0, sp)

import streamlit as st

st.set_page_config(
    page_title="Structured Products Pricer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📈 Structured Products Pricer")
st.caption("Master 272 — Ingénierie Économique et Financière, Paris Dauphine (2026)")

PAGES = {
    "🏠 Home": None,
    "💰 Pricing": "dashboard.pages.pricing",
    "📊 Risk": "dashboard.pages.risk",
    "🗂️ Portfolio": "dashboard.pages.portfolio",
    "🔧 Calibration": "dashboard.pages.calibration",
    "📦 Market Data": "dashboard.pages.data",
}

st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", list(PAGES.keys()))

if page == "🏠 Home":
    st.markdown("""
    ## Welcome

    Multi-product pricer covering:

    | Family | Products |
    |---|---|
    | **Elementary** | Zero-Coupon Bond, Vanilla Call/Put |
    | **Linear / strategies** | Coupon Bond, IR Swap, Call/Put Spread, Butterfly |
    | **Path-dependent** | Barrier (KO/KI), Asian, Lookback, Cliquet |
    | **Digital** | Cash-or-nothing, Asset-or-nothing |
    | **Structured equity** | Autocallable, Phoenix Autocallable, Reverse Convertible, Capital Protected Note, Bonus Certificate, Twin-Win |
    | **Rates exotics** | Cap, Floor, Swaption, **Range Accrual** |

    Use the sidebar to navigate:
    - **Pricing** — price any product, see Greeks/PV
    - **Risk** — Greeks on a maturity × strike grid + scenario bumps
    - **Portfolio** — load 4 inventories, aggregated NAV / risk
    - **Calibration** — fit Nelson-Siegel / Vasicek and Black-Scholes / Heston
    - **Market Data** — load yield curve, vol panel, stock history
    """)
else:
    import importlib
    mod = importlib.import_module(PAGES[page])
    mod.render()


def main() -> None:
    pass  # entry point used by `poetry run dashboard`
