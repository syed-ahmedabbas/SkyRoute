
from algorithms.dijkstra import dijkstra


def search_flight(graph):

    print("\n========== FLIGHT ROUTE SEARCH ==========")

    source = input("Enter source airport code: ").upper()
    destination = input("Enter destination airport code: ").upper()

    print("\nSelect Route Type:")
    print("1. Cheapest Route")
    print("2. Fastest Route")
    print("3. Minimum Stops")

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

    result = dijkstra(graph, source, destination, criteria)

    if result is None:
        print("\nNo route found!")
        return

    print("\n========== SEARCH RESULTS ==========")

    print("Source:", source)
    print("Destination:", destination)

    print("\nFlight Itinerary:")

    for flight in result["flights"]:
        print("--------------------------------")
        print("Flight:", flight.flight_no)
        print("From:", flight.source)
        print("To:", flight.destination)
        print("Price: $", flight.price)
        print("Duration:", flight.duration, "hours")
        print("Departure:", flight.departure)
        print("Arrival:", flight.arrival)

    print("--------------------------------")

    print("\n========== ROUTE SUMMARY ==========")

    print("Total Price: $", result["total_cost"])
    print("Total Duration:", result["total_duration"], "hours")
    print("Total Flights:", result["total_legs"])
    print("Total Stops:", result["total_stops"])

    if criteria == "cheapest":
        print("Optimization: Cheapest Route")

    elif criteria == "fastest":
        print("Optimization: Fastest Route")

    elif criteria == "stops":
        print("Optimization: Minimum Stops")

    print("\n====================================")
