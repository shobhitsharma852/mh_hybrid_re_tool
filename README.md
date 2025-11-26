# MH Hybrid RE Tool ⚡  
*A Streamlit-based Hybrid Renewable Energy Calculator (FT/SAT/EW + Wind + BESS)*

This tool is an interactive Streamlit dashboard that allows users to calculate and analyze hybrid renewable energy performance using solar, wind, and energy storage systems (BESS).  
It simulates energy generation, slab-wise distribution, grid import/export, and cost calculations based on user-supplied Excel inputs.

---

## 🚀 Features

### ✅ **1. Excel-Based Input**
- Upload an Excel file with solar, wind, and BESS configuration.
- Automatically reads:
  - Load data
  - Solar FT/SAT/EW parameters
  - Wind parameters
  - BESS configuration
  - Tariff slabs

### ✅ **2. Slab-wise Energy Simulation**
- Calculates load distribution across slabs A, B, C, D
- Handles solar/wind generation slab-wise  
- Simulates BESS charging/discharging based on rules  
- Computes excess RE and grid import per slab

### ✅ **3. Cost & Billing Analysis**
- Annual cost (Rs)
- Cost per unit
- Grid-only cost  
- Solar/Wind/BESS contribution  
- Slab-based cost breakdown

### ✅ **4. Interactive Visualisations (Streamlit)**
- Bar charts  
- Line charts  
- Performance summary tables  
- % RE mix

### ✅ **5. Configurable Options**
- Solar-only
- Wind-only
- BESS-only
- Solar + Wind
- Hybrid RE (Solar + Wind + BESS)
