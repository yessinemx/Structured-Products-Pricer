import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pricer.calibration.rate_calibration import RateCurveCalibrator
from pricer.calibration.vol_calibration import VolSurfaceCalibrator
from pricer.data.loaders import load_yield_curve, load_vol_panel
from pathlib import Path


def render() -> None:
    st.header("🔧 Model Calibration")
    tab1, tab2, tab3 = st.tabs([
        "Rate Curve (Nelson-Siegel / Vasicek)",
        "Implied Vol Surface (Black-Scholes)",
        "Heston",
    ])

    # ---------- Rate Curve ----------
    with tab1:
        st.subheader("Rate Curve Calibration")
        try:
            default_curve = load_yield_curve()
        except Exception:
            default_curve = pd.DataFrame({
                "maturity": [0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30],
                "rate": [0.052, 0.053, 0.051, 0.047, 0.044, 0.042, 0.042, 0.043, 0.045, 0.044],
            })
        curve_df = st.data_editor(default_curve[["maturity", "rate"]],
                                  num_rows="dynamic", use_container_width=True)
        model_type = st.selectbox("Model", ["nelson_siegel", "vasicek"])

        if st.button("Calibrate rate curve"):
            cal = RateCurveCalibrator(model_type=model_type)
            model = cal.fit(curve_df)
            mats = np.linspace(0.1, 30, 200)
            fitted = [model.spot_rate(T) for T in mats]
            disc = [model.discount_factor(T) for T in mats]

            c1, c2 = st.columns(2)
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=curve_df["maturity"], y=curve_df["rate"],
                                     mode="markers", name="Market", marker=dict(size=10)))
            fig.add_trace(go.Scatter(x=mats, y=fitted, mode="lines", name="Fitted"))
            fig.update_layout(title="Zero rates", xaxis_title="Maturity", yaxis_title="Rate")
            c1.plotly_chart(fig, use_container_width=True)

            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=mats, y=disc, mode="lines", name="P(0,T)"))
            fig2.update_layout(title="Discount factors", xaxis_title="Maturity",
                               yaxis_title="P(0,T)")
            c2.plotly_chart(fig2, use_container_width=True)
            st.success(f"Calibrated parameters: {model}")

    # ---------- Vol surface ----------
    with tab2:
        st.subheader("Implied Volatility Surface")
        spot = st.number_input("Current spot (S)", value=100.0)
        rate = st.number_input("Risk-free rate", value=0.03, format="%.4f", key="vol_r")

        # auto-load processed panel if available
        proc = Path(__file__).resolve().parents[2] / "data" / "processed" / "vol_panel.csv"
        if proc.exists():
            default_opts = load_vol_panel(proc)
        else:
            default_opts = pd.DataFrame({
                "strike": [90, 95, 100, 105, 110, 90, 95, 100, 105, 110],
                "maturity": [0.5] * 5 + [1.0] * 5,
                "market_price": [11.5, 7.8, 5.0, 3.1, 1.8, 13.2, 9.8, 7.0, 4.8, 3.1],
                "option_type": ["call"] * 10,
            })
        opts_df = st.data_editor(default_opts, num_rows="dynamic", use_container_width=True)

        if st.button("Compute implied vols"):
            cal = VolSurfaceCalibrator(S=spot, r=rate)
            iv_df = cal.build_implied_vol_surface(opts_df)
            st.dataframe(iv_df[["strike", "maturity", "implied_vol"]].round(4),
                         use_container_width=True)

            pivot = iv_df.pivot_table(index="maturity", columns="strike", values="implied_vol")
            fig = go.Figure(data=go.Heatmap(
                z=pivot.values,
                x=[str(k) for k in pivot.columns],
                y=[f"{T}Y" for T in pivot.index],
                colorscale="Viridis",
                colorbar=dict(title="IV"),
            ))
            fig.update_layout(title="IV surface", xaxis_title="Strike", yaxis_title="Maturity")
            st.plotly_chart(fig, use_container_width=True)

    # ---------- Heston ----------
    with tab3:
        st.subheader("Heston Calibration")
        st.write("Calibrate κ, θ, ξ, ρ, v0 against the option panel above.")
        spot_h = st.number_input("Spot", value=100.0, key="hs_S")
        rate_h = st.number_input("Risk-free rate", value=0.03, format="%.4f", key="hs_r")
        proc = Path(__file__).resolve().parents[2] / "data" / "processed" / "vol_panel.csv"
        if proc.exists():
            opts = load_vol_panel(proc)
            st.caption(f"Loaded {len(opts)} options from {proc.name}")
        else:
            st.warning("No vol panel found at data/processed/vol_panel.csv "
                       "(run scripts/generate_sample_data.py).")
            return

        if st.button("Calibrate Heston"):
            with st.spinner("Optimising Heston parameters..."):
                cal = VolSurfaceCalibrator(S=spot_h, r=rate_h)
                model = cal.calibrate_heston(opts.head(20))  # cap n for speed
            st.success(f"κ={model.kappa:.3f} θ={model.theta:.4f} ξ={model.xi:.3f} "
                       f"ρ={model.rho:.3f} v0={model.v0:.4f}")
