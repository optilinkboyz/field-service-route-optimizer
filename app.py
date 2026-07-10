"""
Streamlit demo: upload a Jobs/Technicians/Depot Excel workbook, run the
VRPTW optimizer, and compare against the naive time-window-order dispatch
most small field-service businesses run without routing software.

Run with:  streamlit run app.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from streamlit.components.v1 import html as st_html

from src.data_loader import load_from_excel
from src.vrp_model import solve_vrptw
from src.baseline import simulate_naive_dispatch
from src.kpis import compute_kpis
from src.visualize import route_map

st.set_page_config(page_title="Field Service Route Optimizer", layout="wide")
st.title("Field Service Route Optimizer -- demo")
st.caption(
    "Upload a Jobs / Technicians / Depot workbook (see data/sample_jobs.xlsx "
    "for the template). Compares optimized routing against the naive "
    "time-window-order dispatch most shops run without routing software."
)

uploaded = st.file_uploader("Job data (.xlsx)", type=["xlsx"])
default_path = os.path.join(os.path.dirname(__file__), "data", "sample_jobs.xlsx")
use_sample = st.checkbox("Use bundled sample dataset instead", value=uploaded is None)

time_limit = st.slider("Solver time limit (seconds)", 5, 60, 20)
run = st.button("Run optimizer", type="primary")

if run:
    path = default_path if use_sample else uploaded
    with st.spinner("Loading data and building travel-time matrix..."):
        d = load_from_excel(path)

    with st.spinner("Simulating current (naive) dispatch..."):
        baseline = simulate_naive_dispatch(
            d["locations"], d["time_matrix"], d["service_times"], d["time_windows"],
            d["job_ids"], d["num_vehicles"], d["allowed_vehicles_per_node"],
        )
        base_kpi = compute_kpis(baseline, d["time_matrix"], d["job_ids"])

    with st.spinner(f"Solving optimized routes (up to {time_limit}s)..."):
        result = solve_vrptw(
            d["time_matrix"], d["service_times"], d["time_windows"],
            d["num_vehicles"], d["allowed_vehicles_per_node"], time_limit_s=time_limit,
        )
        opt_kpi = compute_kpis(result, d["time_matrix"], d["job_ids"])

    st.subheader(f"Solver status: {result['status']}")

    def pct_change(before, after):
        if not before:
            return "n/a"
        return f"{(after - before) / before * 100:+.0f}%"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total drive time (min)", opt_kpi["total_drive_min"], pct_change(base_kpi["total_drive_min"], opt_kpi["total_drive_min"]))
    c2.metric("Drive min per job", opt_kpi["drive_min_per_job"], pct_change(base_kpi["drive_min_per_job"], opt_kpi["drive_min_per_job"]))
    c3.metric("Jobs served", f"{opt_kpi['jobs_served']}/{opt_kpi['jobs_total']}", f"was {base_kpi['jobs_served']}/{base_kpi['jobs_total']}")
    c4.metric("Vehicles used", opt_kpi["vehicles_used"], f"was {base_kpi['vehicles_used']}")

    tab1, tab2 = st.tabs(["Optimized routes", "Current (naive) dispatch"])
    with tab1:
        m = route_map(result, d["locations"], d["job_ids"], d["tech_ids"], "Optimized Routes")
        st_html(m._repr_html_(), height=550)
    with tab2:
        m2 = route_map(baseline, d["locations"], d["job_ids"], d["tech_ids"], "Baseline Routes")
        st_html(m2._repr_html_(), height=550)
else:
    st.info("Set your parameters and click **Run optimizer** to see results.")
