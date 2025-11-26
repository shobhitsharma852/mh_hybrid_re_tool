# dashboard/components/charts.py

import streamlit as st
import pandas as pd

from core.config import SLAB_LABELS
from core.models import OptionResult


# =========================
# 1. ENERGY MIX BAR CHART
# =========================

def render_energy_mix_chart(options: list[OptionResult]) -> None:
    """
    Simple stacked chart showing RE vs Grid for each option.
    """
    rows = []
    for opt in options:
        re_used = opt.total_load_kwh - opt.grid_kwh
        rows.append(
            {
                "Option": opt.name,
                "RE Used (kWh/yr)": re_used,
                "Grid (kWh/yr)": opt.grid_kwh,
            }
        )

    df = pd.DataFrame(rows).set_index("Option")
    st.subheader("Energy Mix – Source Contribution per Option")
    st.bar_chart(df, use_container_width=True)


# =========================
# 2. SLAB-WISE SUMMARY
# =========================

def build_slab_summary_df(opt: OptionResult) -> pd.DataFrame:
    """
    Build a slab-wise table similar to Excel's 'SLAB WISE ENERGY' block.
    """
    rows = []
    for s in SLAB_LABELS:
        load = float(opt.load_slab_kwh.get(s, 0.0))
        used_re = float(opt.used_re_slab_kwh.get(s, 0.0))
        bess = float(opt.bess_slab_kwh.get(s, 0.0))
        grid = float(opt.grid_slab_kwh.get(s, 0.0))
        excess = float(opt.excess_slab_kwh.get(s, 0.0))

        re_percent = (used_re / load * 100.0) if load > 0 else 0.0

        rows.append(
            {
                "Slab": s,
                "Load (kWh)": round(load, 0),
                "RE Used (kWh)": round(used_re, 0),
                "BESS Discharge (kWh)": round(bess, 0),
                "Grid (kWh)": round(grid, 0),
                "Excess RE (kWh)": round(excess, 0),
                "RE %": round(re_percent, 1),
            }
        )

    return pd.DataFrame(rows)


def render_slab_summary(opt: OptionResult) -> None:
    """
    Render slab-wise table + stacked bar chart for one option.
    """
    st.subheader(f"Slab-wise Summary – {opt.name}")

    df_slab = build_slab_summary_df(opt)
    st.dataframe(df_slab, use_container_width=True)

    # Stacked bar: RE + BESS + Grid for each slab
    plot_df = df_slab.set_index("Slab")[
        ["RE Used (kWh)", "BESS Discharge (kWh)", "Grid (kWh)"]
    ]
    st.bar_chart(plot_df, use_container_width=True)
