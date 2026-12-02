
class Flight:
    def __init__(self, flight_no, source, destination,
                 price, duration, departure, arrival):

        self.flight_no = flight_no
        self.source = source
        self.destination = destination
        self.price = price
        self.duration = duration
        self.departure = departure
        self.arrival = arrival

    def to_dict(self):
        return {
            "flight_no": self.flight_no,
            "source": self.source,
            "destination": self.destination,
            "price": self.price,
            "duration": self.duration,
            "departure": self.departure,
            "arrival": self.arrival,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["flight_no"],
            data["source"],
            data["destination"],
            float(data["price"]),
            float(data["duration"]),
            data["departure"],
            data["arrival"],
        )

    def display(self):
        print("--------------------------------")
        print("Flight Number:", self.flight_no)
        print("From:", self.source)
        print("To:", self.destination)
        print("Price: $", self.price)
        print("Duration:", self.duration, "hours")
        print("Departure:", self.departure)
        print("Arrival:", self.arrival)
        print("--------------------------------")


class Graph:

    def __init__(self):
        # Adjacency list
        self.graph = {}

        # Airport information
        self.airports = {}

    def add_airport(self, code, name, country, lat=None, lon=None):

        if code in self.airports:
            print("Airport already exists!")
            return False

        self.airports[code] = {
            "name": name,
            "country": country,
            "lat": float(lat) if lat is not None else 0.0,
            "lon": float(lon) if lon is not None else 0.0,
        }

        self.graph[code] = {}
        return True

    def update_airport(self, code, name, country, lat=None, lon=None):

        if code not in self.airports:
            return False

        existing = self.airports[code]
        self.airports[code] = {
            "name": name,
            "country": country,
            "lat": float(lat) if lat is not None else existing.get("lat", 0.0),
            "lon": float(lon) if lon is not None else existing.get("lon", 0.0),
        }
        return True

    def delete_airport(self, code):

        if code not in self.airports:
            return False

        del self.airports[code]
        self.graph.pop(code, None)

        for source in list(self.graph.keys()):
            if code in self.graph[source]:
                del self.graph[source][code]

        return True

    def add_flight(self, flight):

        if flight.source not in self.graph:
            print("Source airport does not exist!")
            return False

        if flight.destination not in self.graph:
            print("Destination airport does not exist!")
            return False

        if flight.price < 0 or flight.duration <= 0:
            print("Invalid flight information!")
            return False

        if flight.destination not in self.graph[flight.source]:
            self.graph[flight.source][flight.destination] = []

        self.graph[flight.source][flight.destination].append(flight)
        return True

    def get_all_flights(self):

        flights = []
        for airport in self.graph:
            for destination in self.graph[airport]:
                flights.extend(self.graph[airport][destination])
        return flights

    def to_dict(self):
        return {
            "airports": [
                {
                    "code": code,
                    "name": details["name"],
                    "country": details["country"],
                    "lat": details.get("lat", 0.0),
                    "lon": details.get("lon", 0.0),
                }
                for code, details in sorted(self.airports.items())
            ],
            "flights": [
                flight.to_dict()
                for flight in self.get_all_flights()
            ],
        }

    @classmethod
    def from_dict(cls, data):
        graph = cls()
        for airport in data.get("airports", []):
            graph.add_airport(
                airport["code"],
                airport["name"],
                airport["country"],
                lat=airport.get("lat"),
                lon=airport.get("lon"),
            )
        for flight_data in data.get("flights", []):
            graph.add_flight(Flight.from_dict(flight_data))
        return graph

    def get_flights(self, airport):

        if airport not in self.graph:
            return []

        flights = []

        for destination in self.graph[airport]:
            for flight in self.graph[airport][destination]:
                flights.append(flight)

        return flights

    def display_airports(self):

        print("\n========== AIRPORTS ==========")

        for code, details in self.airports.items():
            print(code, "-", details["name"], "-", details["country"])

    def display_flights(self):

        print("\n========== ALL FLIGHTS ==========")

        for airport in self.graph:

            for destination in self.graph[airport]:

                for flight in self.graph[airport][destination]:
                    flight.display()

    def display_connections(self):

        print("\n========== AIRPORT CONNECTIONS ==========")

        for airport in self.graph:

            print(airport, "->", end=" ")

            for destination in self.graph[airport]:
                print(destination, end=" ")

            print()
