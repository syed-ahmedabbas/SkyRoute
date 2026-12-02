
from algorithms.routing_utils import build_route_summary, is_flight_allowed


def bellman_ford(
    graph,
    source,
    destination,
    discounts=None,
    excluded_airports=None,
    booking_manager=None,
    passengers=1,
    enforce_schedule=False,
    min_layover_hours=1.0,
):
    """Find the cheapest discounted route using Bellman-Ford with negative-cycle check."""

    if discounts is None:
        discounts = {}

    # Check whether airports exist
    if source not in graph.airports:
        return None

    if destination not in graph.airports:
        return None

    excluded = set(excluded_airports) if excluded_airports else set()

    # Create a list of all allowed flights (edges)
    edges = []

    for airport in graph.graph:
        for next_airport in graph.graph[airport]:
            for flight in graph.graph[airport][next_airport]:
                if is_flight_allowed(
                    flight,
                    source=source,
                    destination=destination,
                    excluded_airports=excluded,
                    booking_manager=booking_manager,
                    passengers=passengers,
                ):
                    edges.append(flight)

    # Initialize distances
    distances = {airport: float("inf") for airport in graph.airports}
    distances[source] = 0

    # Store previous airport and flight
    previous = {}

    # Relax all edges V-1 times
    vertices = len(graph.airports)

    for _ in range(vertices - 1):

        updated = False

        for flight in edges:

            current = flight.source
            next_airport = flight.destination

            if distances[current] == float("inf"):
                continue

            discount = discounts.get(flight.flight_no, 0)
            weight = flight.price - discount
            new_distance = distances[current] + weight

            if new_distance < distances[next_airport]:
                distances[next_airport] = new_distance
                previous[next_airport] = (current, flight)
                updated = True

        if not updated:
            break

    # Check for negative-weight cycles
    for flight in edges:

        current = flight.source
        next_airport = flight.destination

        if distances[current] == float("inf"):
            continue

        discount = discounts.get(flight.flight_no, 0)
        weight = flight.price - discount

        if distances[current] + weight < distances[next_airport]:
            return {"negative_cycle": True}

    # Check whether destination is reachable
    if distances[destination] == float("inf"):
        return None

    # Reconstruct the route (guard against cycle in predecessors)
    route = []
    current = destination
    visited = set()

    while current != source:
        if current not in previous or current in visited:
            return None
        visited.add(current)
        previous_airport, flight = previous[current]
        route.append(flight)
        current = previous_airport

    route.reverse()

    return build_route_summary(
        route,
        criteria="promotional",
        optimized_distance=distances[destination],
        discounts=discounts,
        min_layover_hours=min_layover_hours,
        include_layovers=enforce_schedule,
    )
