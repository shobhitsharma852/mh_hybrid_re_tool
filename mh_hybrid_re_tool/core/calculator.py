# core/calculator.py

from typing import Dict, Tuple

from .models import (
    LoadConfig,
    SolarConfig,
    WindConfig,
    BESSConfig,
    TariffConfig,
    OptionResult,
)
from .config import (
    SLAB_LABELS,
    DEFAULT_GRID_TARIFFS,
    DEFAULT_SOLAR_RATE,
    DEFAULT_WIND_RATE,
    DEFAULT_BESS_RATE,
)


# -------------------------------------------------
# Tariff helpers
# -------------------------------------------------

def build_default_tariff_config() -> TariffConfig:
    """Create a TariffConfig with the defaults from config.py."""
    return TariffConfig(
        grid_tariff_slab=DEFAULT_GRID_TARIFFS.copy(),
        solar_rate_rs_per_kwh=DEFAULT_SOLAR_RATE,
        wind_rate_rs_per_kwh=DEFAULT_WIND_RATE,
        bess_rate_rs_per_kwh=DEFAULT_BESS_RATE,
    )


# -------------------------------------------------
# Generic helpers
# -------------------------------------------------

def distribute_annual_to_slabs(
    total_kwh: float,
    slab_fraction: Dict[str, float],
) -> Dict[str, float]:
    """
    Take a total annual kWh and a dict of slab fractions (A/C/B/D)
    and return annual kWh per slab.

    If fractions don't sum to 1, we re-normalize them.
    If all fractions are zero, we split equally.
    """
    frac = {s: max(float(slab_fraction.get(s, 0.0)), 0.0) for s in SLAB_LABELS}
    s = sum(frac.values())

    if s <= 0:
        # Equal distribution if we have no info
        equal = total_kwh / len(SLAB_LABELS)
        return {s: equal for s in SLAB_LABELS}

    return {slab: total_kwh * (f / s) for slab, f in frac.items()}


# -------------------------------------------------
# Solar / Wind annual energy
# -------------------------------------------------

def compute_solar_annual_and_slabs(
    solar_cfg: SolarConfig,
    dc_capacity_mwp: float,
) -> Tuple[float, Dict[str, float]]:
    """
    Compute annual solar energy (net of TL losses) and its slab-wise split.

    E_dc_gross = SpGen (kWh/kWp/yr) * DC_MWp * 1000
    E_dc_net   = E_dc_gross * (1 - TL_losses)
    """
    if dc_capacity_mwp <= 0:
        return 0.0, {s: 0.0 for s in SLAB_LABELS}

    gross = solar_cfg.sp_gen_kwh_per_kwp_year * dc_capacity_mwp * 1000.0
    net = gross * (1.0 - solar_cfg.tl_losses_fraction)
    slab_kwh = distribute_annual_to_slabs(net, solar_cfg.slab_fraction)
    return net, slab_kwh


def compute_solar_combo_annual_and_slabs(
    solar_cfgs: Dict[str, SolarConfig],
    dc_capacities_mwp: Dict[str, float],
) -> Tuple[float, Dict[str, float]]:
    """
    Combine FT / SAT / EW etc. into one total solar generation and slab split.
    """
    total = 0.0
    total_slab = {s: 0.0 for s in SLAB_LABELS}

    for name, cfg in solar_cfgs.items():
        dc_cap = float(dc_capacities_mwp.get(name, 0.0))
        if dc_cap <= 0:
            continue

        e_tot, e_slab = compute_solar_annual_and_slabs(cfg, dc_cap)
        total += e_tot
        for s in SLAB_LABELS:
            total_slab[s] += e_slab.get(s, 0.0)

    return total, total_slab


