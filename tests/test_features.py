import os
import tempfile

from algorithms.bellman_ford import bellman_ford
from algorithms.dijkstra import dijkstra
from algorithms.routing_utils import compute_layover_hours, parse_time_minutes
from algorithms.yen_algorithm import yen_k_shortest_paths
from data_structures.graph import Flight, Graph
from database.sample_data import (
    create_sample_graph,
    load_network_graph,
    save_network_graph,
)
from modules.booking_management import BookingManager
from modules.discount import (
    get_promotional_discounts,
    remove_promotional_discount,
    set_promotional_discount,
)


print("\n===== NEW FEATURES TESTING =====")

# Test 1: Time parsing & layover computation
print("\n1. Testing Schedule & Layover Calculation")
assert parse_time_minutes("08:30") == 510
assert parse_time_minutes("invalid") is None
assert compute_layover_hours("11:00", "13:00", min_layover_hours=1.0) == 2.0
assert compute_layover_hours("20:30", "10:00", min_layover_hours=1.0, allow_overnight=True) == 13.5
assert compute_layover_hours("20:30", "10:00", min_layover_hours=1.0, allow_overnight=False) is None
print("Schedule & layover calculation test passed!")

# Test 2: Time-dependent Dijkstra with overnight toggle
print("\n2. Testing Schedule-Aware Routing")
sample = create_sample_graph()
res_overnight = dijkstra(
    sample, "LHE", "JFK", "fastest", enforce_schedule=True, allow_overnight=True
)
assert res_overnight is not None
assert res_overnight["total_duration"] > res_overnight["flight_hours"]
assert res_overnight["layover_hours"] > 0

# Build a small graph where same-day vs overnight differs strictly
sched_graph = Graph()
for code in ("AAA", "BBB", "CCC"):
    sched_graph.add_airport(code, code, "Test")
sched_graph.add_flight(Flight("F1", "AAA", "BBB", 100, 2.0, "10:00", "12:00"))
sched_graph.add_flight(Flight("F2", "BBB", "CCC", 100, 2.0, "12:30", "14:30"))  # only 30m layover
assert (
    dijkstra(
        sched_graph, "AAA", "CCC", "fastest", enforce_schedule=True, allow_overnight=False
    )
    is None
)
print("Schedule-aware routing test passed!")

# Test 3: Multi-criteria filters (max_stops, max_budget, excluded_airports, balanced)
print("\n3. Testing Multi-Criteria Filters & Balanced Scoring")
res_no_doh = dijkstra(sample, "LHE", "JFK", "cheapest", excluded_airports={"DOH"})
assert res_no_doh is not None
assert all(f.source != "DOH" and f.destination != "DOH" for f in res_no_doh["flights"])

assert dijkstra(sample, "LHE", "JFK", "cheapest", max_stops=1) is None
assert dijkstra(sample, "LHE", "JFK", "cheapest", max_budget=500) is None

res_balanced = dijkstra(sample, "LHE", "JFK", "balanced", price_weight=0.5)
assert res_balanced is not None
yen_filtered = yen_k_shortest_paths(
    sample, "LHE", "JFK", k=3, criteria="balanced", excluded_airports={"DOH"}
)
assert len(yen_filtered) >= 1
for route in yen_filtered:
    assert all(f.source != "DOH" and f.destination != "DOH" for f in route)
print("Multi-criteria filters & balanced scoring test passed!")

# Test 4: BookingManager multi-passenger, custom seat selection, capacity filter & cancellation
print("\n4. Testing Multi-Passenger Booking, Seat Map & Capacity Filtering")
with tempfile.TemporaryDirectory() as tmpdir:
    booking_file = os.path.join(tmpdir, "bookings.json")
    manager = BookingManager(storage_file=booking_file)

    route = dijkstra(sample, "LHE", "DXB", "cheapest")["flights"]
    booking = manager.create_booking_from_route(
        route,
        name="Alice",
        phone="123456",
        email="alice@example.com",
        source="LHE",
        destination="DXB",
        passengers=2,
        chosen_seats={"PK101": ["10A", "10B"]},
    )
    assert booking["passengers"] == 2
    assert booking["seats"]["PK101"] == "10A, 10B"
    assert manager.get_available_seat_count("PK101") == 178

    # Reject already occupied seat
    try:
        manager.create_booking_from_route(
            route,
            name="Bob",
            phone="999",
            email="",
            source="LHE",
            destination="DXB",
            passengers=1,
            chosen_seats={"PK101": ["10A"]},
        )
        assert False, "Expected ValueError for occupied seat"
    except ValueError:
        pass

    # Fill remaining 178 seats on PK101 so routing skips PK101 for capacity >= 1
    manager.create_booking_from_route(
        route,
        name="Charter",
        phone="555",
        email="",
        source="LHE",
        destination="DXB",
        passengers=178,
    )
    assert manager.get_available_seat_count("PK101") == 0
    # Dijkstra automatically reroutes around full PK101 via KHI (PK104 -> PK107)
    rerouted = dijkstra(sample, "LHE", "DXB", "cheapest", booking_manager=manager, passengers=1)
    assert rerouted is not None
    assert [f.flight_no for f in rerouted["flights"]] == ["PK104", "PK107"]
    # With max_stops=0, non-stop LHE->DXB (PK101) is full so no route exists
    assert dijkstra(sample, "LHE", "DXB", "cheapest", max_stops=0, booking_manager=manager, passengers=1) is None

    # Reload from disk and cancel booking to release seats
    reloaded = BookingManager(storage_file=booking_file)
    assert reloaded.get_available_seat_count("PK101") == 0
    ok, _ = reloaded.cancel_booking_by_id(booking["booking_id"])
    assert ok is True
    assert reloaded.get_available_seat_count("PK101") == 2

    # Capacity filter in Bellman-Ford
    bf_res = bellman_ford(sample, "LHE", "JFK", {"PK101": 320}, booking_manager=reloaded, passengers=3)
    assert bf_res is not None
    assert all(f.flight_no != "PK101" for f in bf_res["flights"])

print("Multi-passenger, seat selection & capacity filtering test passed!")

# Test 5: Network & Discount Persistence (including GPS lat/lon)
print("\n5. Testing Network & Discount JSON Persistence")
with tempfile.TemporaryDirectory() as tmpdir:
    net_file = os.path.join(tmpdir, "network_data.json")
    disc_file = os.path.join(tmpdir, "discounts.json")

    g_init = load_network_graph(net_file)
    assert len(g_init.airports) == 12
    assert g_init.airports["LHE"]["lat"] == 31.5216
    assert g_init.airports["JFK"]["lon"] == -73.7781

    g_init.add_airport("FRA", "Frankfurt Airport", "Germany", lat=50.0379, lon=8.5622)
    save_network_graph(g_init, net_file)

    g_reloaded = load_network_graph(net_file)
    assert "FRA" in g_reloaded.airports
    assert g_reloaded.airports["FRA"]["lat"] == 50.0379
    assert g_reloaded.airports["FRA"]["lon"] == 8.5622

    set_promotional_discount("EK201", 75, disc_file)
    discs = get_promotional_discounts(disc_file)
    assert discs["EK201"] == 75
    assert remove_promotional_discount("EK201", disc_file) is True
    assert "EK201" not in get_promotional_discounts(disc_file)

print("Network & discount persistence test passed!")
print("\nALL NEW FEATURES TESTS PASSED!")
