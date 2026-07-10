"""Folium map rendering technician routes."""
import folium

ROUTE_COLORS = ["#E45756", "#4C78A8", "#54A24B", "#F58518", "#B279A2", "#9D755D"]


def route_map(result, locations, job_ids, tech_ids, title="Routes"):
    depot_lat, depot_lon = locations[0]
    m = folium.Map(location=[depot_lat, depot_lon], zoom_start=11, tiles="cartodbpositron")

    folium.Marker(
        [depot_lat, depot_lon], tooltip="Depot",
        icon=folium.Icon(color="black", icon="home"),
    ).add_to(m)

    for route in result["routes"]:
        stops = route["stops"]
        if len(stops) <= 2:
            continue
        color = ROUTE_COLORS[route["vehicle_id"] % len(ROUTE_COLORS)]
        tech_name = tech_ids[route["vehicle_id"]]
        coords = [locations[s["node"]] for s in stops]
        folium.PolyLine(coords, color=color, weight=3, opacity=0.8, tooltip=tech_name).add_to(m)

        for order, s in enumerate(stops[1:-1], start=1):
            node = s["node"]
            lat, lon = locations[node]
            hh, mm = divmod(s["arrival_min"], 60)
            folium.CircleMarker(
                [lat, lon], radius=6, color=color, fill=True, fill_opacity=0.9,
                tooltip=f"{tech_name} stop {order}: {job_ids[node]} @ {hh:02d}:{mm:02d}",
            ).add_to(m)

    return m