def compute_wind_annual_and_slabs(
    wind_cfg: WindConfig,
    ac_capacity_mw: float,
) -> Tuple[float, Dict[str, float]]:
    """
    Compute annual wind energy (net of TL losses) and simple slab-wise split.

    SpGen is kWh/kW/year → E_gross = SpGen * MW * 1000
    """
    if ac_capacity_mw <= 0:
        return 0.0, {s: 0.0 for s in SLAB_LABELS}

    gross = wind_cfg.sp_gen_kwh_per_kw_year * ac_capacity_mw * 1000.0
    net = gross * (1.0 - wind_cfg.tl_losses_fraction)

    slab_kwh = distribute_annual_to_slabs(net, wind_cfg.slab_fraction)
    return net, slab_kwh


# -------------------------------------------------
# Option 1 – GRID ONLY
# -------------------------------------------------

from core.models import OptionResult

def compute_option_grid_only(
    load_cfg,
    tariff_cfg,
    name: str = "Grid Only",
) -> OptionResult:
    from core.config import SLAB_LABELS

    total_load = load_cfg.annual_consumption_kwh

    # slab-wise: all supplied by grid
    load_slab = dict(load_cfg.slab_kwh)
    used_re_slab = {s: 0.0 for s in SLAB_LABELS}
    excess_slab = {s: 0.0 for s in SLAB_LABELS}
    grid_slab = dict(load_cfg.slab_kwh)
    bess_slab = {s: 0.0 for s in SLAB_LABELS}

    # grid cost slab-wise
    grid_cost_rs = 0.0
    for s in SLAB_LABELS:
        t = float(tariff_cfg.grid_tariff_slab.get(s, 0.0))
        grid_cost_rs += grid_slab[s] * t

    total_cost_rs = grid_cost_rs
    cost_per_unit = total_cost_rs / total_load if total_load > 0 else 0.0
    re_percent = 0.0

    return OptionResult(
        name=name,
        total_load_kwh=total_load,
        solar_kwh=0.0,
        wind_kwh=0.0,
        bess_discharge_kwh=0.0,
        grid_kwh=sum(grid_slab.values()),
        excess_kwh=0.0,
        re_percent=re_percent,
        cost_per_unit=cost_per_unit,
        total_cost_rs=total_cost_rs,
        cost_breakup_rs={
            "solar": 0.0,
            "wind": 0.0,
            "bess": 0.0,
            "grid": grid_cost_rs,
        },
        load_slab_kwh=load_slab,
        used_re_slab_kwh=used_re_slab,
        grid_slab_kwh=grid_slab,
        excess_slab_kwh=excess_slab,
        bess_slab_kwh=bess_slab,
    )


# -------------------------------------------------
# Base slab matching (no BESS)
# -------------------------------------------------

from core.config import SLAB_LABELS

def match_re_vs_load_slabwise(load_cfg, re_slab):
    """
    For each slab s in {A, C, B, D}:
      used_re_slab[s] = min(RE_s, L_s)
      excess_slab[s]  = max(RE_s - L_s, 0)
      grid_slab[s]    = max(L_s - RE_s, 0)
    """
    used_re_slab = {}
    excess_slab = {}
    grid_slab = {}

    for s in SLAB_LABELS:
        Ls = float(load_cfg.slab_kwh.get(s, 0.0))
        REs = float(re_slab.get(s, 0.0))

        used = min(REs, Ls)
        excess = max(REs - Ls, 0.0)
        grid = max(Ls - REs, 0.0)

        used_re_slab[s] = used
        excess_slab[s] = excess
        grid_slab[s] = grid

    return used_re_slab, excess_slab, grid_slab


# -------------------------------------------------
# Option 2 – SOLAR + WIND (no BESS)
# -------------------------------------------------

