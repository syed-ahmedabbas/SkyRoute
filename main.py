
from database.sample_data import load_network_graph

from modules.flight_search import search_flight
from modules.alternative_routes import search_alternative_routes

from modules.flight_management import (
    create_flight_tree,
    flight_management_menu
)

from modules.booking_management import (
    BookingManager,
    booking_menu
)


def main():

    graph = load_network_graph()

    flight_tree = create_flight_tree(graph)

    booking_manager = BookingManager()

    while True:

        print("\n================================")
        print("       SKYROUTE SYSTEM")
        print(" Airline Flight Route Optimizer")
        print("================================")

        print("1. View All Airports")
        print("2. View All Flights")
        print("3. View Airport Connections")
        print("4. Search Best Flight Route")
        print("5. Find Alternative Routes")
        print("6. Flight Management")
        print("7. Booking Management")
        print("8. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "1":
            graph.display_airports()

        elif choice == "2":
            graph.display_flights()

        elif choice == "3":
            graph.display_connections()

        elif choice == "4":
            search_flight(graph)

        elif choice == "5":
            search_alternative_routes(graph)

        elif choice == "6":
            flight_management_menu(graph, flight_tree)

        elif choice == "7":
            booking_menu(graph, booking_manager)

        elif choice == "8":
            print("\nThank you for using SkyRoute!")
            break

        else:
            print("\nInvalid choice! Try again.")


if __name__ == "__main__":
    main()
