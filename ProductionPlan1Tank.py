import streamlit as st
import pandas as pd
import numpy as np

if "active_og" not in st.session_state:
    st.session_state["active_og"] = None

st.set_page_config(page_title="Tank Production Model", layout="wide")

# -----------------------------
# Defaults
# -----------------------------
OG_DEFAULTS = {
    "OG1": {
        "TGC_factor": 1.05,
        "Temperature_C": 12.5,
        "Biological_FCR": 1.00,
        "Volume_m3": 2500,
        "O2_tank_saturation_mgL": 8.82,
        "Swimming_speed_bl_s": 1.0,
    },
    "OG2": {
        "TGC_factor": 1.00,
        "Temperature_C": 12.0,
        "Biological_FCR": 1.05,
        "Volume_m3": 4500,
        "O2_tank_saturation_mgL": 8.91,
        "Swimming_speed_bl_s": 0.75,
    },
    "OG3": {
        "TGC_factor": 0.95,
        "Temperature_C": 11.5,
        "Biological_FCR": 1.10,
        "Volume_m3": 4500,
        "O2_tank_saturation_mgL": 9.01,
        "Swimming_speed_bl_s": 0.5,
    },
}

COMMON_DEFAULTS = {
    "Degasser_efficiency": 0.50,
    "Oxygenation_kgO2_per_kg_feed": 0.50,
    "O2_demand_fish_kgO2_per_kg_feed": 0.375,
    "CO2_produced_kgCO2_per_kg_feed": 0.41,
    "CO2_new_water_mgL": 0.40,
    "Feed_waste_frac": 0.02,
    "Tank_O2_saturation_frac": 0.90,
    "Protein_frac_feed": 0.38,
    "TAN_excretion_kgTAN_per_kg_protein": 0.092,
    "TAN_limit_mgL": 2.0,
    "CO2_target_limit_mgL": 10.0,
    "Reuse_capacity_Ls_per_tank": 1000.0,
    "New_water_capacity_Ls_per_tank": 700.0,
}

BASE_ADJUSTED_TGC = {"OG1": 3.15, "OG2": 3.00, "OG3": 2.85}

TANK_INPUT_DEFAULTS = {
    "OG1": {"start_weight_g": 90.0, "n_fish": 210_000, "n_days": 119},
    "OG2": {"start_weight_g": 703.0, "n_fish": 136_742, "n_days": 119},
    "OG3": {"start_weight_g": 2060.0, "n_fish": 67_425, "n_days": 119},
}

MORTALITY_DEFAULTS = {
    "total_mortality_frac": 0.05,
    "shares": {"OG1": 0.50, "OG2": 0.30, "OG3": 0.20},
}

# -----------------------------
# Helpers
# -----------------------------
def mgL_to_kg_per_m3(mgL: float) -> float:
    return mgL * 0.001  # 1 mg/L = 0.001 kg/m3

def flow_m3_per_day_to_Ls(m3d: np.ndarray | float) -> np.ndarray | float:
    return (m3d * 1000.0) / 86400.0

def tgc_growth_weights_g(w0_g: float, tgc: float, temp_c: float, n_days: int) -> np.ndarray:
    t = np.arange(0, n_days + 1)
    w0_cuberoot = w0_g ** (1 / 3)
    wt = (w0_cuberoot + (tgc * temp_c * t) / 1000.0) ** 3
    return wt

def init_state_from_og(og_key: str):
    og = OG_DEFAULTS[og_key]
    common = COMMON_DEFAULTS.copy()

    st.session_state["assumptions"] = {
        "OG": og_key,
        "Adjusted_TGC": BASE_ADJUSTED_TGC[og_key] * og["TGC_factor"],
        **og,
        **common,
    }

    st.session_state["tank_inputs"] = TANK_INPUT_DEFAULTS[og_key].copy()

    st.session_state["total_mortality_frac"] = MORTALITY_DEFAULTS["total_mortality_frac"]
    st.session_state["mortality_shares"] = MORTALITY_DEFAULTS["shares"].copy()

    st.session_state["active_og"] = og_key

