
from data_structures.avl_tree import AVLTree
from data_structures.graph import Flight
from database.sample_data import save_network_graph


def create_flight_tree(graph):

    tree = AVLTree()

    for airport in graph.graph:
        for destination in graph.graph[airport]:
            for flight in graph.graph[airport][destination]:
                tree.insert(flight)

    return tree


def synchronize_graph(graph, tree, persist=False):

    # Clear old flight connections
    graph.graph = {
        airport: {} for airport in graph.airports
    }

    # Add all flights currently stored in AVL Tree
    for flight in tree.get_all_flights():
        graph.add_flight(flight)

    if persist:
        save_network_graph(graph)


def add_flight(graph, tree):

    print("\n========== ADD NEW FLIGHT ==========")

    flight_no = input("Flight Number: ").upper()

    if tree.search(flight_no) is not None:
        print("Flight already exists!")
        return

    source = input("Source Airport: ").upper()
    destination = input("Destination Airport: ").upper()

    if source not in graph.airports or destination not in graph.airports:
        print("Invalid airport code!")
        return

    try:
        price = float(input("Ticket Price: "))
        duration = float(input("Flight Duration (hours): "))

    except ValueError:
        print("Price and duration must be numbers!")
        return

    departure = input("Departure Time (HH:MM): ")
    arrival = input("Arrival Time (HH:MM): ")

    if price < 0 or duration <= 0:
        print("Invalid price or duration!")
        return

    flight = Flight(
        flight_no,
        source,
        destination,
        price,
        duration,
        departure,
        arrival
    )

    tree.insert(flight)

    synchronize_graph(graph, tree, persist=True)

    print("\nFlight added successfully!")


def search_flight(tree):

    print("\n========== SEARCH FLIGHT ==========")

    flight_no = input("Enter Flight Number: ").upper()

    flight = tree.search(flight_no)

    if flight is None:
        print("Flight not found!")
    else:
        flight.display()


def delete_flight(graph, tree):

    print("\n========== DELETE FLIGHT ==========")

    flight_no = input("Enter Flight Number: ").upper()

    deleted = tree.delete(flight_no)

    if deleted:
        synchronize_graph(graph, tree, persist=True)
        print("Flight deleted successfully!")
    else:
        print("Flight not found!")


def update_flight(graph, tree):

    print("\n========== UPDATE FLIGHT ==========")

    flight_no = input("Enter Flight Number: ").upper()

    existing = tree.search(flight_no)

    if existing is None:
        print("Flight not found!")
        return

    print("\nEnter updated information:")

    source = input(
        "New Source Airport [" + existing.source + "]: "
    ).upper()

    destination = input(
        "New Destination Airport [" + existing.destination + "]: "
    ).upper()

    if source == "":
        source = existing.source

    if destination == "":
        destination = existing.destination

    if source not in graph.airports or destination not in graph.airports:
        print("Invalid airport code!")
        return

    try:
        price_input = input(
            "New Price [" + str(existing.price) + "]: "
        )

        duration_input = input(
            "New Duration [" + str(existing.duration) + "]: "
        )

        price = existing.price if price_input == "" else float(price_input)

        duration = (
            existing.duration
            if duration_input == ""
            else float(duration_input)
        )

    except ValueError:
        print("Price and duration must be numbers!")
        return

    departure = input(
        "New Departure [" + existing.departure + "]: "
    )

    arrival = input(
        "New Arrival [" + existing.arrival + "]: "
    )

    if departure == "":
        departure = existing.departure

    if arrival == "":
        arrival = existing.arrival

    if price < 0 or duration <= 0:
        print("Invalid price or duration!")
        return

    updated = Flight(
        flight_no,
        source,
        destination,
        price,
        duration,
        departure,
        arrival
    )

    tree.update(flight_no, updated)

    synchronize_graph(graph, tree, persist=True)

    print("\nFlight updated successfully!")


def add_airport_cli(graph):

    print("\n========== ADD AIRPORT ==========")

    code = input("Airport Code (e.g. DXB): ").strip().upper()
    name = input("Airport Name: ").strip()
    country = input("Country: ").strip()

    if len(code) != 3 or not code.isalpha() or not name or not country:
        print("Provide a valid 3-letter airport code, name, and country.")
        return

    if graph.add_airport(code, name, country):
        save_network_graph(graph)
        print(f"Airport {code} added successfully!")


def delete_airport_cli(graph, tree):

    print("\n========== DELETE AIRPORT ==========")

    code = input("Airport Code to delete: ").strip().upper()
    if not graph.delete_airport(code):
        print("Airport not found!")
        return

    for flight in list(tree.get_all_flights()):
        if flight.source == code or flight.destination == code:
            tree.delete(flight.flight_no)

    save_network_graph(graph)
    print(f"Airport {code} and connected flights deleted.")


def flight_management_menu(graph, tree):

    while True:

        print("\n================================")
        print("       FLIGHT MANAGEMENT")
        print("================================")

        print("1. Display All Flights")
        print("2. Search Flight")
        print("3. Add New Flight")
        print("4. Update Flight")
        print("5. Delete Flight")
        print("6. Add Airport")
        print("7. Delete Airport")
        print("8. Return to Main Menu")

        choice = input("\nEnter your choice: ")

        if choice == "1":
            tree.display()

        elif choice == "2":
            search_flight(tree)

        elif choice == "3":
            add_flight(graph, tree)

        elif choice == "4":
            update_flight(graph, tree)

        elif choice == "5":
            delete_flight(graph, tree)

        elif choice == "6":
            add_airport_cli(graph)

        elif choice == "7":
            delete_airport_cli(graph, tree)

        elif choice == "8":
            break

        else:
            print("Invalid choice!")
