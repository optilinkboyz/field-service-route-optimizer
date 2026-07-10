"""
Reads the Jobs / Technicians / Depot Excel intake template and builds the
node list, time matrix, service times, time windows, and skill-based
vehicle allow-list that solve_vrptw() expects. Node 0 is always the depot.
"""
import pandas as pd
from .travel_time import build_time_matrix


def load_from_excel(path):
    jobs_df = pd.read_excel(path, sheet_name="Jobs")
    techs_df = pd.read_excel(path, sheet_name="Technicians")
    depot_df = pd.read_excel(path, sheet_name="Depot")
    depot = depot_df.iloc[0]

    locations = [(depot["lat"], depot["lon"])]
    service_times = [0]
    time_windows = [(int(techs_df["shift_start_min"].min()), int(techs_df["shift_end_min"].max()))]
    job_ids = [None]
    skill_required = [None]

    for row in jobs_df.itertuples():
        locations.append((row.lat, row.lon))
        service_times.append(int(row.service_min))
        time_windows.append((int(row.tw_open_min), int(row.tw_close_min)))
        job_ids.append(row.job_id)
        skill_required.append(row.skill_required)

    time_matrix = build_time_matrix(locations)

    tech_ids = list(techs_df["tech_id"])
    tech_skills = list(techs_df["skill"])
    allowed_vehicles_per_node = [None]  # depot: unused
    for node in range(1, len(locations)):
        req_skill = skill_required[node]
        allowed = [v for v, s in enumerate(tech_skills) if s == req_skill]
        allowed_vehicles_per_node.append(allowed if allowed else None)

    return {
        "locations": locations,
        "time_matrix": time_matrix,
        "service_times": service_times,
        "time_windows": time_windows,
        "job_ids": job_ids,
        "num_vehicles": len(tech_ids),
        "tech_ids": tech_ids,
        "allowed_vehicles_per_node": allowed_vehicles_per_node,
    }