# -----------------------------
# UI
# -----------------------------
st.title("Single-tank production model")

colA, colB = st.columns([1, 2])

with colA:
    og_choice = st.selectbox("Select on-growing system", ["OG1", "OG2", "OG3"])

    if st.session_state["active_og"] != og_choice:
        init_state_from_og(og_choice)

with st.sidebar:
    st.header("Assumptions (auto-filled, editable)")
    a = st.session_state["assumptions"]

    # Growth / tank
    a["Volume_m3"] = st.number_input("Tank volume (m³)", value=float(a["Volume_m3"]), min_value=1.0, step=10.0)
    a["Temperature_C"] = st.number_input("Temperature (°C)", value=float(a["Temperature_C"]), step=0.1)
    a["Adjusted_TGC"] = st.number_input("Adjusted TGC", value=float(a["Adjusted_TGC"]), step=0.01)
    a["Biological_FCR"] = st.number_input("Biological FCR", value=float(a["Biological_FCR"]), step=0.01)

    st.divider()

    # Water quality / metabolism / feed
    a["Feed_waste_frac"] = st.number_input("Feed waste (fraction)", value=float(a["Feed_waste_frac"]), step=0.005, format="%.3f")
    a["O2_demand_fish_kgO2_per_kg_feed"] = st.number_input(
        "O₂ demand fish (kg O₂ / kg feed)", value=float(a["O2_demand_fish_kgO2_per_kg_feed"]), step=0.001
    )
    a["CO2_produced_kgCO2_per_kg_feed"] = st.number_input(
        "CO₂ produced (kg CO₂ / kg feed)", value=float(a["CO2_produced_kgCO2_per_kg_feed"]), step=0.001
    )
    a["CO2_new_water_mgL"] = st.number_input("CO₂ new water (mg/L)", value=float(a["CO2_new_water_mgL"]), step=0.01)

    a["Protein_frac_feed"] = st.number_input("Protein of feed (fraction)", value=float(a["Protein_frac_feed"]), step=0.01, format="%.2f")
    a["TAN_excretion_kgTAN_per_kg_protein"] = st.number_input(
        "TAN excretion (kg TAN / kg protein)", value=float(a["TAN_excretion_kgTAN_per_kg_protein"]), step=0.001
    )

    st.divider()

    # Limits / capacities
    a["CO2_target_limit_mgL"] = st.number_input("CO₂ target limit (mg/L)", value=float(a["CO2_target_limit_mgL"]), step=0.5)
    a["TAN_limit_mgL"] = st.number_input("TAN limit (mg/L)", value=float(a["TAN_limit_mgL"]), step=0.1)

    a["Reuse_capacity_Ls_per_tank"] = st.number_input("Re-use capacity per tank (L/s)", value=float(a["Reuse_capacity_Ls_per_tank"]), step=50.0)
    a["New_water_capacity_Ls_per_tank"] = st.number_input("New water capacity per tank (L/s)", value=float(a["New_water_capacity_Ls_per_tank"]), step=50.0)

    st.divider()

    # Mortality
    st.header("Mortality")
    total_mortality_frac = st.number_input(
        "Total mortality (fraction, full cycle)",
        value=float(st.session_state.get("total_mortality_frac", MORTALITY_DEFAULTS["total_mortality_frac"])),
        min_value=0.0,
        max_value=1.0,
        step=0.005,
        format="%.3f",
    )
    st.session_state["total_mortality_frac"] = total_mortality_frac

    shares = st.session_state.get("mortality_shares", MORTALITY_DEFAULTS["shares"].copy())

    s1, s2, s3 = st.columns(3)
    with s1:
        shares["OG1"] = st.number_input("OG1 share", value=float(shares["OG1"]), min_value=0.0, max_value=1.0, step=0.05)
    with s2:
        shares["OG2"] = st.number_input("OG2 share", value=float(shares["OG2"]), min_value=0.0, max_value=1.0, step=0.05)
    with s3:
        shares["OG3"] = st.number_input("OG3 share", value=float(shares["OG3"]), min_value=0.0, max_value=1.0, step=0.05)

    st.session_state["mortality_shares"] = shares

    share_sum = shares["OG1"] + shares["OG2"] + shares["OG3"]
    if abs(share_sum - 1.0) > 1e-6:
        st.error(f"Mortality shares must sum to 1.00 (current: {share_sum:.3f}).")

