"""
streamlit_app.py -- Streamlit web UI for the Helper Phage Calculator.

Canonical run command (bind to localhost, no baseUrlPath needed):
    streamlit run streamlit_app.py --server.port 8506 --server.address 127.0.0.1

The app is served behind a path-stripping reverse proxy at:
    https://ywserver-lab.taila5628e.ts.net/phagecalc/
(trailing slash; proxy strips /phagecalc prefix before forwarding)
Do NOT set --server.baseUrlPath; rely on relative assets only.
"""

import streamlit as st
from phage_calc_core import calculate, STRAINS, format_scientific

st.set_page_config(
    page_title="Helper Phage Calculator",
    page_icon=":test_tube:",
    layout="centered",
)

# -------------------------------------------------------------------------
# Custom CSS -- approximate the iOS dark-orange theme from the desktop app
# -------------------------------------------------------------------------
st.markdown(
    """
    <style>
    body, .stApp {
        background-color: #1C1C1E;
        color: #FFFFFF;
    }
    .result-box {
        background-color: #333333;
        border-radius: 12px;
        padding: 18px 20px;
        font-size: 15px;
        line-height: 1.7;
        color: #FFFFFF;
        font-family: 'SF Pro Display', 'Helvetica Neue', sans-serif;
        margin-bottom: 12px;
    }
    .highlight-box {
        background-color: #FF9500;
        border-radius: 12px;
        padding: 18px 20px;
        font-size: 20px;
        font-weight: bold;
        color: #1C1C1E;
        text-align: center;
        font-family: 'SF Pro Display', 'Helvetica Neue', sans-serif;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------------------------------------------
# Header
# -------------------------------------------------------------------------
st.title("Helper Phage Calculator")
st.caption("Calculate helper phage volume based on bacterial density")

st.divider()

# -------------------------------------------------------------------------
# Input widgets
# -------------------------------------------------------------------------
col_in, col_out = st.columns(2, gap="large")

with col_in:
    st.subheader("Parameters")

    strain = st.selectbox("Bacterial Strain", STRAINS, index=0)

    od600 = st.number_input(
        "OD600",
        min_value=0.0,
        value=0.2,
        step=0.01,
        format="%.3f",
    )

    volume_ml = st.number_input(
        "Culture Volume (mL)",
        min_value=0.0,
        value=1.0,
        step=0.1,
        format="%.2f",
    )

    moi = st.number_input(
        "MOI",
        min_value=0.0,
        value=10.0,
        step=1.0,
        format="%.1f",
    )

    stock_conc = st.number_input(
        "Phage Stock (PFU/mL)",
        min_value=0.0,
        value=2e12,
        step=1e11,
        format="%.2e",
    )

# -------------------------------------------------------------------------
# Calculation + results
# -------------------------------------------------------------------------
with col_out:
    st.subheader("Results")

    try:
        if stock_conc <= 0:
            st.error("Phage stock concentration must be > 0.")
        elif od600 < 0:
            st.error("OD600 must be >= 0.")
        elif volume_ml <= 0:
            st.error("Culture volume must be > 0.")
        else:
            res = calculate(
                stock_conc=stock_conc,
                moi=moi,
                volume_ml=volume_ml,
                od600=od600,
                strain=strain,
            )

            details_html = (
                f"<b>CFU/mL</b> for {res.strain} at OD600 = {res.od600}<br>"
                f"CFU/mL: {res.cfu_ml_fmt}<br>"
                f"Total Cells: {res.total_cells_fmt}<br><br>"
                f"<b>Helper Phage Required:</b><br>"
                f"{res.required_phage_fmt} PFU"
            )

            st.markdown(
                f'<div class="result-box">{details_html}</div>',
                unsafe_allow_html=True,
            )

            st.markdown(
                f'<div class="highlight-box">{res.add_line}</div>',
                unsafe_allow_html=True,
            )

    except KeyError as exc:
        st.error(f"Unknown strain: {exc}")
    except Exception as exc:
        st.error(f"Calculation error: {exc}")

# -------------------------------------------------------------------------
# Footer
# -------------------------------------------------------------------------
st.divider()
st.caption(
    "Strain multipliers: XL1-Blue 8.0 × 10⁸, "
    "TG1 8.5 × 10⁸, Lemo21 6.5 × 10⁸ CFU/mL per OD600"
)
