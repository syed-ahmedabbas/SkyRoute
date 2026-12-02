from data_structures.graph import Flight, Graph


print("\n===== GRAPH TESTING =====")

# Test 1: Add airports & duplicate prevention
print("\n1. Testing Airport Management")
g = Graph()
assert g.add_airport("LHE", "Allama Iqbal International", "Pakistan") is True
assert g.add_airport("DXB", "Dubai International", "UAE") is True
assert g.add_airport("JFK", "John F Kennedy", "USA") is True
assert g.add_airport("LHE", "Duplicate", "Pakistan") is False
assert g.update_airport("LHE", "Lahore Intl", "Pakistan") is True
assert g.airports["LHE"]["name"] == "Lahore Intl"
print("Airport management test passed!")

# Test 2: Add flights & validation
print("\n2. Testing Flight Addition & Validation")
f1 = Flight("PK101", "LHE", "DXB", 300, 3.0, "08:00", "11:00")
f2 = Flight("EK201", "DXB", "JFK", 650, 12.0, "14:00", "02:00")
bad_src = Flight("XX001", "XXX", "DXB", 100, 1.0, "08:00", "09:00")
bad_price = Flight("XX002", "LHE", "DXB", -10, 1.0, "08:00", "09:00")
bad_dur = Flight("XX003", "LHE", "DXB", 100, 0, "08:00", "09:00")

assert g.add_flight(f1) is True
assert g.add_flight(f2) is True
assert g.add_flight(bad_src) is False
assert g.add_flight(bad_price) is False
assert g.add_flight(bad_dur) is False
assert len(g.get_flights("LHE")) == 1
assert len(g.get_all_flights()) == 2
print("Flight addition & validation test passed!")

# Test 3: Serialization round-trip
print("\n3. Testing Graph Serialization")
data = g.to_dict()
restored = Graph.from_dict(data)
assert set(restored.airports.keys()) == {"LHE", "DXB", "JFK"}
assert len(restored.get_all_flights()) == 2
print("Graph serialization test passed!")

# Test 4: Delete airport cleans up connected flights
print("\n4. Testing Airport Deletion Cleanup")
assert g.delete_airport("DXB") is True
assert "DXB" not in g.airports
assert g.get_all_flights() == []
assert g.delete_airport("DXB") is False
print("Airport deletion cleanup test passed!")

print("\nALL GRAPH TESTS PASSED!")
