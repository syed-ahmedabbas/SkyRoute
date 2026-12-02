
from data_structures.min_heap import MinHeap
from algorithms.dijkstra import dijkstra, get_weight
from algorithms.routing_utils import (
    compute_layover_hours,
    compute_normalization_scales,
)


def shortest_path(
    graph,
    source,
    destination,
    criteria,
    banned_nodes=None,
    banned_edges=None,
    **kwargs,
):
    """Find a single shortest path as a list of Flight objects."""
    result = dijkstra(
        graph,
        source,
        destination,
        criteria=criteria,
        banned_nodes=banned_nodes,
        banned_edges=banned_edges,
        **kwargs,
    )
    return result["flights"] if result is not None else None


def route_cost(
    route,
    criteria,
    price_weight=0.5,
    max_price=1.0,
    max_duration=1.0,
    enforce_schedule=False,
    min_layover_hours=1.0,
):
    """Calculate total route objective score for ranking candidate paths."""
    total = 0.0
    for index, flight in enumerate(route):
        layover = 0.0
        if enforce_schedule and index > 0:
            wait = compute_layover_hours(
                route[index - 1].arrival,
                flight.departure,
                min_layover_hours=min_layover_hours,
                allow_overnight=True,
            )
            layover = 0.0 if wait is None else wait
        total += get_weight(
            flight,
            criteria,
            price_weight=price_weight,
            max_price=max_price,
            max_duration=max_duration,
            layover_hours=layover,
        )
    return total


def route_key(route):

    return tuple(flight.flight_no for flight in route)


def yen_k_shortest_paths(
    graph,
    source,
    destination,
    k=3,
    criteria="cheapest",
    price_weight=0.5,
    max_stops=None,
    max_budget=None,
    excluded_airports=None,
    booking_manager=None,
    passengers=1,
    enforce_schedule=False,
    min_layover_hours=1.0,
    allow_overnight=True,
):
    """Return up to k loopless optimal routes matching criteria and filters."""

    if k <= 0:
        return []

    if criteria not in ("cheapest", "fastest", "stops", "balanced"):
        raise ValueError("Invalid route selection!")

    max_price, max_duration = (
        compute_normalization_scales(graph)
        if criteria == "balanced"
        else (1.0, 1.0)
    )

    filter_kwargs = {
        "price_weight": price_weight,
        "max_stops": max_stops,
        "max_budget": max_budget,
        "excluded_airports": excluded_airports,
        "booking_manager": booking_manager,
        "passengers": passengers,
        "enforce_schedule": enforce_schedule,
        "min_layover_hours": min_layover_hours,
        "allow_overnight": allow_overnight,
    }

    # Find the first shortest route
    first_route = shortest_path(
        graph, source, destination, criteria, **filter_kwargs
    )

    if first_route is None:
        return []

    accepted_routes = [first_route]
    accepted_keys = {route_key(first_route)}

    # Candidate routes are stored in our MinHeap
    candidates = MinHeap()
    candidate_keys = set()
    counter = 0

    # Generate alternative routes
    while len(accepted_routes) < k:

        previous_route = accepted_routes[-1]

        # Try each possible spur point
        for spur_index in range(len(previous_route)):

            root_path = previous_route[:spur_index]

            if spur_index == 0:
                spur_node = source
                initial_arrival = None
                initial_legs = 0
                initial_cost = 0.0
            else:
                spur_node = root_path[-1].destination
                initial_arrival = root_path[-1].arrival
                initial_legs = len(root_path)
                initial_cost = sum(f.price for f in root_path)

            # Prevent returning to an earlier airport
            root_nodes = [source]
            for flight in root_path:
                root_nodes.append(flight.destination)

            banned_nodes = set(root_nodes[:-1])

            # Temporarily remove matching next flights
            banned_edges = set()
            root_key = route_key(root_path)

            for accepted_route in accepted_routes:

                if len(accepted_route) <= spur_index:
                    continue

                accepted_root = route_key(accepted_route[:spur_index])

                if accepted_root == root_key:
                    flight = accepted_route[spur_index]
                    banned_edges.add((
                        flight.source,
                        flight.destination,
                        flight.flight_no
                    ))

            # Find a new path from the spur point
            spur_path = shortest_path(
                graph,
                spur_node,
                destination,
                criteria,
                banned_nodes=banned_nodes,
                banned_edges=banned_edges,
                initial_arrival=initial_arrival,
                initial_legs=initial_legs,
                initial_cost=initial_cost,
                **filter_kwargs,
            )

            if spur_path is None:
                continue

            # Combine root and spur paths
            total_route = root_path + spur_path
            key = route_key(total_route)

            if key in accepted_keys or key in candidate_keys:
                continue

            cost = route_cost(
                total_route,
                criteria,
                price_weight=price_weight,
                max_price=max_price,
                max_duration=max_duration,
                enforce_schedule=enforce_schedule,
                min_layover_hours=min_layover_hours,
            )

            counter += 1
            candidates.insert((cost, counter, total_route))
            candidate_keys.add(key)

        # No more alternative routes
        if candidates.is_empty():
            break

        # Select the next shortest candidate
        _, _, best_route = candidates.extract_min()
        best_key = route_key(best_route)
        candidate_keys.remove(best_key)
        accepted_routes.append(best_route)
        accepted_keys.add(best_key)

    return accepted_routes
