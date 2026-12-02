
import json
import os

from algorithms.dijkstra import dijkstra


SEAT_LETTERS = ["A", "B", "C", "D", "E", "F"]


class BookingManager:

    def __init__(self, storage_file=None):
        self.bookings = {}
        self.occupied_seats = {}
        self.next_booking_number = 1
        self.seat_capacity = 180

        if storage_file is None:
            storage_file = os.path.join(
                os.path.dirname(__file__),
                "..",
                "database",
                "bookings.json"
            )

        self.storage_file = os.path.abspath(storage_file)
        os.makedirs(os.path.dirname(self.storage_file), exist_ok=True)

        # Load previously saved bookings
        self.load_bookings()

    # Save bookings permanently in JSON file
    def save_bookings(self):

        data = {
            "bookings": self.bookings,
            "next_booking_number": self.next_booking_number
        }

        with open(self.storage_file, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        print("Booking data saved successfully!")

    def _parse_booking_seat_labels(self, booking, flight_no):
        """Extract list of seat labels for a flight from a booking record."""
        assignments = booking.get("seat_assignments", {})
        if flight_no in assignments and isinstance(assignments[flight_no], list):
            return [str(s).strip().upper() for s in assignments[flight_no] if str(s).strip()]

        raw = booking.get("seats", {}).get(flight_no, "")
        if isinstance(raw, list):
            return [str(s).strip().upper() for s in raw if str(s).strip()]
        return [s.strip().upper() for s in str(raw).split(",") if s.strip()]

    # Load bookings from JSON file
    def load_bookings(self):

        if not os.path.exists(self.storage_file):
            self.save_bookings()
            return

        try:
            with open(self.storage_file, "r", encoding="utf-8") as file:
                data = json.load(file)

            self.bookings = data.get("bookings", {})
            self.next_booking_number = data.get("next_booking_number", 1)
            self.occupied_seats = {}

            # Restore seats of confirmed bookings
            for booking in self.bookings.values():

                if booking.get("status") == "CONFIRMED":

                    for flight_no in booking.get("seats", {}):

                        if flight_no not in self.occupied_seats:
                            self.occupied_seats[flight_no] = set()

                        for seat in self._parse_booking_seat_labels(booking, flight_no):
                            seat_number = self.seat_number_from_label(seat)
                            self.occupied_seats[flight_no].add(seat_number)

            print("Previous bookings loaded successfully!")

        except (json.JSONDecodeError, OSError, KeyError, TypeError, ValueError):

            print("Warning: Could not load booking data.")

            self.bookings = {}
            self.occupied_seats = {}
            self.next_booking_number = 1

    # Convert seat label into seat number
    def seat_number_from_label(self, seat):

        seat = str(seat).strip().upper()
        if len(seat) < 2 or seat[-1] not in SEAT_LETTERS:
            raise ValueError(f"Invalid seat label: {seat}")

        row = int(seat[:-1])
        letter = seat[-1]
        seat_number = ((row - 1) * 6) + SEAT_LETTERS.index(letter) + 1

        if not (1 <= seat_number <= self.seat_capacity):
            raise ValueError(f"Seat out of range: {seat}")

        return seat_number

    # Convert seat number into seat label
    def seat_label(self, seat_number):

        row = ((seat_number - 1) // 6) + 1
        letter = SEAT_LETTERS[(seat_number - 1) % 6]

        return str(row) + letter

    def get_occupied_seat_labels(self, flight_no):
        """Return a set of occupied seat labels (e.g. {'1A', '1B'}) for a flight."""
        occupied = self.occupied_seats.get(flight_no, set())
        return {self.seat_label(num) for num in occupied}

    def get_available_seat_count(self, flight_no):
        """Return remaining available seats on a flight."""
        occupied = len(self.occupied_seats.get(flight_no, set()))
        return max(0, self.seat_capacity - occupied)

    def is_flight_available(self, flight_no, passengers=1):
        """Check whether a flight has at least `passengers` available seats."""
        return self.get_available_seat_count(flight_no) >= max(1, int(passengers))

    # Find the next available seat on a flight
    def find_available_seat(self, flight_no):

        seats = self.find_available_seats(flight_no, count=1)
        return seats[0] if seats else None

    def find_available_seats(self, flight_no, count=1):
        """Return a list of `count` available seat numbers, or None if insufficient."""
        if flight_no not in self.occupied_seats:
            self.occupied_seats[flight_no] = set()

        selected = []
        for number in range(1, self.seat_capacity + 1):
            if number not in self.occupied_seats[flight_no]:
                selected.append(number)
                if len(selected) == count:
                    return selected
        return None

    def create_booking_from_route(
        self,
        flights,
        name,
        phone,
        email,
        source,
        destination,
        passengers=1,
        chosen_seats=None,
        discount_amount=0.0,
        total_duration=None,
    ):
        """
        Validate, reserve seats, and persist a booking for an explicit list of flights.

        chosen_seats may map flight_no -> list[str] (or comma-separated/single str).
        discount_amount is the per-passenger promotional discount on the route.
        """
        name = (name or "").strip()
        phone = (phone or "").strip()
        email = (email or "").strip()

        if not name or not phone:
            raise ValueError("Passenger name and phone number are required.")

        passengers = int(passengers)
        if passengers < 1:
            raise ValueError("Passenger count must be at least 1.")

        if not flights:
            raise ValueError("At least one flight is required for booking.")

        chosen_seats = chosen_seats or {}
        assigned_numbers = {}

        for flight in flights:
            flight_no = flight.flight_no
            if flight_no not in self.occupied_seats:
                self.occupied_seats[flight_no] = set()

            if flight_no in chosen_seats and chosen_seats[flight_no]:
                raw_selection = chosen_seats[flight_no]
                if isinstance(raw_selection, str):
                    labels = [s.strip().upper() for s in raw_selection.split(",") if s.strip()]
                else:
                    labels = [str(s).strip().upper() for s in raw_selection if str(s).strip()]

                if len(labels) != passengers:
                    raise ValueError(
                        f"Select exactly {passengers} seat(s) for flight {flight_no}."
                    )

                nums = []
                for label in labels:
                    seat_num = self.seat_number_from_label(label)
                    if seat_num in self.occupied_seats[flight_no]:
                        raise ValueError(
                            f"Seat {label} on flight {flight_no} is already occupied."
                        )
                    if seat_num in nums:
                        raise ValueError(
                            f"Duplicate seat {label} selected for flight {flight_no}."
                        )
                    nums.append(seat_num)

                assigned_numbers[flight_no] = nums
            else:
                seat_nums = self.find_available_seats(flight_no, count=passengers)
                if seat_nums is None:
                    raise ValueError(
                        f"Only {self.get_available_seat_count(flight_no)} seat(s) "
                        f"available on flight {flight_no}."
                    )
                assigned_numbers[flight_no] = seat_nums

        booking_id = "SR" + str(self.next_booking_number).zfill(4)

        assigned_seats = {}
        seat_assignments = {}

        for flight in flights:
            flight_no = flight.flight_no
            seat_nums = assigned_numbers[flight_no]
            for seat_num in seat_nums:
                self.occupied_seats[flight_no].add(seat_num)
            labels = [self.seat_label(n) for n in seat_nums]
            seat_assignments[flight_no] = labels
            assigned_seats[flight_no] = ", ".join(labels)

        flight_details = [
            {
                "flight_no": flight.flight_no,
                "source": flight.source,
                "destination": flight.destination,
                "price": flight.price,
                "duration": flight.duration,
                "departure": flight.departure,
                "arrival": flight.arrival,
            }
            for flight in flights
        ]

        unit_price = sum(flight.price for flight in flights)
        original_total = unit_price * passengers
        total_discount = float(discount_amount) * passengers
        final_total = max(0, original_total - total_discount)
        if isinstance(final_total, float) and final_total.is_integer():
            final_total = int(final_total)
        if isinstance(total_discount, float) and total_discount.is_integer():
            total_discount = int(total_discount)

        computed_duration = (
            total_duration
            if total_duration is not None
            else round(sum(flight.duration for flight in flights), 2)
        )

        booking = {
            "booking_id": booking_id,
            "name": name,
            "phone": phone,
            "email": email,
            "source": source,
            "destination": destination,
            "passengers": passengers,
            "flights": flight_details,
            "seats": assigned_seats,
            "seat_assignments": seat_assignments,
            "original_price": original_total,
            "discount_amount": total_discount,
            "total_price": final_total,
            "total_duration": computed_duration,
            "status": "CONFIRMED",
        }

        self.bookings[booking_id] = booking
        self.next_booking_number += 1

        try:
            self.save_bookings()
        except OSError:
            del self.bookings[booking_id]
            for flight_no, seat_nums in assigned_numbers.items():
                for seat_num in seat_nums:
                    self.occupied_seats[flight_no].discard(seat_num)
            self.next_booking_number -= 1
            raise

        return booking

    def cancel_booking_by_id(self, booking_id):
        """Cancel a confirmed booking and release all reserved seats."""
        booking_id = booking_id.strip().upper()
        booking = self.bookings.get(booking_id)

        if booking is None:
            return False, "Booking not found."

        if booking["status"] == "CANCELLED":
            return False, "This booking is already cancelled."

        for flight_no in booking.get("seats", {}):
            if flight_no in self.occupied_seats:
                for seat in self._parse_booking_seat_labels(booking, flight_no):
                    seat_number = self.seat_number_from_label(seat)
                    self.occupied_seats[flight_no].discard(seat_number)

        booking["status"] = "CANCELLED"
        self.save_bookings()
        return True, f"Booking {booking_id} cancelled successfully."

    # Display booking details
    def display_booking(self, booking):

        print("\n================================")
        print("         BOOKING DETAILS")
        print("================================")

        print("Booking ID:", booking["booking_id"])
        print("Passenger:", booking["name"])
        print("Passengers:", booking.get("passengers", 1))
        print("Phone:", booking["phone"])
        print("Email:", booking["email"])
        print("Source:", booking["source"])
        print("Destination:", booking["destination"])
        print("Status:", booking["status"])

        print("\nFlight Itinerary:")

        for flight in booking["flights"]:

            flight_no = flight["flight_no"]
            seat = booking["seats"][flight_no]

            print("--------------------------------")
            print("Flight:", flight_no)
            print("From:", flight["source"])
            print("To:", flight["destination"])
            print("Seat(s):", seat)
            print("Price: $", flight["price"])
            print("Duration:", flight["duration"], "hours")

        print("--------------------------------")
        if booking.get("discount_amount", 0) > 0:
            print("Original Price: $", booking.get("original_price", booking["total_price"]))
            print("Discount Applied: $", booking["discount_amount"])
        print("Total Price: $", booking["total_price"])
        print("Total Duration:", booking["total_duration"], "hours")
        print("================================")

    # Create a new flight booking
    def create_booking(self, graph):

        print("\n========== NEW FLIGHT BOOKING ==========")

        source = input("Enter source airport: ").strip().upper()
        destination = input("Enter destination airport: ").strip().upper()

        if source not in graph.airports:
            print("Invalid source airport!")
            return

        if destination not in graph.airports:
            print("Invalid destination airport!")
            return

        if source == destination:
            print("Source and destination cannot be the same!")
            return

        try:
            passengers = int(input("Number of passengers [1]: ").strip() or "1")
            if passengers < 1:
                raise ValueError
        except ValueError:
            print("Invalid passenger count!")
            return

        print("\nSelect Route Preference:")
        print("1. Cheapest Route")
        print("2. Fastest Route")
        print("3. Minimum Stops")

        choice = input("Enter choice: ").strip()

        criteria_options = {
            "1": "cheapest",
            "2": "fastest",
            "3": "stops"
        }

        if choice not in criteria_options:
            print("Invalid route preference!")
            return

        criteria = criteria_options[choice]

        # Find the best route with seat capacity check
        result = dijkstra(
            graph,
            source,
            destination,
            criteria,
            booking_manager=self,
            passengers=passengers,
        )

        if result is None:
            print("No available route found with sufficient seats!")
            return

        print("\n========== AVAILABLE ITINERARY ==========")

        for flight in result["flights"]:
            flight.display()
            print("Available seats:", self.get_available_seat_count(flight.flight_no))

        print("Total Price (per passenger): $", result["total_cost"])
        print("Total Price (all passengers): $", result["total_cost"] * passengers)
        print("Total Duration:", result["total_duration"], "hours")
        print("Total Stops:", result["total_stops"])

        confirm = input(
            "\nContinue with this booking? (y/n): "
        ).strip().lower()

        if confirm != "y":
            print("Booking cancelled by passenger.")
            return

        # Collect passenger information
        print("\n========== PASSENGER INFORMATION ==========")

        name = input("Passenger Name: ").strip()
        phone = input("Phone Number: ").strip()
        email = input("Email Address: ").strip()

        try:
            booking = self.create_booking_from_route(
                result["flights"],
                name=name,
                phone=phone,
                email=email,
                source=source,
                destination=destination,
                passengers=passengers,
                total_duration=result["total_duration"],
            )
        except ValueError as error:
            print(str(error))
            return

        print("\nBooking successful!")
        self.display_booking(booking)

    # Search for a booking
    def search_booking(self):

        print("\n========== SEARCH BOOKING ==========")

        booking_id = input("Enter Booking ID: ").strip().upper()

        booking = self.bookings.get(booking_id)

        if booking is None:
            print("Booking not found!")

        else:
            self.display_booking(booking)

    # Display all bookings
    def display_all_bookings(self):

        print("\n========== ALL BOOKINGS ==========")

        if not self.bookings:
            print("No bookings available!")
            return

        for booking in self.bookings.values():

            print("--------------------------------")
            print("Booking ID:", booking["booking_id"])
            print("Passenger:", booking["name"])
            print(
                "Route:",
                booking["source"],
                "to",
                booking["destination"]
            )
            print("Total Price: $", booking["total_price"])
            print("Status:", booking["status"])

    # Cancel an existing booking
    def cancel_booking(self):

        print("\n========== CANCEL BOOKING ==========")

        booking_id = input("Enter Booking ID: ").strip().upper()

        booking = self.bookings.get(booking_id)

        if booking is None:
            print("Booking not found!")
            return

        if booking["status"] == "CANCELLED":
            print("This booking is already cancelled!")
            return

        confirm = input(
            "Are you sure you want to cancel? (y/n): "
        ).strip().lower()

        if confirm != "y":
            print("Cancellation stopped.")
            return

        # Release reserved seats and save
        _, message = self.cancel_booking_by_id(booking_id)
        print(message)
        print("Booking ID:", booking_id)


# Booking management menu
def booking_menu(graph, manager):

    while True:

        print("\n================================")
        print("       BOOKING MANAGEMENT")
        print("================================")

        print("1. Create New Booking")
        print("2. Search Booking")
        print("3. Display All Bookings")
        print("4. Cancel Booking")
        print("5. Return to Main Menu")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            manager.create_booking(graph)

        elif choice == "2":
            manager.search_booking()

        elif choice == "3":
            manager.display_all_bookings()

        elif choice == "4":
            manager.cancel_booking()

        elif choice == "5":
            break

        else:
            print("Invalid choice! Try again.")