# -----------------------------
# Tank inputs (OG-dependent defaults, editable)
# -----------------------------
with colB:
    st.subheader("Tank inputs")

    if "tank_inputs" not in st.session_state:
        st.session_state["tank_inputs"] = TANK_INPUT_DEFAULTS[og_choice].copy()

    if st.session_state["assumptions"].get("OG") == og_choice and st.button("Load tank input defaults for this OG"):
        st.session_state["tank_inputs"] = TANK_INPUT_DEFAULTS[og_choice].copy()

    ti = st.session_state["tank_inputs"]

    c1, c2, c3 = st.columns(3)
    with c1:
        ti["start_weight_g"] = st.number_input("Start weight (g/fish)", value=float(ti["start_weight_g"]), min_value=1.0, step=10.0)
    with c2:
        ti["n_fish"] = st.number_input("Number of fish", value=int(ti["n_fish"]), min_value=1, step=10_000)
    with c3:
        ti["n_days"] = st.number_input("Simulation length (days)", value=int(ti["n_days"]), min_value=1, step=7)

    st.session_state["tank_inputs"] = ti

start_weight_g = float(st.session_state["tank_inputs"]["start_weight_g"])
n_fish = int(st.session_state["tank_inputs"]["n_fish"])
n_days = int(st.session_state["tank_inputs"]["n_days"])

# -----------------------------
# Mortality calculations
# -----------------------------
total_mortality_frac = float(st.session_state.get("total_mortality_frac", MORTALITY_DEFAULTS["total_mortality_frac"]))
shares = st.session_state.get("mortality_shares", MORTALITY_DEFAULTS["shares"].copy())

og_share = float(shares.get(og_choice, 0.0))
og_total_mortality = total_mortality_frac * og_share
og_total_mortality = min(max(og_total_mortality, 0.0), 0.999999)

if n_days > 0 and og_total_mortality > 0:
    daily_mortality_frac = 1.0 - (1.0 - og_total_mortality) ** (1.0 / n_days)
else:
    daily_mortality_frac = 0.0

with st.sidebar:
    st.metric("OG total mortality", f"{og_total_mortality:.2%}")
    st.metric("Daily mortality", f"{daily_mortality_frac:.4%} / day")

# -----------------------------
# Model run
# -----------------------------
a = st.session_state["assumptions"]

days = np.arange(0, n_days + 1)

weights_g = tgc_growth_weights_g(
    w0_g=start_weight_g,
    tgc=float(a["Adjusted_TGC"]),
    temp_c=float(a["Temperature_C"]),
    n_days=n_days,
)

# SGR (%/day)
sgr_pct_day = np.full_like(weights_g, np.nan, dtype=float)
valid = (weights_g[1:] > 0) & (weights_g[:-1] > 0)
sgr_pct_day[1:][valid] = 100.0 * (np.log(weights_g[1:][valid]) - np.log(weights_g[:-1][valid]))

# Fish count over time
fish_n_series = float(n_fish) * (1.0 - daily_mortality_frac) ** days

biomass_kg = fish_n_series * weights_g / 1000.0
biomass_gain_kg = np.diff(biomass_kg, prepend=biomass_kg[0])

feed_kg = np.maximum(biomass_gain_kg, 0.0) * float(a["Biological_FCR"])
denom = (1.0 - float(a["Feed_waste_frac"]))
feed_applied_kg = feed_kg / denom if denom > 0 else feed_kg

o2_demand_kg_day = feed_applied_kg * float(a["O2_demand_fish_kgO2_per_kg_feed"])
co2_prod_kg_day = feed_applied_kg * float(a["CO2_produced_kgCO2_per_kg_feed"])

