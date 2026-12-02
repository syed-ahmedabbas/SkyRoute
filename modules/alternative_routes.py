
from algorithms.yen_algorithm import yen_k_shortest_paths


def search_alternative_routes(graph):

    print("\n========== ALTERNATIVE FLIGHT ROUTES ==========")

    source = input("Enter source airport code: ").upper()
    destination = input("Enter destination airport code: ").upper()

    print("\nSelect Optimization:")
    print("1. Cheapest Routes")
    print("2. Fastest Routes")
    print("3. Minimum Stops Routes")

    choice = input("\nEnter your choice: ")

    if choice == "1":
        criteria = "cheapest"

    elif choice == "2":
        criteria = "fastest"

    elif choice == "3":
        criteria = "stops"

    else:
        print("Invalid selection!")
        return

    try:
        k = int(input("\nHow many alternative routes do you want? "))

        if k <= 0:
            print("Please enter a number greater than zero!")
            return

    except ValueError:
        print("Please enter a valid number!")
        return

    routes = yen_k_shortest_paths(
        graph, source, destination, k, criteria
    )

    if not routes:
        print("\nNo routes found!")
        return

    print("\n========== ALTERNATIVE ROUTE RESULTS ==========")

    for index, route in enumerate(routes):

        total_price = sum(flight.price for flight in route)

        total_duration = sum(
            flight.duration for flight in route
        )

        total_legs = len(route)

        total_stops = max(0, total_legs - 1)

        print("\n========================================")
        print("ROUTE RANK:", index + 1)
        print("========================================")

        for flight in route:

            print(
                flight.source, "->", flight.destination,
                "| Flight:", flight.flight_no,
                "| Price: $", flight.price,
                "| Duration:", flight.duration, "hours"
            )

        print("----------------------------------------")
        print("Total Price: $", total_price)
        print("Total Duration:", total_duration, "hours")
        print("Total Flights:", total_legs)
        print("Total Stops:", total_stops)

    print("\nTotal Alternative Routes Found:", len(routes))
    print("========================================")
