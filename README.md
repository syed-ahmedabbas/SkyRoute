<<<<<<< HEAD
# SkyRoute — Airline Flight Route Optimizer (Horizon Edition)

SkyRoute is a Python-based **Airline Flight Route Optimization & Booking System** built around core **Data Structures and Algorithms (DSA)**. It models airports and flight connections as a weighted directed multigraph and provides both a modern desktop GUI (`customtkinter` + `matplotlib`) and an interactive CLI to search optimal routes, explore alternative itineraries, calculate promotional fares, manage flight records, and handle passenger bookings.

---

## Table of Contents

- [Features](#features)
- [Project Architecture](#project-architecture)
- [Data Structures & Algorithms](#data-structures--algorithms)
- [Sample Network Dataset](#sample-network-dataset)
- [Getting Started](#getting-started)
- [Running Tests](#running-tests)
- [Known Notes](#known-notes)

---

## Features

### 1. Best Route Search (Dijkstra's Algorithm)
- Finds the optimal path between a source and destination airport using a custom `MinHeap` priority queue.
- Supports four optimization criteria:
  - **Cheapest Route**: minimizes total ticket price (`flight.price`).
  - **Fastest Route**: minimizes total flight + layover duration.
  - **Minimum Stops**: minimizes the number of flight legs (`weight = 1` per flight).
  - **Balanced (Price + Speed)**: weighted normalized score controlled by `price_weight` (`0.0` to `1.0`).
- Supports **multi-criteria filters** (`max_stops`, `max_budget`, `excluded_airports`), **schedule & layover enforcement** (`min_layover_hours`, `allow_overnight`), and **seat capacity checks** (`booking_manager`, `passengers`).

### 2. Alternative Route Discovery (Yen's K-Shortest Paths)
- Computes up to *K* distinct, ranked alternative routes between two airports across all four criteria (`cheapest`, `fastest`, `stops`, `balanced`) with full filter, schedule, and seat-availability support.
- Uses root/spur path decomposition with banned nodes/edges and a custom `MinHeap` candidate pool to prevent cycles and duplicate itineraries.

### 3. Promotional Fares & Negative-Cycle Detection (Bellman-Ford Algorithm)
- Evaluates promotional flight discounts stored in `database/discounts.json` (seeded with `PK101`: `$320`) where adjusted edge weights (`price - discount`) can become negative.
- Supports adding, updating, and removing promotions directly in the GUI, detects negative-weight cycles safely, and allows booking the discounted route directly.

### 4. Flight & Airport Management (AVL Tree + Graph Synchronization + JSON Persistence)
- Indexes all `Flight` objects in a self-balancing `AVLTree` keyed by `flight_no` for $O(\log F)$ search, insertion, deletion, and updates, plus sorted in-order listing.
- Supports **Airport Management** (add/delete airports with automatic cleanup of connected flights) and resetting to the default sample dataset.
- Automatically synchronizes changes back to the `Graph` adjacency structure and persists network data to `database/network_data.json`.

### 5. Booking Management, Multi-Passenger & Visual Cabin Seat Map
- Supports **direct booking** from **Find Flights**, **Alternative Routes**, and **Promotional Fares** (`BookRouteDialog`), as well as creating bookings from the **Bookings** page.
- Includes an interactive **30 × 6 Cabin Seat Map** (`SeatMapDialog`, rows `1–30`, seats `A–F`) for manual seat selection or automatic seat assignment, supporting **multi-passenger** bookings (`1–9` passengers).
- Automatically checks available seats during route search, skips full flights, releases seats upon cancellation, and persists records to `database/bookings.json`.

### 6. Interactive GUI, Light/Dark Theme & GPS Route Network
- Built with `customtkinter` and `tkintermapview` (`gui/app.py`, `gui/theme.py`, `gui/map_view.py`, `gui/dialogs.py`) featuring a **Light/Dark Mode** theme switcher and 7 views:
  - **Dashboard**: 4-card KPI strip, Hub Connectivity & Network Insights from the Graph, and Recent Bookings feed with instant Boarding Pass access.
  - **Find Flights**: Dijkstra route search with `⇄` Origin/Destination swap, collapsible Advanced Filters & Weights drawer, boarding-strip cards, and direct booking.
  - **Alternative Routes**: Yen's K-shortest paths UI with boarding-strip comparison cards and direct booking per option.
  - **Promotional Fares**: Bellman-Ford discounted fare UI with live promotion manager and discounted booking.
  - **Flight Management**: Tabbed view for **Flights (AVL Tree)** (instant lookup + sortable columns) and **Airports (GPS Network)** (`lat`/`lon` coordinates persisted to `database/network_data.json`).
  - **Bookings**: multi-passenger reservations, interactive 30×6 fuselage cabin seat map, digital **Boarding Pass / E-Ticket** modal with `.txt` export, and cancellation.
  - **Route Network**: real GPS map (`TkinterMapView` with CartoDB Positron/Dark Matter tiles and offline canvas fallback), great-circle geodesic flight arcs, interactive airport markers, and `Fit Route` / `World View` controls.

---

## Project Architecture

```text
DSA PROJECT/
├── gui_main.py                  # GUI application entry point
├── main.py                      # CLI application entry point
├── requirements.txt             # Python GUI dependencies (customtkinter, matplotlib)
├── project.py                   # Reserved placeholder file
├── algorithms/
│   ├── dijkstra.py              # Shortest path (cheapest, fastest, stops, balanced, filters, schedule)
│   ├── bellman_ford.py          # Discounted shortest path & negative-cycle detection
│   ├── yen_algorithm.py         # Yen's K-shortest loopless paths (with filters & schedule)
│   └── routing_utils.py         # Shared time/layover, scaling, filtering & summary helpers
├── data_structures/
│   ├── graph.py                 # Flight model & directed multigraph (airport/flight CRUD + JSON)
│   ├── min_heap.py              # Custom binary Min-Heap priority queue
│   └── avl_tree.py              # Self-balancing AVL Tree (insert, delete, update, search, inorder)
├── modules/
│   ├── flight_search.py         # CLI wrapper for Dijkstra route search
│   ├── alternative_routes.py    # CLI wrapper for Yen's K-shortest routes
│   ├── flight_management.py     # AVL Tree <-> Graph synchronization & CLI flight/airport CRUD
│   ├── booking_management.py    # BookingManager, multi-passenger seat allocation & JSON persistence
│   └── discount.py              # Promotional flight discount persistence & management
├── database/
│   ├── sample_data.py           # Preloaded 12-airport / 25-flight dataset & network JSON loader/saver
│   ├── network_data.json        # Persisted airports & flights (generated on first run)
│   ├── discounts.json           # Persisted promotional discounts (when customized)
│   └── bookings.json            # Persistent JSON store for passenger bookings
├── gui/
│   ├── app.py                   # CustomTkinter desktop GUI (7 views + live Light/Dark theme switcher)
│   ├── theme.py                 # Centralized Light/Dark color tokens and typography
│   ├── map_view.py              # Interactive GPS Route Network map (TkinterMapView + great-circle arcs)
│   └── dialogs.py               # Cabin SeatMapDialog, BookRouteDialog & BoardingPassDialog (.txt export)
├── utils/
│   └── __init__.py              # Reserved utilities package
└── tests/
    ├── test_min_heap.py         # MinHeap unit tests
    ├── test_avl_tree.py         # AVLTree insertion, search, delete, update, balance & rotation tests
    ├── test_graph.py            # Graph airport/flight CRUD, validation & serialization tests
    ├── test_dijkstra.py         # Dijkstra tests across criteria and edge cases
    ├── test_bellman_ford.py     # Bellman-Ford discount & negative-cycle tests
    ├── test_yen_algorithm.py    # Yen's K-shortest path ranking & uniqueness tests
    └── test_features.py         # Schedule/layover, filters, seat map, capacity & persistence tests
```

---

## Data Structures & Algorithms

| Component | File | Purpose | Time Complexity |
| :--- | :--- | :--- | :--- |
| **Directed Multigraph** | `data_structures/graph.py` | Stores airports (`dict`) and outgoing flights (`graph[src][dst] -> list[Flight]`) | Add airport/flight: $O(1)$ |
| **Min-Heap** | `data_structures/min_heap.py` | Custom priority queue powering Dijkstra and Yen's candidate selection | `insert` / `extract_min`: $O(\log N)$, `build_heap`: $O(N)$ |
| **AVL Tree** | `data_structures/avl_tree.py` | Self-balancing BST keyed by `flight_no` with LL, RR, LR, RL rotations | `search` / `insert` / `delete` / `update`: $O(\log F)$ |
| **Dijkstra's Algorithm** | `algorithms/dijkstra.py` | Optimal path for non-negative weights (`price`, `duration`, `stops`) | $O((V + E) \log E)$ |
| **Bellman-Ford Algorithm** | `algorithms/bellman_ford.py` | Shortest path supporting negative edge weights from promotional credits | $O(V \cdot E)$ |
| **Yen's Algorithm** | `algorithms/yen_algorithm.py` | Top-$K$ distinct routes via iterative spur deviations over Dijkstra | $O(K \cdot V \cdot (V + E) \log E)$ |

> Note: $V$ = number of airports, $E$ = number of flight edges, $F$ = flights in the AVL tree.

---

## Sample Network Dataset

`database/sample_data.py` initializes **12 international airports** and **25 scheduled flights**:

- **Airports**: `LHE` (Lahore), `ISB` (Islamabad), `KHI` (Karachi), `DXB` (Dubai), `DOH` (Doha), `IST` (Istanbul), `LHR` (London), `CDG` (Paris), `JFK` (New York), `SIN` (Singapore), `KUL` (Kuala Lumpur), `BKK` (Bangkok).
- **Example Route (`LHE` → `JFK`)**:
  - Cheapest (Dijkstra): `LHE → DOH (PK102) → CDG (QR205) → JFK (AF302)` — **$980**, `19.0` hours, `2` stops.
  - Fastest (Dijkstra): **18.0** hours (`$1030`, `2` stops).
  - Promotional (Bellman-Ford with `PK101` `$320` discount): `LHE → DXB (PK101) → CDG (EK204) → JFK (AF302)` — **$750** adjusted fare (`$1070` original).

---

## Getting Started

### Prerequisites
- **Python 3.10+** (tested on Python 3.12 and 3.14)
- Dependencies for the GUI (`main.py` CLI uses only the Python standard library):
  ```bash
  pip install -r requirements.txt
  ```

### Run the Desktop GUI
```bash
python gui_main.py
```

### Run the Command-Line Interface (CLI)
```bash
python main.py
```

---

## Running Tests

The test scripts import packages from the project root, so run them as Python modules from the project root directory:

```bash
python -m tests.test_min_heap
python -m tests.test_avl_tree
python -m tests.test_graph
python -m tests.test_dijkstra
python -m tests.test_bellman_ford
python -m tests.test_yen_algorithm
python -m tests.test_features
```

---

## Known Notes

- Airport coordinates for the 12 core hubs in **Route Network** use a curated geographic layout, while any newly added airports are placed dynamically along a surrounding ring.
- `project.py` remains an empty placeholder file.
=======
# SkyRoute
>>>>>>> 96c6a8988107b7c147d9e282742b46446f6c2f66
