import math
from util import Node, StackFrontier, QueueFrontier
import cost
edges = {}
coords={}

def neighbors_for_station(station):
    """
    Returns (line, next_station) pairs
    """
    result = set()
    for (next_station, time, line) in edges.get(station, []):
        result.add((line, next_station))
    return result

def heuristic(a, b):
    """
    Straight-line distance heuristic using coords.
    Returns estimated minutes (scaled).
    """
    if a not in coords or b not in coords:
        return 0.0
    (x1, y1) = coords[a]
    (x2, y2) = coords[b]
    dist = math.sqrt((x1 - x2)**2 + (y1 - y2)**2)
    return dist 

def reconstruct_route(node):
    """
    Reconstruct path from start to goal
    Returns [(line, station_id), ...]
    """
    route = []

    while node.parent is not None:
        route.append((node.action, node.state))
        node = node.parent

    route.reverse()
    return route


def shortest_route(start, target):
    """
    Find the shortest route between two stations using BFS.
    """
    frontier = QueueFrontier()
    start_node = Node(
        state=start,  # (current_station, path_taken)
        parent=None,
        action="START"
    )
    frontier.add(start_node)
    explored = set([start])
    expanded = 0

    while not frontier.empty():
        node = frontier.remove()
        expanded += 1

        # Expand neighbors
        for (line, next_station) in neighbors_for_station(node.state):
            if not frontier.contains_state(next_station) and next_station not in explored:
                child = Node(
                    state=next_station,
                    parent=node,
                    action=line
                )

                if child.state == target:
                    return reconstruct_route(child), expanded
                frontier.add(child)
                explored.add(next_station)

    return None, expanded

def dfs_first_route(start, target):
    """
    DFS: return the FIRST route found to target (stop immediately).
    Returns: (dfs_path, expanded_nodes)
    dfs_path format: [(station_id, line_used_to_reach_it), ...]
    first element is (start, None)
    """
    frontier = StackFrontier()
    frontier.add(Node(
        state=start,   # (current_station, path)
        parent=None,
        action="START"
    ))
    explored = set([start])
    expanded = 0

    while not frontier.empty():
        node = frontier.remove()
        expanded += 1

        if node.state == target:
            return reconstruct_route(node), expanded

        for (line, next_station) in neighbors_for_station(node.state):
            if next_station not in explored and not frontier.contains_state(next_station):
                child = Node(state=next_station, parent=node, action=line)
                frontier.add(child)
                explored.add(next_station)

    return None, expanded
    
def gbfs_route(start, target):
    frontier = []  # (h, Node)
    frontier.append((heuristic(start, target),
                     Node(state=start, parent=None, action="START")))

    explored = set()
    expanded = 0

    while frontier:
        frontier.sort(key=lambda x: x[0])
        _, node = frontier.pop(0)

        if node.state in explored:
            continue

        explored.add(node.state)
        expanded += 1

        if node.state == target:
            return reconstruct_route(node), expanded

        for (line, next_station) in neighbors_for_station(node.state):
            if next_station not in explored:
                child = Node(
                    state=next_station,
                    parent=node,
                    action=line
                )
                frontier.append((heuristic(next_station, target), child))

    return None, expanded


def astar_route(start, target, transfer_penalty=5):
    frontier = []  # (f_cost, Node)

    start_node = Node(state=start, parent=None, action="START")
    g0 = 0
    f0 = g0 + heuristic(start, target)
    frontier.append((f0, g0, start_node))

    g_cost = {start: 0}
    expanded = 0

    while frontier:
        frontier.sort(key=lambda x: x[0])
        f,g, node = frontier.pop(0)

        if g != g_cost.get(node.state, float("inf")):
            continue

        expanded += 1

        if node.state == target:
            return reconstruct_route(node), expanded

        prev_line = node.action

        for (line, next_station) in neighbors_for_station(node.state):
            step_cost = cost.edge_cost(node.state, next_station, edges)

            if prev_line not in (None, "START") and line != prev_line:
                step_cost += transfer_penalty

            new_g = g + step_cost

            if new_g < g_cost.get(next_station, float("inf")):
                g_cost[next_station] = new_g
                new_f = new_g + heuristic(next_station, target)

                child = Node(
                    state=next_station,
                    parent=node,
                    action=line
                )
                frontier.append((new_f, new_g, child))

    return None, expanded
