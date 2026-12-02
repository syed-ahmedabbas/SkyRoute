
import json
import os

from data_structures.graph import Graph, Flight


DEFAULT_NETWORK_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "network_data.json")
)


CORE_AIRPORT_COORDS = {
    "LHE": (31.5216, 74.4036),
    "ISB": (33.5490, 72.8258),
    "KHI": (24.9065, 67.1608),
    "DXB": (25.2532, 55.3657),
    "DOH": (25.2731, 51.6081),
    "IST": (41.2753, 28.7519),
    "LHR": (51.4700, -0.4543),
    "CDG": (49.0097, 2.5479),
    "JFK": (40.6413, -73.7781),
    "SIN": (1.3644, 103.9915),
    "KUL": (2.7456, 101.7099),
    "BKK": (13.6900, 100.7501),
}


def create_sample_graph():

    graph = Graph()

    # Adding airports with real GPS coordinates
    airports = [
        ("LHE", "Allama Iqbal International", "Pakistan"),
        ("ISB", "Islamabad International", "Pakistan"),
        ("KHI", "Jinnah International", "Pakistan"),
        ("DXB", "Dubai International", "UAE"),
        ("DOH", "Hamad International", "Qatar"),
        ("IST", "Istanbul Airport", "Turkey"),
        ("LHR", "Heathrow Airport", "UK"),
        ("CDG", "Charles de Gaulle", "France"),
        ("JFK", "John F Kennedy", "USA"),
        ("SIN", "Changi Airport", "Singapore"),
        ("KUL", "Kuala Lumpur International", "Malaysia"),
        ("BKK", "Suvarnabhumi Airport", "Thailand")
    ]

    for code, name, country in airports:
        lat, lon = CORE_AIRPORT_COORDS[code]
        graph.add_airport(code, name, country, lat=lat, lon=lon)

    # Adding flight connections
    flights = [
        ("PK101", "LHE", "DXB", 300, 3.0, "08:00", "11:00"),
        ("PK102", "LHE", "DOH", 250, 4.0, "09:00", "13:00"),
        ("PK103", "LHE", "IST", 400, 6.0, "07:00", "13:00"),
        ("PK104", "LHE", "KHI", 100, 2.0, "10:00", "12:00"),
        ("PK105", "ISB", "DXB", 280, 3.5, "08:30", "12:00"),
        ("PK106", "ISB", "DOH", 260, 4.0, "11:00", "15:00"),
        ("PK107", "KHI", "DXB", 220, 2.5, "06:00", "08:30"),
        ("PK108", "KHI", "DOH", 240, 3.0, "07:00", "10:00"),

        ("EK201", "DXB", "LHR", 350, 7.0, "14:00", "21:00"),
        ("QR202", "DOH", "LHR", 300, 7.5, "15:00", "22:30"),
        ("TK203", "IST", "LHR", 210, 4.0, "16:00", "20:00"),
        ("EK204", "DXB", "CDG", 320, 7.0, "13:00", "20:00"),
        ("QR205", "DOH", "CDG", 280, 6.5, "14:00", "20:30"),
        ("TK206", "IST", "CDG", 180, 3.5, "15:00", "18:30"),

        ("EK207", "DXB", "SIN", 250, 7.0, "12:00", "19:00"),
        ("SQ208", "SIN", "KUL", 80, 1.0, "21:00", "22:00"),
        ("SQ209", "SIN", "BKK", 120, 2.5, "20:00", "22:30"),
        ("MH210", "KUL", "BKK", 90, 2.0, "09:00", "11:00"),

        ("BA301", "LHR", "JFK", 500, 8.0, "09:00", "17:00"),
        ("AF302", "CDG", "JFK", 450, 8.5, "10:00", "18:30"),
        ("BA303", "LHR", "CDG", 150, 1.5, "08:00", "09:30"),
        ("AF304", "CDG", "LHR", 140, 1.5, "12:00", "13:30"),

        ("PK401", "KHI", "IST", 350, 5.5, "09:00", "14:30"),
        ("EK402", "DXB", "BKK", 230, 6.0, "11:00", "17:00"),
        ("QR403", "DOH", "SIN", 270, 7.5, "10:00", "17:30")
    ]

    for details in flights:

        flight = Flight(*details)

        graph.add_flight(flight)

    return graph


def save_network_graph(graph, filepath=None):
    """Persist airports and flights to JSON."""
    target = filepath or DEFAULT_NETWORK_FILE
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as file:
        json.dump(graph.to_dict(), file, indent=4)


def load_network_graph(filepath=None):
    """Load persisted network graph from JSON, or seed from sample data."""
    target = filepath or DEFAULT_NETWORK_FILE
    if not os.path.exists(target):
        graph = create_sample_graph()
        save_network_graph(graph, target)
        return graph

    try:
        with open(target, "r", encoding="utf-8") as file:
            data = json.load(file)
        graph = Graph.from_dict(data)
        updated = False
        for code, details in graph.airports.items():
            if code in CORE_AIRPORT_COORDS and (
                details.get("lat", 0.0) == 0.0 and details.get("lon", 0.0) == 0.0
            ):
                lat, lon = CORE_AIRPORT_COORDS[code]
                details["lat"] = lat
                details["lon"] = lon
                updated = True
        if updated:
            save_network_graph(graph, target)
        return graph
    except (json.JSONDecodeError, OSError, KeyError, TypeError, ValueError):
        graph = create_sample_graph()
        save_network_graph(graph, target)
        return graph


def reset_network_graph(filepath=None):
    """Restore network data to the default sample airports and flights."""
    graph = create_sample_graph()
    save_network_graph(graph, filepath)
    return graph
