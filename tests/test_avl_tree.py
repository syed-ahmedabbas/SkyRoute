
from database.sample_data import create_sample_graph
from data_structures.avl_tree import AVLTree
from data_structures.graph import Flight


graph = create_sample_graph()

print("\n===== AVL TREE TESTING =====")


# Test 1: Insert all sample flights
print("\n1. Testing Flight Insertion")

tree = AVLTree()

for airport in graph.graph:
    for destination in graph.graph[airport]:
        for flight in graph.graph[airport][destination]:
            tree.insert(flight)

flights = tree.get_all_flights()

assert len(flights) == 25

print("Total flights inserted:", len(flights))
print("Insertion test passed!")


# Test 2: Search for a flight
print("\n2. Testing Flight Search")

flight = tree.search("PK101")

assert flight is not None
assert flight.flight_no == "PK101"

print("Found flight:", flight.flight_no)
print("Search test passed!")


# Test 3: Search for a missing flight
print("\n3. Testing Missing Flight")

flight = tree.search("XX999")

assert flight is None

print("Missing flight test passed!")


# Test 4: Delete a flight
print("\n4. Testing Flight Deletion")

deleted = tree.delete("PK101")

assert deleted is True
assert tree.search("PK101") is None
assert len(tree.get_all_flights()) == 24

print("Deletion test passed!")


# Test 5: Update a flight
print("\n5. Testing Flight Update")

updated_flight = Flight(
    "PK102",
    "LHE",
    "DOH",
    275,
    4.0,
    "09:00",
    "13:00"
)

updated = tree.update("PK102", updated_flight)

assert updated is True
assert tree.search("PK102").price == 275

print("Updated flight price:", tree.search("PK102").price)
print("Update test passed!")


# Test 6: Check sorted order
print("\n6. Testing Inorder Traversal")

flight_numbers = [
    flight.flight_no for flight in tree.get_all_flights()
]

assert flight_numbers == sorted(flight_numbers)

print("Flights are sorted by flight number!")
print("Inorder traversal test passed!")


# Test 7: Check AVL balance
print("\n7. Testing AVL Balance")



def check_balance(node, avl_tree):

    if node is None:
        return True

    left_height = avl_tree.get_height(node.left)
    right_height = avl_tree.get_height(node.right)

    balance = left_height - right_height

    if abs(balance) > 1:
        return False

    return (
        check_balance(node.left, avl_tree)
        and check_balance(node.right, avl_tree)
    )



assert check_balance(tree.root, tree)

print("AVL tree is balanced!")


# Test 8: Test all four rotations
print("\n8. Testing AVL Rotations")

rotation_cases = [
    (["C", "B", "A"], "B"),  # LL
    (["A", "B", "C"], "B"),  # RR
    (["C", "A", "B"], "B"),  # LR
    (["A", "C", "B"], "B")   # RL
]

for values, expected_root in rotation_cases:

    test_tree = AVLTree()

    for value in values:

        test_flight = Flight(
            value, "LHE", "JFK", 100, 2.0,
            "08:00", "10:00"
        )

        test_tree.insert(test_flight)

    assert test_tree.root.flight.flight_no == expected_root

    assert check_balance(test_tree.root, test_tree) or (
        abs(
            test_tree.get_height(test_tree.root.left)
            - test_tree.get_height(test_tree.root.right)
        ) <= 1
    )

print("All four rotation tests passed!")


print("\nALL AVL TREE TESTS PASSED!")
