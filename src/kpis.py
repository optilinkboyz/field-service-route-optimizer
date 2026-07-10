"""KPIs computed from a routes result -- comparable across optimizer and baseline."""


def compute_kpis(result, time_matrix, job_ids):
    total_drive_min = 0
    vehicles_used = 0
    jobs_served = 0
    for route in result["routes"]:
        stops = route["stops"]
        if len(stops) <= 2:
            continue  # depot -> depot, vehicle never left
        vehicles_used += 1
        jobs_served += len(stops) - 2  # exclude depot start/end
        for a, b in zip(stops, stops[1:]):
            total_drive_min += time_matrix[a["node"]][b["node"]]

    drive_min_per_job = round(total_drive_min / jobs_served, 1) if jobs_served else None

    return {
        "total_drive_min": total_drive_min,
        "drive_min_per_job": drive_min_per_job,
        "vehicles_used": vehicles_used,
        "jobs_served": jobs_served,
        "jobs_dropped": len(result["dropped_nodes"]),
        "jobs_total": len(job_ids) - 1,  # exclude depot placeholder
    }
