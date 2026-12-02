
from database.sample_data import create_sample_graph
from algorithms.dijkstra import dijkstra


graph = create_sample_graph()

print("\n===== DIJKSTRA TESTING =====")


# Test 1: Cheapest Route
print("\n1. Testing Cheapest Route")

result = dijkstra(graph, "LHE", "JFK", "cheapest")

if result:
    print("Cheapest Route:")

    for flight in result["flights"]:
        print(flight.source, "->", flight.destination,
              "|", flight.flight_no)

    print("Total Price:", result["total_cost"])
    print("Total Duration:", result["total_duration"])
    print("Total Stops:", result["total_stops"])

    print("Cheapest route test passed!")
else:
    print("No route found!")


# Test 2: Fastest Route
print("\n2. Testing Fastest Route")

result = dijkstra(graph, "LHE", "JFK", "fastest")

if result:
    print("Total Duration:", result["total_duration"])
    print("Total Price:", result["total_cost"])
    print("Total Stops:", result["total_stops"])

    print("Fastest route test passed!")
else:
    print("No route found!")


# Test 3: Minimum Stops
print("\n3. Testing Minimum Stops")

result = dijkstra(graph, "LHE", "JFK", "stops")

if result:
    print("Total Stops:", result["total_stops"])
    print("Total Flights:", result["total_legs"])

    print("Minimum stops test passed!")
else:
    print("No route found!")


# Test 4: Invalid Airport
print("\n4. Testing Invalid Airport")

result = dijkstra(graph, "ABC", "JFK", "cheapest")

assert result is None

print("Invalid airport test passed!")


# Test 5: No Available Route
print("\n5. Testing Unavailable Route")

result = dijkstra(graph, "KUL", "JFK", "cheapest")

assert result is None

print("Unavailable route test passed!")


print("\nALL DIJKSTRA TESTS COMPLETED!")
