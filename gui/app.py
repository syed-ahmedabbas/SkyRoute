"""SkyRoute Airline Dispatch & Route Optimizer Desktop Application."""

import customtkinter as ctk
from tkinter import messagebox

from algorithms.bellman_ford import bellman_ford
from algorithms.dijkstra import dijkstra
from algorithms.routing_utils import build_route_summary
from algorithms.yen_algorithm import yen_k_shortest_paths
from data_structures.graph import Flight
from database.sample_data import reset_network_graph, save_network_graph
from gui.dialogs import BoardingPassDialog, BookRouteDialog, SeatMapDialog
from gui.map_view import RouteMapWidget
from gui.theme import FONTS, get_theme
from modules.discount import (
    get_promotional_discounts,
    remove_promotional_discount,
    set_promotional_discount,
)
from modules.flight_management import create_flight_tree, synchronize_graph


COUNTRY_DEFAULT_COORDS = {
    "Pakistan": (30.3753, 69.3451),
    "UAE": (24.4539, 54.3773),
    "Qatar": (25.2854, 51.5310),
    "Turkey": (39.9334, 32.8597),
    "UK": (51.5072, -0.1276),
    "France": (48.8566, 2.3522),
    "USA": (39.8283, -98.5795),
    "Germany": (50.1109, 8.6821),
    "Singapore": (1.3521, 103.8198),
    "Malaysia": (3.1390, 101.6869),
    "Thailand": (13.7563, 100.5018),
}


