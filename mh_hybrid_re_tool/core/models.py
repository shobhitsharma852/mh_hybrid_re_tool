# core/models.py

from dataclasses import dataclass
from typing import Dict


@dataclass
class LoadConfig:
    """Basic load info extracted from Summary sheet."""
    plant_load_mw: float                  # e.g. 1 MW
    annual_consumption_kwh: float         # e.g. 8,760,000
    slab_kwh: Dict[str, float]            # {"A": ..., "C": ..., "B": ..., "D": ...}


@dataclass
class SolarConfig:
    """One solar plant type (FT / SAT / EW) pulled from Summary."""
    name: str                             # "FT", "SAT", "EW"
    dc_ac_ratio: float                    # e.g. 1.5
    sp_gen_kwh_per_kwp_year: float        # e.g. 1607.0
    tl_losses_fraction: float             # e.g. 0.10
    slab_fraction: Dict[str, float]       # {"A": ..., "C": ..., "B": ..., "D": ...}


@dataclass
class WindConfig:
    """Wind plant info from Summary."""
    sp_gen_kwh_per_kw_year: float         # kWh / kW / year
    tl_losses_fraction: float             # e.g. 0.10
    slab_fraction: Dict[str, float]       # {"A": ..., "C": ..., "B": ..., "D": ...}


@dataclass
class BESSConfig:
    """BESS sizing + performance assumptions."""
    capacity_mwh: float                   # installed size (MWh)
    dod: float = 0.9                      # depth of discharge (0–1)
    round_trip_eff: float = 0.85          # 0–1

    @property
    def usable_mwh_per_cycle(self) -> float:
        return self.capacity_mwh * self.dod * self.round_trip_eff


@dataclass
class TariffConfig:
    """Grid and RE energy rates."""
    grid_tariff_slab: Dict[str, float]    # {"A": 6.84, "C": 9.16, ...}
    solar_rate_rs_per_kwh: float
    wind_rate_rs_per_kwh: float
    bess_rate_rs_per_kwh: float


@dataclass
class OptionResult:
    name: str

    # Totals (already existed)
    total_load_kwh: float
    solar_kwh: float
    wind_kwh: float
    bess_discharge_kwh: float
    grid_kwh: float
    excess_kwh: float
    re_percent: float
    cost_per_unit: float
    total_cost_rs: float
    cost_breakup_rs: Dict[str, float]

    # 🔹 NEW: slab-wise breakdowns (A, C, B, D)
    load_slab_kwh: Dict[str, float]
    used_re_slab_kwh: Dict[str, float]
    grid_slab_kwh: Dict[str, float]
    excess_slab_kwh: Dict[str, float]
    bess_slab_kwh: Dict[str, float]
