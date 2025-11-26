# core/excel_loader.py

from typing import Dict, Optional
import pandas as pd

from .models import LoadConfig, SolarConfig, WindConfig
from .config import SLAB_LABELS


def load_summary_sheet(path: str) -> pd.DataFrame:
    """Read the 'Summary' sheet as a raw DataFrame."""
    return pd.read_excel(path, sheet_name="Summary")


def load_data_sheet(path: str) -> pd.DataFrame:
    """Read the 'Data' sheet as a raw DataFrame."""
    return pd.read_excel(path, sheet_name="Data")


# ---------- LOAD SECTION ----------

def parse_load_config(summary_df: pd.DataFrame) -> LoadConfig:
    plant_load_mw = float(
        summary_df.loc[summary_df["Load Details"] == "Plant Load (MW)", "Unnamed: 2"].iloc[0]
    )

    annual_consumption_kwh = float(
        summary_df.loc[summary_df["Load Details"] == "Annual Consumption", "Unnamed: 2"].iloc[0]
    )

    slab_df = summary_df.loc[6:9, ["Load Details", "Unnamed: 2"]]
    slab_map: Dict[str, float] = {}

    for _, row in slab_df.iterrows():
        label = row["Load Details"]
        val = float(row["Unnamed: 2"])
        if label.startswith("A "):
            slab_map["A"] = val
        elif label.startswith("C "):
            slab_map["C"] = val
        elif label.startswith("B "):
            slab_map["B"] = val
        elif label.startswith("D "):
            slab_map["D"] = val

    for s in SLAB_LABELS:
        slab_map.setdefault(s, 0.0)

    return LoadConfig(
        plant_load_mw=plant_load_mw,
        annual_consumption_kwh=annual_consumption_kwh,
        slab_kwh=slab_map,
    )


# ---------- SOLAR SECTION ----------

def _parse_solar_column(summary_df, col_name, label) -> Optional[SolarConfig]:
    block = summary_df.loc[11:22, ["Load Details", col_name]]

    try:
        ac_mw = float(block.loc[block["Load Details"] == "Plant AC Capacity (MW)", col_name].iloc[0])
    except IndexError:
        return None

    if ac_mw == 0:
        return None

    dc_ac_ratio = float(block.loc[block["Load Details"] == "DC / AC Ratio (%)", col_name].iloc[0])
    sp_gen = float(block.loc[block["Load Details"] == "Sp Generation (kWhr/kWp/Year)", col_name].iloc[0])
    tl_losses = float(block.loc[block["Load Details"] == "TL Losses", col_name].iloc[0])

    slab_fraction = {s: 0.0 for s in SLAB_LABELS}
    slab_rows = summary_df.loc[19:22, ["Load Details", "Unnamed: 3"]]

    for _, row in slab_rows.iterrows():
        lname = row["Load Details"]
        frac = float(row["Unnamed: 3"])
        if lname.startswith("A "):
            slab_fraction["A"] = frac
        elif lname.startswith("C "):
            slab_fraction["C"] = frac
        elif lname.startswith("B "):
            slab_fraction["B"] = frac
        elif lname.startswith("D "):
            slab_fraction["D"] = frac

    return SolarConfig(
        name=label,
        dc_ac_ratio=dc_ac_ratio,
        sp_gen_kwh_per_kwp_year=sp_gen,
        tl_losses_fraction=tl_losses,
        slab_fraction=slab_fraction,
    )


def parse_solar_configs(summary_df):
    cfg = {}
    ft = _parse_solar_column(summary_df, "Unnamed: 2", "FT")
    if ft:
        cfg["FT"] = ft

    sat = _parse_solar_column(summary_df, "Unnamed: 5", "SAT")
    if sat:
        cfg["SAT"] = sat

    ew = _parse_solar_column(summary_df, "Unnamed: 8", "EW")
    if ew:
        cfg["EW"] = ew

    return cfg


# ---------- WIND SECTION ----------

def parse_wind_config(summary_df) -> Optional[WindConfig]:
    block = summary_df.loc[24:35, ["Load Details", "Unnamed: 2", "Unnamed: 3"]]

    try:
        sp_gen = float(block.loc[block["Load Details"] == "Sp Generation (kWhr/kWp/Year)", "Unnamed: 2"].iloc[0])
    except IndexError:
        return None

    tl_losses = float(block.loc[block["Load Details"] == "TL Losses", "Unnamed: 2"].iloc[0])

    slab_fraction = {s: 0.0 for s in SLAB_LABELS}

    return WindConfig(
        sp_gen_kwh_per_kw_year=sp_gen,
        tl_losses_fraction=tl_losses,
        slab_fraction=slab_fraction,
    )