def compute_option_solar_wind_combo(
    load_cfg,
    solar_cfgs,
    solar_dc_mwp_dict,
    wind_cfg,
    wind_ac_mw: float,
    tariff_cfg,
    name: str = "Solar + Wind",
) -> OptionResult:
    from core.config import SLAB_LABELS

    total_load = load_cfg.annual_consumption_kwh

    # 1) Solar + Wind annual/slab
    solar_total_kwh, solar_slab_kwh = compute_solar_combo_annual_and_slabs(
        solar_cfgs, solar_dc_mwp_dict
    )

    if (wind_cfg is None) or (wind_ac_mw <= 0.0):
        wind_total_kwh = 0.0
        wind_slab_kwh = {s: 0.0 for s in SLAB_LABELS}
    else:
        wind_total_kwh, wind_slab_kwh = compute_wind_annual_and_slabs(
            wind_cfg, wind_ac_mw
        )

    # 2) RE slab = solar + wind
    re_slab = {
        s: solar_slab_kwh.get(s, 0.0) + wind_slab_kwh.get(s, 0.0)
        for s in SLAB_LABELS
    }

    # 3) Match RE vs load (no BESS here)
    used_re_slab, excess_slab, grid_slab = match_re_vs_load_slabwise(
        load_cfg, re_slab
    )

    re_used_total = sum(used_re_slab.values())
    excess_total = sum(excess_slab.values())
    grid_total = sum(grid_slab.values())

    # 4) Costs
    solar_cost_rs = solar_total_kwh * tariff_cfg.solar_rate_rs_per_kwh
    wind_cost_rs = wind_total_kwh * tariff_cfg.wind_rate_rs_per_kwh

    grid_cost_rs = 0.0
    for s in SLAB_LABELS:
        t = float(tariff_cfg.grid_tariff_slab.get(s, 0.0))
        grid_cost_rs += grid_slab[s] * t

    total_cost_rs = solar_cost_rs + wind_cost_rs + grid_cost_rs
    cost_per_unit = total_cost_rs / total_load if total_load > 0 else 0.0
    re_percent = (re_used_total / total_load * 100.0) if total_load > 0 else 0.0

    bess_slab = {s: 0.0 for s in SLAB_LABELS}

    return OptionResult(
        name=name,
        total_load_kwh=total_load,
        solar_kwh=solar_total_kwh,
        wind_kwh=wind_total_kwh,
        bess_discharge_kwh=0.0,
        grid_kwh=grid_total,
        excess_kwh=excess_total,
        re_percent=re_percent,
        cost_per_unit=cost_per_unit,
        total_cost_rs=total_cost_rs,
        cost_breakup_rs={
            "solar": solar_cost_rs,
            "wind": wind_cost_rs,
            "bess": 0.0,
            "grid": grid_cost_rs,
        },
        load_slab_kwh=dict(load_cfg.slab_kwh),
        used_re_slab_kwh=used_re_slab,
        grid_slab_kwh=grid_slab,
        excess_slab_kwh=excess_slab,
        bess_slab_kwh=bess_slab,
    )



# -------------------------------------------------
# Option 3 – SOLAR + WIND + BESS
# -------------------------------------------------

def apply_bess_from_B_to_AD(
    load_cfg: LoadConfig,
    used_re_slab: Dict[str, float],
    excess_slab: Dict[str, float],
    grid_slab: Dict[str, float],
    bess_cfg: BESSConfig,
) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, float], Dict[str, float]]:
    """
    Simplified annual BESS logic:

    - Charge only from surplus RE in slab B (9am–5pm)
    - Discharge only into slabs A and D (night + evening)
    - Assume up to 1 full cycle per day (365 cycles/year)
    - Round-trip efficiency is already embedded via BESSConfig fields
    """
    bess_discharge_slab = {s: 0.0 for s in SLAB_LABELS}

    # Max annual energy that can flow through BESS (kWh)
    # usable_mwh_per_cycle already includes DOD * efficiency
    max_discharge_kwh = bess_cfg.usable_mwh_per_cycle * 365.0 * 1000.0

    if max_discharge_kwh <= 0:
        return used_re_slab, excess_slab, grid_slab, bess_discharge_slab

    # Available surplus in B
    surplus_B = excess_slab.get("B", 0.0)
    # Energy we charge into battery (limited by surplus and capacity)
    charge_kwh = min(surplus_B, max_discharge_kwh)

    if charge_kwh <= 0:
        return used_re_slab, excess_slab, grid_slab, bess_discharge_slab

    # Discharge energy (this is what load sees)
    discharge_kwh = charge_kwh  # usable_mwh_per_cycle already had efficiency

    # Reduce excess in B by the charged amount
    excess_slab["B"] -= charge_kwh

    # Now use discharge_kwh to cover deficits in A, then D
    for slab in ["A", "D"]:
        deficit = grid_slab.get(slab, 0.0)
        if deficit <= 0 or discharge_kwh <= 0:
            continue

        use = min(deficit, discharge_kwh)
        bess_discharge_slab[slab] += use
        used_re_slab[slab] += use        # this stored RE now serves load
        grid_slab[slab] -= use           # grid is reduced
        discharge_kwh -= use

    return used_re_slab, excess_slab, grid_slab, bess_discharge_slab


