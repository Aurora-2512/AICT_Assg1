def edge_cost(u, v, edges):
    for (next_station, time, line) in edges.get(u, []):
        if next_station == v:
            return time
    return float("inf")


def compute_route_cost(route, edges, transfer_penalty=5):
    """
    route: [(line, station_id), ...]
    """
    total = 0
    prev_station = None
    prev_line = None

    for (line, station) in route:
        if prev_station is not None:
            total += edge_cost(prev_station, station, edges)
            if prev_line not in (None, "START") and line not in (None, "START") and line != prev_line:
                total += transfer_penalty
        prev_station = station
        prev_line = line

    return total
