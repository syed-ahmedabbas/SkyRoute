import customtkinter as ctk
from tkinter import filedialog, messagebox

from gui.theme import FONTS, get_theme


SEAT_LETTERS = ["A", "B", "C", "D", "E", "F"]
EXIT_ROWS = {12, 24}


class SeatMapDialog(ctk.CTkToplevel):
    """Interactive 30x6 fuselage cabin seat selector across every leg of a route."""

    def __init__(
        self,
        parent,
        flights,
        booking_manager,
        passengers=1,
        initial_selection=None,
        on_confirm=None,
        theme=None,
    ):
        super().__init__(parent)
        self.flights = flights
        self.booking_manager = booking_manager
        self.passengers = max(1, int(passengers))
        self.on_confirm = on_confirm
        self.theme = theme or get_theme("light")

        self.selections = {}
        initial_selection = initial_selection or {}
        for flight in flights:
            existing = list(initial_selection.get(flight.flight_no, []))
            self.selections[flight.flight_no] = existing[: self.passengers]

        self.active_leg_index = 0
        self.seat_buttons = {}

        self.title("Cabin Seat Selection")
        self.geometry("720x790")
        self.minsize(640, 660)
        self.configure(fg_color=self.theme["background"])
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self._render_leg(0)

    def _build_ui(self):
        t = self.theme

        header = ctk.CTkFrame(
            self,
            fg_color=t["card"],
            border_width=1,
            border_color=t["border"],
            corner_radius=12,
        )
        header.pack(fill="x", padx=18, pady=(16, 10))

        ctk.CTkLabel(
            header,
            text="Cabin Seat Map",
            font=FONTS["heading"],
            text_color=t["text"],
        ).pack(anchor="w", padx=16, pady=(12, 2))

        ctk.CTkLabel(
            header,
            text=f"Select {self.passengers} seat(s) per flight leg  •  30 Rows (A–F)",
            font=FONTS["small"],
            text_color=t["muted"],
        ).pack(anchor="w", padx=16, pady=(0, 12))

        # Leg selector tabs
        self.leg_tab_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.leg_tab_frame.pack(fill="x", padx=18, pady=(0, 8))

        self.leg_buttons = []
        for idx, flight in enumerate(self.flights):
            btn = ctk.CTkButton(
                self.leg_tab_frame,
                text=f"{flight.flight_no} ({flight.source} → {flight.destination})",
                height=34,
                corner_radius=8,
                border_width=1,
                border_color=t["border"],
                fg_color=t["card"],
                hover_color=t["card_hover"],
                text_color=t["text"],
                font=FONTS["small_bold"],
                command=lambda i=idx: self._render_leg(i),
            )
            btn.pack(side="left", padx=(0, 8))
            self.leg_buttons.append(btn)

        # Status & selected seat pills bar
        info_bar = ctk.CTkFrame(
            self,
            fg_color=t["card"],
            border_width=1,
            border_color=t["border"],
            corner_radius=10,
        )
        info_bar.pack(fill="x", padx=18, pady=(0, 8))

        left_info = ctk.CTkFrame(info_bar, fg_color="transparent")
        left_info.pack(side="left", fill="x", expand=True, padx=14, pady=10)

        self.status_label = ctk.CTkLabel(
            left_info,
            text="",
            font=FONTS["body_bold"],
            text_color=t["text"],
        )
        self.status_label.pack(anchor="w")

        self.pills_frame = ctk.CTkFrame(left_info, fg_color="transparent")
        self.pills_frame.pack(anchor="w", pady=(4, 0))

        ctk.CTkButton(
            info_bar,
            text="Auto-Fill",
            width=96,
            height=32,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=self._auto_fill_current_leg,
        ).pack(side="right", padx=14, pady=10)

        # Legend
        legend = ctk.CTkFrame(self, fg_color="transparent")
        legend.pack(fill="x", padx=22, pady=(0, 6))
        for label, color in [
            ("Available", t["card"]),
            ("Selected", t["primary"]),
            ("Occupied", t["occupied"]),
        ]:
            box = ctk.CTkFrame(
                legend,
                width=14,
                height=14,
                fg_color=color,
                border_width=1,
                border_color=t["border"],
                corner_radius=4,
            )
            box.pack(side="left", padx=(0, 6))
            ctk.CTkLabel(
                legend,
                text=label,
                font=FONTS["small"],
                text_color=t["muted"],
            ).pack(side="left", padx=(0, 16))

        ctk.CTkLabel(
            legend,
            text="Exit Rows: 12, 24",
            font=FONTS["small_bold"],
            text_color=t["accent"],
        ).pack(side="right")

        # Fuselage Cabin Grid
        self.grid_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=t["card"],
            border_width=1,
            border_color=t["border"],
            corner_radius=12,
        )
        self.grid_scroll.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        # Footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=18, pady=(0, 16))

        ctk.CTkButton(
            footer,
            text="Cancel",
            width=120,
            height=40,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["body_bold"],
            command=self.destroy,
        ).pack(side="left")

        ctk.CTkButton(
            footer,
            text="Confirm Seat Selection",
            height=40,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["body_bold"],
            command=self._confirm,
        ).pack(side="right", fill="x", expand=True, padx=(10, 0))

    def _render_leg(self, leg_index):
        t = self.theme
        self.active_leg_index = leg_index
        flight = self.flights[leg_index]
        flight_no = flight.flight_no

        for idx, btn in enumerate(self.leg_buttons):
            is_active = idx == leg_index
            btn.configure(
                fg_color=t["primary"] if is_active else t["card"],
                text_color=t["primary_text"] if is_active else t["text"],
            )

        for widget in self.grid_scroll.winfo_children():
            widget.destroy()

        self.seat_buttons = {}
        occupied = self.booking_manager.get_occupied_seat_labels(flight_no)
        selected = self.selections[flight_no]

        # Column headers
        header_row = ctk.CTkFrame(self.grid_scroll, fg_color="transparent")
        header_row.pack(pady=(10, 4))
        ctk.CTkLabel(header_row, text="ROW", width=46, font=FONTS["micro"], text_color=t["muted"]).pack(
            side="left", padx=4
        )
        for idx, letter in enumerate(SEAT_LETTERS):
            if idx == 3:
                ctk.CTkLabel(header_row, text="AISLE", width=44, font=FONTS["micro"], text_color=t["muted"]).pack(
                    side="left"
                )
            ctk.CTkLabel(
                header_row,
                text=letter,
                width=52,
                font=FONTS["small_bold"],
                text_color=t["muted"],
            ).pack(side="left", padx=3)

        total_rows = self.booking_manager.seat_capacity // 6
        for row in range(1, total_rows + 1):
            if row in EXIT_ROWS:
                exit_banner = ctk.CTkFrame(
                    self.grid_scroll,
                    fg_color=t["accent_soft"],
                    corner_radius=6,
                )
                exit_banner.pack(fill="x", padx=28, pady=(6, 2))
                ctk.CTkLabel(
                    exit_banner,
                    text=f"EMERGENCY EXIT ROW {row}  •  EXTRA LEGROOM",
                    font=FONTS["micro"],
                    text_color=t["accent"],
                ).pack(pady=3)

            row_frame = ctk.CTkFrame(self.grid_scroll, fg_color="transparent")
            row_frame.pack(pady=2)

            ctk.CTkLabel(
                row_frame,
                text=f"{row:02d}",
                width=46,
                font=FONTS["mono_bold"],
                text_color=t["muted"],
            ).pack(side="left", padx=4)

            for idx, letter in enumerate(SEAT_LETTERS):
                if idx == 3:
                    ctk.CTkLabel(
                        row_frame,
                        text="│",
                        width=44,
                        font=FONTS["mono"],
                        text_color=t["border"],
                    ).pack(side="left")

                label = f"{row}{letter}"
                is_occ = label in occupied
                is_sel = label in selected

                fg = t["occupied"] if is_occ else (t["primary"] if is_sel else t["card_alt"])
                txt_col = (
                    t["occupied_text"]
                    if is_occ
                    else (t["primary_text"] if is_sel else t["text"])
                )

                btn = ctk.CTkButton(
                    row_frame,
                    text=label,
                    width=52,
                    height=30,
                    corner_radius=6,
                    border_width=1,
                    border_color=t["border"],
                    font=FONTS["mono_bold"],
                    fg_color=fg,
                    text_color=txt_col,
                    hover_color=t["occupied"] if is_occ else t["primary_hover"],
                    state="disabled" if is_occ else "normal",
                    command=lambda s=label: self._toggle_seat(s),
                )
                btn.pack(side="left", padx=3)
                self.seat_buttons[label] = btn

        self._update_status()

    def _toggle_seat(self, label):
        t = self.theme
        flight_no = self.flights[self.active_leg_index].flight_no
        selected = self.selections[flight_no]

        if label in selected:
            selected.remove(label)
            self.seat_buttons[label].configure(fg_color=t["card_alt"], text_color=t["text"])
        else:
            if len(selected) >= self.passengers:
                removed = selected.pop(0)
                if removed in self.seat_buttons:
                    self.seat_buttons[removed].configure(fg_color=t["card_alt"], text_color=t["text"])
            selected.append(label)
            self.seat_buttons[label].configure(fg_color=t["primary"], text_color=t["primary_text"])

        self._update_status()

    def _auto_fill_current_leg(self):
        flight_no = self.flights[self.active_leg_index].flight_no
        selected = self.selections[flight_no]
        occupied = self.booking_manager.get_occupied_seat_labels(flight_no)

        for num in range(1, self.booking_manager.seat_capacity + 1):
            if len(selected) >= self.passengers:
                break
            label = self.booking_manager.seat_label(num)
            if label not in occupied and label not in selected:
                selected.append(label)

        self._render_leg(self.active_leg_index)

    def _update_status(self):
        t = self.theme
        flight = self.flights[self.active_leg_index]
        selected = self.selections[flight.flight_no]
        avail = self.booking_manager.get_available_seat_count(flight.flight_no)

        self.status_label.configure(
            text=f"{flight.flight_no}: {len(selected)}/{self.passengers} selected  •  {avail} seats available"
        )

        for widget in self.pills_frame.winfo_children():
            widget.destroy()

        if not selected:
            ctk.CTkLabel(
                self.pills_frame,
                text="No seats selected yet",
                font=FONTS["small"],
                text_color=t["muted"],
            ).pack(side="left")
        else:
            for idx, seat_lbl in enumerate(selected, start=1):
                pill = ctk.CTkFrame(
                    self.pills_frame,
                    fg_color=t["primary_soft"],
                    corner_radius=6,
                )
                pill.pack(side="left", padx=(0, 6))
                ctk.CTkLabel(
                    pill,
                    text=f"Pax {idx}: {seat_lbl}",
                    font=FONTS["mono_bold"],
                    text_color=t["primary"],
                ).pack(padx=8, pady=2)

    def _confirm(self):
        for flight in self.flights:
            flight_no = flight.flight_no
            selected = self.selections[flight_no]
            if len(selected) != self.passengers:
                occupied = self.booking_manager.get_occupied_seat_labels(flight_no)
                for num in range(1, self.booking_manager.seat_capacity + 1):
                    if len(selected) >= self.passengers:
                        break
                    label = self.booking_manager.seat_label(num)
                    if label not in occupied and label not in selected:
                        selected.append(label)
                if len(selected) != self.passengers:
                    messagebox.showwarning(
                        "Insufficient Seats",
                        f"Flight {flight_no} does not have {self.passengers} available seats.",
                        parent=self,
                    )
                    return

        if self.on_confirm:
            self.on_confirm(self.selections)
        self.destroy()


