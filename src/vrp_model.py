"""
Vehicle Routing Problem with Time Windows (VRPTW) + skill matching,
using OR-Tools' constraint_solver routing module (purpose-built for VRP --
this is a different OR-Tools module than the CP-SAT one used for the
manufacturing-scheduling project, since routing problems have their own
specialized solver with built-in metaheuristics for exactly this class
of problem).

Node 0 is always the depot by convention. Jobs that are mathematically
infeasible to serve (e.g. an impossibly tight time window given travel
time) are allowed to be dropped at a heavy penalty rather than making
the whole solve infeasible -- the result reports any dropped jobs so
you know to flag them to the dispatcher rather than silently losing them.
"""
from ortools.constraint_solver import routing_enums_pb2, pywrapcp

DROP_PENALTY = 100_000  # cost of skipping a job entirely; must dwarf any real route cost


def solve_vrptw(
    time_matrix,        # n x n minutes, node 0 = depot
    service_times,       # list[int], minutes, service_times[0] = 0 for depot
    time_windows,        # list[(open, close)] minutes, time_windows[0] = depot shift window
    num_vehicles,
    allowed_vehicles_per_node,  # list[list[int]] -- which vehicle ids may serve each node (node 0: all)
    max_wait_slack=90,
    time_limit_s=20,
):
    n = len(time_matrix)
    manager = pywrapcp.RoutingIndexManager(n, num_vehicles, 0)
    routing = pywrapcp.RoutingModel(manager)

    def time_callback(from_index, to_index):
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        return time_matrix[from_node][to_node] + service_times[from_node]

    transit_callback_index = routing.RegisterTransitCallback(time_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

    depot_window = time_windows[0]
    routing.AddDimension(
        transit_callback_index,
        max_wait_slack,
        depot_window[1],
        False,  # don't force cumul=0 at start; depot window sets it explicitly below
        "Time",
    )
    time_dimension = routing.GetDimensionOrDie("Time")

    for node in range(1, n):
        index = manager.NodeToIndex(node)
        open_t, close_t = time_windows[node]
        time_dimension.CumulVar(index).SetRange(open_t, close_t)

    for vehicle_id in range(num_vehicles):
        start_index = routing.Start(vehicle_id)
        end_index = routing.End(vehicle_id)
        time_dimension.CumulVar(start_index).SetRange(depot_window[0], depot_window[1])
        time_dimension.CumulVar(end_index).SetRange(depot_window[0], depot_window[1])
        routing.AddVariableMinimizedByFinalizer(time_dimension.CumulVar(start_index))
        routing.AddVariableMinimizedByFinalizer(time_dimension.CumulVar(end_index))

    for node in range(1, n):
        index = manager.NodeToIndex(node)
        allowed = allowed_vehicles_per_node[node]
        if allowed is not None:
            routing.VehicleVar(index).SetValues(list(allowed) + [-1])
        routing.AddDisjunction([index], DROP_PENALTY)

    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_parameters.time_limit.FromSeconds(time_limit_s)

    solution = routing.SolveWithParameters(search_parameters)

    result = {"status": "SOLVED" if solution else "NO_SOLUTION", "routes": [], "dropped_nodes": []}
    if not solution:
        return result

    for node in range(1, n):
        index = manager.NodeToIndex(node)
        if solution.Value(routing.NextVar(index)) == index:
            result["dropped_nodes"].append(node)

    for vehicle_id in range(num_vehicles):
        index = routing.Start(vehicle_id)
        route = []
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            arrival = solution.Value(time_dimension.CumulVar(index))
            route.append({"node": node, "arrival_min": arrival})
            index = solution.Value(routing.NextVar(index))
        node = manager.IndexToNode(index)  # end node (depot)
        arrival = solution.Value(time_dimension.CumulVar(index))
        route.append({"node": node, "arrival_min": arrival})
        result["routes"].append({"vehicle_id": vehicle_id, "stops": route})

    return result
