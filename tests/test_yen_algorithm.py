
from database.sample_data import create_sample_graph
from algorithms.yen_algorithm import yen_k_shortest_paths
from algorithms.dijkstra import dijkstra


graph = create_sample_graph()

print("\n===== YEN'S K-SHORTEST PATHS TESTING =====")


# Test 1: Find three cheapest routes
print("\n1. Testing Three Cheapest Routes")

routes = yen_k_shortest_paths(
    graph, "LHE", "JFK", 3, "cheapest"
)

assert len(routes) == 3

for i, route in enumerate(routes):

    total_price = sum(flight.price for flight in route)

    print("\nRoute", i + 1)

    for flight in route:
        print(
            flight.source, "->", flight.destination,
            "|", flight.flight_no
        )

    print("Total Price:", total_price)

print("Three cheapest routes test passed!")


# Test 2: Check routes are sorted
print("\n2. Testing Route Ranking")

prices = []

for route in routes:
    prices.append(
        sum(flight.price for flight in route)
    )

assert prices == sorted(prices)

print("Routes are correctly ranked!")
print("Route prices:", prices)


# Test 3: Check routes are different
print("\n3. Testing Unique Routes")

route_keys = []

for route in routes:
    key = tuple(flight.flight_no for flight in route)
    route_keys.append(key)

assert len(route_keys) == len(set(route_keys))

print("All routes are unique!")


# Test 4: Compare first route with Dijkstra
print("\n4. Comparing With Dijkstra")

dijkstra_result = dijkstra(
    graph, "LHE", "JFK", "cheapest"
)

first_price = sum(
    flight.price for flight in routes[0]
)

assert first_price == dijkstra_result["total_cost"]

print("Yen's first route matches Dijkstra!")


# Test 5: Fastest alternative routes
print("\n5. Testing Fastest Routes")

fastest_routes = yen_k_shortest_paths(
    graph, "LHE", "JFK", 3, "fastest"
)

assert len(fastest_routes) == 3

durations = []

for route in fastest_routes:
    durations.append(
        sum(flight.duration for flight in route)
    )

assert durations == sorted(durations)

print("Fastest route durations:", durations)
print("Fastest routes test passed!")


# Test 6: Invalid airport
print("\n6. Testing Invalid Airport")

routes = yen_k_shortest_paths(
    graph, "ABC", "JFK", 3, "cheapest"
)

assert routes == []

print("Invalid airport test passed!")


# Test 7: Zero routes requested
print("\n7. Testing K = 0")

routes = yen_k_shortest_paths(
    graph, "LHE", "JFK", 0, "cheapest"
)

assert routes == []

print("K = 0 test passed!")


print("\nALL YEN'S ALGORITHM TESTS PASSED!")
