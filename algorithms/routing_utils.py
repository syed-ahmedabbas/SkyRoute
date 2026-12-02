def parse_time_minutes(time_str):
    """Parse an HH:MM string into minutes since midnight, or None if invalid."""
    if not isinstance(time_str, str) or ":" not in time_str:
        return None
    parts = time_str.strip().split(":")
    if len(parts) != 2:
        return None
    try:
        hours = int(parts[0])
        minutes = int(parts[1])
    except ValueError:
        return None
    if not (0 <= hours < 24 and 0 <= minutes < 60):
        return None
    return hours * 60 + minutes


def compute_layover_hours(
    prev_arrival_str,
    next_departure_str,
    min_layover_hours=1.0,
    allow_overnight=True,
):
    """
    Calculate layover wait time in hours between two consecutive flights.

    Returns None when allow_overnight is False and the connection violates
    the minimum same-day layover requirement.
    """
    arr_mins = parse_time_minutes(prev_arrival_str)
    dep_mins = parse_time_minutes(next_departure_str)
    if arr_mins is None or dep_mins is None:
        return 0.0

    min_mins = max(0, int(round(min_layover_hours * 60)))
    diff_mins = dep_mins - arr_mins

    if diff_mins >= min_mins:
        return round(diff_mins / 60.0, 2)

    if not allow_overnight:
        return None

    while diff_mins < min_mins:
        diff_mins += 1440

    return round(diff_mins / 60.0, 2)


def compute_route_layovers(route, min_layover_hours=1.0):
    """Return a list of layover hours between consecutive legs in a route."""
    layovers = []
    for index in range(len(route) - 1):
        wait = compute_layover_hours(
            route[index].arrival,
            route[index + 1].departure,
            min_layover_hours=min_layover_hours,
            allow_overnight=True,
        )
        layovers.append(0.0 if wait is None else wait)
    return layovers


def compute_normalization_scales(graph):
    """Return (max_price, max_duration) across all flights for balanced scoring."""
    max_price = 1.0
    max_duration = 1.0
    for airport in graph.graph:
        for dest in graph.graph[airport]:
            for flight in graph.graph[airport][dest]:
                if flight.price > max_price:
                    max_price = float(flight.price)
                if flight.duration > max_duration:
                    max_duration = float(flight.duration)
    return max_price, max_duration


def is_flight_allowed(
    flight,
    source=None,
    destination=None,
    excluded_airports=None,
    booking_manager=None,
    passengers=1,
):
    """Check whether a flight satisfies airport exclusion and seat capacity filters."""
    if excluded_airports:
        if flight.source != source and flight.source in excluded_airports:
            return False
        if (
            flight.destination != destination
            and flight.destination in excluded_airports
        ):
            return False

    if booking_manager is not None:
        if not booking_manager.is_flight_available(flight.flight_no, passengers):
            return False

    return True


def build_route_summary(
    route,
    criteria="cheapest",
    optimized_distance=None,
    discounts=None,
    min_layover_hours=1.0,
    include_layovers=False,
):
    """Build a consistent summary dictionary for a list of Flight objects."""
    flight_hours = round(sum(flight.duration for flight in route), 2)
    layovers = compute_route_layovers(route, min_layover_hours=min_layover_hours)
    layover_hours = round(sum(layovers), 2)
    total_duration = (
        round(flight_hours + layover_hours, 2)
        if include_layovers
        else flight_hours
    )
    total_cost = sum(flight.price for flight in route)
    total_legs = len(route)
    total_stops = max(0, total_legs - 1)

    summary = {
        "flights": route,
        "total_cost": total_cost,
        "flight_hours": flight_hours,
        "layover_hours": layover_hours,
        "layovers": layovers,
        "total_duration": total_duration,
        "total_legs": total_legs,
        "total_stops": total_stops,
        "selected_criteria": criteria,
        "optimized_distance": optimized_distance,
    }

    if discounts is not None:
        total_discount = sum(
            discounts.get(flight.flight_no, 0) for flight in route
        )
        summary["total_discount"] = total_discount
        summary["discounted_cost"] = total_cost - total_discount
        summary["negative_cycle"] = False

    return summary