def compute_option_solar_wind_bess(
    load_cfg,
    solar_cfgs,
    solar_dc_mwp_dict,
    wind_cfg,
    wind_ac_mw: float,
    bess_cfg,
    tariff_cfg,
    name: str = "Solar + Wind + BESS",
) -> OptionResult:
    from core.config import SLAB_LABELS

    total_load = load_cfg.annual_consumption_kwh

    # 1) Solar + Wind
    solar_total_kwh, solar_slab_kwh = compute_solar_combo_annual_and_slabs(
        solar_cfgs, solar_dc_mwp_dict
    )

    if (wind_cfg is None) or (wind_ac_mw <= 0.0):
        wind_total_kwh = 0.0
        wind_slab_kwh = {s: 0.0 for s in SLAB_LABELS}
    else:
        wind_total_kwh, wind_slab_kwh = compute_wind_annual_and_slabs(
            wind_cfg, wind_ac_mw
        )

    re_slab = {
        s: solar_slab_kwh.get(s, 0.0) + wind_slab_kwh.get(s, 0.0)
        for s in SLAB_LABELS
    }

    # 2) Base match
    used_re_slab, excess_slab, grid_slab = match_re_vs_load_slabwise(
        load_cfg, re_slab
    )

    # 3) Apply BESS (B → A,D)
    (
        used_re_slab,
        excess_slab,
        grid_slab,
        bess_slab,
    ) = apply_bess_from_B_to_AD(load_cfg, used_re_slab, excess_slab, grid_slab, bess_cfg)

    re_used_total = sum(used_re_slab.values())
    excess_total = sum(excess_slab.values())
    grid_total = sum(grid_slab.values())
    bess_discharge_total = sum(bess_slab.values())

    # 4) Costs
    solar_cost_rs = solar_total_kwh * tariff_cfg.solar_rate_rs_per_kwh
    wind_cost_rs = wind_total_kwh * tariff_cfg.wind_rate_rs_per_kwh
    bess_cost_rs = bess_discharge_total * tariff_cfg.bess_rate_rs_per_kwh

    grid_cost_rs = 0.0
    for s in SLAB_LABELS:
        t = float(tariff_cfg.grid_tariff_slab.get(s, 0.0))
        grid_cost_rs += grid_slab[s] * t

    total_cost_rs = solar_cost_rs + wind_cost_rs + bess_cost_rs + grid_cost_rs
    cost_per_unit = total_cost_rs / total_load if total_load > 0 else 0.0
    re_percent = (re_used_total / total_load * 100.0) if total_load > 0 else 0.0

    return OptionResult(
        name=name,
        total_load_kwh=total_load,
        solar_kwh=solar_total_kwh,
        wind_kwh=wind_total_kwh,
        bess_discharge_kwh=bess_discharge_total,
        grid_kwh=grid_total,
        excess_kwh=excess_total,
        re_percent=re_percent,
        cost_per_unit=cost_per_unit,
        total_cost_rs=total_cost_rs,
        cost_breakup_rs={
            "solar": solar_cost_rs,
            "wind": wind_cost_rs,
            "bess": bess_cost_rs,
            "grid": grid_cost_rs,
        },
        load_slab_kwh=dict(load_cfg.slab_kwh),
        used_re_slab_kwh=used_re_slab,
        grid_slab_kwh=grid_slab,
        excess_slab_kwh=excess_slab,
        bess_slab_kwh=bess_slab,
    )
