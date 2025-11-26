# app_streamlit.py

import streamlit as st
import pandas as pd

from mh_hybrid_re_tool.core.excel_loader import (
    load_summary_sheet,
    parse_load_config,
    parse_solar_configs,
    parse_wind_config,
)
from mh_hybrid_re_tool.core.calculator import (
    build_default_tariff_config,
    compute_option_grid_only,
    compute_option_solar_wind_combo,
    compute_option_solar_wind_bess,
)
from core.models import BESSConfig
from core.config import SLAB_LABELS


# -----------------------
# Small helpers
# -----------------------

def option_result_to_dict(opt):
    """Convert OptionResult dataclass into a flat dict for display."""
    return {
        "Option": opt.name,
        "Total Load (kWh/yr)": round(opt.total_load_kwh, 0),
        "Solar Gen (kWh/yr)": round(opt.solar_kwh, 0),
        "Wind Gen (kWh/yr)": round(opt.wind_kwh, 0),
        "BESS Discharge (kWh/yr)": round(opt.bess_discharge_kwh, 0),
        "Grid Import (kWh/yr)": round(opt.grid_kwh, 0),
        "Excess RE (kWh/yr)": round(opt.excess_kwh, 0),
        "RE % of Load": round(opt.re_percent, 1),
        "Rs/unit (Total)": round(opt.cost_per_unit, 2),
        "Total Cost (Rs)": round(opt.total_cost_rs, 0),
        "Cost – Solar (Rs)": round(opt.cost_breakup_rs.get("solar", 0.0), 0),
        "Cost – Wind (Rs)": round(opt.cost_breakup_rs.get("wind", 0.0), 0),
        "Cost – BESS (Rs)": round(opt.cost_breakup_rs.get("bess", 0.0), 0),
        "Cost – Grid (Rs)": round(opt.cost_breakup_rs.get("grid", 0.0), 0),
    }


def energy_mix_df(options):
    rows = []
    for opt in options:
        rows.append(
            {
                "Option": opt.name,
                "Solar": opt.solar_kwh,
                "Wind": opt.wind_kwh,
                "BESS": opt.bess_discharge_kwh,
                "Grid": opt.grid_kwh,
            }
        )
    return pd.DataFrame(rows)


# -----------------------
# Streamlit UI
# -----------------------

st.set_page_config(
    page_title="MH Hybrid RE Calculator (Python v2)",
    layout="wide",
)

st.title("MH Hybrid RE Calculator – Python Dashboard")
st.caption("Now with FT/SAT/EW, Wind and BESS (annual, slab-wise)")

# --- File upload ---

st.sidebar.header("1. Input Excel")

uploaded_file = st.sidebar.file_uploader(
    "Upload MH BESS-Solar-Wind Energy Calculator_Rev0.xlsx",
    type=["xlsx", "xls"],
)

if uploaded_file is None:
    st.info("⬅️ Upload the original Excel file in the sidebar to begin.")
    st.stop()

summary_df = load_summary_sheet(uploaded_file)

# --- Parse configs from Excel ---

load_cfg = parse_load_config(summary_df)
solar_cfgs = parse_solar_configs(summary_df)  # dict: FT, SAT, EW (if present)
wind_cfg = parse_wind_config(summary_df)

if "FT" not in solar_cfgs:
    st.error("FT Solar config not found in Summary sheet. Check the Excel layout.")
    st.stop()

# --- Sidebar: capacities and tariffs ---

st.sidebar.header("2. Plant Sizing")

st.sidebar.subheader("Solar DC capacities (MWp)")
solar_dc_ft = st.sidebar.number_input(
    "FT DC (MWp)", min_value=0.0, value=3.0, step=0.1
)
solar_dc_sat = st.sidebar.number_input(
    "SAT DC (MWp)", min_value=0.0, value=0.0, step=0.1
)
solar_dc_ew = st.sidebar.number_input(
    "EW DC (MWp)", min_value=0.0, value=0.0, step=0.1
)

solar_dc_dict = {
    "FT": solar_dc_ft,
    "SAT": solar_dc_sat,
    "EW": solar_dc_ew,
}

st.sidebar.subheader("Wind")
wind_ac_mw = st.sidebar.number_input(
    "Wind AC Capacity (MW)", min_value=0.0, value=10.0, step=0.5
)

st.sidebar.subheader("BESS")
bess_mwh = st.sidebar.number_input(
    "BESS Energy Capacity (MWh)", min_value=0.0, value=4.0, step=0.5
)
bess_dod = st.sidebar.number_input(
    "BESS DOD (0–1)", min_value=0.0, max_value=1.0, value=0.9, step=0.05
)
bess_eff = st.sidebar.number_input(
    "Round-trip Efficiency (0–1)", min_value=0.0, max_value=1.0, value=0.85, step=0.05
)

bess_cfg = BESSConfig(capacity_mwh=bess_mwh, dod=bess_dod, round_trip_eff=bess_eff)

st.sidebar.header("3. Tariffs & LCOE (assumptions)")

tariff_cfg = build_default_tariff_config()

