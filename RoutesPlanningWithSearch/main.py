import csv
import sys
import cost
import search
import time

stations={}
name_to_station_ids = {}
edges = {}

def load_mrt_data(mode="today"):
    stations.clear()
    name_to_station_ids.clear()
    edges.clear()

    with open("RoutesPlanningWithSearch/data/stations.csv", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sid = row["station_id"].strip()
            name = row["station_name"].strip()
            stations[sid] = name
            name_to_station_ids.setdefault(name.lower(), set()).add(sid)

    edge_file = "RoutesPlanningWithSearch/data/edges_today.csv" if mode == "today" else "RoutesPlanningWithSearch/data/edges_future.csv"
    with open(edge_file, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            u = row["from_id"].strip()
            v = row["to_id"].strip()
            t = int(row["time"])
            line = row["line"].strip()
            edges.setdefault(u, []).append((v, t, line))
            edges.setdefault(v, []).append((u, t, line))

def load_coords():
    coords = {}
    with open("RoutesPlanningWithSearch/data/stations_coords.csv", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sid = row["station_id"].strip()
            coords[sid] = (float(row["x"]), float(row["y"]))
    return coords

def station_id_for_name(name):
    key = name.strip().lower()
    ids = list(name_to_station_ids.get(key, []))
    return ids[0] if len(ids) == 1 else None


def print_grouped_route(route):
    """
    route: [(line, station_id), ...]
    Groups consecutive segments with the same line.
    """
    if len(route) < 2:
        print("Already at destination.")
        return

    start_station = route[0][1]
    current_line = route[1][0]

    for i in range(1, len(route)):
        line, station = route[i]

        if line != current_line:
            end_station = route[i-1][1]
            print(f"Take {current_line} from {stations[start_station]} to {stations[end_station]}")

            start_station = end_station
            current_line = line

    # print last segment
    end_station = route[-1][1]
    print(f"Take {current_line} from {stations[start_station]} to {stations[end_station]}")

def run_and_print(title: str, fn, start: str, target: str):
    """Run a search function, print route + cost + expanded + timing."""
    print(f"\n=== {title} ===")
    t0 = time.perf_counter()
    route, expanded = fn(start, target)
    t1 = time.perf_counter()

    if not route:
        print(f"No {title} route found.")
        return

    full_route = [("START", start)] + route
    print_grouped_route(full_route)

    c = cost.compute_route_cost(full_route, edges)
    ms = (t1 - t0) * 1000
    print(f"Cost: {c} min | Expanded: {expanded} | Time: {ms:.2f} ms")

def main():
    while True:
        print("Welcome to the ChangiLinkAI MRT Route Finder!")
        mode = input("Please select mode (today / future) or 0 to exit: ").strip().lower()
        if mode == "0":
            print("Goodbye!")
            break
        if mode not in ("today", "future"):
            print("Invalid mode. Please enter 'today' or 'future'.")
            continue
        
        load_mrt_data(mode)
        coords=load_coords()

        # inject graph into search module
        search.edges = edges
        search.coords = coords

        start = station_id_for_name(input("Start Station: "))
        target = station_id_for_name(input("Target Station: "))

        run_and_print("BFS", search.shortest_route, start, target)
        run_and_print("DFS", search.dfs_first_route, start, target)
        run_and_print("GBFS", search.gbfs_route, start, target)

        print("\n=== A* ===")
        t0 = time.perf_counter()
        route_astar, expanded_astar = search.astar_route(start, target, transfer_penalty=5)
        t1 = time.perf_counter()

        if route_astar:
            route_astar = [("START", start)] + route_astar
            print_grouped_route(route_astar)
            c = cost.compute_route_cost(route_astar, edges)
            print(f"Cost: {c} min | Expanded: {expanded_astar} | Time: {(t1-t0)*1000:.2f} ms")
        else:
            print("No route found.")

if __name__ == "__main__":
    main()