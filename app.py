import streamlit as st
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="3D Shelf-Life & Crispness Simulation", layout="wide")

st.title("🍪 3D Simulation: Crispness Loss & Shelf-Life Prediction")
st.markdown(
    "**Course:** Physical Modeling of Foods (BAVA) | "
    "**Coupled Properties:** Packaging Water Vapor Permeability $\\rightarrow$ Water Activity ($a_w$) $\\rightarrow$ Mechanical Crispness"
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
max_days = st.sidebar.slider("Simulation Horizon [Days]", 30, 365, 180, 15)

st.sidebar.header("2. Biscuit / Snack Matrix Properties")
aw_init = st.sidebar.slider("Initial Water Activity (aw,0)", 0.10, 0.35, 0.20, 0.02)
aw_crit = st.sidebar.slider("Critical Softening Threshold (aw,crit)", 0.40, 0.65, 0.50, 0.02)
dry_mass_g = st.sidebar.slider("Dry Food Mass in Package [g]", 50, 500, 150, 25)
pack_area_m2 = st.sidebar.slider("Package Surface Area [m²]", 0.02, 0.20, 0.06, 0.01)

# --- COUPLED MASS TRANSFER + SORPTION + TEXTURE MODEL ---
# Linearized GAB/BET isotherm slope b (g water / g dry solids per unit aw)
b_slope = 0.14
aw_ext = rh_env / 100.0

def simulate_aw_and_crispness(days_arr, wvtr_val):
    # First-order moisture uptake rate constant k_eff [1/day]
    # Derived from dM/dt = WVTR * A * (aw_ext - aw) / (1 - aw_ext_ref)
    k_eff = (wvtr_val * pack_area_m2) / (dry_mass_g * b_slope * 0.75)
    aw_t = aw_ext - (aw_ext - aw_init) * np.exp(-k_eff * days_arr)
    # Mechanical Crispness / Fracturability Index (100% = fresh snap, drops sharply near aw_crit)
    crispness = 100.0 / (1.0 + np.exp(28.0 * (aw_t - aw_crit)))
    return aw_t, crispness, k_eff

days_vec = np.linspace(0, max_days, 120)
aw_vec, crisp_vec, k_now = simulate_aw_and_crispness(days_vec, wvtr)

# Exact analytical shelf life (days to reach aw_crit)
if aw_ext > aw_crit and aw_crit > aw_init:
    shelf_life_days = -(1.0 / k_now) * np.log((aw_ext - aw_crit) / (aw_ext - aw_init))
    shelf_life_str = f"{shelf_life_days:.1f} days"
else:
    shelf_life_days = None
    shelf_life_str = "> Simulation Horizon (Stable)"

# --- TOP KPI METRICS ---
c1, c2, c3 = st.columns(3)
c1.metric("Predicted Crispy Shelf Life", shelf_life_str, f"Limit: aw = {aw_crit:.2f}")
c2.metric(f"Water Activity at Day {max_days}", f"{aw_vec[-1]:.3f}", f"Started at {aw_init:.2f}")
c3.metric(f"Retained Crispness at Day {max_days}", f"{crisp_vec[-1]:.1f} %")

# --- 3D MESHGRID (TIME vs. FILM PERMEABILITY) ---
t_grid = np.linspace(0, max_days, 55)
wvtr_grid = np.linspace(0.5, 25.0, 55)
TT, WW = np.meshgrid(t_grid, wvtr_grid)
AW_3D, CRISP_3D, _ = simulate_aw_and_crispness(TT, WW)
CRIT_PLANE = np.full_like(AW_3D, aw_crit)

col1, col2 = st.columns(2)

# --- 3D PLOT 1: WATER ACTIVITY SURFACE + CRITICAL THRESHOLD PLANE ---
with col1:
    fig1 = go.Figure()
    fig1.add_trace(go.Surface(
        x=TT, y=WW, z=AW_3D,
        colorscale="Blues",
        colorbar=dict(title="aw", len=0.7),
        opacity=0.92,
        name="Internal aw"
    ))
    fig1.add_trace(go.Surface(
        x=TT, y=WW, z=CRIT_PLANE,
        colorscale=[[0, "rgba(220, 38, 38, 0.45)"], [1, "rgba(220, 38, 38, 0.45)"]],
        showscale=False,
        name="Critical Limit (aw,crit)"
    ))
    fig1.add_trace(go.Scatter3d(
        x=days_vec, y=np.full_like(days_vec, wvtr), z=aw_vec,
        mode="lines",
        line=dict(color="gold", width=6),
        name="Selected Film Trajectory"
    ))
    fig1.update_layout(
        title="3D Water Activity Rise vs. Critical Limit (Red Plane)",
        scene=dict(
            xaxis_title="Storage Time [Days]",
            yaxis_title="Film WVTR [g/m²·day]",
            zaxis_title="Water Activity (aw)",
            zaxis=dict(range=[0.1, 0.9])
        ),
        height=540,
        margin=dict(l=0, r=0, b=0, t=40)
    )
    st.plotly_chart(fig1, use_container_width=True)

# --- 3D PLOT 2: MECHANICAL CRISPNESS LOSS SURFACE ---
with col2:
    fig2 = go.Figure()
    fig2.add_trace(go.Surface(
        x=TT, y=WW, z=CRISP_3D,
        colorscale="RdYlGn",
        colorbar=dict(title="Crispness %", len=0.7),
        opacity=0.92,
        name="Crispness Index"
    ))
    fig2.add_trace(go.Scatter3d(
        x=days_vec, y=np.full_like(days_vec, wvtr), z=crisp_vec,
        mode="lines",
        line=dict(color="black", width=6),
        name="Selected Film Trajectory"
    ))
    fig2.update_layout(
        title="3D Mechanical Crispness / Fracturability Decay",
        scene=dict(
            xaxis_title="Storage Time [Days]",
            yaxis_title="Film WVTR [g/m²·day]",
            zaxis_title="Crispness Index [%]",
            zaxis=dict(range=[0, 100])
        ),
        height=540,
        margin=dict(l=0, r=0, b=0, t=40)
    )
    st.plotly_chart(fig2, use_container_width=True)
