from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="PCB Metal Recovery Lab", layout="centered")
st.title("PCB Metal Recovery Lab")
st.caption("Simplified teaching models of metal recovery from e-waste boards.")

tab_sep, tab_smelt, tab_leach, tab_ew, tab_anim = st.tabs(
    ["Separation", "Smelting", "Leaching", "Electrowinning", "Animated view"]
)

# ---------- Separation (Monte Carlo) ----------
with tab_sep:
    mag = st.slider("Magnet strength (%)", 0, 100, 85)
    eddy = st.slider("Eddy current strength (%)", 0, 100, 80)
    n = st.slider("Particles simulated", 1000, 20000, 5000, 1000)

    rng = np.random.default_rng(42)
    kind = rng.choice(["Iron", "Cu/Al", "Plastic"], size=n, p=[0.2, 0.3, 0.5])
    u = rng.random(n)
    m, e = mag / 100, eddy / 100
    to_mag = ((kind == "Iron") & (u < m)) | ((kind == "Plastic") & (u < 0.04 * m))
    to_eddy = ~to_mag & (((kind == "Cu/Al") & (u < e)) | ((kind == "Plastic") & (u < 0.05 * e)))

    fe_ok = ((kind == "Iron") & to_mag).sum()
    cu_ok = ((kind == "Cu/Al") & to_eddy).sum()
    sorted_total = to_mag.sum() + to_eddy.sum()

    a, b, c = st.columns(3)
    a.metric("Iron recovered", f"{fe_ok / (kind == 'Iron').sum():.0%}")
    b.metric("Cu/Al recovered", f"{cu_ok / (kind == 'Cu/Al').sum():.0%}")
    c.metric("Purity", f"{(fe_ok + cu_ok) / max(sorted_total, 1):.0%}")

    bins = np.where(to_mag, "Magnet bin", np.where(to_eddy, "Eddy bin", "Residue"))
    st.bar_chart(pd.crosstab(bins, kind))

# ---------- Smelting ----------
def smelt_recovery(T, flux, o2):
    t_eff = T + 0.8 * o2
    melt = 1 / (1 + np.exp(-(t_eff - 1180) / 30))
    fluidity = max(0, 1 - abs(flux - 25) / 25)
    return melt * (0.86 + 0.13 * fluidity)

with tab_smelt:
    T = st.slider("Furnace temperature (°C)", 1000, 1450, 1250, 10)
    flux = st.slider("Silica flux (%)", 0, 50, 25)
    o2 = st.slider("Oxygen enrichment (%)", 0, 100, 30)
    rec = smelt_recovery(T, flux, o2)
    a, b = st.columns(2)
    a.metric("Cu to metal phase", f"{rec:.0%}")
    b.metric("Cu lost to slag/dust", f"{1 - rec:.0%}")
    fl = np.arange(0, 51)
    st.line_chart(
        pd.DataFrame({"Cu recovery (%)": [100 * smelt_recovery(T, f, o2) for f in fl]}, index=fl)
    )
    st.caption("Chart: recovery versus flux at the current temperature and oxygen setting.")

# ---------- Leaching ----------
def rate_constant(T, acid, size):
    tk = T + 273.15
    return 0.012 * np.exp(-45000 / 8.314 * (1 / tk - 1 / 323.15)) * (acid / 1.5) ** 0.6 / np.sqrt(size / 2)

with tab_leach:
    T2 = st.slider("Temperature (°C)", 20, 80, 50)
    acid = st.slider("H2SO4 concentration (M)", 0.5, 3.0, 1.5, 0.1)
    size = st.slider("Particle size (mm)", 0.5, 10.0, 2.0, 0.5)
    k = rate_constant(T2, acid, size)
    t = np.arange(0, 241)
    st.line_chart(pd.DataFrame({"Cu dissolved (%)": 100 * (1 - np.exp(-k * t))}, index=t))
    a, b = st.columns(2)
    a.metric("Rate constant (1/min)", f"{k:.3f}")
    b.metric("Time to 90%", f"{np.log(10) / k:.0f} min")

# ---------- Electrowinning ----------
with tab_ew:
    amps = st.slider("Current (A)", 1, 50, 20)
    eff = st.slider("Current efficiency (%)", 70, 99, 92) / 100
    volts = st.slider("Cell voltage (V)", 1.8, 3.0, 2.0, 0.1)
    hours = np.linspace(0, 24, 97)
    F, M = 96485, 63.55
    grams = eff * amps * hours * 3600 * M / (2 * F)
    st.line_chart(pd.DataFrame({"Copper plated (g)": grams}, index=hours))
    a, b = st.columns(2)
    a.metric("Copper in 24 h", f"{grams[-1] / 1000:.2f} kg")
    b.metric("Energy (kWh per kg Cu)", f"{volts * 2 * F / (M * eff) / 3600:.2f}")

# ---------- Animated view ----------
with tab_anim:
    page = Path(__file__).parent / "pcb-metal-extraction.html"
    if page.exists():
        components.html(page.read_text(encoding="utf-8"), height=950, scrolling=True)
    else:
        st.info("Add pcb-metal-extraction.html next to app.py to show the animated simulator here.")
