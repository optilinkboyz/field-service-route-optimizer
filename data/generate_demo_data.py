"""
Generates a synthetic but realistic field-service dataset:
'QuickFix HVAC & Plumbing' -- a small home-services company dispatching
technicians to jobs around a service area (modeled loosely on Austin, TX).

Since we don't have a real client yet, and the sandbox has no access to
a live routing engine (OSRM/Google Distance Matrix), locations are
synthetic lat/lon points and travel times are derived from straight-line
(Haversine) distance x a road-network detour factor -- a standard
approximation for prototyping VRP models before wiring up a real
routing API. See src/travel_time.py for the swap-in point.
"""
import random
import pandas as pd

random.seed(7)

# Service area bounding box (roughly greater Austin, TX)
LAT_RANGE = (30.20, 30.45)
LON_RANGE = (-97.85, -97.60)
DEPOT = {"name": "Shop (Depot)", "lat": 30.30, "lon": -97.74}

SKILLS = ["HVAC", "Plumbing"]
N_JOBS = 26
N_TECHS = 4

# Work day: minutes from 7:00 AM. Day ends 17:00 -> 600 minutes.
DAY_START = 0
DAY_END = 600
TIME_WINDOW_OPTIONS = [
    (0, 180),      # 7am-10am
    (120, 300),    # 9am-12pm
    (180, 420),    # 10am-3pm
    (300, 480),    # 12pm-5pm (wide afternoon)
    (360, 600),    # 1pm-5pm
]

jobs_rows = []
for i in range(1, N_JOBS + 1):
    job_id = f"S{i:03d}"
    lat = round(random.uniform(*LAT_RANGE), 5)
    lon = round(random.uniform(*LON_RANGE), 5)
    skill = random.choice(SKILLS)
    duration = random.choice([30, 30, 45, 60, 60, 90])  # minutes
    tw_open, tw_close = random.choice(TIME_WINDOW_OPTIONS)
    priority = random.choice(["Normal", "Normal", "Normal", "Urgent"])
    jobs_rows.append({
        "job_id": job_id, "lat": lat, "lon": lon,
        "skill_required": skill, "service_min": duration,
        "tw_open_min": tw_open, "tw_close_min": tw_close,
        "priority": priority,
    })

techs_rows = []
tech_skill_cycle = ["HVAC", "Plumbing", "HVAC", "Plumbing"]
for i in range(1, N_TECHS + 1):
    techs_rows.append({
        "tech_id": f"T{i}",
        "skill": tech_skill_cycle[(i - 1) % len(tech_skill_cycle)],
        "shift_start_min": DAY_START,
        "shift_end_min": DAY_END,
        "depot_lat": DEPOT["lat"], "depot_lon": DEPOT["lon"],
    })

jobs_df = pd.DataFrame(jobs_rows)
techs_df = pd.DataFrame(techs_rows)

out_path = "/sessions/gallant-awesome-cori/mnt/outputs/field-routing/data/sample_jobs.xlsx"
with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
    jobs_df.to_excel(writer, sheet_name="Jobs", index=False)
    techs_df.to_excel(writer, sheet_name="Technicians", index=False)
    pd.DataFrame([DEPOT]).to_excel(writer, sheet_name="Depot", index=False)

print(f"Wrote {out_path}")
print(jobs_df.head())
print(techs_df)
print(f"{len(jobs_df)} jobs, {len(techs_df)} technicians")