o2_demand_kg_hour = o2_demand_kg_day / 24.0
co2_prod_kg_hour = co2_prod_kg_day / 24.0

tan_prod_kg_day = feed_applied_kg * float(a["Protein_frac_feed"]) * float(a["TAN_excretion_kgTAN_per_kg_protein"])

density_kg_m3 = biomass_kg / float(a["Volume_m3"])

# -----------------------------
# Water flows (with fallback: increase NEW water if reuse capped)
# -----------------------------
tan_limit_mgL = float(a["TAN_limit_mgL"])
co2_limit_mgL = float(a["CO2_target_limit_mgL"])
co2_newwater_mgL = float(a["CO2_new_water_mgL"])
degasser_eff = float(a["Degasser_efficiency"])  # fraction, e.g. 0.50

new_cap_Ls = float(a["New_water_capacity_Ls_per_tank"])
reuse_cap_Ls = float(a["Reuse_capacity_Ls_per_tank"])

# Base new water requirement from TAN (L/s)
if tan_limit_mgL <= 0:
    q_new_required_Ls = np.full_like(days, np.nan, dtype=float)
else:
    q_new_required_Ls = (tan_prod_kg_day * 1_000_000.0 / 86400.0) / tan_limit_mgL

# Apply cap initially
q_new_applied_Ls = np.minimum(q_new_required_Ls, new_cap_Ls)

# CO2 load in mg/s (from kg/h)
co2_load_mg_s = co2_prod_kg_hour * 1_000_000.0 / 3600.0

# Reuse requirement based on (initial) applied new water
if co2_limit_mgL <= 0 or degasser_eff <= 0:
    q_reuse_required_Ls = np.full_like(days, np.nan, dtype=float)
else:
    new_water_removal_mg_s = q_new_applied_Ls * (co2_limit_mgL - co2_newwater_mgL)
    reuse_numerator = (co2_load_mg_s - new_water_removal_mg_s) / co2_limit_mgL
    reuse_numerator = np.maximum(reuse_numerator, 0.0)
    q_reuse_required_Ls = reuse_numerator / degasser_eff

q_reuse_applied_Ls = np.minimum(q_reuse_required_Ls, reuse_cap_Ls)

# ---- Fallback fix ----
# If reuse is capped and CO2 is still not covered, add extra NEW water (up to its cap)
if co2_limit_mgL > 0 and (co2_limit_mgL - co2_newwater_mgL) > 0:
    # CO2 removal achieved by reuse (mg/s): Qreuse * Climit * eff
    co2_removed_by_reuse_mg_s = q_reuse_applied_Ls * co2_limit_mgL * degasser_eff

    # Remaining CO2 after applied new + applied reuse (mg/s)
    remaining_co2_mg_s = co2_load_mg_s - co2_removed_by_reuse_mg_s - (
        q_new_applied_Ls * (co2_limit_mgL - co2_newwater_mgL)
    )
    remaining_co2_mg_s = np.maximum(remaining_co2_mg_s, 0.0)

    extra_new_needed_Ls = remaining_co2_mg_s / (co2_limit_mgL - co2_newwater_mgL)

    # Increase new water (but not beyond cap)
    q_new_applied_Ls = np.minimum(q_new_applied_Ls + extra_new_needed_Ls, new_cap_Ls)

    # Recompute reuse requirement with final applied new water (optional but consistent)
    new_water_removal_mg_s_final = q_new_applied_Ls * (co2_limit_mgL - co2_newwater_mgL)
    reuse_numerator_final = (co2_load_mg_s - new_water_removal_mg_s_final) / co2_limit_mgL
    reuse_numerator_final = np.maximum(reuse_numerator_final, 0.0)
    q_reuse_required_Ls = reuse_numerator_final / degasser_eff

    # Applied reuse remains capped
    q_reuse_applied_Ls = np.minimum(q_reuse_required_Ls, reuse_cap_Ls)

