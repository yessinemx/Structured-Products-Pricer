import streamlit as st
import numpy as np
import plotly.graph_objects as go

from pricer.products.base import MarketData
from pricer.products.elementary.vanilla_option import VanillaOption
from pricer.products.elementary.zero_coupon_bond import ZeroCouponBond
from pricer.products.structured.coupon_bond import CouponBond
from pricer.products.structured.swap import Swap
from pricer.products.structured.barrier_option import BarrierOption
from pricer.products.structured.autocallable import Autocallable
from pricer.products.structured.option_strategies import CallSpread, PutSpread, Butterfly
from pricer.products.structured.reverse_convertible import ReverseConvertible
from pricer.products.structured.capital_protected_note import CapitalProtectedNote
from pricer.products.structured.bonus_certificate import BonusCertificate
from pricer.products.structured.phoenix_autocallable import PhoenixAutocallable
from pricer.products.structured.twin_win import TwinWin
from pricer.products.exotic.asian_option import AsianOption
from pricer.products.exotic.lookback_option import LookbackOption
from pricer.products.exotic.digital_option import DigitalOption
from pricer.products.exotic.cliquet_option import CliquetOption
from pricer.products.rates_exotic.cap_floor import Cap, Floor
from pricer.products.rates_exotic.swaption import Swaption
from pricer.products.rates_exotic.range_accrual import RangeAccrual


GROUPS = {
    "Elementary": ["Vanilla Option", "Zero-Coupon Bond"],
    "Linear / strategies": ["Coupon Bond", "Swap", "Call Spread", "Put Spread", "Butterfly"],
    "Path-dependent / digital": [
        "Barrier Option", "Asian Option", "Lookback Option",
        "Digital Option", "Cliquet Option",
    ],
    "Structured equity": [
        "Autocallable", "Phoenix Autocallable", "Reverse Convertible",
        "Capital Protected Note", "Bonus Certificate", "Twin-Win",
    ],
    "Rates exotics": ["Cap", "Floor", "Swaption", "Range Accrual"],
}


def _market(spot, rate, vol, div) -> MarketData:
    return MarketData(spot=spot, risk_free_rate=rate, volatility=vol, dividend_yield=div)


def _payoff_chart(product, S_grid):
    """Approximate intrinsic payoff at maturity for visualisation."""
    market = MarketData(spot=100.0, risk_free_rate=0.0, volatility=1e-6, dividend_yield=0.0)
    ys = []
    for s in S_grid:
        m = MarketData(spot=float(s), risk_free_rate=0.0, volatility=1e-6, dividend_yield=0.0)
        try:
            ys.append(product.price(m))
        except Exception:
            ys.append(np.nan)
    return ys


