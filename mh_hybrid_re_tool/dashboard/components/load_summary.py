import streamlit as st
from core.config import SLAB_LABELS


def render_load_summary(load_cfg, solar_dc_dict, wind_ac_mw, bess_cfg):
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
        - **Solar DC FT:** {solar_dc_dict.get('FT', 0.0):.2f} MWp  
        - **Solar DC SAT:** {solar_dc_dict.get('SAT', 0.0):.2f} MWp  
        - **Solar DC EW:** {solar_dc_dict.get('EW', 0.0):.2f} MWp  
        - **Wind AC:** {wind_ac_mw:.2f} MW  
        - **BESS:** {bess_cfg.capacity_mwh:.2f} MWh (DOD={bess_cfg.dod:.2f}, η={bess_cfg.round_trip_eff:.2f})  
        """
    )
