# test_loader.py

print(">>> test_loader.py started")

from core.excel_loader import (
    load_summary_sheet,
    parse_load_config,
    parse_solar_configs,
    parse_wind_config,
)
from core.calculator import (
    build_default_tariff_config,
    compute_option_grid_only,
    compute_option_solar_wind,
)

# Path to your Excel
path = r"D:\Insolare\AI Class\Model\mh_hybrid_re_tool\MH BESS-Solar-Wind Energy Calculator_Rev0 (1).xlsx"

# 1) Load configs from Excel
summary_df = load_summary_sheet(path)
print("\n>>> SUMMARY DF (TOP 5 ROWS):")
print(summary_df.head())

load_cfg = parse_load_config(summary_df)
print("\n>>> LOAD CONFIG:")
print(load_cfg)

solar_cfgs = parse_solar_configs(summary_df)
ft_cfg = solar_cfgs.get("FT")
print("\n>>> SOLAR CONFIGS (FT only for now):")
print("FT =>", ft_cfg)

wind_cfg = parse_wind_config(summary_df)
print("\n>>> WIND CONFIG:")
print(wind_cfg)

# 2) Tariff setup
tariff_cfg = build_default_tariff_config()

# 3) Compute options
print("\n=== OPTION 1: GRID ONLY ===")
opt1 = compute_option_grid_only(load_cfg, tariff_cfg)
print(opt1)

if ft_cfg is not None and wind_cfg is not None:
    print("\n=== OPTION 2: SOLAR + WIND ===")
    # You can change these capacities to match Excel Options
    solar_dc_mwp = 3.0   # example: FT 150% -> 2 MW AC, 3 MWp DC
    wind_ac_mw = 10.0    # example: 10 MW wind
    opt2 = compute_option_solar_wind(
        load_cfg, ft_cfg, solar_dc_mwp, wind_cfg, wind_ac_mw, tariff_cfg
    )
    print(opt2)
else:
    print("\n[WARN] FT solar or wind config missing; Option 2 not computed.")
