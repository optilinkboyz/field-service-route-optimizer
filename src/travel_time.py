"""
Travel-time matrix between all locations (depot + jobs).

For a real client engagement, replace `haversine_time_matrix` with a call
to a real routing engine (self-hosted OSRM, or the Google/Mapbox Distance
Matrix API) -- that will account for actual roads, one-way streets, and
traffic. This Haversine-based approximation (straight-line distance x a
detour factor, converted to time via an assumed average speed) is a
standard placeholder for prototyping VRP models before that's wired up,
and is good enough to validate the optimization logic and demo the tool.
"""
import math

DETOUR_FACTOR = 1.35     # real roads are longer than straight-line distance
AVG_SPEED_MPH = 25        # city driving with stops, lights, etc.


def haversine_miles(lat1, lon1, lat2, lon2):
    R = 3958.8  # Earth radius in miles
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def build_time_matrix(locations):
    """locations: list of (lat, lon) tuples, index 0 = depot by convention.
    Returns a matrix of travel times in whole minutes."""
    n = len(locations)
    matrix = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            miles = haversine_miles(*locations[i], *locations[j]) * DETOUR_FACTOR
            minutes = miles / AVG_SPEED_MPH * 60
            matrix[i][j] = max(1, round(minutes))
    return matrix