def render() -> None:
    st.header("💰 Product Pricer")

    with st.sidebar:
        st.subheader("Equity market")
        spot = st.number_input("Spot (S)", value=100.0, step=1.0)
        rate = st.number_input("Risk-free rate", value=0.03, step=0.001, format="%.4f")
        vol = st.number_input("Volatility (σ)", value=0.20, step=0.01, format="%.2f")
        div = st.number_input("Dividend yield (q)", value=0.0, step=0.005, format="%.3f")

    market = _market(spot, rate, vol, div)

    family = st.selectbox("Family", list(GROUPS.keys()))
    product_type = st.selectbox("Product", GROUPS[family])

    product = None

    # ---- Elementary ----
    if product_type == "Vanilla Option":
        c1, c2, c3 = st.columns(3)
        K = c1.number_input("Strike (K)", value=100.0)
        T = c2.number_input("Maturity (years)", value=1.0)
        opt = c3.selectbox("Type", ["call", "put"])
        product = VanillaOption(K, T, opt)

    elif product_type == "Zero-Coupon Bond":
        c1, c2 = st.columns(2)
        fv = c1.number_input("Face value", value=1000.0)
        T = c2.number_input("Maturity (years)", value=5.0)
        product = ZeroCouponBond(fv, T)

    # ---- Linear / strategies ----
    elif product_type == "Coupon Bond":
        c1, c2, c3, c4 = st.columns(4)
        fv = c1.number_input("Face value", value=1000.0)
        cr = c2.number_input("Coupon rate", value=0.05, format="%.3f")
        T = c3.number_input("Maturity (years)", value=5.0)
        freq = c4.number_input("Frequency/year", value=2, step=1)
        product = CouponBond(fv, cr, T, int(freq))

    elif product_type == "Swap":
        c1, c2, c3 = st.columns(3)
        notional = c1.number_input("Notional", value=1_000_000.0)
        fixed = c2.number_input("Fixed rate", value=0.03, format="%.3f")
        T = c3.number_input("Maturity (years)", value=5.0)
        payer = st.checkbox("Pay fixed", value=True)
        product = Swap(notional, fixed, T, payer=payer)

    elif product_type == "Call Spread":
        c1, c2, c3 = st.columns(3)
        K1 = c1.number_input("Strike low (K1)", value=95.0)
        K2 = c2.number_input("Strike high (K2)", value=110.0)
        T = c3.number_input("Maturity (years)", value=1.0)
        product = CallSpread(K1, K2, T)

    elif product_type == "Put Spread":
        c1, c2, c3 = st.columns(3)
        K1 = c1.number_input("Strike low (K1)", value=90.0)
        K2 = c2.number_input("Strike high (K2)", value=105.0)
        T = c3.number_input("Maturity (years)", value=1.0)
        product = PutSpread(K1, K2, T)

    elif product_type == "Butterfly":
        c1, c2, c3, c4 = st.columns(4)
        K1 = c1.number_input("K1", value=90.0)
        K2 = c2.number_input("K2 (mid)", value=100.0)
        K3 = c3.number_input("K3", value=110.0)
        T = c4.number_input("Maturity (years)", value=1.0)
        product = Butterfly(K1, K2, K3, T)

    # ---- Path-dependent / digital ----
    elif product_type == "Barrier Option":
        c1, c2, c3, c4, c5 = st.columns(5)
        K = c1.number_input("Strike (K)", value=100.0)
        H = c2.number_input("Barrier (H)", value=80.0)
        T = c3.number_input("Maturity (years)", value=1.0)
        bt = c4.selectbox("Barrier", ["DO", "DI", "UO", "UI"])
        ot = c5.selectbox("Option", ["call", "put"])
        product = BarrierOption(K, H, T, bt, ot)

    elif product_type == "Asian Option":
        c1, c2, c3, c4, c5 = st.columns(5)
        K = c1.number_input("Strike", value=100.0)
        T = c2.number_input("Maturity (years)", value=1.0)
        ot = c3.selectbox("Type", ["call", "put"])
        avg = c4.selectbox("Averaging", ["arithmetic", "geometric"])
        n = c5.number_input("Fixings", value=12, step=1)
        product = AsianOption(K, T, ot, avg, int(n))

    elif product_type == "Lookback Option":
        c1, c2, c3, c4 = st.columns(4)
        T = c1.number_input("Maturity (years)", value=1.0)
        ot = c2.selectbox("Type", ["call", "put"])
        style = c3.selectbox("Style", ["floating", "fixed"])
        K_in = c4.number_input("Strike (fixed only)", value=100.0)
        K = K_in if style == "fixed" else None
        product = LookbackOption(T, ot, style, K)

    elif product_type == "Digital Option":
        c1, c2, c3, c4, c5 = st.columns(5)
        K = c1.number_input("Strike", value=100.0)
        T = c2.number_input("Maturity (years)", value=1.0)
        ot = c3.selectbox("Type", ["call", "put"])
        style = c4.selectbox("Style", ["cash", "asset"])
        Q = c5.number_input("Cash payoff", value=1.0)
        product = DigitalOption(K, T, ot, Q, style)

    elif product_type == "Cliquet Option":
        c1, c2, c3, c4 = st.columns(4)
        N = c1.number_input("Notional", value=1000.0)
        T = c2.number_input("Maturity (years)", value=5.0)
        n = c3.number_input("Resets", value=5, step=1)
        cap = c4.number_input("Local cap", value=0.05, format="%.3f")
        floor = st.number_input("Local floor", value=-0.05, format="%.3f")
        gfloor = st.number_input("Global floor", value=0.0, format="%.3f")
        product = CliquetOption(N, T, int(n), cap, floor, gfloor)

    # ---- Structured equity ----
    elif product_type == "Autocallable":
        notional = st.number_input("Notional", value=1000.0)
        strike = st.number_input("Initial fixing (strike)", value=spot)
        ac = st.slider("Autocall barrier (%)", 80, 120, 100) / 100
        prot = st.slider("Protection barrier (%)", 50, 100, 70) / 100
        cpn = st.number_input("Annual coupon", value=0.08, format="%.3f")
        obs = [float(x) for x in st.text_input("Observation dates", "1,2,3,4,5").split(",")]
        product = Autocallable(notional, strike, ac, prot, cpn, obs)

    elif product_type == "Phoenix Autocallable":
        notional = st.number_input("Notional", value=1000.0)
        strike = st.number_input("Strike", value=spot)
        ac = st.slider("Autocall barrier (%)", 80, 120, 100) / 100
        cb = st.slider("Coupon barrier (%)", 40, 100, 70) / 100
        prot = st.slider("Protection barrier (%)", 30, 100, 60) / 100
        cpn = st.number_input("Coupon per period", value=0.08, format="%.3f")
        memory = st.checkbox("Memory effect", value=True)
        obs = [float(x) for x in st.text_input("Observation dates", "1,2,3,4,5").split(",")]
        product = PhoenixAutocallable(notional, strike, ac, cb, prot, cpn, obs, memory)

    elif product_type == "Reverse Convertible":
        c1, c2, c3, c4 = st.columns(4)
        N = c1.number_input("Notional", value=1000.0)
        K = c2.number_input("Strike", value=spot)
        c = c3.number_input("Coupon rate", value=0.08, format="%.3f")
        T = c4.number_input("Maturity (years)", value=1.0)
        product = ReverseConvertible(N, K, c, T)

    elif product_type == "Capital Protected Note":
        c1, c2, c3 = st.columns(3)
        N = c1.number_input("Notional", value=1000.0)
        K = c2.number_input("Strike", value=spot)
        T = c3.number_input("Maturity (years)", value=3.0)
        c1, c2, c3 = st.columns(3)
        prot = c1.slider("Protection (%)", 80, 100, 100) / 100
        part = c2.slider("Participation (%)", 10, 200, 50) / 100
        cap_in = c3.number_input("Cap (%) — 0 = uncapped", value=0.0)
        product = CapitalProtectedNote(N, K, T, prot, part, cap_in / 100 if cap_in > 0 else None)

    elif product_type == "Bonus Certificate":
        c1, c2, c3, c4, c5 = st.columns(5)
        N = c1.number_input("Notional", value=1000.0)
        K = c2.number_input("Strike", value=spot)
        bonus = c3.number_input("Bonus (× K)", value=1.10, format="%.2f")
        bar = c4.slider("Barrier (% K)", 30, 100, 70) / 100
        T = c5.number_input("Maturity", value=2.0)
        product = BonusCertificate(N, K, bonus, bar, T)

    elif product_type == "Twin-Win":
        c1, c2, c3, c4 = st.columns(4)
        N = c1.number_input("Notional", value=1000.0)
        K = c2.number_input("Strike", value=spot)
        bar = c3.slider("Barrier (% K)", 30, 100, 70) / 100
        T = c4.number_input("Maturity", value=2.0)
        c1, c2 = st.columns(2)
        pu = c1.number_input("Participation up", value=1.0)
        pd_ = c2.number_input("Participation down", value=1.0)
        product = TwinWin(N, K, bar, pu, pd_, T)

    # ---- Rates exotics ----
    elif product_type in ("Cap", "Floor"):
        c1, c2, c3, c4, c5 = st.columns(5)
        N = c1.number_input("Notional", value=1_000_000.0)
        Kr = c2.number_input("Strike rate", value=0.04, format="%.4f")
        T = c3.number_input("Maturity", value=5.0)
        f = c4.number_input("Freq/year", value=2, step=1)
        bv = c5.number_input("Black vol", value=0.20, format="%.2f")
        cls = Cap if product_type == "Cap" else Floor
        product = cls(N, Kr, T, int(f), bv)

    elif product_type == "Swaption":
        c1, c2, c3 = st.columns(3)
        N = c1.number_input("Notional", value=1_000_000.0)
        Kr = c2.number_input("Strike rate", value=0.03, format="%.4f")
        To = c3.number_input("Option maturity", value=1.0)
        c1, c2, c3 = st.columns(3)
        Tn = c1.number_input("Swap tenor", value=5.0)
        f = c2.number_input("Freq/year", value=2, step=1)
        bv = c3.number_input("Black vol", value=0.20, format="%.2f")
        payer = st.checkbox("Payer swaption", value=True)
        product = Swaption(N, Kr, To, Tn, int(f), bv, payer)

    elif product_type == "Range Accrual":
        c1, c2, c3 = st.columns(3)
        N = c1.number_input("Notional", value=1_000_000.0)
        L = c2.number_input("Lower rate", value=0.02, format="%.4f")
        U = c3.number_input("Upper rate", value=0.05, format="%.4f")
        c1, c2, c3, c4 = st.columns(4)
        cpn = c1.number_input("Coupon", value=0.05, format="%.4f")
        T = c2.number_input("Maturity", value=5.0)
        f = c3.number_input("Freq/year", value=4, step=1)
        bv = c4.number_input("Black vol", value=0.20, format="%.2f")
        product = RangeAccrual(N, L, U, cpn, T, int(f), bv)

    # --------- output ---------
    if product is not None and st.button("Price", type="primary"):
        with st.spinner("Pricing..."):
            try:
                price = product.price(market)
            except Exception as e:
                st.error(f"Pricing failed: {e}")
                return

            try:
                greeks = product.greeks(market)
            except Exception as e:
                greeks = {"price": price}
                st.warning(f"Greeks unavailable: {e}")

        st.subheader("Results")
        cols = st.columns(min(len(greeks), 6))
        for col, (k, v) in zip(cols, list(greeks.items())[:6]):
            col.metric(k.capitalize(), f"{v:,.4f}")

        # Payoff chart for equity-style products
        if hasattr(product, "strike") or product_type in (
            "Reverse Convertible", "Bonus Certificate", "Twin-Win",
            "Capital Protected Note", "Cliquet Option",
        ):
            try:
                S_grid = np.linspace(spot * 0.4, spot * 1.6, 80)
                ys = _payoff_chart(product, S_grid)
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=S_grid, y=ys, mode="lines",
                                         name="Approx. payoff at T"))
                fig.add_vline(x=spot, line_dash="dot", line_color="grey",
                              annotation_text="Spot")
                fig.update_layout(title="Payoff (low-vol approximation)",
                                  xaxis_title="S_T", yaxis_title="PV", height=400)
                st.plotly_chart(fig, use_container_width=True)
            except Exception:
                pass
