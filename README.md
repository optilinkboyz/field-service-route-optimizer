# Field Service Route Optimizer -- Demo

A Vehicle Routing Problem with Time Windows (VRPTW) solver for small
field-service businesses (HVAC, plumbing, electrical, delivery): takes a
job list with locations, time windows, and skill requirements, and
produces technician routes that minimize total drive time versus the
naive time-window-order dispatch most shops run without routing software.

Validated: skill-based vehicle matching, time-window feasibility, and the
"drop infeasible jobs rather than fail" mechanism were each confirmed
against hand-computed expected results before running on the full
dataset.

On the bundled synthetic dataset (26 jobs, 4 technicians, 2 skill
categories), the optimizer serves all 26 jobs at 460 total drive-minutes
(17.7 min/job) versus the baseline's 692 minutes (26.6 min/job) to serve
the same 26 jobs -- a 33% cut in total drive time for identical work
completed.

## Project layout

```
field-routing/
  data/
    generate_demo_data.py   # builds the synthetic demo dataset
    sample_jobs.xlsx        # Jobs / Technicians / Depot sheets -- also the intake template
  src/
    vrp_model.py             # the VRPTW model (this is the core IP)
    travel_time.py           # Haversine-based travel time matrix (swap for OSRM/Google API with a real client)
    data_loader.py           # reads Excel intake into model inputs
    baseline.py               # naive time-window-order dispatch, for ROI comparison
    kpis.py                   # drive time / jobs served metrics
    visualize.py               # Folium interactive map
  app.py                       # Streamlit demo UI
  requirements.txt
```

## How the model works

1. Node 0 is always the depot; every job is a node with a lat/lon,
   service duration, time window, and required skill (e.g. HVAC vs
   Plumbing).
2. **Travel times**: `travel_time.py` computes Haversine (straight-line)
   distance between every pair of locations, multiplies by a road-network
   detour factor (1.35x) and converts to time via an assumed average
   city-driving speed. This is a standard placeholder for prototyping --
   for a real client, swap this module for a real routing engine
   (self-hosted OSRM, or the Google/Mapbox Distance Matrix API) so actual
   roads and traffic are reflected. Everything else in the model is
   unaffected by that swap.
3. **VRPTW solve** (`vrp_model.py`, using OR-Tools' `constraint_solver`
   routing module -- a different, purpose-built OR-Tools module from the
   CP-SAT one used in the manufacturing-scheduling project):
   - Each vehicle starts and ends at the depot.
   - A `Time` dimension tracks cumulative elapsed time per vehicle;
     each job's time window constrains that dimension directly.
   - Skill matching is enforced via `VehicleVar(...).SetValues(...)`,
     restricting which vehicles are even allowed to visit a given job.
   - Jobs that are mathematically infeasible to reach in time are
     allowed to be **dropped at a heavy penalty** (`AddDisjunction`)
     rather than making the whole solve fail -- the result reports any
     dropped jobs so you can flag them to the dispatcher instead of
     silently losing them.
   - Solved with `PATH_CHEAPEST_ARC` for an initial solution and
     `GUIDED_LOCAL_SEARCH` to improve it within the time budget.
4. **Baseline** (`baseline.py`): assigns jobs to the next available
   qualified technician, processed in time-window order (the realistic
   manual heuristic -- handle the most time-sensitive jobs first), with
   no resequencing for travel efficiency. This is the fair "before"
   comparison -- not an artificially incompetent strawman.

## Extending this for a real client

- Swap `data/sample_jobs.xlsx` for the client's real job list, technician
  roster, and depot location, in the same three-sheet format.
- Swap `travel_time.py` for a real routing engine before quoting numbers
  to a client -- Haversine-based times are a reasonable proxy for
  demoing the *optimization logic*, but real road networks (one-way
  streets, highway access, river crossings) can meaningfully change
  which routes are actually fastest.
- If technicians have limited job capacity per day (e.g. can only carry
  N parts) rather than just a time budget, add a capacity dimension via
  `AddDimensionWithVehicleCapacity`.
- If some jobs have skill requirements the model should treat as a soft
  preference rather than a hard constraint (e.g. "prefer HVAC tech but
  Plumbing tech can do it in a pinch"), that needs a different modeling
  approach -- ask me to extend this if a client's shop works that way.

---

## Setting this up in WSL (Windows Subsystem for Linux)

Same setup as the manufacturing scheduling project -- if you've already
got a venv and workflow going for that one, you can reuse the same
pattern here with a separate virtual environment for this project.

**1. Update packages and install Python essentials** (skip if already done):

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
```

**2. Copy this project folder into your WSL filesystem** (into your Linux
home directory, not `/mnt/c/...`, for speed and to avoid file-locking
issues):

```bash
mkdir -p ~/projects
cp -r /mnt/c/Users/<you>/Downloads/field-routing ~/projects/
cd ~/projects/field-routing
```

**3. Create and activate a virtual environment:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**4. Install dependencies:**

```bash
pip install -r requirements.txt
```

**5. Regenerate the demo dataset (optional):**

```bash
python3 data/generate_demo_data.py
```

**6. Run the Streamlit demo:**

```bash
streamlit run app.py
```

Open the printed `http://localhost:8501` URL in your Windows browser --
WSL2 forwards localhost ports automatically. Check "Use bundled sample
dataset" and click **Run optimizer** to see the interactive maps and KPI
comparison.

**7. Standalone map files**: `optimized_routes.html` and
`baseline_routes.html` are saved, interactive Folium maps you can open
directly in any browser (double-click from Windows Explorer, or `explorer.exe .` from
inside the WSL folder) without running Streamlit at all -- handy for a
quick screen-share with a prospective client. `portfolio_optimized_routes.png`
and `portfolio_baseline_routes.png` are static versions sized for
uploading to a portfolio.

## Common WSL gotchas

- Activate the venv (`source .venv/bin/activate`) before installing or
  running anything -- don't mix system Python with the venv.
- If port 8501 is in use (e.g. from the manufacturing-scheduling demo
  still running), use `streamlit run app.py --server.port 8502`.
- Keep the project in the Linux filesystem (`~/projects/...`), not under
  `/mnt/c/...`, for speed and to avoid odd file-locking behavior.
