import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title="Shelf-Life & Crispness Simulation", layout="wide")

st.title("🍪 Simulation: Crispness Loss & Shelf-Life Prediction")
st.markdown(
    "**Course:** Physical Modeling of Foods (BAVA) | "
    "**Coupled Properties:** Packaging Water Vapor Permeability $\\rightarrow$ Water Activity ($a_w$) $\\rightarrow$ Crispness"
)

# --- SIDEBAR CONTROLS ---
st.sidebar.header("1. Packaging & Storage Conditions")
film_choice = st.sidebar.selectbox(
    "Select Packaging Film",
    [
        "Bio-based PLA Film (WVTR = 18 g/m²·day)",
        "Standard Polypropylene / PP (WVTR = 4.5 g/m²·day)",
        "High-Barrier Metallized Film (WVTR = 0.8 g/m²·day)",
        "Custom Film (Adjust Slider Below)"
    ]
)

if "PLA" in film_choice:
    default_wvtr = 18.0
elif "Standard" in film_choice:
    default_wvtr = 4.5
elif "High-Barrier" in film_choice:
    default_wvtr = 0.8
else:
    default_wvtr = 6.0

wvtr = st.sidebar.slider("Water Vapor Transmission Rate, WVTR [g/(m²·day)]", 0.5, 25.0, float(default_wvtr), 0.5)
rh_env = st.sidebar.slider("External Storage Relative Humidity [%]", 40, 90, 75, 5)
max_days = st.sidebar.slider("Storage Duration [Days]", 30, 365, 180, 15)

st.sidebar.header("2. Biscuit / Snack Matrix Properties")
aw_init = st.sidebar.slider("Initial Water Activity (aw,0)", 0.10, 0.35, 0.20, 0.02)
aw_crit = st.sidebar.slider("Critical Softening Limit (aw,crit)", 0.40, 0.65, 0.50, 0.02)
dry_mass_g = st.sidebar.slider("Dry Food Mass in Package [g]", 50, 500, 150, 25)
pack_area_m2 = st.sidebar.slider("Package Surface Area [m²]", 0.02, 0.20, 0.06, 0.01)

# --- MODEL CALCULATION ---
b_slope = 0.14
aw_ext = rh_env / 100.0

k_eff = (wvtr * pack_area_m2) / (dry_mass_g * b_slope * 0.75)
days = np.linspace(0, max_days, 300)
aw_t = aw_ext - (aw_ext - aw_init) * np.exp(-k_eff * days)
crispness = 100.0 / (1.0 + np.exp(28.0 * (aw_t - aw_crit)))

if aw_ext > aw_crit and aw_crit > aw_init:
    shelf_life = -(1.0 / k_eff) * np.log((aw_ext - aw_crit) / (aw_ext - aw_init))
    shelf_life_label = f"{shelf_life:.1f} days"
else:
    shelf_life = None
    shelf_life_label = f"> {max_days} days (Stable)"

# --- TOP METRICS ---
c1, c2, c3 = st.columns(3)
c1.metric("Predicted Crispy Shelf Life", shelf_life_label, f"Critical aw = {aw_crit:.2f}")
c2.metric(f"Final Water Activity (Day {max_days})", f"{aw_t[-1]:.3f}", f"Initial aw = {aw_init:.2f}")
c3.metric(f"Final Crispness (Day {max_days})", f"{crispness[-1]:.1f} %")

# --- 2D PLOTS ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.6))

# Left Plot: Water Activity over Time
ax1.plot(days, aw_t, color="#1d4ed8", linewidth=2.5, label="Internal Water Activity, aw(t)")
ax1.axhline(aw_crit, color="#dc2626", linestyle="--", linewidth=1.8, label=f"Critical Limit (aw,crit = {aw_crit:.2f})")
if shelf_life is not None and shelf_life <= max_days:
    ax1.axvline(shelf_life, color="#d97706", linestyle=":", linewidth=1.8, label=f"Shelf Life ≈ {shelf_life:.1f} d")
ax1.set_xlabel("Storage Time [Days]")
ax1.set_ylabel("Water Activity, aw [-]")
ax1.set_title("Moisture Uptake & Water Activity Rise")
ax1.set_ylim(0, 1.0)
ax1.grid(True, alpha=0.3)
ax1.legend(loc="lower right")

# Right Plot: Crispness / Fracturability Decay
ax2.plot(days, crispness, color="#15803d", linewidth=2.5, label="Crispness Index [%]")
ax2.axhline(50, color="#6b7280", linestyle="--", linewidth=1.2, label="50% Crispness Loss")
if shelf_life is not None and shelf_life <= max_days:
    ax2.axvline(shelf_life, color="#d97706", linestyle=":", linewidth=1.8, label=f"Shelf Life ≈ {shelf_life:.1f} d")
ax2.set_xlabel("Storage Time [Days]")
ax2.set_ylabel("Crispness / Fracturability [%]")
ax2.set_title("Mechanical Crispness Loss Over Storage")
ax2.set_ylim(0, 105)
ax2.grid(True, alpha=0.3)
ax2.legend(loc="lower left")

plt.tight_layout()
st.pyplot(fig)