class BookRouteDialog(ctk.CTkToplevel):
    """Modal dialog to book any searched route directly with optional seat picking."""

    def __init__(
        self,
        parent,
        booking_manager,
        flights,
        source,
        destination,
        passengers=1,
        discount_amount=0.0,
        total_duration=None,
        on_booked=None,
        theme=None,
    ):
        super().__init__(parent)
        self.booking_manager = booking_manager
        self.flights = flights
        self.source = source
        self.destination = destination
        self.passengers = max(1, int(passengers))
        self.discount_amount = float(discount_amount)
        self.total_duration = (
            total_duration
            if total_duration is not None
            else round(sum(f.duration for f in flights), 2)
        )
        self.on_booked = on_booked
        self.theme = theme or get_theme("light")
        self.chosen_seats = {}

        self.title(f"Book Route: {source} → {destination}")
        self.geometry("590x700")
        self.minsize(540, 640)
        self.configure(fg_color=self.theme["background"])
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        t = self.theme

        ctk.CTkLabel(
            self,
            text=f"Confirm Itinerary: {self.source} → {self.destination}",
            font=FONTS["heading"],
            text_color=t["text"],
        ).pack(anchor="w", padx=22, pady=(20, 8))

        summary_card = ctk.CTkFrame(
            self,
            fg_color=t["card"],
            border_width=1,
            border_color=t["border"],
            corner_radius=12,
        )
        summary_card.pack(fill="x", padx=20, pady=6)

        legs_text = "\n".join(
            f"{f.flight_no}   {f.source} → {f.destination}   |   ${f.price}   |   {f.departure}–{f.arrival}"
            for f in self.flights
        )
        ctk.CTkLabel(
            summary_card,
            text=legs_text,
            font=FONTS["mono"],
            text_color=t["text"],
            justify="left",
        ).pack(anchor="w", padx=16, pady=(12, 8))

        self.price_label = ctk.CTkLabel(
            summary_card,
            text="",
            font=FONTS["body_bold"],
            text_color=t["primary"],
            justify="left",
        )
        self.price_label.pack(anchor="w", padx=16, pady=(0, 12))

        form = ctk.CTkFrame(
            self,
            fg_color=t["card"],
            border_width=1,
            border_color=t["border"],
            corner_radius=12,
        )
        form.pack(fill="x", padx=20, pady=8)

        for label_text, attr_name, placeholder in [
            ("Passenger Full Name *", "name_entry", "e.g. Ayesha Khan"),
            ("Phone Number *", "phone_entry", "e.g. +92 300 1234567"),
            ("Email Address", "email_entry", "Optional"),
        ]:
            ctk.CTkLabel(form, text=label_text, font=FONTS["small_bold"], text_color=t["muted"]).pack(
                anchor="w", padx=16, pady=(12, 2)
            )
            entry = ctk.CTkEntry(
                form,
                height=36,
                placeholder_text=placeholder,
                fg_color=t["input_bg"],
                border_color=t["border"],
                text_color=t["text"],
            )
            entry.pack(fill="x", padx=16)
            setattr(self, attr_name, entry)

        ctk.CTkLabel(form, text="Passengers", font=FONTS["small_bold"], text_color=t["muted"]).pack(
            anchor="w", padx=16, pady=(12, 2)
        )
        self.passengers_menu = ctk.CTkComboBox(
            form,
            values=[str(i) for i in range(1, 10)],
            height=36,
            state="readonly",
            fg_color=t["input_bg"],
            border_color=t["border"],
            text_color=t["text"],
            command=self._on_passenger_change,
        )
        self.passengers_menu.set(str(self.passengers))
        self.passengers_menu.pack(fill="x", padx=16, pady=(0, 14))

        seat_row = ctk.CTkFrame(
            self,
            fg_color=t["card"],
            border_width=1,
            border_color=t["border"],
            corner_radius=12,
        )
        seat_row.pack(fill="x", padx=20, pady=6)

        self.seat_preview_label = ctk.CTkLabel(
            seat_row,
            text="Seats: Auto-assign next available",
            font=FONTS["small"],
            text_color=t["muted"],
            wraplength=330,
            justify="left",
        )
        self.seat_preview_label.pack(side="left", padx=14, pady=12)

        ctk.CTkButton(
            seat_row,
            text="Select Seats",
            width=130,
            height=34,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["small_bold"],
            command=self._open_seat_map,
        ).pack(side="right", padx=14, pady=10)

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(12, 20))

        ctk.CTkButton(
            actions,
            text="Cancel",
            width=120,
            height=42,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["body_bold"],
            command=self.destroy,
        ).pack(side="left")

        ctk.CTkButton(
            actions,
            text="Confirm Booking",
            height=42,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["body_bold"],
            command=self._submit_booking,
        ).pack(side="right", fill="x", expand=True, padx=(10, 0))

        self._refresh_price_summary()

    def _on_passenger_change(self, value):
        self.passengers = int(value)
        self.chosen_seats = {}
        self.seat_preview_label.configure(
            text="Seats: Auto-assign next available",
            text_color=self.theme["muted"],
        )
        self._refresh_price_summary()

    def _refresh_price_summary(self):
        unit_price = sum(f.price for f in self.flights)
        gross = unit_price * self.passengers
        discount_total = self.discount_amount * self.passengers
        net = max(0, gross - discount_total)
        if discount_total > 0:
            text = (
                f"Passengers: {self.passengers}  •  "
                f"Original: ${gross}  •  Discount: -${discount_total:g}  •  "
                f"Total: ${net:g}  •  {self.total_duration}h"
            )
        else:
            text = (
                f"Passengers: {self.passengers}  •  "
                f"Total: ${net:g}  •  {self.total_duration}h"
            )
        self.price_label.configure(text=text)

    def _open_seat_map(self):
        SeatMapDialog(
            self,
            self.flights,
            self.booking_manager,
            passengers=self.passengers,
            initial_selection=self.chosen_seats,
            on_confirm=self._on_seats_selected,
            theme=self.theme,
        )

    def _on_seats_selected(self, seats):
        self.chosen_seats = seats
        preview = "  |  ".join(
            f"{fno}: {', '.join(labels)}" for fno, labels in seats.items()
        )
        self.seat_preview_label.configure(
            text=f"Selected: {preview}",
            text_color=self.theme["primary"],
        )

    def _submit_booking(self):
        try:
            booking = self.booking_manager.create_booking_from_route(
                self.flights,
                name=self.name_entry.get(),
                phone=self.phone_entry.get(),
                email=self.email_entry.get(),
                source=self.source,
                destination=self.destination,
                passengers=self.passengers,
                chosen_seats=self.chosen_seats,
                discount_amount=self.discount_amount,
                total_duration=self.total_duration,
            )
        except (ValueError, OSError) as error:
            messagebox.showwarning("Booking Error", str(error), parent=self)
            return

        seats_info = "\n".join(
            f"{fno}: {seat}" for fno, seat in booking["seats"].items()
        )
        messagebox.showinfo(
            "Booking Confirmed",
            f"Booking Reference: {booking['booking_id']}\n"
            f"Passenger: {booking['name']} (x{booking['passengers']})\n"
            f"Total Paid: ${booking['total_price']}\n\n"
            f"Seats:\n{seats_info}",
            parent=self,
        )

        if self.on_booked:
            self.on_booked(booking)
        self.destroy()