for slab in SLAB_LABELS:
    label = {
        "A": "A (12am–6am)",
        "C": "C (6am–9am)",
        "B": "B (9am–5pm)",
        "D": "D (5pm–12am)",
    }[slab]
    new_val = st.sidebar.number_input(
        f"Grid Tariff {label} (Rs/kWh)",
        min_value=0.0,
        value=float(tariff_cfg.grid_tariff_slab[slab]),
        step=0.1,
    )
    tariff_cfg.grid_tariff_slab[slab] = new_val

tariff_cfg.solar_rate_rs_per_kwh = st.sidebar.number_input(
    "Solar LCOE (Rs/kWh)",
    min_value=0.0,
    value=float(tariff_cfg.solar_rate_rs_per_kwh),
    step=0.1,
)

tariff_cfg.wind_rate_rs_per_kwh = st.sidebar.number_input(
    "Wind LCOE (Rs/kWh)",
    min_value=0.0,
    value=float(tariff_cfg.wind_rate_rs_per_kwh),
    step=0.1,
)

tariff_cfg.bess_rate_rs_per_kwh = st.sidebar.number_input(
    "BESS LCOE (Rs/kWh)",
    min_value=0.0,
    value=float(tariff_cfg.bess_rate_rs_per_kwh),
    step=0.1,
)


# -----------------------
# Calculations
# -----------------------

st.header("Results")

col_info, col_opts = st.columns([1, 2])

with col_info:
    st.subheader("Load Summary (from Excel)")
    st.markdown(
        f"""
        - **Plant Load:** {load_cfg.plant_load_mw:.1f} MW  
        - **Annual Consumption:** {load_cfg.annual_consumption_kwh:,.0f} kWh  
        - **Slab-wise Load:**  
          - A (12am–6am): {load_cfg.slab_kwh['A']:,.0f} kWh  
          - C (6am–9am): {load_cfg.slab_kwh['C']:,.0f} kWh  
          - B (9am–5pm): {load_cfg.slab_kwh['B']:,.0f} kWh  
          - D (5pm–12am): {load_cfg.slab_kwh['D']:,.0f} kWh  
        """
    )

    st.subheader("Selected Plant Sizes")
    st.markdown(
        f"""
        - **Solar DC FT:** {solar_dc_ft:.2f} MWp  
        - **Solar DC SAT:** {solar_dc_sat:.2f} MWp  
        - **Solar DC EW:** {solar_dc_ew:.2f} MWp  
        - **Wind AC:** {wind_ac_mw:.2f} MW  
        - **BESS:** {bess_mwh:.2f} MWh (DOD={bess_dod:.2f}, η={bess_eff:.2f})  
        """
    )

with col_opts:
    # Options
    opt_grid = compute_option_grid_only(load_cfg, tariff_cfg, name="Grid Only")

    if wind_cfg is None:
        # If no wind config parsed, just set wind MW = 0
        opt_sw = compute_option_solar_wind_combo(
            load_cfg, solar_cfgs, solar_dc_dict, wind_cfg=None, wind_ac_mw=0.0, tariff_cfg=tariff_cfg,
            name="Solar Only (no BESS)"
        )
        opt_sw_bess = compute_option_solar_wind_bess(
            load_cfg, solar_cfgs, solar_dc_dict, wind_cfg=None, wind_ac_mw=0.0,
            bess_cfg=bess_cfg, tariff_cfg=tariff_cfg,
            name="Solar + BESS"
        )
    else:
        opt_sw = compute_option_solar_wind_combo(
            load_cfg, solar_cfgs, solar_dc_dict, wind_cfg, wind_ac_mw, tariff_cfg,
            name="Solar + Wind"
        )
        opt_sw_bess = compute_option_solar_wind_bess(
            load_cfg, solar_cfgs, solar_dc_dict, wind_cfg, wind_ac_mw,
            bess_cfg=bess_cfg, tariff_cfg=tariff_cfg,
            name="Solar + Wind + BESS"
        )

    options = [opt_grid, opt_sw, opt_sw_bess]

    st.subheader("Option Comparison")

    df_results = pd.DataFrame([option_result_to_dict(o) for o in options])
    st.dataframe(df_results, use_container_width=True)

    st.subheader("Key Metrics")
    c1, c2, c3 = st.columns(3)
    c1.metric("Grid Only – Rs/unit", f"{opt_grid.cost_per_unit:.2f}")
    c2.metric(options[1].name + " – Rs/unit", f"{options[1].cost_per_unit:.2f}")
    c3.metric(options[2].name + " – Rs/unit", f"{options[2].cost_per_unit:.2f}")

    # ---------------- Plot: Energy mix ----------------
    st.subheader("Energy Mix – Source Contribution per Option")

    df_mix = energy_mix_df(options)
    df_mix_plot = df_mix.set_index("Option")

    st.bar_chart(df_mix_plot, use_container_width=True)


st.markdown("---")
st.caption(
    "Version 2: FT / SAT / EW + Wind + BESS using Summary sheet. "
    "Next steps can include hourly profiles and automated optimisation."
)

