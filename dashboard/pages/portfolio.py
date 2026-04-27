from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from pricer.data.loaders import load_portfolio_from_excel, load_yield_curve
from pricer.models.rate_models.nelson_siegel import NelsonSiegelModel
from pricer.portfolio.aggregator import PortfolioAggregator
from pricer.products.base import MarketData

INVENTORY_PATH = Path(__file__).resolve().parents[2] / "data" / "portfolios" / "Inventaire.xlsx"


def render() -> None:
    st.header("🗂️ Portfolio Dashboard")

    with st.sidebar:
        st.subheader("Market parameters")
        spot = st.number_input("Spot (S)", value=100.0)
        rate = st.number_input("Risk-free rate", value=0.03, format="%.4f")
        vol = st.number_input("Volatility (σ)", value=0.20, format="%.2f")
        use_curve = st.checkbox("Use loaded yield curve", value=True)

    discount_curve = None
    if use_curve:
        try:
            curve_df = load_yield_curve()
            ns = NelsonSiegelModel().fit(curve_df["maturity"].values,
                                         curve_df["rate"].values)
            discount_curve = ns.discount_factor
            st.caption(f"Curve fit: β0={ns.beta0:.3f} β1={ns.beta1:.3f} "
                       f"β2={ns.beta2:.3f} τ={ns.tau:.2f}")
        except Exception as e:
            st.warning(f"Could not load curve: {e}")

    market = MarketData(spot=spot, risk_free_rate=rate, volatility=vol,
                        discount_curve=discount_curve)

    upload = st.file_uploader("Upload portfolio inventory (Excel)", type=["xlsx"])
    path = upload if upload else (INVENTORY_PATH if INVENTORY_PATH.exists() else None)

    if path is None:
        st.info("No inventory found. Run `python scripts/generate_sample_data.py` "
                "to create one in `data/portfolios/Inventaire.xlsx`.")
        return

    portfolios = load_portfolio_from_excel(path)
    if not portfolios:
        st.error("No portfolios parsed. Check the Excel format.")
        return

    agg = PortfolioAggregator(portfolios)

    st.subheader("Aggregated risk")
    df = agg.aggregate(market)
    st.dataframe(
        df.style.format("{:,.2f}").highlight_max(axis=0, color="lightgreen")
            .highlight_min(axis=0, color="lightsalmon"),
        use_container_width=True,
    )

    nav = agg.nav_breakdown(market)
    fig = px.bar(nav.reset_index(), x="index", y="NAV",
                 title="NAV by Portfolio", labels={"index": "Portfolio"})
    st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("Position-level detail")
    pf_name = st.selectbox("Portfolio", [p.name for p in portfolios])
    pf = next(p for p in portfolios if p.name == pf_name)
    rows = []
    for pos in pf.positions:
        try:
            px_unit = pos.product.price(market)
        except Exception as e:
            px_unit = float("nan")
            st.warning(f"{pos.label}: {e}")
        rows.append({
            "label": pos.label,
            "product": type(pos.product).__name__,
            "qty": pos.quantity,
            "price": px_unit,
            "pv": pos.quantity * px_unit if px_unit == px_unit else float("nan"),
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
