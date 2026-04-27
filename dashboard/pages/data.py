from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pricer.data.loaders import (
    load_stock_history,
    load_vol_panel,
    load_yield_curve,
    realised_volatility,
)
from pricer.data.market_data import MarketDataFetcher

ROOT = Path(__file__).resolve().parents[2]


def render() -> None:
    st.header("📦 Market Data")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Yield curve", "Stock history", "Options panel", "Refresh from APIs",
    ])

    # ---------- Yield curve ----------
    with tab1:
        st.subheader("Snapshot zero-rate curve")
        try:
            curve = load_yield_curve()
            st.dataframe(curve, use_container_width=True)
            fig = px.line(curve, x="maturity", y="rate", markers=True,
                          title="Zero rate curve")
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Could not load curve: {e}")

    # ---------- Stock history ----------
    with tab2:
        ticker = st.text_input("Ticker", value="AAPL")
        df = load_stock_history(ticker)
        if df.empty:
            st.info(f"No cached data for {ticker}. Use the 'Refresh' tab or "
                    "run scripts/generate_sample_data.py.")
        else:
            st.dataframe(df.tail(10), use_container_width=True)
            fig = px.line(df, x="date", y="close", title=f"{ticker} — close")
            st.plotly_chart(fig, use_container_width=True)
            window = st.slider("Vol window (days)", 30, 504, 252)
            sigma = realised_volatility(df["close"], window)
            st.metric(f"Realised vol ({window}d)", f"{sigma:.2%}")

    # ---------- Options panel ----------
    with tab3:
        proc = ROOT / "data" / "processed" / "vol_panel.csv"
        if proc.exists():
            df = load_vol_panel(proc)
            st.dataframe(df, use_container_width=True)
            if "implied_volatility" in df.columns:
                fig = go.Figure()
                for T in sorted(df["maturity"].unique()):
                    sub = df[df["maturity"] == T]
                    fig.add_trace(go.Scatter(x=sub["strike"], y=sub["implied_volatility"],
                                              mode="markers+lines", name=f"T={T}"))
                fig.update_layout(title="Vol smile by maturity",
                                   xaxis_title="Strike", yaxis_title="IV")
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No options panel cached.")

    # ---------- Refresh ----------
    with tab4:
        st.write("Pull fresh data from FRED / yfinance / Alpha Vantage. "
                 "Falls back to cache if API keys are missing.")
        ticker = st.text_input("Stock ticker", value="AAPL", key="r_ticker")
        if st.button("Refresh"):
            f = MarketDataFetcher()
            with st.spinner("Fetching..."):
                curve = f.fetch_yield_curve()
                stock = f.fetch_stock(ticker)
                opts = f.fetch_options(ticker)
            st.success(f"curve={len(curve)} rows | stock={len(stock)} rows | "
                       f"options={len(opts)} rows")
