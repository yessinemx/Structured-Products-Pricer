import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pricer.products.base import MarketData
from pricer.products.elementary.vanilla_option import VanillaOption
from pricer.products.structured.barrier_option import BarrierOption
from pricer.products.exotic.asian_option import AsianOption
from pricer.products.exotic.digital_option import DigitalOption
from pricer.risk.greeks import RiskEngine


def render() -> None:
    st.header("📊 Risk — Maturity × Strike Grid")

    with st.sidebar:
        st.subheader("Market")
        spot = st.number_input("Spot (S)", value=100.0, step=1.0)
        rate = st.number_input("Risk-free rate", value=0.03, step=0.001, format="%.4f")
        vol = st.number_input("Volatility (σ)", value=0.20, step=0.01, format="%.2f")

    market = MarketData(spot=spot, risk_free_rate=rate, volatility=vol)
    engine = RiskEngine(market)

    c1, c2, c3 = st.columns(3)
    family = c1.selectbox("Product", ["Vanilla", "Barrier (DO)", "Asian", "Digital"])
    option_type = c2.selectbox("Type", ["call", "put"])
    greek = c3.selectbox("Greek", ["price", "delta", "gamma", "vega", "theta", "rho"])

    c1, c2, c3 = st.columns(3)
    K_min = c1.number_input("Strike min (% spot)", value=70) / 100
    K_max = c2.number_input("Strike max (% spot)", value=130) / 100
    n_strikes = c3.number_input("# strikes", value=15, step=1)

    c1, c2 = st.columns(2)
    T_max = c1.number_input("Max maturity (years)", value=2.0)
    n_T = c2.number_input("# maturities", value=5, step=1)

    strikes = np.linspace(spot * K_min, spot * K_max, int(n_strikes)).tolist()
    maturities = np.linspace(0.25, T_max, int(n_T)).tolist()

    if family == "Vanilla":
        factory = lambda K, T: VanillaOption(K, T, option_type)
    elif family == "Barrier (DO)":
        factory = lambda K, T: BarrierOption(K, spot * 0.7, T, "DO", option_type)
    elif family == "Asian":
        factory = lambda K, T: AsianOption(K, T, option_type, "geometric")
    else:
        factory = lambda K, T: DigitalOption(K, T, option_type, 1.0, "cash")

    with st.spinner("Computing risk matrix..."):
        df = engine.risk_matrix(factory, strikes, maturities)

    if greek not in df.columns:
        st.warning(f"{greek} not provided by this product, falling back to price.")
        greek = "price"

    pivot = df.pivot(index="maturity", columns="strike", values=greek)
    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=[f"{k:.1f}" for k in pivot.columns],
        y=[f"{t:.2f}Y" for t in pivot.index],
        colorscale="RdYlGn",
        colorbar=dict(title=greek.capitalize()),
    ))
    fig.update_layout(title=f"{greek.capitalize()} surface ({family} {option_type})",
                      xaxis_title="Strike", yaxis_title="Maturity")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(pivot.style.background_gradient(cmap="RdYlGn"), use_container_width=True)

    st.divider()
    st.subheader("Scenario bumps (single product)")
    K_sc = st.number_input("Strike for scenario", value=spot)
    T_sc = st.number_input("Maturity for scenario", value=1.0)
    bump = st.slider("Bump %", 0.5, 20.0, 5.0) / 100
    product = factory(K_sc, T_sc)
    res = engine.bump_and_reprice(product, bump)
    st.dataframe(pd.DataFrame(res.items(), columns=["Scenario", "Value"]).set_index("Scenario"),
                 use_container_width=True)
