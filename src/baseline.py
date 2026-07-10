"""
Naive 'as currently dispatched' baseline: mimics a human dispatcher who
assigns jobs round-robin to whichever qualified technician is free next,
visiting jobs in the order they came in (job_id order) rather than
resequencing for travel efficiency. This is the honest 'before' picture
most small field-service businesses run without optimization software --
a whiteboard or spreadsheet, assign-as-they-come.
"""


def simulate_naive_dispatch(locations, time_matrix, service_times, time_windows, job_ids, num_vehicles, allowed_vehicles_per_node):
    vehicle_time = [time_windows[0][0]] * num_vehicles   # current clock per vehicle
    vehicle_node = [0] * num_vehicles                     # current location per vehicle
    routes = [[{"node": 0, "arrival_min": time_windows[0][0]}] for _ in range(num_vehicles)]
    dropped_nodes = []

    # A real dispatcher, even without optimization software, still handles
    # the most time-sensitive jobs first -- so this baseline processes jobs
    # in time-window order (earliest-open first), not arbitrary job-id order.
    # This is the fairest 'naive but not incompetent' comparison.
    node_order = sorted(range(1, len(locations)), key=lambda n: time_windows[n][0])

    for node in node_order:
        allowed = allowed_vehicles_per_node[node] or list(range(num_vehicles))
        # pick whichever allowed vehicle can get there soonest (still "naive" --
        # no lookahead, no resequencing, just next-available-qualified-tech)
        best_v, best_arrival = None, None
        for v in allowed:
            travel = time_matrix[vehicle_node[v]][node]
            arrival = max(vehicle_time[v] + travel, time_windows[node][0])
            if arrival <= time_windows[node][1]:
                if best_arrival is None or vehicle_time[v] + travel < best_arrival:
                    best_v, best_arrival = v, arrival
        if best_v is None:
            dropped_nodes.append(node)
            continue
        routes[best_v].append({"node": node, "arrival_min": best_arrival})
        vehicle_time[best_v] = best_arrival + service_times[node]
        vehicle_node[best_v] = node

    for v in range(num_vehicles):
        travel_home = time_matrix[vehicle_node[v]][0]
        end_time = vehicle_time[v] + travel_home
        routes[v].append({"node": 0, "arrival_min": end_time})

    return {
        "status": "SOLVED",
        "routes": [{"vehicle_id": v, "stops": routes[v]} for v in range(num_vehicles)],
        "dropped_nodes": dropped_nodes,
    }
