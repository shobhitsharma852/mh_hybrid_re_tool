import streamlit as st

from core.excel_loader import (
    load_summary_sheet,
    parse_load_config,
    parse_solar_configs,
    parse_wind_config,
)
from core.config import SLAB_LABELS

from dashboard.components.sidebar_inputs import render_sidebar_inputs
from dashboard.components.load_summary import render_load_summary
from dashboard.components.option_results import render_option_results


def main():
    st.set_page_config(
        page_title="MH Hybrid RE Calculator (Clean Dashboard)",
        layout="wide",
    )

    st.title("MH Hybrid RE Calculator – Python Dashboard")
    st.caption("FT/SAT/EW + Wind + BESS (annual, slab-wise)")

    # ---------- 1) Upload Excel ----------
    st.sidebar.header("1. Input Excel")

    uploaded_file = st.sidebar.file_uploader(
        "Upload MH BESS-Solar-Wind Energy Calculator_Rev0.xlsx",
        type=["xlsx", "xls"],
    )

    if uploaded_file is None:
        st.info("⬅️ Upload the original Excel file in the sidebar to begin.")
        st.stop()

    # Read and parse
    summary_df = load_summary_sheet(uploaded_file)

    load_cfg = parse_load_config(summary_df)
    solar_cfgs = parse_solar_configs(summary_df)  # FT, SAT, EW (if present)
    wind_cfg = parse_wind_config(summary_df)

    if "FT" not in solar_cfgs:
        st.error("FT Solar config not found in Summary sheet. Check the Excel layout.")
        st.stop()

    # ---------- 2) Sidebar inputs (plant sizing + tariffs) ----------
    solar_dc_dict, wind_ac_mw, bess_cfg, tariff_cfg = render_sidebar_inputs(
        solar_cfgs, wind_cfg
    )

    # ---------- 3) Main layout ----------
    st.header("Results")
    col_info, col_opts = st.columns([1, 2])

    with col_info:
        render_load_summary(load_cfg, solar_dc_dict, wind_ac_mw, bess_cfg)

    with col_opts:
        render_option_results(
            load_cfg,
            solar_cfgs,
            solar_dc_dict,
            wind_cfg,
            wind_ac_mw,
            bess_cfg,
            tariff_cfg,
        )

    st.markdown("---")
    st.caption(
        "Clean modular version. Next steps: refine BESS logic and add more detailed plots."
    )


if __name__ == "__main__":
    main()
