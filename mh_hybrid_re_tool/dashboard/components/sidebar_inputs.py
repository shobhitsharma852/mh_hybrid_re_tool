import streamlit as st

from core.models import BESSConfig
from core.calculator import build_default_tariff_config
from core.config import SLAB_LABELS


def render_sidebar_inputs(solar_cfgs, wind_cfg):
    """
    Renders all sidebar widgets and returns:
      - solar_dc_dict: dict {'FT': MWp, 'SAT': MWp, 'EW': MWp}
      - wind_ac_mw: float
      - bess_cfg: BESSConfig
      - tariff_cfg: TariffConfig
    """
    st.sidebar.header("2. Plant Sizing")

    # ---- Solar ----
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

    # ---- Wind ----
    st.sidebar.subheader("Wind")
    wind_ac_mw = st.sidebar.number_input(
        "Wind AC Capacity (MW)", min_value=0.0, value=10.0, step=0.5
    )

    # ---- BESS ----
    st.sidebar.subheader("BESS")
    bess_mwh = st.sidebar.number_input(
        "BESS Energy Capacity (MWh)", min_value=0.0, value=4.0, step=0.5
    )
    bess_dod = st.sidebar.number_input(
        "BESS DOD (0–1)", min_value=0.0, max_value=1.0, value=0.9, step=0.05
    )
    bess_eff = st.sidebar.number_input(
        "Round-trip Efficiency (0–1)",
        min_value=0.0,
        max_value=1.0,
        value=0.85,
        step=0.05,
    )

    bess_cfg = BESSConfig(capacity_mwh=bess_mwh, dod=bess_dod, round_trip_eff=bess_eff)

    # ---- Tariffs ----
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

    return solar_dc_dict, wind_ac_mw, bess_cfg, tariff_cfg
