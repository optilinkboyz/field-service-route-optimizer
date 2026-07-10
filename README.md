# Field Service Route Optimizer -- Demo

A Vehicle Routing Problem with Time Windows (VRPTW) solver for small
field-service businesses (HVAC, plumbing, electrical, delivery): takes a
job list with locations, time windows, and skill requirements, and
produces technician routes that minimize total drive time versus the
naive time-window-order dispatch most shops run without routing software.

## Results

On a synthetic dataset modeled on a small HVAC/plumbing dispatch
operation (26 jobs, 4 technicians, 2 skill categories), the optimizer
serves all 26 jobs at 460 total drive-minutes (17.7 min/job) versus the
baseline's 692 minutes (26.6 min/job) to serve the same 26 jobs -- a
**33% cut in total drive time** for identical work completed.

**Before -- naive time-window-order dispatch:**

![Baseline routes](portfolio_baseline_routes.png)

**After -- optimized routes (VRPTW):**

![Optimized routes](portfolio_optimized_routes.png)

Interactive versions (`baseline_routes.html`, `optimized_routes.html`)
are included in this repo -- download and open either directly in a
browser for a zoomable, hoverable map with per-stop arrival times.

**Validation**: skill-based vehicle matching, time-window feasibility,
and the "drop infeasible jobs rather than fail" mechanism were each
confirmed against hand-computed expected results before running on the
full dataset -- see "How the model works" below.

## Project layout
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
   routing module -- purpose-built for VRP, a different OR-Tools module
   from the CP-SAT one used in the manufacturing-scheduling project):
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
- If technicians have limited job capacity per day rather than just a
  time budget, add a capacity dimension via `AddDimensionWithVehicleCapacity`.