class SkyRouteApp(ctk.CTk):

    def __init__(self, graph, booking_manager):
        super().__init__()

        self.graph = graph
        self.booking_manager = booking_manager
        self.flight_tree = create_flight_tree(self.graph)

        self.theme_mode = "light"
        self.theme = get_theme(self.theme_mode)
        self.current_page = "dashboard"
        self.nav_buttons = {}
        self.bookings_badge_label = None
        self.map_widget_panel = None
        self.fm_sort_col = "flight_no"
        self.fm_sort_asc = True

        ctk.set_appearance_mode(self.theme_mode)
        ctk.set_default_color_theme("blue")

        self.title("SkyRoute | Airline Route Optimizer")
        self.geometry("1320x820")
        self.minsize(1100, 680)
        self.configure(fg_color=self.theme["background"])

        self._build_shell()
        self.show_dashboard()

    # --------------------------------------------------
    # SHELL & THEME ENGINE
    # --------------------------------------------------

    def _build_shell(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        t = self.theme

        # Sidebar
        self.sidebar = ctk.CTkFrame(
            self,
            width=232,
            corner_radius=0,
            fg_color=t["sidebar"],
            border_width=1,
            border_color=t["border"],
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        brand_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_frame.pack(fill="x", padx=18, pady=(24, 20))

        self.brand_title = ctk.CTkLabel(
            brand_frame,
            text="✈  SkyRoute",
            font=("Segoe UI", 21, "bold"),
            text_color=t["primary"],
        )
        self.brand_title.pack(anchor="w")

        self.brand_sub = ctk.CTkLabel(
            brand_frame,
            text="Dispatch & Route Optimizer",
            font=FONTS["small"],
            text_color=t["muted"],
        )
        self.brand_sub.pack(anchor="w", pady=(2, 0))

        self.nav_container = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.nav_container.pack(fill="x", padx=12)

        nav_items = [
            ("dashboard", "Dashboard", self.show_dashboard),
            ("find_flights", "Find Flights", self.show_find_flights),
            ("alternative_routes", "Alternative Routes", self.show_alternative_routes),
            ("promotional_fares", "Promotional Fares", self.show_promotional_fares),
            ("flight_management", "Flight Management", self.show_flight_management),
            ("bookings", "Bookings", self.show_bookings),
            ("route_network", "Route Network", self.show_route_network),
        ]

        self.nav_buttons = {}
        for key, label, cmd in nav_items:
            row = ctk.CTkFrame(self.nav_container, fg_color="transparent", corner_radius=8)
            row.pack(fill="x", pady=3)

            btn = ctk.CTkButton(
                row,
                text=f"  {label}",
                height=38,
                anchor="w",
                corner_radius=8,
                fg_color="transparent",
                hover_color=t["card_hover"],
                text_color=t["text"],
                font=FONTS["body_bold"],
                command=cmd,
            )
            btn.pack(side="left", fill="x", expand=True)
            self.nav_buttons[key] = (row, btn)

            if key == "bookings":
                self.bookings_badge_label = ctk.CTkLabel(
                    row,
                    text="0",
                    width=26,
                    height=20,
                    corner_radius=10,
                    fg_color=t["primary_soft"],
                    text_color=t["primary"],
                    font=FONTS["micro"],
                )
                self.bookings_badge_label.pack(side="right", padx=(0, 8))

        # Sidebar Footer: Theme Switcher
        self.sidebar_footer = ctk.CTkFrame(
            self.sidebar,
            fg_color=t["card_alt"],
            border_width=1,
            border_color=t["border"],
            corner_radius=10,
        )
        self.sidebar_footer.pack(side="bottom", fill="x", padx=14, pady=18)

        self.theme_label = ctk.CTkLabel(
            self.sidebar_footer,
            text="Dark Mode",
            font=FONTS["small_bold"],
            text_color=t["text"],
        )
        self.theme_label.pack(side="left", padx=12, pady=10)

        self.theme_switch = ctk.CTkSwitch(
            self.sidebar_footer,
            text="",
            width=44,
            progress_color=t["primary"],
            command=self.toggle_theme,
        )
        self.theme_switch.pack(side="right", padx=10, pady=10)

        # Main Area
        self.main_area = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color=t["background"],
        )
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_rowconfigure(1, weight=1)
        self.main_area.grid_columnconfigure(0, weight=1)

        # Top Bar
        self.topbar = ctk.CTkFrame(
            self.main_area,
            height=60,
            corner_radius=0,
            fg_color=t["sidebar"],
            border_width=1,
            border_color=t["border"],
        )
        self.topbar.grid(row=0, column=0, sticky="ew")
        self.topbar.grid_propagate(False)

        self.page_title = ctk.CTkLabel(
            self.topbar,
            text="Dashboard",
            font=FONTS["heading"],
            text_color=t["text"],
        )
        self.page_title.pack(side="left", padx=24, pady=16)

        self.topbar_meta = ctk.CTkLabel(
            self.topbar,
            text="",
            font=FONTS["small"],
            text_color=t["muted"],
        )
        self.topbar_meta.pack(side="right", padx=24, pady=16)

        # Scrollable Content Container (for forms, tables, dashboards)
        self.content = ctk.CTkScrollableFrame(
            self.main_area,
            fg_color=t["background"],
            corner_radius=0,
        )
        self.content.grid(row=1, column=0, sticky="nsew", padx=20, pady=16)

        # Full-Viewport Non-Scrollable Container (for GPS Route Network map)
        self.full_frame = ctk.CTkFrame(
            self.main_area,
            fg_color=t["background"],
            corner_radius=0,
        )

        self._update_sidebar_badges()

    def _update_sidebar_badges(self):
        t = self.theme
        confirmed = sum(
            1
            for b in self.booking_manager.bookings.values()
            if b.get("status") == "CONFIRMED"
        )
        if self.bookings_badge_label is not None:
            self.bookings_badge_label.configure(
                text=str(confirmed),
                fg_color=t["primary_soft"],
                text_color=t["primary"],
            )
        total_airports = len(self.graph.airports)
        total_flights = len(self.flight_tree.get_all_flights())
        self.topbar_meta.configure(
            text=f"{total_airports} Airports  •  {total_flights} Flights",
            text_color=t["muted"],
        )

    def _set_active_nav(self, active_key):
        self.current_page = active_key
        t = self.theme
        for key, (row, btn) in self.nav_buttons.items():
            if key == active_key:
                row.configure(fg_color=t["primary_soft"])
                btn.configure(
                    fg_color="transparent",
                    text_color=t["primary"],
                    hover_color=t["primary_soft"],
                )
            else:
                row.configure(fg_color="transparent")
                btn.configure(
                    fg_color="transparent",
                    text_color=t["text"],
                    hover_color=t["card_hover"],
                )

    def toggle_theme(self):
        self.theme_mode = "dark" if self.theme_switch.get() == 1 else "light"
        self.theme = get_theme(self.theme_mode)
        ctk.set_appearance_mode(self.theme_mode)

        t = self.theme
        self.configure(fg_color=t["background"])
        self.sidebar.configure(fg_color=t["sidebar"], border_color=t["border"])
        self.brand_title.configure(text_color=t["primary"])
        self.brand_sub.configure(text_color=t["muted"])
        self.sidebar_footer.configure(fg_color=t["card_alt"], border_color=t["border"])
        self.theme_label.configure(text_color=t["text"])
        self.theme_switch.configure(progress_color=t["primary"])
        self.main_area.configure(fg_color=t["background"])
        self.topbar.configure(fg_color=t["sidebar"], border_color=t["border"])
        self.page_title.configure(text_color=t["text"])
        self.content.configure(fg_color=t["background"])
        self.full_frame.configure(fg_color=t["background"])

        self._set_active_nav(self.current_page)
        self._update_sidebar_badges()

        page_map = {
            "dashboard": self.show_dashboard,
            "find_flights": self.show_find_flights,
            "alternative_routes": self.show_alternative_routes,
            "promotional_fares": self.show_promotional_fares,
            "flight_management": self.show_flight_management,
            "bookings": self.show_bookings,
            "route_network": self.show_route_network,
        }
        page_map.get(self.current_page, self.show_dashboard)()

    def clear_content(self, title, nav_key, use_full_viewport=False):
        self.page_title.configure(text=title)
        self._set_active_nav(nav_key)
        self._update_sidebar_badges()
        self.map_widget_panel = None

        for widget in self.content.winfo_children():
            widget.destroy()
        for widget in self.full_frame.winfo_children():
            widget.destroy()

        if use_full_viewport:
            self.content.grid_remove()
            self.full_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=14)
        else:
            self.full_frame.grid_remove()
            self.content.grid(row=1, column=0, sticky="nsew", padx=20, pady=16)

    # --------------------------------------------------
    # SHARED HELPERS (CARDS, FILTERS, BOARDING STRIPS)
    # --------------------------------------------------

    def _card(self, parent, **kwargs):
        t = self.theme
        defaults = {
            "fg_color": t["card"],
            "border_width": 1,
            "border_color": t["border"],
            "corner_radius": 12,
        }
        defaults.update(kwargs)
        return ctk.CTkFrame(parent, **defaults)

    def _map_criteria(self, label):
        return {
            "Cheapest Route": "cheapest",
            "Fastest Route": "fastest",
            "Minimum Stops": "stops",
            "Balanced (Price + Speed)": "balanced",
        }.get(label, "cheapest")

    def _swap_airports(self, src_menu, dst_menu):
        src = src_menu.get()
        dst = dst_menu.get()
        src_menu.set(dst)
        dst_menu.set(src)

    def _create_search_bar_with_filters(self, parent, airport_codes, prefix, on_search, button_text, include_k=False):
        t = self.theme
        search_card = self._card(parent)
        search_card.pack(fill="x", pady=(4, 10))

        # Top row: Origin <-> Destination + Criteria (+ K) + Search Button
        top_row = ctk.CTkFrame(search_card, fg_color="transparent")
        top_row.pack(fill="x", padx=18, pady=(16, 10))

        # Origin
        orig_box = ctk.CTkFrame(top_row, fg_color="transparent")
        orig_box.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(orig_box, text="ORIGIN", font=FONTS["micro"], text_color=t["muted"]).pack(anchor="w")
        src_menu = ctk.CTkComboBox(
            orig_box,
            values=airport_codes,
            width=120,
            height=38,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        src_menu.set(airport_codes[0])
        src_menu.pack(pady=(3, 0))

        # Swap button
        swap_btn = ctk.CTkButton(
            top_row,
            text="⇄",
            width=38,
            height=38,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["primary"],
            font=("Segoe UI", 16, "bold"),
            command=lambda: self._swap_airports(src_menu, dst_menu),
        )
        swap_btn.pack(side="left", padx=4, pady=(16, 0))

        # Destination
        dst_box = ctk.CTkFrame(top_row, fg_color="transparent")
        dst_box.pack(side="left", padx=(6, 14))
        ctk.CTkLabel(dst_box, text="DESTINATION", font=FONTS["micro"], text_color=t["muted"]).pack(anchor="w")
        dst_menu = ctk.CTkComboBox(
            dst_box,
            values=airport_codes,
            width=120,
            height=38,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        dst_menu.set(airport_codes[1] if len(airport_codes) > 1 else airport_codes[0])
        dst_menu.pack(pady=(3, 0))

        # Optimization criteria
        crit_box = ctk.CTkFrame(top_row, fg_color="transparent")
        crit_box.pack(side="left", padx=(0, 14))
        ctk.CTkLabel(crit_box, text="OPTIMIZATION", font=FONTS["micro"], text_color=t["muted"]).pack(anchor="w")
        crit_menu = ctk.CTkComboBox(
            crit_box,
            values=[
                "Cheapest Route",
                "Fastest Route",
                "Minimum Stops",
                "Balanced (Price + Speed)",
            ],
            width=210,
            height=38,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        crit_menu.set("Cheapest Route")
        crit_menu.pack(pady=(3, 0))

        if include_k:
            k_box = ctk.CTkFrame(top_row, fg_color="transparent")
            k_box.pack(side="left", padx=(0, 14))
            ctk.CTkLabel(k_box, text="ROUTES (K)", font=FONTS["micro"], text_color=t["muted"]).pack(anchor="w")
            k_entry = ctk.CTkEntry(
                k_box,
                width=76,
                height=38,
                fg_color=t["input_bg"],
                border_color=t["border"],
                text_color=t["text"],
            )
            k_entry.insert(0, "3")
            k_entry.pack(pady=(3, 0))
            setattr(self, f"{prefix}_k_entry", k_entry)

        ctk.CTkButton(
            top_row,
            text=button_text,
            height=38,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["body_bold"],
            command=on_search,
        ).pack(side="right", fill="x", expand=True, pady=(16, 0))

        # Collapsible Advanced Filters & Weights Drawer
        drawer_state = {"open": False}
        drawer_frame = ctk.CTkFrame(
            search_card,
            fg_color=t["card_alt"],
            corner_radius=10,
        )

        toggle_bar = ctk.CTkFrame(search_card, fg_color="transparent")
        toggle_bar.pack(fill="x", padx=18, pady=(0, 12))

        toggle_btn = ctk.CTkButton(
            toggle_bar,
            text="▸  Advanced Filters & Weights",
            width=220,
            height=28,
            anchor="w",
            fg_color="transparent",
            hover_color=t["card_hover"],
            text_color=t["muted"],
            font=FONTS["small_bold"],
        )
        toggle_btn.pack(side="left")

        def toggle_drawer():
            drawer_state["open"] = not drawer_state["open"]
            if drawer_state["open"]:
                toggle_btn.configure(text="▾  Advanced Filters & Weights", text_color=t["primary"])
                drawer_frame.pack(fill="x", padx=18, pady=(0, 16))
            else:
                toggle_btn.configure(text="▸  Advanced Filters & Weights", text_color=t["muted"])
                drawer_frame.pack_forget()

        toggle_btn.configure(command=toggle_drawer)

        # Populate Drawer
        row1 = ctk.CTkFrame(drawer_frame, fg_color="transparent")
        row1.pack(fill="x", padx=14, pady=(12, 6))
        for col in range(5):
            row1.grid_columnconfigure(col, weight=1)

        # Passengers
        ctk.CTkLabel(row1, text="Passengers", font=FONTS["small"], text_color=t["muted"]).grid(
            row=0, column=0, sticky="w", padx=4
        )
        pax_menu = ctk.CTkComboBox(
            row1,
            values=[str(i) for i in range(1, 10)],
            height=34,
            state="readonly",
            fg_color=t["card"],
            border_color=t["border"],
            text_color=t["text"],
        )
        pax_menu.set("1")
        pax_menu.grid(row=1, column=0, sticky="ew", padx=4, pady=(2, 4))

        # Max Stops
        ctk.CTkLabel(row1, text="Max Stops", font=FONTS["small"], text_color=t["muted"]).grid(
            row=0, column=1, sticky="w", padx=4
        )
        stops_menu = ctk.CTkComboBox(
            row1,
            values=["Any", "0", "1", "2", "3"],
            height=34,
            state="readonly",
            fg_color=t["card"],
            border_color=t["border"],
            text_color=t["text"],
        )
        stops_menu.set("Any")
        stops_menu.grid(row=1, column=1, sticky="ew", padx=4, pady=(2, 4))

        # Max Budget
        ctk.CTkLabel(row1, text="Max Budget ($)", font=FONTS["small"], text_color=t["muted"]).grid(
            row=0, column=2, sticky="w", padx=4
        )
        budget_entry = ctk.CTkEntry(
            row1,
            height=34,
            placeholder_text="Optional",
            fg_color=t["card"],
            border_color=t["border"],
            text_color=t["text"],
        )
        budget_entry.grid(row=1, column=2, sticky="ew", padx=4, pady=(2, 4))

        # Avoid Layover
        ctk.CTkLabel(row1, text="Avoid Airport", font=FONTS["small"], text_color=t["muted"]).grid(
            row=0, column=3, sticky="w", padx=4
        )
        avoid_menu = ctk.CTkComboBox(
            row1,
            values=["None"] + airport_codes,
            height=34,
            state="readonly",
            fg_color=t["card"],
            border_color=t["border"],
            text_color=t["text"],
        )
        avoid_menu.set("None")
        avoid_menu.grid(row=1, column=3, sticky="ew", padx=4, pady=(2, 4))

        # Min Layover Hours
        ctk.CTkLabel(row1, text="Min Layover (hrs)", font=FONTS["small"], text_color=t["muted"]).grid(
            row=0, column=4, sticky="w", padx=4
        )
        layover_entry = ctk.CTkEntry(
            row1,
            height=34,
            fg_color=t["card"],
            border_color=t["border"],
            text_color=t["text"],
        )
        layover_entry.insert(0, "1.0")
        layover_entry.grid(row=1, column=4, sticky="ew", padx=4, pady=(2, 4))

        # Slider + Schedule Checkboxes
        row2 = ctk.CTkFrame(drawer_frame, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=(4, 12))

        weight_label = ctk.CTkLabel(
            row2,
            text="Balanced: 50% Price / 50% Speed",
            font=FONTS["small_bold"],
            text_color=t["muted"],
        )
        weight_label.pack(side="left", padx=(0, 12))

        weight_slider = ctk.CTkSlider(
            row2,
            from_=0.0,
            to=1.0,
            number_of_steps=10,
            width=200,
            progress_color=t["primary"],
            button_color=t["primary"],
            command=lambda val, lbl=weight_label: lbl.configure(
                text=f"Balanced: {int(round(val * 100))}% Price / {100 - int(round(val * 100))}% Speed"
            ),
        )
        weight_slider.set(0.5)
        weight_slider.pack(side="left", padx=(0, 20))

        schedule_var = ctk.BooleanVar(value=False)
        overnight_var = ctk.BooleanVar(value=True)

        ctk.CTkCheckBox(
            row2,
            text="Enforce Schedule & Layovers",
            variable=schedule_var,
            font=FONTS["small"],
            text_color=t["text"],
            fg_color=t["primary"],
        ).pack(side="left", padx=(0, 14))

        ctk.CTkCheckBox(
            row2,
            text="Allow Overnight",
            variable=overnight_var,
            font=FONTS["small"],
            text_color=t["text"],
            fg_color=t["primary"],
        ).pack(side="left")

        setattr(self, f"{prefix}_source_menu", src_menu)
        setattr(self, f"{prefix}_destination_menu", dst_menu)
        setattr(self, f"{prefix}_criteria_menu", crit_menu)
        setattr(self, f"{prefix}_pax_menu", pax_menu)
        setattr(self, f"{prefix}_stops_menu", stops_menu)
        setattr(self, f"{prefix}_budget_entry", budget_entry)
        setattr(self, f"{prefix}_avoid_menu", avoid_menu)
        setattr(self, f"{prefix}_layover_entry", layover_entry)
        setattr(self, f"{prefix}_weight_slider", weight_slider)
        setattr(self, f"{prefix}_schedule_var", schedule_var)
        setattr(self, f"{prefix}_overnight_var", overnight_var)

    def _read_route_filters(self, prefix, source, destination):
        passengers = int(getattr(self, f"{prefix}_pax_menu").get())
        stops_val = getattr(self, f"{prefix}_stops_menu").get()
        max_stops = None if stops_val == "Any" else int(stops_val)

        budget_raw = getattr(self, f"{prefix}_budget_entry").get().strip()
        max_budget = None
        if budget_raw:
            try:
                max_budget = float(budget_raw)
                if max_budget <= 0:
                    raise ValueError
            except ValueError:
                return None, "Max budget must be a positive number."

        layover_raw = getattr(self, f"{prefix}_layover_entry").get().strip() or "1.0"
        try:
            min_layover_hours = float(layover_raw)
            if min_layover_hours < 0:
                raise ValueError
        except ValueError:
            return None, "Min layover hours must be zero or positive."

        avoid_val = getattr(self, f"{prefix}_avoid_menu").get()
        excluded = set()
        if avoid_val != "None":
            if avoid_val in (source, destination):
                return None, "Avoided airport cannot be the Origin or Destination."
            excluded.add(avoid_val)

        return {
            "passengers": passengers,
            "max_stops": max_stops,
            "max_budget": max_budget,
            "excluded_airports": excluded,
            "price_weight": float(getattr(self, f"{prefix}_weight_slider").get()),
            "enforce_schedule": bool(getattr(self, f"{prefix}_schedule_var").get()),
            "min_layover_hours": min_layover_hours,
            "allow_overnight": bool(getattr(self, f"{prefix}_overnight_var").get()),
            "booking_manager": self.booking_manager,
        }, None

    def _render_boarding_strip_card(
        self,
        parent,
        summary,
        source,
        destination,
        passengers=1,
        badge_text="OPTIMAL ROUTE",
        discount_per_pax=0.0,
        discounts_map=None,
    ):
        """Render a structured airline boarding-pass / flight-strip card for a route."""
        t = self.theme
        flights = summary["flights"]
        layovers = summary.get("layovers", [])
        discounts_map = discounts_map or {}

        card = self._card(parent)
        card.pack(fill="x", pady=8)

        # Header Strip
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 10))

        badge = ctk.CTkFrame(header, fg_color=t["primary_soft"], corner_radius=6)
        badge.pack(side="left")
        ctk.CTkLabel(
            badge,
            text=badge_text,
            font=FONTS["micro"],
            text_color=t["primary"],
        ).pack(padx=10, pady=4)

        stops_txt = "Non-stop" if summary["total_stops"] == 0 else f"{summary['total_stops']} Stop(s)"
        ctk.CTkLabel(
            header,
            text=f"  {source} → {destination}  •  {stops_txt}  •  {summary['total_duration']}h total",
            font=FONTS["body_bold"],
            text_color=t["text"],
        ).pack(side="left", padx=8)

        # Price + Book CTA on right
        net_total = (
            summary.get("discounted_cost", summary["total_cost"]) * passengers
            if discount_per_pax > 0
            else summary["total_cost"] * passengers
        )
        gross_total = summary["total_cost"] * passengers

        cta_box = ctk.CTkFrame(header, fg_color="transparent")
        cta_box.pack(side="right")

        if discount_per_pax > 0:
            ctk.CTkLabel(
                cta_box,
                text=f"${gross_total}",
                font=("Consolas", 12, "overstrike"),
                text_color=t["muted"],
            ).pack(side="left", padx=(0, 6))

        ctk.CTkLabel(
            cta_box,
            text=f"${net_total}",
            font=("Consolas", 20, "bold"),
            text_color=t["success"] if discount_per_pax > 0 else t["primary"],
        ).pack(side="left", padx=(0, 14))

        ctk.CTkButton(
            cta_box,
            text="Book This Route",
            height=36,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=lambda: self._open_book_route_dialog(
                flights,
                source,
                destination,
                passengers=passengers,
                discount_amount=discount_per_pax,
                total_duration=summary["total_duration"],
            ),
        ).pack(side="right")

        # Visual Horizontal Flight-Leg Timeline
        timeline = ctk.CTkFrame(card, fg_color=t["card_alt"], corner_radius=10)
        timeline.pack(fill="x", padx=20, pady=(0, 16))

        for idx, flight in enumerate(flights):
            avail = self.booking_manager.get_available_seat_count(flight.flight_no)
            leg_row = ctk.CTkFrame(timeline, fg_color="transparent")
            leg_row.pack(fill="x", padx=14, pady=8)

            # Left: Flight number + route IATA + schedule
            ctk.CTkLabel(
                leg_row,
                text=flight.flight_no,
                font=FONTS["mono_bold"],
                text_color=t["primary"],
                width=70,
                anchor="w",
            ).pack(side="left")

            ctk.CTkLabel(
                leg_row,
                text=f"{flight.source} ({flight.departure})  ━━✈━━  {flight.destination} ({flight.arrival})",
                font=FONTS["mono_bold"],
                text_color=t["text"],
            ).pack(side="left", padx=8)

            # Right: capacity pill + price + duration
            cap_color = t["success"] if avail > 20 else t["accent"]
            cap_bg = t["success_soft"] if avail > 20 else t["accent_soft"]
            cap_pill = ctk.CTkFrame(leg_row, fg_color=cap_bg, corner_radius=6)
            cap_pill.pack(side="right", padx=(8, 0))
            ctk.CTkLabel(
                cap_pill,
                text=f"{avail}/{self.booking_manager.seat_capacity} seats",
                font=FONTS["micro"],
                text_color=cap_color,
            ).pack(padx=8, pady=3)

            disc = discounts_map.get(flight.flight_no, 0)
            fare_str = f"${flight.price} (-${disc})" if disc > 0 else f"${flight.price}"
            ctk.CTkLabel(
                leg_row,
                text=f"{flight.duration}h  •  {fare_str}",
                font=FONTS["mono"],
                text_color=t["muted"],
            ).pack(side="right", padx=8)

            if idx < len(layovers):
                wait_h = layovers[idx]
                hrs = int(wait_h)
                mins = int(round((wait_h - hrs) * 60))
                layover_txt = f"{hrs}h {mins}m layover in {flight.destination}"
                lay_bar = ctk.CTkFrame(timeline, fg_color="transparent")
                lay_bar.pack(fill="x", padx=28, pady=(0, 4))
                ctk.CTkLabel(
                    lay_bar,
                    text=f"⏱  {layover_txt}",
                    font=FONTS["small_bold"],
                    text_color=t["accent"],
                ).pack(anchor="w")

    def _open_book_route_dialog(
        self,
        flights,
        source,
        destination,
        passengers=1,
        discount_amount=0.0,
        total_duration=None,
    ):
        BookRouteDialog(
            self,
            self.booking_manager,
            flights,
            source,
            destination,
            passengers=passengers,
            discount_amount=discount_amount,
            total_duration=total_duration,
            on_booked=lambda _b: self._update_sidebar_badges(),
            theme=self.theme,
        )

    def _show_message_card(self, parent, message):
        t = self.theme
        for widget in parent.winfo_children():
            widget.destroy()
        card = self._card(parent)
        card.pack(fill="x", pady=8)
        ctk.CTkLabel(
            card,
            text=message,
            font=FONTS["body"],
            text_color=t["accent"],
            wraplength=760,
        ).pack(padx=20, pady=18)

    # --------------------------------------------------
    # 1. DASHBOARD
    # --------------------------------------------------

    def show_dashboard(self):
        self.clear_content("Dashboard", "dashboard")
        t = self.theme

        flights = self.flight_tree.get_all_flights()
        total_airports = len(self.graph.airports)
        total_flights = len(flights)
        confirmed_bookings = [
            b for b in self.booking_manager.bookings.values()
            if b.get("status") == "CONFIRMED"
        ]
        avg_fare = (
            round(sum(f.price for f in flights) / total_flights)
            if total_flights
            else 0
        )

        # 4-Card KPI Strip
        kpi_row = ctk.CTkFrame(self.content, fg_color="transparent")
        kpi_row.pack(fill="x", pady=(4, 16))
        for idx in range(4):
            kpi_row.grid_columnconfigure(idx, weight=1)

        kpis = [
            ("TOTAL AIRPORTS", str(total_airports), "Global hubs active", t["primary"]),
            ("ACTIVE FLIGHTS", str(total_flights), "Indexed in AVL tree", t["text"]),
            ("CONFIRMED BOOKINGS", str(len(confirmed_bookings)), "Active reservations", t["success"]),
            ("AVG LEG FARE", f"${avg_fare}", "Across scheduled routes", t["accent"]),
        ]

        for idx, (label, value, sub, accent_col) in enumerate(kpis):
            card = self._card(kpi_row)
            card.grid(row=0, column=idx, padx=6, sticky="nsew")
            ctk.CTkLabel(card, text=label, font=FONTS["micro"], text_color=t["muted"]).pack(
                anchor="w", padx=18, pady=(16, 4)
            )
            ctk.CTkLabel(card, text=value, font=FONTS["kpi"], text_color=accent_col).pack(
                anchor="w", padx=18
            )
            ctk.CTkLabel(card, text=sub, font=FONTS["small"], text_color=t["muted"]).pack(
                anchor="w", padx=18, pady=(2, 16)
            )

        # Two-column section: Hub Connectivity & Recent Bookings
        split = ctk.CTkFrame(self.content, fg_color="transparent")
        split.pack(fill="both", expand=True)
        split.grid_columnconfigure(0, weight=1)
        split.grid_columnconfigure(1, weight=1)

        # Left: Hub Connectivity & Network Insights
        hub_card = self._card(split)
        hub_card.grid(row=0, column=0, padx=(6, 8), sticky="nsew")

        ctk.CTkLabel(
            hub_card,
            text="Hub Connectivity & Network Insights",
            font=FONTS["heading"],
            text_color=t["text"],
        ).pack(anchor="w", padx=18, pady=(16, 4))
        ctk.CTkLabel(
            hub_card,
            text="Busiest hubs computed directly from the Graph adjacency list.",
            font=FONTS["small"],
            text_color=t["muted"],
        ).pack(anchor="w", padx=18, pady=(0, 12))

        hub_stats = []
        for code, info in self.graph.airports.items():
            out_count = len(self.graph.get_flights(code))
            in_count = sum(
                len(self.graph.graph[src].get(code, []))
                for src in self.graph.graph
            )
            hub_stats.append((out_count + in_count, out_count, in_count, code, info["name"]))
        hub_stats.sort(reverse=True)

        for total_deg, out_c, in_c, code, name in hub_stats[:5]:
            row = ctk.CTkFrame(hub_card, fg_color=t["card_alt"], corner_radius=8)
            row.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(
                row,
                text=code,
                font=FONTS["mono_bold"],
                text_color=t["primary"],
                width=48,
            ).pack(side="left", padx=(12, 6), pady=8)
            ctk.CTkLabel(
                row,
                text=name,
                font=FONTS["small_bold"],
                text_color=t["text"],
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=f"{out_c} out / {in_c} in",
                font=FONTS["mono"],
                text_color=t["muted"],
            ).pack(side="right", padx=12)

        # Sample corridor insight
        if "LHE" in self.graph.airports and "JFK" in self.graph.airports:
            cheapest = dijkstra(self.graph, "LHE", "JFK", "cheapest")
            fastest = dijkstra(self.graph, "LHE", "JFK", "fastest")
            insight_lines = []
            if cheapest:
                insight_lines.append(
                    f"Cheapest LHE→JFK: ${cheapest['total_cost']} ({cheapest['total_duration']}h, {cheapest['total_stops']} stops)"
                )
            if fastest:
                insight_lines.append(
                    f"Fastest LHE→JFK: {fastest['total_duration']}h (${fastest['total_cost']}, {fastest['total_stops']} stops)"
                )
            if insight_lines:
                corridor = ctk.CTkFrame(hub_card, fg_color=t["primary_soft"], corner_radius=8)
                corridor.pack(fill="x", padx=16, pady=(12, 16))
                ctk.CTkLabel(
                    corridor,
                    text="\n".join(insight_lines),
                    font=FONTS["small_bold"],
                    text_color=t["primary"],
                    justify="left",
                ).pack(anchor="w", padx=12, pady=10)

        # Right: Recent Bookings Feed
        recent_card = self._card(split)
        recent_card.grid(row=0, column=1, padx=(8, 6), sticky="nsew")

        header_r = ctk.CTkFrame(recent_card, fg_color="transparent")
        header_r.pack(fill="x", padx=18, pady=(16, 10))
        ctk.CTkLabel(
            header_r,
            text="Recent Bookings",
            font=FONTS["heading"],
            text_color=t["text"],
        ).pack(side="left")
        ctk.CTkButton(
            header_r,
            text="Find Flights →",
            height=30,
            width=110,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=self.show_find_flights,
        ).pack(side="right")

        all_bookings = list(reversed(list(self.booking_manager.bookings.values())))
        if not all_bookings:
            ctk.CTkLabel(
                recent_card,
                text="No bookings recorded yet.",
                font=FONTS["body"],
                text_color=t["muted"],
            ).pack(padx=18, pady=24)
        else:
            for b in all_bookings[:5]:
                b_row = ctk.CTkFrame(recent_card, fg_color=t["card_alt"], corner_radius=8)
                b_row.pack(fill="x", padx=16, pady=4)

                is_conf = b.get("status") == "CONFIRMED"
                st_col = t["success"] if is_conf else t["danger"]
                ctk.CTkLabel(
                    b_row,
                    text=f"{b['booking_id']}  •  {b['name']}",
                    font=FONTS["body_bold"],
                    text_color=t["text"],
                ).pack(side="left", padx=12, pady=8)

                ctk.CTkButton(
                    b_row,
                    text="Boarding Pass",
                    width=105,
                    height=26,
                    corner_radius=6,
                    border_width=1,
                    border_color=t["border"],
                    fg_color=t["card"],
                    hover_color=t["card_hover"],
                    text_color=t["text"],
                    font=FONTS["micro"],
                    command=lambda bk=b: BoardingPassDialog(self, bk, theme=self.theme),
                ).pack(side="right", padx=(6, 10), pady=6)

                ctk.CTkLabel(
                    b_row,
                    text=f"{b['source']}→{b['destination']}  ${b['total_price']}  ({b['status']})",
                    font=FONTS["mono"],
                    text_color=st_col,
                ).pack(side="right", padx=6)

    # --------------------------------------------------
    # 2. FIND FLIGHTS (DIJKSTRA)
    # --------------------------------------------------

    def show_find_flights(self):
        self.clear_content("Find Flights", "find_flights")
        airport_codes = sorted(self.graph.airports.keys())
        if not airport_codes:
            self._show_message_card(self.content, "No airports available in the network.")
            return

        self._create_search_bar_with_filters(
            self.content,
            airport_codes,
            prefix="find",
            on_search=self.perform_flight_search,
            button_text="Search Best Route",
        )

        self.results_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.results_frame.pack(fill="both", expand=True, pady=6)

    def perform_flight_search(self):
        source = self.find_source_menu.get()
        destination = self.find_destination_menu.get()
        if source == destination:
            self._show_message_card(self.results_frame, "Origin and destination cannot be the same.")
            return

        criteria = self._map_criteria(self.find_criteria_menu.get())
        filters, err = self._read_route_filters("find", source, destination)
        if err:
            self._show_message_card(self.results_frame, err)
            return

        for widget in self.results_frame.winfo_children():
            widget.destroy()

        result = dijkstra(self.graph, source, destination, criteria, **filters)
        if result is None:
            self._show_message_card(
                self.results_frame,
                "No route matched your criteria, filters, and seat availability.",
            )
            return

        self._render_boarding_strip_card(
            self.results_frame,
            result,
            source,
            destination,
            passengers=filters["passengers"],
            badge_text=f"DIJKSTRA • {criteria.upper()}",
        )

    # --------------------------------------------------
    # 3. ALTERNATIVE ROUTES (YEN'S ALGORITHM)
    # --------------------------------------------------

    def show_alternative_routes(self):
        self.clear_content("Alternative Routes", "alternative_routes")
        airport_codes = sorted(self.graph.airports.keys())
        if not airport_codes:
            self._show_message_card(self.content, "No airports available.")
            return

        self._create_search_bar_with_filters(
            self.content,
            airport_codes,
            prefix="alt",
            on_search=self.perform_alternative_search,
            button_text="Find Alternative Routes",
            include_k=True,
        )

        self.alt_results_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.alt_results_frame.pack(fill="both", expand=True, pady=6)

    def perform_alternative_search(self):
        source = self.alt_source_menu.get()
        destination = self.alt_destination_menu.get()
        if source == destination:
            self._show_message_card(self.alt_results_frame, "Origin and destination cannot be the same.")
            return

        try:
            k = int(self.alt_k_entry.get())
            if not (1 <= k <= 10):
                raise ValueError
        except ValueError:
            self._show_message_card(self.alt_results_frame, "Enter a route count (K) between 1 and 10.")
            return

        criteria = self._map_criteria(self.alt_criteria_menu.get())
        filters, err = self._read_route_filters("alt", source, destination)
        if err:
            self._show_message_card(self.alt_results_frame, err)
            return

        for widget in self.alt_results_frame.winfo_children():
            widget.destroy()

        routes = yen_k_shortest_paths(self.graph, source, destination, k, criteria, **filters)
        if not routes:
            self._show_message_card(
                self.alt_results_frame,
                "No alternative routes matched your criteria and filters.",
            )
            return

        for idx, route in enumerate(routes, start=1):
            summary = build_route_summary(
                route,
                criteria=criteria,
                min_layover_hours=filters["min_layover_hours"],
                include_layovers=filters["enforce_schedule"],
            )
            self._render_boarding_strip_card(
                self.alt_results_frame,
                summary,
                source,
                destination,
                passengers=filters["passengers"],
                badge_text=f"OPTION #{idx} • {criteria.upper()}",
            )

    # --------------------------------------------------
    # 4. PROMOTIONAL FARES (BELLMAN-FORD)
    # --------------------------------------------------

    def show_promotional_fares(self):
        self.clear_content("Promotional Fares", "promotional_fares")
        t = self.theme
        airport_codes = sorted(self.graph.airports.keys())

        # Active Promotions & Manager Card
        promo_card = self._card(self.content)
        promo_card.pack(fill="x", pady=(4, 10))

        ctk.CTkLabel(
            promo_card,
            text="Active Promotional Credits",
            font=FONTS["subheading"],
            text_color=t["text"],
        ).pack(anchor="w", padx=18, pady=(14, 6))

        self.promo_list_box = ctk.CTkFrame(promo_card, fg_color="transparent")
        self.promo_list_box.pack(fill="x", padx=18, pady=4)
        self._refresh_promo_badges()

        manage_row = ctk.CTkFrame(promo_card, fg_color=t["card_alt"], corner_radius=8)
        manage_row.pack(fill="x", padx=18, pady=(8, 14))

        flight_codes = sorted(f.flight_no for f in self.flight_tree.get_all_flights())
        self.promo_flight_menu = ctk.CTkComboBox(
            manage_row,
            values=flight_codes or ["PK101"],
            width=140,
            height=34,
            state="readonly",
            fg_color=t["card"],
            border_color=t["border"],
            text_color=t["text"],
        )
        if flight_codes:
            self.promo_flight_menu.set(flight_codes[0])
        self.promo_flight_menu.pack(side="left", padx=(10, 8), pady=8)

        self.promo_amount_entry = ctk.CTkEntry(
            manage_row,
            width=150,
            height=34,
            placeholder_text="Credit $ (e.g. 150)",
            fg_color=t["card"],
            border_color=t["border"],
            text_color=t["text"],
        )
        self.promo_amount_entry.pack(side="left", padx=6, pady=8)

        ctk.CTkButton(
            manage_row,
            text="Save Promotion",
            width=120,
            height=34,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=self._save_gui_promo,
        ).pack(side="left", padx=6, pady=8)

        ctk.CTkButton(
            manage_row,
            text="Remove",
            width=90,
            height=34,
            corner_radius=8,
            fg_color=t["danger"],
            hover_color=t["danger_hover"],
            text_color="#FFFFFF",
            font=FONTS["small_bold"],
            command=self._remove_gui_promo,
        ).pack(side="left", padx=6, pady=8)

        # Search Bar
        search_card = self._card(self.content)
        search_card.pack(fill="x", pady=(0, 10))

        row = ctk.CTkFrame(search_card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=16)

        self.promo_source_menu = ctk.CTkComboBox(
            row,
            values=airport_codes,
            width=120,
            height=38,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        self.promo_source_menu.set(airport_codes[0])
        self.promo_source_menu.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            row,
            text="⇄",
            width=38,
            height=38,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["primary"],
            font=("Segoe UI", 16, "bold"),
            command=lambda: self._swap_airports(self.promo_source_menu, self.promo_destination_menu),
        ).pack(side="left", padx=4)

        self.promo_destination_menu = ctk.CTkComboBox(
            row,
            values=airport_codes,
            width=120,
            height=38,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        self.promo_destination_menu.set(airport_codes[1] if len(airport_codes) > 1 else airport_codes[0])
        self.promo_destination_menu.pack(side="left", padx=(6, 14))

        ctk.CTkLabel(row, text="Passengers:", font=FONTS["small"], text_color=t["muted"]).pack(side="left")
        self.promo_pax_menu = ctk.CTkComboBox(
            row,
            values=[str(i) for i in range(1, 10)],
            width=70,
            height=38,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        self.promo_pax_menu.set("1")
        self.promo_pax_menu.pack(side="left", padx=(6, 14))

        self.promo_schedule_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            row,
            text="Include Layover Time",
            variable=self.promo_schedule_var,
            font=FONTS["small"],
            text_color=t["text"],
            fg_color=t["primary"],
        ).pack(side="left", padx=(0, 14))

        ctk.CTkButton(
            row,
            text="Find Discounted Route",
            height=38,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["body_bold"],
            command=self.perform_promotional_search,
        ).pack(side="right", fill="x", expand=True)

        self.promo_results_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.promo_results_frame.pack(fill="both", expand=True, pady=6)

    def _refresh_promo_badges(self):
        t = self.theme
        for widget in self.promo_list_box.winfo_children():
            widget.destroy()

        discounts = get_promotional_discounts()
        if not discounts:
            ctk.CTkLabel(
                self.promo_list_box,
                text="No active promotional credits.",
                font=FONTS["small"],
                text_color=t["muted"],
            ).pack(anchor="w")
            return

        for fno, amt in discounts.items():
            pill = ctk.CTkFrame(self.promo_list_box, fg_color=t["success_soft"], corner_radius=6)
            pill.pack(side="left", padx=(0, 8), pady=2)
            ctk.CTkLabel(
                pill,
                text=f"{fno}: -${amt}",
                font=FONTS["mono_bold"],
                text_color=t["success"],
            ).pack(padx=10, pady=4)

    def _save_gui_promo(self):
        fno = self.promo_flight_menu.get().strip().upper()
        try:
            amount = float(self.promo_amount_entry.get().strip())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid Credit", "Enter a positive discount amount.")
            return
        set_promotional_discount(fno, amount)
        self.promo_amount_entry.delete(0, "end")
        self._refresh_promo_badges()

    def _remove_gui_promo(self):
        fno = self.promo_flight_menu.get().strip().upper()
        if remove_promotional_discount(fno):
            self._refresh_promo_badges()
        else:
            messagebox.showinfo("Not Found", f"No active promotion on {fno}.")

    def perform_promotional_search(self):
        source = self.promo_source_menu.get()
        destination = self.promo_destination_menu.get()
        passengers = int(self.promo_pax_menu.get())
        include_layovers = bool(self.promo_schedule_var.get())

        if source == destination:
            self._show_message_card(self.promo_results_frame, "Origin and destination cannot be the same.")
            return

        for widget in self.promo_results_frame.winfo_children():
            widget.destroy()

        discounts = get_promotional_discounts()
        result = bellman_ford(
            self.graph,
            source,
            destination,
            discounts,
            booking_manager=self.booking_manager,
            passengers=passengers,
            enforce_schedule=include_layovers,
        )

        if result is None:
            self._show_message_card(
                self.promo_results_frame,
                "No promotional route found with sufficient seats.",
            )
            return

        if result.get("negative_cycle", False):
            self._show_message_card(
                self.promo_results_frame,
                "A negative-weight cycle was detected with current discounts. Reduce discount values to resolve.",
            )
            return

        self._render_boarding_strip_card(
            self.promo_results_frame,
            result,
            source,
            destination,
            passengers=passengers,
            badge_text=f"BELLMAN-FORD • -${result['total_discount']} CREDIT",
            discount_per_pax=result["total_discount"],
            discounts_map=discounts,
        )

    # --------------------------------------------------
    # 5. FLIGHT & AIRPORT MANAGEMENT (TABBED)
    # --------------------------------------------------

    def show_flight_management(self, active_tab="Flights (AVL Tree)"):
        self.clear_content("Flight Management", "flight_management")
        t = self.theme

        tabview = ctk.CTkTabview(
            self.content,
            fg_color=t["background"],
            segmented_button_fg_color=t["card_alt"],
            segmented_button_selected_color=t["primary"],
            segmented_button_selected_hover_color=t["primary_hover"],
            segmented_button_unselected_color=t["card_alt"],
            segmented_button_unselected_hover_color=t["card_hover"],
            text_color=t["text"],
        )
        tabview.pack(fill="both", expand=True)
        tabview.add("Flights (AVL Tree)")
        tabview.add("Airports (GPS Network)")
        tabview.set(active_tab)

        self._build_flights_tab(tabview.tab("Flights (AVL Tree)"))
        self._build_airports_tab(tabview.tab("Airports (GPS Network)"))

    def _build_flights_tab(self, parent):
        t = self.theme
        airport_codes = sorted(self.graph.airports.keys())

        split = ctk.CTkFrame(parent, fg_color="transparent")
        split.pack(fill="both", expand=True, pady=6)
        split.grid_columnconfigure(0, weight=1)
        split.grid_columnconfigure(1, weight=2)

        # Left: Flight Editor Form
        form = self._card(split)
        form.grid(row=0, column=0, padx=(0, 10), sticky="new")

        ctk.CTkLabel(form, text="Flight Editor", font=FONTS["subheading"], text_color=t["text"]).pack(
            anchor="w", padx=16, pady=(14, 8)
        )

        def add_field(lbl, attr, placeholder=""):
            ctk.CTkLabel(form, text=lbl, font=FONTS["small"], text_color=t["muted"]).pack(
                anchor="w", padx=16, pady=(6, 2)
            )
            e = ctk.CTkEntry(
                form,
                height=34,
                placeholder_text=placeholder,
                fg_color=t["input_bg"],
                border_color=t["border"],
                text_color=t["text"],
            )
            e.pack(fill="x", padx=16)
            setattr(self, attr, e)

        add_field("Flight Number", "fm_flight_no", "e.g. PK501")

        ctk.CTkLabel(form, text="Origin Airport", font=FONTS["small"], text_color=t["muted"]).pack(
            anchor="w", padx=16, pady=(6, 2)
        )
        self.fm_source = ctk.CTkComboBox(
            form,
            values=airport_codes,
            height=34,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        if airport_codes:
            self.fm_source.set(airport_codes[0])
        self.fm_source.pack(fill="x", padx=16)

        ctk.CTkLabel(form, text="Destination Airport", font=FONTS["small"], text_color=t["muted"]).pack(
            anchor="w", padx=16, pady=(6, 2)
        )
        self.fm_destination = ctk.CTkComboBox(
            form,
            values=airport_codes,
            height=34,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        if len(airport_codes) > 1:
            self.fm_destination.set(airport_codes[1])
        self.fm_destination.pack(fill="x", padx=16)

        add_field("Ticket Price ($)", "fm_price", "e.g. 350")
        add_field("Duration (Hours)", "fm_duration", "e.g. 3.5")
        add_field("Departure (HH:MM)", "fm_departure", "e.g. 09:30")
        add_field("Arrival (HH:MM)", "fm_arrival", "e.g. 13:00")

        btn_grid = ctk.CTkFrame(form, fg_color="transparent")
        btn_grid.pack(fill="x", padx=16, pady=14)
        btn_grid.grid_columnconfigure(0, weight=1)
        btn_grid.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            btn_grid,
            text="Add Flight",
            height=34,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=self.add_gui_flight,
        ).grid(row=0, column=0, padx=(0, 4), pady=4, sticky="ew")

        ctk.CTkButton(
            btn_grid,
            text="Update Flight",
            height=34,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["small_bold"],
            command=self.update_gui_flight,
        ).grid(row=0, column=1, padx=(4, 0), pady=4, sticky="ew")

        self.fm_status = ctk.CTkLabel(
            form,
            text="Ready",
            font=FONTS["small"],
            text_color=t["muted"],
            wraplength=260,
        )
        self.fm_status.pack(anchor="w", padx=16, pady=(0, 14))

        # Right: Instant Search + Sortable Table
        table_card = self._card(split)
        table_card.grid(row=0, column=1, sticky="nsew")

        search_bar = ctk.CTkFrame(table_card, fg_color="transparent")
        search_bar.pack(fill="x", padx=16, pady=(14, 8))

        self.fm_search_entry = ctk.CTkEntry(
            search_bar,
            height=34,
            placeholder_text="Search flight # (AVL O(log F)) or filter by airport...",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        self.fm_search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.fm_search_entry.bind("<KeyRelease>", lambda _e: self.refresh_flight_list())

        ctk.CTkButton(
            search_bar,
            text="AVL Lookup",
            width=100,
            height=34,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=self.search_gui_flight,
        ).pack(side="right")

        # Sortable Header Row
        hdr = ctk.CTkFrame(table_card, fg_color=t["card_alt"], corner_radius=6)
        hdr.pack(fill="x", padx=16, pady=(4, 4))

        for col_key, col_label, w in [
            ("flight_no", "Flight", 80),
            ("source", "Route", 110),
            ("price", "Price", 70),
            ("duration", "Duration", 80),
            ("seats", "Seats", 85),
        ]:
            ctk.CTkButton(
                hdr,
                text=col_label,
                width=w,
                height=28,
                anchor="w",
                fg_color="transparent",
                hover_color=t["card_hover"],
                text_color=t["muted"],
                font=FONTS["micro"],
                command=lambda k=col_key: self._sort_flights_by(k),
            ).pack(side="left", padx=4)

        self.fm_list_frame = ctk.CTkFrame(table_card, fg_color="transparent")
        self.fm_list_frame.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.refresh_flight_list()

    def _sort_flights_by(self, col_key):
        if self.fm_sort_col == col_key:
            self.fm_sort_asc = not self.fm_sort_asc
        else:
            self.fm_sort_col = col_key
            self.fm_sort_asc = True
        self.refresh_flight_list()

    def _load_flight_into_form(self, flight):
        self.fm_flight_no.delete(0, "end")
        self.fm_flight_no.insert(0, flight.flight_no)
        self.fm_source.set(flight.source)
        self.fm_destination.set(flight.destination)
        self.fm_price.delete(0, "end")
        self.fm_price.insert(0, str(flight.price))
        self.fm_duration.delete(0, "end")
        self.fm_duration.insert(0, str(flight.duration))
        self.fm_departure.delete(0, "end")
        self.fm_departure.insert(0, flight.departure)
        self.fm_arrival.delete(0, "end")
        self.fm_arrival.insert(0, flight.arrival)
        self.fm_status.configure(text=f"Loaded {flight.flight_no}", text_color=self.theme["primary"])

    def add_gui_flight(self):
        fno = self.fm_flight_no.get().strip().upper()
        if not fno:
            self.fm_status.configure(text="Enter a flight number.", text_color=self.theme["accent"])
            return
        if self.flight_tree.search(fno) is not None:
            self.fm_status.configure(text="Flight already exists.", text_color=self.theme["accent"])
            return
        try:
            src = self.fm_source.get()
            dst = self.fm_destination.get()
            price = float(self.fm_price.get())
            dur = float(self.fm_duration.get())
            dep = self.fm_departure.get().strip()
            arr = self.fm_arrival.get().strip()
            if src == dst or price < 0 or dur <= 0 or not dep or not arr:
                raise ValueError("Check route, price, duration, and times.")
            flight = Flight(fno, src, dst, price, dur, dep, arr)
            self.flight_tree.insert(flight)
            synchronize_graph(self.graph, self.flight_tree, persist=True)
            self._update_sidebar_badges()
            self.fm_status.configure(text=f"Added {fno}.", text_color=self.theme["success"])
            self.refresh_flight_list()
        except ValueError as err:
            self.fm_status.configure(text=str(err), text_color=self.theme["danger"])

    def update_gui_flight(self):
        fno = self.fm_flight_no.get().strip().upper()
        if self.flight_tree.search(fno) is None:
            self.fm_status.configure(text="Load an existing flight first.", text_color=self.theme["accent"])
            return
        try:
            src = self.fm_source.get()
            dst = self.fm_destination.get()
            price = float(self.fm_price.get())
            dur = float(self.fm_duration.get())
            dep = self.fm_departure.get().strip()
            arr = self.fm_arrival.get().strip()
            if src == dst or price < 0 or dur <= 0 or not dep or not arr:
                raise ValueError("Check route, price, duration, and times.")
            self.flight_tree.update(fno, Flight(fno, src, dst, price, dur, dep, arr))
            synchronize_graph(self.graph, self.flight_tree, persist=True)
            self.fm_status.configure(text=f"Updated {fno}.", text_color=self.theme["success"])
            self.refresh_flight_list()
        except ValueError as err:
            self.fm_status.configure(text=str(err), text_color=self.theme["danger"])

    def _delete_inline_flight(self, fno):
        if not messagebox.askyesno("Delete Flight", f"Delete flight {fno}?"):
            return
        if self.flight_tree.delete(fno):
            synchronize_graph(self.graph, self.flight_tree, persist=True)
            self._update_sidebar_badges()
            self.fm_status.configure(text=f"Deleted {fno}.", text_color=self.theme["accent"])
            self.refresh_flight_list()

    def search_gui_flight(self):
        fno = self.fm_search_entry.get().strip().upper()
        if not fno:
            return
        flight = self.flight_tree.search(fno)
        if flight is None:
            self.fm_status.configure(text=f"{fno} not found in AVL tree.", text_color=self.theme["accent"])
        else:
            self._load_flight_into_form(flight)

    def refresh_flight_list(self):
        t = self.theme
        for w in self.fm_list_frame.winfo_children():
            w.destroy()

        query = self.fm_search_entry.get().strip().upper() if hasattr(self, "fm_search_entry") else ""
        flights = self.flight_tree.get_all_flights()
        if query:
            flights = [
                f for f in flights
                if query in f.flight_no or query in f.source or query in f.destination
            ]

        key_map = {
            "flight_no": lambda f: f.flight_no,
            "source": lambda f: (f.source, f.destination),
            "price": lambda f: f.price,
            "duration": lambda f: f.duration,
            "seats": lambda f: self.booking_manager.get_available_seat_count(f.flight_no),
        }
        flights.sort(key=key_map.get(self.fm_sort_col, key_map["flight_no"]), reverse=not self.fm_sort_asc)

        if not flights:
            ctk.CTkLabel(self.fm_list_frame, text="No matching flights.", font=FONTS["body"], text_color=t["muted"]).pack(
                pady=18
            )
            return

        for f in flights:
            avail = self.booking_manager.get_available_seat_count(f.flight_no)
            row = ctk.CTkFrame(
                self.fm_list_frame,
                fg_color=t["card_alt"],
                corner_radius=8,
            )
            row.pack(fill="x", pady=3)

            ctk.CTkLabel(row, text=f.flight_no, width=80, anchor="w", font=FONTS["mono_bold"], text_color=t["primary"]).pack(
                side="left", padx=(10, 4), pady=7
            )
            ctk.CTkLabel(
                row, text=f"{f.source} → {f.destination}", width=110, anchor="w", font=FONTS["mono"], text_color=t["text"]
            ).pack(side="left", padx=4)
            ctk.CTkLabel(row, text=f"${f.price}", width=70, anchor="w", font=FONTS["mono"], text_color=t["text"]).pack(
                side="left", padx=4
            )
            ctk.CTkLabel(
                row, text=f"{f.duration}h", width=80, anchor="w", font=FONTS["mono"], text_color=t["muted"]
            ).pack(side="left", padx=4)
            ctk.CTkLabel(
                row, text=f"{avail}/180", width=85, anchor="w", font=FONTS["mono"], text_color=t["success"]
            ).pack(side="left", padx=4)

            ctk.CTkButton(
                row,
                text="Delete",
                width=64,
                height=26,
                corner_radius=6,
                fg_color=t["danger"],
                hover_color=t["danger_hover"],
                text_color="#FFFFFF",
                font=FONTS["micro"],
                command=lambda fno=f.flight_no: self._delete_inline_flight(fno),
            ).pack(side="right", padx=(4, 8))

            ctk.CTkButton(
                row,
                text="Edit",
                width=58,
                height=26,
                corner_radius=6,
                border_width=1,
                border_color=t["border"],
                fg_color=t["card"],
                hover_color=t["card_hover"],
                text_color=t["text"],
                font=FONTS["micro"],
                command=lambda fl=f: self._load_flight_into_form(fl),
            ).pack(side="right", padx=4)

    def _build_airports_tab(self, parent):
        t = self.theme
        form = self._card(parent)
        form.pack(fill="x", pady=6)

        ctk.CTkLabel(form, text="Add / Manage GPS Airports", font=FONTS["subheading"], text_color=t["text"]).pack(
            anchor="w", padx=16, pady=(14, 8)
        )

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=4)
        for c in range(5):
            row.grid_columnconfigure(c, weight=1)

        self.ap_code_entry = ctk.CTkEntry(
            row, height=34, placeholder_text="IATA (e.g. FRA)", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        self.ap_code_entry.grid(row=0, column=0, padx=4, sticky="ew")

        self.ap_name_entry = ctk.CTkEntry(
            row, height=34, placeholder_text="Airport Name", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        self.ap_name_entry.grid(row=0, column=1, padx=4, sticky="ew")

        self.ap_country_entry = ctk.CTkEntry(
            row, height=34, placeholder_text="Country", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        self.ap_country_entry.grid(row=0, column=2, padx=4, sticky="ew")

        self.ap_lat_entry = ctk.CTkEntry(
            row, height=34, placeholder_text="Lat (optional)", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        self.ap_lat_entry.grid(row=0, column=3, padx=4, sticky="ew")

        self.ap_lon_entry = ctk.CTkEntry(
            row, height=34, placeholder_text="Lon (optional)", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        self.ap_lon_entry.grid(row=0, column=4, padx=4, sticky="ew")

        btns = ctk.CTkFrame(form, fg_color="transparent")
        btns.pack(fill="x", padx=16, pady=(10, 14))

        ctk.CTkButton(
            btns,
            text="Add Airport",
            height=34,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=self.add_gui_airport,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btns,
            text="Reset Sample Network",
            height=34,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["small_bold"],
            command=self.reset_gui_network,
        ).pack(side="right")

        # Airport Directory List
        list_card = self._card(parent)
        list_card.pack(fill="both", expand=True, pady=(6, 4))

        for code, info in sorted(self.graph.airports.items()):
            ap_row = ctk.CTkFrame(list_card, fg_color=t["card_alt"], corner_radius=8)
            ap_row.pack(fill="x", padx=14, pady=3)
            ctk.CTkLabel(ap_row, text=code, width=56, anchor="w", font=FONTS["mono_bold"], text_color=t["primary"]).pack(
                side="left", padx=(12, 6), pady=7
            )
            ctk.CTkLabel(
                ap_row, text=f"{info['name']} ({info['country']})", anchor="w", font=FONTS["body"], text_color=t["text"]
            ).pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                ap_row,
                text=f"{info.get('lat', 0.0):.4f}°, {info.get('lon', 0.0):.4f}°",
                font=FONTS["mono"],
                text_color=t["muted"],
            ).pack(side="left", padx=12)
            ctk.CTkButton(
                ap_row,
                text="Delete",
                width=64,
                height=26,
                corner_radius=6,
                fg_color=t["danger"],
                hover_color=t["danger_hover"],
                text_color="#FFFFFF",
                font=FONTS["micro"],
                command=lambda c=code: self._delete_airport_inline(c),
            ).pack(side="right", padx=10)

    def add_gui_airport(self):
        code = self.ap_code_entry.get().strip().upper()
        name = self.ap_name_entry.get().strip()
        country = self.ap_country_entry.get().strip()
        lat_raw = self.ap_lat_entry.get().strip()
        lon_raw = self.ap_lon_entry.get().strip()

        if len(code) != 3 or not code.isalpha() or not name or not country:
            messagebox.showwarning("Invalid Airport", "Enter a 3-letter IATA code, name, and country.")
            return

        if lat_raw and lon_raw:
            try:
                lat, lon = float(lat_raw), float(lon_raw)
            except ValueError:
                messagebox.showwarning("Invalid Coordinates", "Latitude and longitude must be numbers.")
                return
        else:
            base_lat, base_lon = COUNTRY_DEFAULT_COORDS.get(country, (25.0, 45.0))
            offset = (len(self.graph.airports) % 7) * 0.6
            lat, lon = base_lat + offset, base_lon + offset

        if not self.graph.add_airport(code, name, country, lat=lat, lon=lon):
            messagebox.showwarning("Duplicate Airport", f"Airport {code} already exists.")
            return

        save_network_graph(self.graph)
        self.show_flight_management("Airports (GPS Network)")

    def _delete_airport_inline(self, code):
        if not messagebox.askyesno("Delete Airport", f"Delete airport {code} and all connected flights?"):
            return
        self.graph.delete_airport(code)
        for flight in list(self.flight_tree.get_all_flights()):
            if flight.source == code or flight.destination == code:
                self.flight_tree.delete(flight.flight_no)
        save_network_graph(self.graph)
        self.show_flight_management("Airports (GPS Network)")

    def reset_gui_network(self):
        if not messagebox.askyesno("Reset Network", "Restore the default 12 airports and 25 flights?"):
            return
        self.graph = reset_network_graph()
        self.flight_tree = create_flight_tree(self.graph)
        self.show_flight_management("Airports (GPS Network)")

    # --------------------------------------------------
    # 6. BOOKINGS & BOARDING PASSES
    # --------------------------------------------------

    def show_bookings(self):
        self.clear_content("Bookings", "bookings")
        t = self.theme
        airport_codes = sorted(self.graph.airports.keys())

        # Create Booking Form
        form = self._card(self.content)
        form.pack(fill="x", pady=(4, 12))

        ctk.CTkLabel(form, text="Create Reservation", font=FONTS["subheading"], text_color=t["text"]).pack(
            anchor="w", padx=18, pady=(14, 8)
        )

        grid = ctk.CTkFrame(form, fg_color="transparent")
        grid.pack(fill="x", padx=18)
        for c in range(4):
            grid.grid_columnconfigure(c, weight=1)

        ctk.CTkLabel(grid, text="Origin", font=FONTS["small"], text_color=t["muted"]).grid(row=0, column=0, sticky="w", padx=4)
        self.booking_source = ctk.CTkComboBox(
            grid, values=airport_codes, height=34, state="readonly", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        if airport_codes:
            self.booking_source.set(airport_codes[0])
        self.booking_source.grid(row=1, column=0, sticky="ew", padx=4, pady=(2, 8))

        ctk.CTkLabel(grid, text="Destination", font=FONTS["small"], text_color=t["muted"]).grid(row=0, column=1, sticky="w", padx=4)
        self.booking_destination = ctk.CTkComboBox(
            grid, values=airport_codes, height=34, state="readonly", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        if len(airport_codes) > 1:
            self.booking_destination.set(airport_codes[1])
        self.booking_destination.grid(row=1, column=1, sticky="ew", padx=4, pady=(2, 8))

        ctk.CTkLabel(grid, text="Optimization", font=FONTS["small"], text_color=t["muted"]).grid(row=0, column=2, sticky="w", padx=4)
        self.booking_criteria = ctk.CTkComboBox(
            grid,
            values=["Cheapest Route", "Fastest Route", "Minimum Stops", "Balanced (Price + Speed)"],
            height=34,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        self.booking_criteria.set("Cheapest Route")
        self.booking_criteria.grid(row=1, column=2, sticky="ew", padx=4, pady=(2, 8))

        ctk.CTkLabel(grid, text="Passengers", font=FONTS["small"], text_color=t["muted"]).grid(row=0, column=3, sticky="w", padx=4)
        self.booking_passengers = ctk.CTkComboBox(
            grid,
            values=[str(i) for i in range(1, 10)],
            height=34,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        self.booking_passengers.set("1")
        self.booking_passengers.grid(row=1, column=3, sticky="ew", padx=4, pady=(2, 8))

        ctk.CTkLabel(grid, text="Passenger Name *", font=FONTS["small"], text_color=t["muted"]).grid(row=2, column=0, sticky="w", padx=4)
        self.booking_name = ctk.CTkEntry(
            grid, height=34, placeholder_text="Full name", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        self.booking_name.grid(row=3, column=0, sticky="ew", padx=4, pady=(2, 8))

        ctk.CTkLabel(grid, text="Phone *", font=FONTS["small"], text_color=t["muted"]).grid(row=2, column=1, sticky="w", padx=4)
        self.booking_phone = ctk.CTkEntry(
            grid, height=34, placeholder_text="Phone number", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        self.booking_phone.grid(row=3, column=1, sticky="ew", padx=4, pady=(2, 8))

        ctk.CTkLabel(grid, text="Email", font=FONTS["small"], text_color=t["muted"]).grid(row=2, column=2, sticky="w", padx=4)
        self.booking_email = ctk.CTkEntry(
            grid, height=34, placeholder_text="Optional", fg_color=t["input_bg"], border_color=t["border"], text_color=t["text"]
        )
        self.booking_email.grid(row=3, column=2, sticky="ew", padx=4, pady=(2, 8))

        opts = ctk.CTkFrame(form, fg_color="transparent")
        opts.pack(fill="x", padx=22, pady=(4, 14))

        self.booking_pick_seats_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            opts,
            text="Select seats on cabin map",
            variable=self.booking_pick_seats_var,
            font=FONTS["small"],
            text_color=t["text"],
            fg_color=t["primary"],
        ).pack(side="left", padx=(0, 16))

        self.booking_schedule_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            opts,
            text="Enforce schedule & layovers",
            variable=self.booking_schedule_var,
            font=FONTS["small"],
            text_color=t["text"],
            fg_color=t["primary"],
        ).pack(side="left")

        ctk.CTkButton(
            opts,
            text="Find Route & Book",
            width=180,
            height=36,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["body_bold"],
            command=self.create_gui_booking,
        ).pack(side="right")

        # Search Booking Bar
        search_card = self._card(self.content)
        search_card.pack(fill="x", pady=(0, 12))
        srow = ctk.CTkFrame(search_card, fg_color="transparent")
        srow.pack(fill="x", padx=18, pady=12)

        self.booking_search_entry = ctk.CTkEntry(
            srow,
            height=36,
            placeholder_text="Search by Booking ID / PNR (e.g. SR0001)",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
        )
        self.booking_search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(
            srow,
            text="View Boarding Pass",
            width=150,
            height=36,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=self.search_gui_booking,
        ).pack(side="right")

        self.booking_list_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.booking_list_frame.pack(fill="both", expand=True)
        self.refresh_booking_list()

    def create_gui_booking(self):
        source = self.booking_source.get()
        destination = self.booking_destination.get()
        name = self.booking_name.get().strip()
        phone = self.booking_phone.get().strip()
        email = self.booking_email.get().strip()
        passengers = int(self.booking_passengers.get())
        pick_seats = bool(self.booking_pick_seats_var.get())
        enforce_schedule = bool(self.booking_schedule_var.get())

        if source == destination:
            messagebox.showwarning("Invalid Route", "Origin and destination cannot be the same.")
            return
        if not name or not phone:
            messagebox.showwarning("Missing Details", "Passenger name and phone are required.")
            return

        criteria = self._map_criteria(self.booking_criteria.get())
        result = dijkstra(
            self.graph,
            source,
            destination,
            criteria,
            booking_manager=self.booking_manager,
            passengers=passengers,
            enforce_schedule=enforce_schedule,
        )
        if result is None:
            messagebox.showwarning("No Route", f"No route found with {passengers} seat(s) free.")
            return

        def finalize(chosen_seats=None):
            try:
                booking = self.booking_manager.create_booking_from_route(
                    result["flights"],
                    name=name,
                    phone=phone,
                    email=email,
                    source=source,
                    destination=destination,
                    passengers=passengers,
                    chosen_seats=chosen_seats,
                    total_duration=result["total_duration"],
                )
            except (ValueError, OSError) as err:
                messagebox.showerror("Booking Error", str(err))
                return

            self.booking_name.delete(0, "end")
            self.booking_phone.delete(0, "end")
            self.booking_email.delete(0, "end")
            self.refresh_booking_list()
            self._update_sidebar_badges()
            BoardingPassDialog(self, booking, theme=self.theme)

        if pick_seats:
            SeatMapDialog(
                self,
                result["flights"],
                self.booking_manager,
                passengers=passengers,
                on_confirm=finalize,
                theme=self.theme,
            )
        else:
            finalize(None)

    def search_gui_booking(self):
        bid = self.booking_search_entry.get().strip().upper()
        if not bid:
            return
        booking = self.booking_manager.bookings.get(bid)
        if booking is None:
            messagebox.showwarning("Not Found", f"No booking found with PNR {bid}.")
            return
        BoardingPassDialog(self, booking, theme=self.theme)

    def cancel_gui_booking(self, booking_id):
        if not messagebox.askyesno("Cancel Booking", f"Cancel reservation {booking_id}?"):
            return
        ok, msg = self.booking_manager.cancel_booking_by_id(booking_id)
        if not ok:
            messagebox.showinfo("Notice", msg)
            return
        self.refresh_booking_list()
        self._update_sidebar_badges()
        messagebox.showinfo("Cancelled", msg)

    def refresh_booking_list(self):
        t = self.theme
        for w in self.booking_list_frame.winfo_children():
            w.destroy()

        bookings = list(reversed(list(self.booking_manager.bookings.values())))
        if not bookings:
            self._show_message_card(self.booking_list_frame, "No bookings recorded yet.")
            return

        for b in bookings:
            card = self._card(self.booking_list_frame)
            card.pack(fill="x", pady=5)

            is_conf = b.get("status") == "CONFIRMED"
            st_col = t["success"] if is_conf else t["danger"]
            st_bg = t["success_soft"] if is_conf else t["danger_soft"]

            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=12)

            ctk.CTkLabel(row, text=b["booking_id"], font=FONTS["mono_bold"], text_color=t["primary"]).pack(
                side="left", padx=(0, 12)
            )
            ctk.CTkLabel(
                row,
                text=f"{b['name']} (x{b.get('passengers', 1)})",
                font=FONTS["body_bold"],
                text_color=t["text"],
            ).pack(side="left", padx=(0, 14))
            ctk.CTkLabel(
                row,
                text=f"{b['source']} → {b['destination']}  •  ${b['total_price']}  •  {b['total_duration']}h",
                font=FONTS["mono"],
                text_color=t["muted"],
            ).pack(side="left")

            badge = ctk.CTkFrame(row, fg_color=st_bg, corner_radius=6)
            badge.pack(side="left", padx=12)
            ctk.CTkLabel(badge, text=b["status"], font=FONTS["micro"], text_color=st_col).pack(padx=8, pady=3)

            ctk.CTkButton(
                row,
                text="Cancel",
                width=74,
                height=30,
                corner_radius=6,
                fg_color=t["danger"],
                hover_color=t["danger_hover"],
                text_color="#FFFFFF",
                font=FONTS["small_bold"],
                state="normal" if is_conf else "disabled",
                command=lambda bid=b["booking_id"]: self.cancel_gui_booking(bid),
            ).pack(side="right", padx=(6, 0))

            ctk.CTkButton(
                row,
                text="Boarding Pass",
                width=120,
                height=30,
                corner_radius=6,
                border_width=1,
                border_color=t["border"],
                fg_color=t["card_alt"],
                hover_color=t["card_hover"],
                text_color=t["text"],
                font=FONTS["small_bold"],
                command=lambda bk=b: BoardingPassDialog(self, bk, theme=self.theme),
            ).pack(side="right")

    # --------------------------------------------------
    # 7. ROUTE NETWORK (REAL GPS MAP)
    # --------------------------------------------------

    def show_route_network(self):
        self.clear_content("Route Network", "route_network", use_full_viewport=True)
        t = self.theme
        airport_codes = sorted(self.graph.airports.keys())

        # Floating Control Bar
        controls = self._card(self.full_frame)
        controls.pack(fill="x", pady=(0, 8))

        bar = ctk.CTkFrame(controls, fg_color="transparent")
        bar.pack(fill="x", padx=14, pady=10)

        self.network_source = ctk.CTkComboBox(
            bar,
            values=airport_codes,
            width=86,
            height=34,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
            command=lambda _val: self.draw_route_network(),
        )
        if "LHE" in airport_codes:
            self.network_source.set("LHE")
        elif airport_codes:
            self.network_source.set(airport_codes[0])
        self.network_source.pack(side="left", padx=(0, 4))

        ctk.CTkButton(
            bar,
            text="⇄",
            width=34,
            height=34,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["primary"],
            font=("Segoe UI", 14, "bold"),
            command=lambda: (self._swap_airports(self.network_source, self.network_destination), self.draw_route_network()),
        ).pack(side="left", padx=2)

        self.network_destination = ctk.CTkComboBox(
            bar,
            values=airport_codes,
            width=86,
            height=34,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
            command=lambda _val: self.draw_route_network(),
        )
        if "JFK" in airport_codes:
            self.network_destination.set("JFK")
        elif len(airport_codes) > 1:
            self.network_destination.set(airport_codes[1])
        self.network_destination.pack(side="left", padx=(4, 8))

        self.network_criteria = ctk.CTkComboBox(
            bar,
            values=["Cheapest", "Fastest", "Min Stops", "Balanced", "Promotional"],
            width=120,
            height=34,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
            command=lambda _val: self.draw_route_network(),
        )
        self.network_criteria.set("Cheapest")
        self.network_criteria.pack(side="left", padx=(0, 8))

        self.network_show_all_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            bar,
            text="All Routes",
            variable=self.network_show_all_var,
            font=FONTS["small"],
            text_color=t["text"],
            fg_color=t["primary"],
            command=self.draw_route_network,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            bar,
            text="Fit Route",
            width=76,
            height=34,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["small_bold"],
            command=self._fit_active_route,
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            bar,
            text="World",
            width=64,
            height=34,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["small_bold"],
            command=lambda: self.map_widget_panel.world_view() if self.map_widget_panel else None,
        ).pack(side="left", padx=3)

        # Animation Pause/Play & Speed Controls
        self._network_anim_paused = False
        self.anim_toggle_btn = ctk.CTkButton(
            bar,
            text="❚❚ Pause",
            width=80,
            height=34,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=self._toggle_network_animation,
        )
        self.anim_toggle_btn.pack(side="right", padx=(4, 0))

        self.anim_speed_menu = ctk.CTkComboBox(
            bar,
            values=["0.5x", "1x", "2x"],
            width=72,
            height=34,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
            command=self._change_network_anim_speed,
        )
        self.anim_speed_menu.set("1x")
        self.anim_speed_menu.pack(side="right", padx=4)

        ctk.CTkLabel(
            bar,
            text="Flow:",
            font=FONTS["small"],
            text_color=t["muted"],
        ).pack(side="right", padx=(6, 2))

        self.network_info = ctk.CTkLabel(
            self.full_frame,
            text="Click any airport marker on the map to inspect details or set Origin/Destination.",
            font=FONTS["small_bold"],
            text_color=t["muted"],
        )
        self.network_info.pack(anchor="w", padx=4, pady=(0, 6))

        self.map_widget_panel = RouteMapWidget(
            self.full_frame,
            self.graph,
            self.theme,
            on_set_origin=self._map_set_origin,
            on_set_destination=self._map_set_destination,
        )
        self.map_widget_panel.pack(fill="both", expand=True)

        self._active_map_flights = []
        self.draw_route_network()

    def _map_set_origin(self, code):
        self.network_source.set(code)
        if self.network_source.get() != self.network_destination.get():
            self.draw_route_network()

    def _map_set_destination(self, code):
        self.network_destination.set(code)
        if self.network_source.get() != self.network_destination.get():
            self.draw_route_network()

    def _fit_active_route(self):
        if self.map_widget_panel is not None:
            self.map_widget_panel.fit_route(getattr(self, "_active_map_flights", []))

    def _toggle_network_animation(self):
        self._network_anim_paused = not self._network_anim_paused
        if self.map_widget_panel is not None:
            self.map_widget_panel.set_animation_paused(self._network_anim_paused)
        self.anim_toggle_btn.configure(
            text="▶ Play" if self._network_anim_paused else "❚❚ Pause"
        )

    def _change_network_anim_speed(self, speed_label):
        if self.map_widget_panel is not None:
            self.map_widget_panel.set_animation_speed(speed_label)

    def draw_route_network(self):
        t = self.theme
        source = self.network_source.get()
        destination = self.network_destination.get()
        if source == destination:
            self._active_map_flights = []
            self.network_info.configure(
                text=f"Origin and destination are both {source}. Select two different airports to highlight a route.",
                text_color=t["accent"],
            )
            if self.map_widget_panel is not None:
                self.map_widget_panel.render_network(
                    route_flights=[],
                    show_all=bool(self.network_show_all_var.get()),
                    is_promo=False,
                )
            return

        crit_map = {
            "Cheapest": "cheapest",
            "Fastest": "fastest",
            "Min Stops": "stops",
            "Balanced": "balanced",
            "Promotional": "promotional",
        }
        criteria = crit_map[self.network_criteria.get()]

        is_promo = criteria == "promotional"
        if is_promo:
            discounts = get_promotional_discounts()
            result = bellman_ford(self.graph, source, destination, discounts)
            if result is not None and result.get("negative_cycle"):
                result = None
        else:
            result = dijkstra(self.graph, source, destination, criteria)

        flights = result["flights"] if result is not None else []
        self._active_map_flights = flights

        if result is None:
            self.network_info.configure(
                text=f"No route found between {source} and {destination}.",
                text_color=t["accent"],
            )
        else:
            fare = result.get("discounted_cost", result["total_cost"])
            self.network_info.configure(
                text=(
                    f"{source} → {destination}   •   "
                    f"Fare: ${fare}   •   Duration: {result['total_duration']}h   •   "
                    f"Stops: {result['total_stops']}   •   Mode: {self.network_criteria.get()}"
                ),
                text_color=t["success"] if is_promo else t["primary"],
            )

        if self.map_widget_panel is not None:
            self.map_widget_panel.render_network(
                route_flights=flights,
                show_all=bool(self.network_show_all_var.get()),
                is_promo=is_promo,
            )
