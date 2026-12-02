
class AVLNode:

    def __init__(self, flight):
        self.flight = flight
        self.left = None
        self.right = None
        self.height = 1


class AVLTree:

    def __init__(self):
        self.root = None

    # Get height of a node
    def get_height(self, node):

        if node is None:
            return 0

        return node.height

    # Calculate balance factor
    def get_balance(self, node):

        if node is None:
            return 0

        return (
            self.get_height(node.left)
            - self.get_height(node.right)
        )

    # Update node height
    def update_height(self, node):

        node.height = 1 + max(
            self.get_height(node.left),
            self.get_height(node.right)
        )

    # Right rotation
    def right_rotate(self, y):

        x = y.left
        temporary = x.right

        x.right = y
        y.left = temporary

        self.update_height(y)
        self.update_height(x)

        return x

    # Left rotation
    def left_rotate(self, x):

        y = x.right
        temporary = y.left

        y.left = x
        x.right = temporary

        self.update_height(x)
        self.update_height(y)

        return y

    # Insert a flight
    def insert(self, flight):

        self.root = self._insert(self.root, flight)

    def _insert(self, node, flight):

        if node is None:
            return AVLNode(flight)

        if flight.flight_no < node.flight.flight_no:

            node.left = self._insert(node.left, flight)

        elif flight.flight_no > node.flight.flight_no:

            node.right = self._insert(node.right, flight)

        else:
            print("Flight already exists!")
            return node

        self.update_height(node)

        balance = self.get_balance(node)

        # Left Left case
        if balance > 1 and flight.flight_no < node.left.flight.flight_no:
            return self.right_rotate(node)

        # Right Right case
        if balance < -1 and flight.flight_no > node.right.flight.flight_no:
            return self.left_rotate(node)

        # Left Right case
        if balance > 1 and flight.flight_no > node.left.flight.flight_no:

            node.left = self.left_rotate(node.left)

            return self.right_rotate(node)

        # Right Left case
        if balance < -1 and flight.flight_no < node.right.flight.flight_no:

            node.right = self.right_rotate(node.right)

            return self.left_rotate(node)

        return node

    # Search for a flight
    def search(self, flight_no):

        current = self.root

        while current is not None:

            if flight_no == current.flight.flight_no:
                return current.flight

            elif flight_no < current.flight.flight_no:
                current = current.left

            else:
                current = current.right

        return None

    # Find the smallest node
    def get_minimum_node(self, node):

        current = node

        while current.left is not None:
            current = current.left

        return current

    # Delete a flight
    def delete(self, flight_no):

        self.root, deleted = self._delete(
            self.root, flight_no
        )

        return deleted

    def _delete(self, node, flight_no):

        if node is None:
            return node, False

        deleted = False

        if flight_no < node.flight.flight_no:

            node.left, deleted = self._delete(
                node.left, flight_no
            )

        elif flight_no > node.flight.flight_no:

            node.right, deleted = self._delete(
                node.right, flight_no
            )

        else:

            deleted = True

            # No left child
            if node.left is None:
                return node.right, True

            # No right child
            elif node.right is None:
                return node.left, True

            # Two children
            successor = self.get_minimum_node(node.right)

            node.flight = successor.flight

            node.right, _ = self._delete(
                node.right, successor.flight.flight_no
            )

        if node is None:
            return node, deleted

        self.update_height(node)

        balance = self.get_balance(node)

        # Left Left case
        if balance > 1 and self.get_balance(node.left) >= 0:
            return self.right_rotate(node), deleted

        # Left Right case
        if balance > 1 and self.get_balance(node.left) < 0:

            node.left = self.left_rotate(node.left)

            return self.right_rotate(node), deleted

        # Right Right case
        if balance < -1 and self.get_balance(node.right) <= 0:
            return self.left_rotate(node), deleted

        # Right Left case
        if balance < -1 and self.get_balance(node.right) > 0:

            node.right = self.right_rotate(node.right)

            return self.left_rotate(node), deleted

        return node, deleted

    # Update an existing flight
    def update(self, flight_no, updated_flight):

        existing = self.search(flight_no)

        if existing is None:
            return False

        if updated_flight.flight_no != flight_no:
            if self.search(updated_flight.flight_no) is not None:
                return False

            self.delete(flight_no)
            self.insert(updated_flight)

        else:
            self._replace_flight(self.root, flight_no, updated_flight)

        return True

    def _replace_flight(self, node, flight_no, updated_flight):

        if node is None:
            return

        if flight_no < node.flight.flight_no:
            self._replace_flight(node.left, flight_no, updated_flight)

        elif flight_no > node.flight.flight_no:
            self._replace_flight(node.right, flight_no, updated_flight)

        else:
            node.flight = updated_flight

    # Get flights in sorted order
    def get_all_flights(self):

        flights = []

        self._inorder(self.root, flights)

        return flights

    def _inorder(self, node, flights):

        if node is not None:

            self._inorder(node.left, flights)

            flights.append(node.flight)

            self._inorder(node.right, flights)

    # Display all flights
    def display(self):

        flights = self.get_all_flights()

        if not flights:
            print("No flights available!")
            return

        print("\n========== FLIGHTS IN AVL TREE ==========")

        for flight in flights:
            flight.display()
