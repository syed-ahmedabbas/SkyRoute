
from database.sample_data import create_sample_graph
from algorithms.bellman_ford import bellman_ford
from modules.discount import get_promotional_discounts


graph = create_sample_graph()

discounts = get_promotional_discounts()

print("\n===== BELLMAN-FORD TESTING =====")


# Test 1: Discounted Cheapest Route
print("\n1. Testing Discounted Cheapest Route")

result = bellman_ford(
    graph, "LHE", "JFK", discounts
)

assert result is not None
assert result["negative_cycle"] is False

print("\nSelected Flights:")

for flight in result["flights"]:
    print(
        flight.source, "->", flight.destination,
        "|", flight.flight_no
    )

print("\nOriginal Ticket Price:", result["total_cost"])
print("Promotional Credit:", result["total_discount"])
print("Adjusted Fare:", result["discounted_cost"])
print("Total Duration:", result["total_duration"])
print("Total Stops:", result["total_stops"])

assert result["total_cost"] == 1070
assert result["total_discount"] == 320
assert result["discounted_cost"] == 750

print("Discounted route test passed!")


# Test 2: Route Without Promotional Discount
print("\n2. Testing Route Without Discount")

result = bellman_ford(
    graph, "LHE", "JFK"
)

assert result is not None
assert result["discounted_cost"] == result["total_cost"]

print("Original Fare:", result["total_cost"])
print("Normal fare test passed!")


# Test 3: Invalid Airport
print("\n3. Testing Invalid Airport")

result = bellman_ford(
    graph, "ABC", "JFK"
)

assert result is None

print("Invalid airport test passed!")


# Test 4: Unavailable Route
print("\n4. Testing Unavailable Route")

result = bellman_ford(
    graph, "KUL", "JFK"
)

assert result is None

print("Unavailable route test passed!")


# Test 5: Negative Cycle Detection
print("\n5. Testing Negative Cycle Detection")

test_discounts = {
    "AF304": 500
}

result = bellman_ford(
    graph, "LHE", "JFK", test_discounts
)

assert result is not None
assert result["negative_cycle"] is True

print("Negative cycle detected successfully!")


print("\nALL BELLMAN-FORD TESTS PASSED!")
