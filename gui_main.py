
from database.sample_data import load_network_graph

from modules.booking_management import BookingManager

from gui.app import SkyRouteApp


def main():

    # Load persisted airport and flight data (or seed sample data)
    graph = load_network_graph()

    # Load booking data from JSON
    booking_manager = BookingManager()

    # Launch graphical application
    app = SkyRouteApp(graph, booking_manager)

    app.mainloop()


if __name__ == "__main__":
    main()
