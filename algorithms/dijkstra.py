
from data_structures.min_heap import MinHeap
from algorithms.routing_utils import (
    build_route_summary,
    compute_layover_hours,
    compute_normalization_scales,
    is_flight_allowed,
)


def get_weight(
    flight,
    criteria,
    price_weight=0.5,
    max_price=1.0,
    max_duration=1.0,
    layover_hours=0.0,
):
    """
    Returns the weight of a flight
    according to the selected criteria.
    """

    if criteria == "cheapest":
        return flight.price

    elif criteria == "fastest":
        return flight.duration + layover_hours

    elif criteria == "stops":
        return 1

    elif criteria == "balanced":
        pw = max(0.0, min(1.0, float(price_weight)))
        norm_price = flight.price / max(1.0, float(max_price))
        norm_duration = (flight.duration + layover_hours) / max(
            1.0, float(max_duration)
        )
        return (pw * norm_price) + ((1.0 - pw) * norm_duration)

    else:
        raise ValueError("Invalid route selection!")


def dijkstra(
    graph,
    source,
    destination,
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
    banned_nodes=None,
    banned_edges=None,
    initial_arrival=None,
    initial_legs=0,
    initial_cost=0.0,
):
    """Find the optimal route from source to destination with optional filters."""

    if source not in graph.airports or destination not in graph.airports:
        return None

    if criteria not in ("cheapest", "fastest", "stops", "balanced"):
        raise ValueError("Invalid route selection!")

    banned_nodes = banned_nodes or set()
    banned_edges = banned_edges or set()
    excluded = set(excluded_airports) if excluded_airports else set()

    if source in banned_nodes or destination in banned_nodes:
        return None

    if max_stops is not None and max(0, initial_legs - 1) > max_stops:
        return None

    if max_budget is not None and initial_cost > max_budget:
        return None

    max_price, max_duration = (
        compute_normalization_scales(graph)
        if criteria == "balanced"
        else (1.0, 1.0)
    )

    priority_queue = MinHeap()
    counter = 0

    # State key: (airport, stops_key, arrival_key)
    # Track best (metric, cost_so_far) pairs for Pareto pruning under max_budget
    best_states = {}
    start_stops_key = initial_legs if max_stops is not None else 0
    start_arrival_key = initial_arrival if enforce_schedule else None
    start_state = (source, start_stops_key, start_arrival_key)
    best_states[start_state] = [(0.0, float(initial_cost))]

    # Heap items: (metric, counter, airport, cost_so_far, legs_used, last_arrival, route_tuple)
    priority_queue.insert(
        (0.0, counter, source, float(initial_cost), initial_legs, initial_arrival, ())
    )

    while not priority_queue.is_empty():

        (
            current_metric,
            _,
            current_airport,
            cost_so_far,
            legs_used,
            last_arrival,
            route_tuple,
        ) = priority_queue.extract_min()

        if current_airport == destination:
            route = list(route_tuple)
            return build_route_summary(
                route,
                criteria=criteria,
                optimized_distance=current_metric,
                min_layover_hours=min_layover_hours,
                include_layovers=enforce_schedule,
            )

        stops_key = legs_used if max_stops is not None else 0
        arrival_key = last_arrival if enforce_schedule else None
        current_state = (current_airport, stops_key, arrival_key)

        # Skip dominated entries
        if any(
            m < current_metric and (max_budget is None or c <= cost_so_far)
            for m, c in best_states.get(current_state, [])
        ):
            continue

        for next_airport in graph.graph[current_airport]:

            if next_airport in banned_nodes:
                continue

            next_legs = legs_used + 1
            if max_stops is not None and max(0, next_legs - 1) > max_stops:
                continue

            for flight in graph.graph[current_airport][next_airport]:

                edge = (flight.source, flight.destination, flight.flight_no)
                if edge in banned_edges:
                    continue

                if not is_flight_allowed(
                    flight,
                    source=source,
                    destination=destination,
                    excluded_airports=excluded,
                    booking_manager=booking_manager,
                    passengers=passengers,
                ):
                    continue

                # Avoid revisiting airports already in this path
                if any(f.source == next_airport for f in route_tuple):
                    continue

                new_cost = cost_so_far + flight.price
                if max_budget is not None and new_cost > max_budget:
                    continue

                layover_hours = 0.0
                if enforce_schedule and last_arrival is not None:
                    layover_hours = compute_layover_hours(
                        last_arrival,
                        flight.departure,
                        min_layover_hours=min_layover_hours,
                        allow_overnight=allow_overnight,
                    )
                    if layover_hours is None:
                        continue

                weight = get_weight(
                    flight,
                    criteria,
                    price_weight=price_weight,
                    max_price=max_price,
                    max_duration=max_duration,
                    layover_hours=layover_hours,
                )

                new_metric = current_metric + weight
                next_stops_key = next_legs if max_stops is not None else 0
                next_arrival_key = flight.arrival if enforce_schedule else None
                next_state = (next_airport, next_stops_key, next_arrival_key)

                existing = best_states.get(next_state, [])
                if any(
                    m <= new_metric and (max_budget is None or c <= new_cost)
                    for m, c in existing
                ):
                    continue

                # Keep non-dominated frontier for next_state
                if max_budget is None:
                    best_states[next_state] = [(new_metric, new_cost)]
                else:
                    filtered = [
                        (m, c)
                        for m, c in existing
                        if not (new_metric <= m and new_cost <= c)
                    ]
                    filtered.append((new_metric, new_cost))
                    best_states[next_state] = filtered

                counter += 1
                priority_queue.insert(
                    (
                        new_metric,
                        counter,
                        next_airport,
                        new_cost,
                        next_legs,
                        flight.arrival,
                        route_tuple + (flight,),
                    )
                )

    return None