class BoardingPassDialog(ctk.CTkToplevel):
    """Airline boarding-pass / e-ticket modal with .txt export."""

    def __init__(self, parent, booking, theme=None):
        super().__init__(parent)
        self.booking = booking
        self.theme = theme or get_theme("light")

        self.title(f"Boarding Pass — {booking['booking_id']}")
        self.geometry("620x680")
        self.minsize(560, 600)
        self.configure(fg_color=self.theme["background"])
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        t = self.theme
        b = self.booking

        # Outer Boarding Pass Card
        pass_card = ctk.CTkFrame(
            self,
            fg_color=t["card"],
            border_width=1,
            border_color=t["border"],
            corner_radius=14,
        )
        pass_card.pack(fill="both", expand=True, padx=20, pady=(18, 12))

        # Top airline strip
        top_strip = ctk.CTkFrame(pass_card, fg_color=t["primary"], corner_radius=10)
        top_strip.pack(fill="x", padx=12, pady=12)

        ctk.CTkLabel(
            top_strip,
            text="SKYROUTE AIRLINES  •  E-TICKET & BOARDING PASS",
            font=FONTS["small_bold"],
            text_color=t["primary_text"],
        ).pack(side="left", padx=14, pady=10)

        ctk.CTkLabel(
            top_strip,
            text=f"PNR {b['booking_id']}",
            font=FONTS["mono_bold"],
            text_color=t["primary_text"],
        ).pack(side="right", padx=14, pady=10)

        # Route Banner
        route_row = ctk.CTkFrame(pass_card, fg_color="transparent")
        route_row.pack(fill="x", padx=20, pady=(8, 10))

        ctk.CTkLabel(
            route_row,
            text=b["source"],
            font=("Consolas", 28, "bold"),
            text_color=t["text"],
        ).pack(side="left")

        ctk.CTkLabel(
            route_row,
            text="  ✈  ━━━━━━━━━━━  ",
            font=FONTS["mono_bold"],
            text_color=t["primary"],
        ).pack(side="left", padx=8)

        ctk.CTkLabel(
            route_row,
            text=b["destination"],
            font=("Consolas", 28, "bold"),
            text_color=t["text"],
        ).pack(side="left")

        status_color = t["success"] if b["status"] == "CONFIRMED" else t["danger"]
        status_bg = t["success_soft"] if b["status"] == "CONFIRMED" else t["danger_soft"]
        badge = ctk.CTkFrame(route_row, fg_color=status_bg, corner_radius=6)
        badge.pack(side="right")
        ctk.CTkLabel(
            badge,
            text=b["status"],
            font=FONTS["micro"],
            text_color=status_color,
        ).pack(padx=10, pady=4)

        # Passenger metadata grid
        meta_card = ctk.CTkFrame(pass_card, fg_color=t["card_alt"], corner_radius=10)
        meta_card.pack(fill="x", padx=16, pady=6)
        for col in range(3):
            meta_card.grid_columnconfigure(col, weight=1)

        meta_items = [
            ("PASSENGER", f"{b['name']} (x{b.get('passengers', 1)})"),
            ("CONTACT", b["phone"]),
            ("EMAIL", b.get("email") or "—"),
            ("TOTAL DURATION", f"{b['total_duration']} hrs"),
            ("DISCOUNT", f"-${b.get('discount_amount', 0)}"),
            ("TOTAL FARE", f"${b['total_price']}"),
        ]
        for idx, (lbl, val) in enumerate(meta_items):
            r, c = divmod(idx, 3)
            cell = ctk.CTkFrame(meta_card, fg_color="transparent")
            cell.grid(row=r, column=c, sticky="w", padx=12, pady=8)
            ctk.CTkLabel(cell, text=lbl, font=FONTS["micro"], text_color=t["muted"]).pack(anchor="w")
            ctk.CTkLabel(cell, text=val, font=FONTS["body_bold"], text_color=t["text"]).pack(anchor="w")

        # Flight Legs
        ctk.CTkLabel(
            pass_card,
            text="FLIGHT SEGMENTS & SEAT ASSIGNMENTS",
            font=FONTS["micro"],
            text_color=t["muted"],
        ).pack(anchor="w", padx=18, pady=(12, 4))

        legs_scroll = ctk.CTkScrollableFrame(pass_card, fg_color="transparent")
        legs_scroll.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        for idx, fl in enumerate(b["flights"], start=1):
            fno = fl["flight_no"]
            seat = b["seats"].get(fno, "—")
            leg = ctk.CTkFrame(
                legs_scroll,
                fg_color=t["card_alt"],
                border_width=1,
                border_color=t["border"],
                corner_radius=8,
            )
            leg.pack(fill="x", pady=4)

            dep = fl.get("departure", "--:--")
            arr = fl.get("arrival", "--:--")
            ctk.CTkLabel(
                leg,
                text=f"LEG {idx}  •  {fno}   |   {fl['source']} → {fl['destination']}",
                font=FONTS["mono_bold"],
                text_color=t["primary"],
            ).pack(anchor="w", padx=12, pady=(8, 2))

            ctk.CTkLabel(
                leg,
                text=f"Schedule: {dep} – {arr}  ({fl['duration']}h)   |   Seat(s): {seat}   |   Fare: ${fl['price']}",
                font=FONTS["small"],
                text_color=t["text"],
            ).pack(anchor="w", padx=12, pady=(0, 8))

        # Footer buttons
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=20, pady=(0, 18))

        ctk.CTkButton(
            footer,
            text="Save Ticket (.txt)",
            height=40,
            corner_radius=8,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["body_bold"],
            command=self._export_txt,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            footer,
            text="Close",
            width=120,
            height=40,
            corner_radius=8,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["body_bold"],
            command=self.destroy,
        ).pack(side="right")

    def _export_txt(self):
        b = self.booking
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".txt",
            initialfile=f"SkyRoute_Ticket_{b['booking_id']}.txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return

        lines = [
            "====================================================",
            "        SKYROUTE AIRLINES - DIGITAL BOARDING PASS   ",
            "====================================================",
            f"Booking ID (PNR) : {b['booking_id']}",
            f"Status           : {b['status']}",
            f"Passenger        : {b['name']} (x{b.get('passengers', 1)})",
            f"Phone            : {b['phone']}",
            f"Email            : {b.get('email') or 'N/A'}",
            f"Route            : {b['source']} -> {b['destination']}",
            f"Total Duration   : {b['total_duration']} hours",
            f"Discount Applied : ${b.get('discount_amount', 0)}",
            f"Total Paid       : ${b['total_price']}",
            "----------------------------------------------------",
            "FLIGHT SEGMENTS:",
        ]
        for idx, fl in enumerate(b["flights"], start=1):
            fno = fl["flight_no"]
            seat = b["seats"].get(fno, "N/A")
            lines.append(
                f"  {idx}. {fno} | {fl['source']} -> {fl['destination']} | "
                f"{fl.get('departure', '--:--')}-{fl.get('arrival', '--:--')} | "
                f"Seat(s): {seat} | ${fl['price']}"
            )
        lines.append("====================================================")

        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write("\n".join(lines))
            messagebox.showinfo("Ticket Saved", f"Boarding pass saved to:\n{path}", parent=self)
        except OSError as error:
            messagebox.showerror("Save Error", str(error), parent=self)