# Keep legacy names (required vs capped) for your outputs
q_new_capped_Ls = q_new_applied_Ls
q_reuse_capped_Ls = q_reuse_applied_Ls

total_flow_capped_Ls = q_new_capped_Ls + q_reuse_capped_Ls
reuse_share = np.where(total_flow_capped_Ls > 0, q_reuse_capped_Ls / total_flow_capped_Ls, np.nan)
new_share = np.where(total_flow_capped_Ls > 0, q_new_capped_Ls / total_flow_capped_Ls, np.nan)

df = pd.DataFrame({
    "Day": days,
    "Fish_n": np.round(fish_n_series).astype(int),
    "Weight_g_per_fish": weights_g,
    "SGR_pct_day": sgr_pct_day,
    "Biomass_kg": biomass_kg,
    "Density_kg_per_m3": density_kg_m3,
    "Feed_applied_kg_day": feed_applied_kg,

    "O2_demand_kg_hour": o2_demand_kg_hour,
    "CO2_prod_kg_hour": co2_prod_kg_hour,
    "TAN_prod_kg_day": tan_prod_kg_day,

    "New_water_required_Ls": q_new_required_Ls,
    "Reuse_required_Ls": q_reuse_required_Ls,

    "New_water_capped_Ls": q_new_capped_Ls,
    "Reuse_capped_Ls": q_reuse_capped_Ls,
    "Total_flow_capped_Ls": total_flow_capped_Ls,
    "Reuse_share": reuse_share,
    "New_share": new_share,
})

df["Reuse_share_pct"] = df["Reuse_share"] * 100
df["New_share_pct"] = df["New_share"] * 100

st.subheader("Results")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Final biomass (kg)", f"{df['Biomass_kg'].iloc[-1]:,.0f}")
k2.metric("Final density (kg/m³)", f"{df['Density_kg_per_m3'].iloc[-1]:,.1f}")
k3.metric("Peak new water applied (L/s)", f"{np.nanmax(df['New_water_capped_Ls']):,.0f}")
k4.metric("Peak feed applied (kg/day)", f"{df['Feed_applied_kg_day'].max():,.0f}")

tab1, tab2 = st.tabs(["Table", "Plots"])

with tab1:
    df_display = df.copy()

    round_map = {
        "Weight_g_per_fish": 0,
        "SGR_pct_day": 2,
        "Biomass_kg": 0,
        "Density_kg_per_m3": 1,
        "Feed_applied_kg_day": 0,
        "O2_demand_kg_hour": 1,
        "CO2_prod_kg_hour": 1,
        "TAN_prod_kg_day": 2,
        "New_water_required_Ls": 0,
        "New_water_capped_Ls": 0,
        "Reuse_required_Ls": 0,
        "Reuse_capped_Ls": 0,
        "Reuse_share_pct": 1,
        "New_share_pct": 1,
    }

    for col, nd in round_map.items():
        if col in df_display.columns:
            df_display[col] = df_display[col].round(nd)

    st.dataframe(df_display, use_container_width=True)

with tab2:
    plot_options = {
        "Biomass (kg)": ["Biomass_kg"],
        "Density (kg/m3) + SGR": ["Density_kg_per_m3", "SGR_pct_day"],
        "SGR": ["SGR_pct_day"],
        "Feed distributed per day (kg)": ["Feed_applied_kg_day"],
        "O2 demand, CO2 & TAN productions (kg/h)": ["O2_demand_kg_hour", "CO2_prod_kg_hour", "TAN_prod_kg_day"],
        "Flows: new vs reuse": ["New_water_capped_Ls", "Reuse_capped_Ls", "Total_flow_capped_Ls"],
        "Flow shares (%)": ["Reuse_share_pct", "New_share_pct"],
    }

    selected = st.multiselect(
        "Select plots to display",
        options=list(plot_options.keys()),
        default=["Biomass (kg)"],
    )

    for name in selected:
        cols = [c for c in plot_options[name] if c in df.columns]
        if cols:
            st.subheader(name)
            st.line_chart(df.set_index("Day")[cols])