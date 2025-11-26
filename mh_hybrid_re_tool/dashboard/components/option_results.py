# dashboard/components/option_results.py

import streamlit as st
import pandas as pd

from core.models import OptionResult
from core.config import SLAB_LABELS
from core.calculator import (
    compute_option_grid_only,
    compute_option_solar_wind_combo,
    compute_option_solar_wind_bess,
)
from dashboard.components.charts import (
    render_energy_mix_chart,
    render_slab_summary,
)


# ================
# TABLE HELPER
# ================

def option_result_to_dict(opt: OptionResult) -> dict:
    re_used_kwh = opt.total_load_kwh - opt.grid_kwh

    return {
        "Option": opt.name,
        "Total Load (kWh/yr)": round(opt.total_load_kwh, 0),
        "Solar Gen (kWh/yr)": round(opt.solar_kwh, 0),
        "Wind Gen (kWh/yr)": round(opt.wind_kwh, 0),
        "BESS Discharge (kWh/yr)": round(opt.bess_discharge_kwh, 0),
        "Grid Import (kWh/yr)": round(opt.grid_kwh, 0),
        "RE Used (kWh/yr)": round(re_used_kwh, 0),
        "Excess RE (kWh/yr)": round(opt.excess_kwh, 0),
        "RE % of Load": round(opt.re_percent, 1),
        "Rs/unit (Total)": round(opt.cost_per_unit, 2),
        "Total Cost (Rs)": round(opt.total_cost_rs, 0),
        "Cost – Solar (Rs)": round(opt.cost_breakup_rs.get("solar", 0.0), 0),
        "Cost – Wind (Rs)": round(opt.cost_breakup_rs.get("wind", 0.0), 0),
        "Cost – BESS (Rs)": round(opt.cost_breakup_rs.get("bess", 0.0), 0),
        "Cost – Grid (Rs)": round(opt.cost_breakup_rs.get("grid", 0.0), 0),
    }


# ================
# MAIN RENDERER
# ================

def render_option_results(
    load_cfg,
    solar_cfgs,
    solar_dc_dict,
    wind_cfg,
    wind_ac_mw,
    bess_cfg,
    tariff_cfg,
):
    # 1) Option 1 – Grid only
    opt_grid = compute_option_grid_only(load_cfg, tariff_cfg, name="Grid Only")

    # 2) Decide if we are Solar-only or Solar+Wind
    if (wind_cfg is None) or (wind_ac_mw <= 0.0):
        # ➜ No wind effectively
        opt_sw = compute_option_solar_wind_combo(
            load_cfg=load_cfg,
            solar_cfgs=solar_cfgs,
            solar_dc_mwp_dict=solar_dc_dict,
            wind_cfg=None,
            wind_ac_mw=0.0,
            tariff_cfg=tariff_cfg,
            name="Solar Only",
        )

        opt_sw_bess = compute_option_solar_wind_bess(
            load_cfg=load_cfg,
            solar_cfgs=solar_cfgs,
            solar_dc_mwp_dict=solar_dc_dict,
            wind_cfg=None,
            wind_ac_mw=0.0,
            bess_cfg=bess_cfg,
            tariff_cfg=tariff_cfg,
            name="Solar + BESS",
        )
    else:
        # ➜ Wind is present
        opt_sw = compute_option_solar_wind_combo(
            load_cfg=load_cfg,
            solar_cfgs=solar_cfgs,
            solar_dc_mwp_dict=solar_dc_dict,
            wind_cfg=wind_cfg,
            wind_ac_mw=wind_ac_mw,
            tariff_cfg=tariff_cfg,
            name="Solar + Wind",
        )

        opt_sw_bess = compute_option_solar_wind_bess(
            load_cfg=load_cfg,
            solar_cfgs=solar_cfgs,
            solar_dc_mwp_dict=solar_dc_dict,
            wind_cfg=wind_cfg,
            wind_ac_mw=wind_ac_mw,
            bess_cfg=bess_cfg,
            tariff_cfg=tariff_cfg,
            name="Solar + Wind + BESS",
        )

    options: list[OptionResult] = [opt_grid, opt_sw, opt_sw_bess]

    # ================
    # TABLE
    # ================

    df_options = pd.DataFrame([option_result_to_dict(o) for o in options])
    st.subheader("Option Comparison")
    st.dataframe(df_options, use_container_width=True)

    # ================
    # KEY METRICS
    # ================

    st.subheader("Key Metrics")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("**Grid Only – Rs/unit**")
        st.metric(label="", value=f"{opt_grid.cost_per_unit:.2f}")
    with col2:
        st.markdown(f"**{opt_sw.name} – Rs/unit**")
        st.metric(label="", value=f"{opt_sw.cost_per_unit:.2f}")
    with col3:
        st.markdown(f"**{opt_sw_bess.name} – Rs/unit**")
        st.metric(label="", value=f"{opt_sw_bess.cost_per_unit:.2f}")

    # ================
    # ENERGY MIX CHART
    # ================

    render_energy_mix_chart(options)

    # ================
    # SLAB-WISE VIEW
    # ================

    st.subheader("Slab-wise View")

    option_names = [o.name for o in options]
    selected_name = st.selectbox(
        "Select option for slab-wise details:", option_names
    )
    selected_opt = next(o for o in options if o.name == selected_name)

    render_slab_summary(selected_opt)
