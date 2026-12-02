"""Interactive GPS Route Network map component powered by TkinterMapView."""

import math
import customtkinter as ctk

try:
    import tkintermapview
    HAS_MAPVIEW = True
except Exception:
    HAS_MAPVIEW = False

try:
    from PIL import Image, ImageDraw, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

from gui.theme import FONTS, get_map_tile_url


SPEED_SETTINGS = {
    "0.5x": (60, 0.16),
    "1x": (40, 0.32),
    "2x": (25, 0.65),
}


def great_circle_points(lat1, lon1, lat2, lon2, steps=28):
    """Interpolate smooth great-circle (geodesic) points between two coordinates."""
    phi1, lam1 = math.radians(lat1), math.radians(lon1)
    phi2, lam2 = math.radians(lat2), math.radians(lon2)

    x1 = math.cos(phi1) * math.cos(lam1)
    y1 = math.cos(phi1) * math.sin(lam1)
    z1 = math.sin(phi1)

    x2 = math.cos(phi2) * math.cos(lam2)
    y2 = math.cos(phi2) * math.sin(lam2)
    z2 = math.sin(phi2)

    dot = max(-1.0, min(1.0, x1 * x2 + y1 * y2 + z1 * z2))
    omega = math.acos(dot)

    if omega < 1e-6:
        return [(lat1, lon1), (lat2, lon2)]

    sin_omega = math.sin(omega)
    points = []
    for i in range(steps + 1):
        t = i / steps
        a = math.sin((1.0 - t) * omega) / sin_omega
        b = math.sin(t * omega) / sin_omega
        x = a * x1 + b * x2
        y = a * y1 + b * y2
        z = a * z1 + b * z2
        lat = math.degrees(math.atan2(z, math.hypot(x, y)))
        lon = math.degrees(math.atan2(y, x))
        points.append((lat, lon))
    return points


def _interpolate_along_polyline(points, float_index):
    """Return smoothly interpolated (lat, lon) at a fractional index along points."""
    if not points:
        return (0.0, 0.0)
    if len(points) == 1:
        return points[0]
    idx = int(float_index) % (len(points) - 1)
    frac = float_index - int(float_index)
    lat1, lon1 = points[idx]
    lat2, lon2 = points[idx + 1]
    return (lat1 + (lat2 - lat1) * frac, lon1 + (lon2 - lon1) * frac)


class RouteMapWidget(ctk.CTkFrame):
    """GPS map panel with TomTom/CartoDB tiles, dotted geodesic arcs, and packet animation."""

    def __init__(
        self,
        parent,
        graph,
        theme,
        on_set_origin=None,
        on_set_destination=None,
    ):
        super().__init__(
            parent,
            fg_color=theme["card"],
            border_width=1,
            border_color=theme["border"],
            corner_radius=12,
        )
        self.graph = graph
        self.theme = theme
        self.on_set_origin = on_set_origin
        self.on_set_destination = on_set_destination

        self.markers = []
        self.paths = []
        self.packet_markers = []
        self._packet_icon = None
        self._route_polyline = []
        self._anim_phase = 0.0
        self._anim_after_id = None
        self._anim_paused = False
        self._anim_speed = "1x"

        self.detail_card = None
        self.map_widget = None
        self.fallback_canvas = None
        self._fallback_packet_ids = []
        self._last_route_flights = []
        self._last_show_all = True
        self._last_is_promo = False

        self._init_map()

    def _init_map(self):
        if HAS_MAPVIEW:
            try:
                self.map_widget = tkintermapview.TkinterMapView(
                    self,
                    width=960,
                    height=580,
                    corner_radius=10,
                )
                self.map_widget.pack(fill="both", expand=True, padx=6, pady=6)
                self.map_widget.set_tile_server(get_map_tile_url(self.theme["mode"]), max_zoom=19)
                self.map_widget.set_position(26.0, 28.0)
                self.map_widget.set_zoom(2)
                return
            except Exception:
                self.map_widget = None

        self.fallback_canvas = ctk.CTkCanvas(
            self,
            bg=self.theme["map_bg"],
            highlightthickness=0,
        )
        self.fallback_canvas.pack(fill="both", expand=True, padx=6, pady=6)

    def _build_packet_icon(self, color_hex):
        """Create a crisp circular packet dot PhotoImage (kept referenced on self)."""
        if not HAS_PIL:
            return None
        size = 14
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse((1, 1, size - 2, size - 2), fill=color_hex, outline="#FFFFFF", width=2)
        return ImageTk.PhotoImage(img)

    def set_animation_paused(self, paused):
        self._anim_paused = bool(paused)
        if not self._anim_paused and self._route_polyline and self._anim_after_id is None:
            self._schedule_next_tick()

    def set_animation_speed(self, speed_label):
        if speed_label in SPEED_SETTINGS:
            self._anim_speed = speed_label

    def _stop_animation(self):
        if self._anim_after_id is not None:
            try:
                self.after_cancel(self._anim_after_id)
            except Exception:
                pass
            self._anim_after_id = None

    def destroy(self):
        self._stop_animation()
        self.clear_overlays()
        super().destroy()

    def apply_theme(self, theme):
        self.theme = theme
        self.configure(fg_color=theme["card"], border_color=theme["border"])
        if self.map_widget is not None:
            try:
                self.map_widget.set_tile_server(get_map_tile_url(theme["mode"]), max_zoom=19)
            except Exception:
                pass
        elif self.fallback_canvas is not None:
            self.fallback_canvas.configure(bg=theme["map_bg"])

        self.render_network(
            self._last_route_flights,
            show_all=self._last_show_all,
            is_promo=self._last_is_promo,
        )

    def clear_overlays(self):
        self._stop_animation()
        if self.map_widget is not None:
            for marker in self.markers:
                try:
                    marker.delete()
                except Exception:
                    pass
            for pmarker in self.packet_markers:
                try:
                    pmarker.delete()
                except Exception:
                    pass
            for path in self.paths:
                try:
                    path.delete()
                except Exception:
                    pass
        self.markers = []
        self.packet_markers = []
        self.paths = []
        self._route_polyline = []
        self._fallback_packet_ids = []

    def render_network(self, route_flights=None, show_all=True, is_promo=False):
        route_flights = route_flights or []
        self._last_route_flights = route_flights
        self._last_show_all = show_all
        self._last_is_promo = is_promo

        route_airports = set()
        for f in route_flights:
            route_airports.add(f.source)
            route_airports.add(f.destination)

        if self.map_widget is None:
            self._render_fallback_canvas(route_flights, route_airports, show_all, is_promo)
            return

        self.clear_overlays()
        t = self.theme

        # Draw background network arcs if enabled
        if show_all:
            seen_pairs = set()
            for src in self.graph.graph:
                src_info = self.graph.airports.get(src, {})
                lat1, lon1 = src_info.get("lat", 0.0), src_info.get("lon", 0.0)
                for dst in self.graph.graph[src]:
                    dst_info = self.graph.airports.get(dst, {})
                    lat2, lon2 = dst_info.get("lat", 0.0), dst_info.get("lon", 0.0)
                    pair = tuple(sorted((src, dst)))
                    if pair in seen_pairs:
                        continue
                    seen_pairs.add(pair)
                    pts = great_circle_points(lat1, lon1, lat2, lon2, steps=22)
                    p = self.map_widget.set_path(pts, color=t["map_arc_dim"], width=1.4)
                    self.paths.append(p)

        # Draw dotted geodesic track for the active route + build continuous polyline for packets
        active_color = t["map_arc_promo"] if is_promo else t["map_arc_active"]
        full_polyline = []

        for flight in route_flights:
            s_info = self.graph.airports.get(flight.source, {})
            d_info = self.graph.airports.get(flight.destination, {})
            pts = great_circle_points(
                s_info.get("lat", 0.0),
                s_info.get("lon", 0.0),
                d_info.get("lat", 0.0),
                d_info.get("lon", 0.0),
                steps=32,
            )

            # Dotted/dashed geodesic line: alternating short segments
            for i in range(0, len(pts) - 1, 2):
                seg = self.map_widget.set_path(
                    [pts[i], pts[i + 1]],
                    color=active_color,
                    width=3.5,
                )
                self.paths.append(seg)

            if full_polyline:
                full_polyline.extend(pts[1:])
            else:
                full_polyline.extend(pts)

            mid_lat, mid_lon = pts[len(pts) // 2]
            leg_marker = self.map_widget.set_marker(
                mid_lat,
                mid_lon,
                text=f"{flight.flight_no} ${flight.price}",
                marker_color_circle=active_color,
                marker_color_outside=t["card"],
                text_color=active_color,
                font=("Consolas", 9, "bold"),
            )
            self.markers.append(leg_marker)

        # Draw airport markers
        for code, info in sorted(self.graph.airports.items()):
            lat = info.get("lat", 0.0)
            lon = info.get("lon", 0.0)
            is_active = code in route_airports
            m = self.map_widget.set_marker(
                lat,
                lon,
                text=code,
                marker_color_circle=active_color if is_active else t["accent"],
                marker_color_outside=t["card"],
                text_color=t["text"],
                font=("Consolas", 10, "bold"),
                command=lambda _marker, c=code: self._show_airport_popup(c),
            )
            self.markers.append(m)

        # Create reusable animated packet markers along the active route
        if len(full_polyline) >= 2:
            self._route_polyline = full_polyline
            self._anim_phase = 0.0
            self._packet_icon = self._build_packet_icon(active_color)

            packet_count = max(4, min(10, len(route_flights) * 3))
            span = len(full_polyline) - 1
            for idx in range(packet_count):
                pos_idx = (idx * span / packet_count) % span
                plat, plon = _interpolate_along_polyline(full_polyline, pos_idx)
                kwargs = {"icon": self._packet_icon, "icon_anchor": "center"} if self._packet_icon else {
                    "marker_color_circle": active_color,
                    "marker_color_outside": "#FFFFFF",
                }
                pm = self.map_widget.set_marker(plat, plon, text=None, **kwargs)
                self.packet_markers.append(pm)

            if not self._anim_paused:
                self._schedule_next_tick()

    def _schedule_next_tick(self):
        interval_ms, _ = SPEED_SETTINGS.get(self._anim_speed, SPEED_SETTINGS["1x"])
        self._anim_after_id = self.after(interval_ms, self._animate_step)

    def _animate_step(self):
        self._anim_after_id = None
        if self._anim_paused or len(self._route_polyline) < 2:
            return

        _, step_delta = SPEED_SETTINGS.get(self._anim_speed, SPEED_SETTINGS["1x"])
        span = len(self._route_polyline) - 1
        self._anim_phase = (self._anim_phase + step_delta) % span

        if self.map_widget is not None and self.packet_markers:
            count = len(self.packet_markers)
            for idx, pm in enumerate(self.packet_markers):
                pos_idx = (self._anim_phase + (idx * span / count)) % span
                plat, plon = _interpolate_along_polyline(self._route_polyline, pos_idx)
                try:
                    pm.set_position(plat, plon)
                except Exception:
                    pass
        elif self.fallback_canvas is not None and self._fallback_packet_ids:
            c = self.fallback_canvas
            w = max(c.winfo_width(), 800)
            h = max(c.winfo_height(), 440)
            count = len(self._fallback_packet_ids)
            for idx, item_id in enumerate(self._fallback_packet_ids):
                pos_idx = (self._anim_phase + (idx * span / count)) % span
                plat, plon = _interpolate_along_polyline(self._route_polyline, pos_idx)
                x = (plon + 180.0) / 360.0 * (w - 80) + 40
                y = (90.0 - plat) / 180.0 * (h - 80) + 40
                c.coords(item_id, x - 5, y - 5, x + 5, y + 5)

        self._schedule_next_tick()

    def _render_fallback_canvas(self, route_flights, route_airports, show_all, is_promo):
        self._stop_animation()
        c = self.fallback_canvas
        if c is None:
            return
        c.delete("all")
        self._fallback_packet_ids = []
        self._route_polyline = []

        t = self.theme
        w = max(c.winfo_width(), 800)
        h = max(c.winfo_height(), 440)

        def to_xy(lat, lon):
            x = (lon + 180.0) / 360.0 * (w - 80) + 40
            y = (90.0 - lat) / 180.0 * (h - 80) + 40
            return x, y

        if show_all:
            for src in self.graph.graph:
                s_info = self.graph.airports.get(src, {})
                for dst in self.graph.graph[src]:
                    d_info = self.graph.airports.get(dst, {})
                    pts = great_circle_points(
                        s_info.get("lat", 0.0),
                        s_info.get("lon", 0.0),
                        d_info.get("lat", 0.0),
                        d_info.get("lon", 0.0),
                        steps=16,
                    )
                    coords = []
                    for plat, plon in pts:
                        coords.extend(to_xy(plat, plon))
                    c.create_line(*coords, fill=t["map_arc_dim"], width=1)

        active_color = t["map_arc_promo"] if is_promo else t["map_arc_active"]
        full_polyline = []
        for flight in route_flights:
            s_info = self.graph.airports.get(flight.source, {})
            d_info = self.graph.airports.get(flight.destination, {})
            pts = great_circle_points(
                s_info.get("lat", 0.0),
                s_info.get("lon", 0.0),
                d_info.get("lat", 0.0),
                d_info.get("lon", 0.0),
                steps=24,
            )
            coords = []
            for plat, plon in pts:
                coords.extend(to_xy(plat, plon))
            c.create_line(*coords, fill=active_color, width=3, dash=(6, 6))
            if full_polyline:
                full_polyline.extend(pts[1:])
            else:
                full_polyline.extend(pts)

        for code, info in sorted(self.graph.airports.items()):
            x, y = to_xy(info.get("lat", 0.0), info.get("lon", 0.0))
            col = active_color if code in route_airports else t["accent"]
            r = 7 if code in route_airports else 5
            item = c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline=t["text"], width=1.5)
            c.create_text(x, y + 14, text=code, fill=t["text"], font=("Consolas", 9, "bold"))
            c.tag_bind(item, "<Button-1>", lambda _e, ap=code: self._show_airport_popup(ap))

        if len(full_polyline) >= 2:
            self._route_polyline = full_polyline
            self._anim_phase = 0.0
            span = len(full_polyline) - 1
            packet_count = max(4, min(10, len(route_flights) * 3))
            for idx in range(packet_count):
                pos_idx = (idx * span / packet_count) % span
                plat, plon = _interpolate_along_polyline(full_polyline, pos_idx)
                px, py = to_xy(plat, plon)
                pid = c.create_oval(
                    px - 5, py - 5, px + 5, py + 5,
                    fill=active_color, outline="#FFFFFF", width=1.5
                )
                self._fallback_packet_ids.append(pid)
            if not self._anim_paused:
                self._schedule_next_tick()

    def _show_airport_popup(self, code):
        self._close_popup()
        t = self.theme
        info = self.graph.airports.get(code, {})
        outgoing = self.graph.get_flights(code)
        dests = sorted({f.destination for f in outgoing})

        self.detail_card = ctk.CTkFrame(
            self,
            fg_color=t["card"],
            border_width=1,
            border_color=t["primary"],
            corner_radius=12,
            width=310,
        )
        self.detail_card.place(relx=0.98, rely=0.04, anchor="ne")

        header = ctk.CTkFrame(self.detail_card, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(12, 4))

        ctk.CTkLabel(
            header,
            text=f"{code}  •  {info.get('country', '')}",
            font=FONTS["subheading"],
            text_color=t["primary"],
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="✕",
            width=26,
            height=24,
            corner_radius=6,
            fg_color="transparent",
            hover_color=t["card_hover"],
            text_color=t["muted"],
            command=self._close_popup,
        ).pack(side="right")

        ctk.CTkLabel(
            self.detail_card,
            text=info.get("name", ""),
            font=FONTS["body_bold"],
            text_color=t["text"],
            wraplength=275,
            justify="left",
        ).pack(anchor="w", padx=14, pady=(0, 4))

        ctk.CTkLabel(
            self.detail_card,
            text=f"GPS: {info.get('lat', 0.0):.4f}°, {info.get('lon', 0.0):.4f}°\n"
            f"Outgoing Flights: {len(outgoing)}  ({', '.join(dests) if dests else 'None'})",
            font=FONTS["small"],
            text_color=t["muted"],
            wraplength=275,
            justify="left",
        ).pack(anchor="w", padx=14, pady=(0, 10))

        btns = ctk.CTkFrame(self.detail_card, fg_color="transparent")
        btns.pack(fill="x", padx=14, pady=(0, 12))

        ctk.CTkButton(
            btns,
            text="Set as Origin",
            height=30,
            corner_radius=6,
            fg_color=t["primary"],
            hover_color=t["primary_hover"],
            text_color=t["primary_text"],
            font=FONTS["small_bold"],
            command=lambda c=code: self._pick_origin(c),
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))

        ctk.CTkButton(
            btns,
            text="Set as Destination",
            height=30,
            corner_radius=6,
            border_width=1,
            border_color=t["border"],
            fg_color=t["card_alt"],
            hover_color=t["card_hover"],
            text_color=t["text"],
            font=FONTS["small_bold"],
            command=lambda c=code: self._pick_destination(c),
        ).pack(side="right", fill="x", expand=True)

    def _close_popup(self):
        if self.detail_card is not None:
            try:
                self.detail_card.destroy()
            except Exception:
                pass
            self.detail_card = None

    def _pick_origin(self, code):
        self._close_popup()
        if self.on_set_origin:
            self.on_set_origin(code)

    def _pick_destination(self, code):
        self._close_popup()
        if self.on_set_destination:
            self.on_set_destination(code)

    def fit_route(self, route_flights):
        if self.map_widget is None or not route_flights:
            self.world_view()
            return

        lats = []
        lons = []
        for f in route_flights:
            s = self.graph.airports.get(f.source, {})
            d = self.graph.airports.get(f.destination, {})
            lats.extend([s.get("lat", 0.0), d.get("lat", 0.0)])
            lons.extend([s.get("lon", 0.0), d.get("lon", 0.0)])

        top_left = (max(lats) + 4.0, min(lons) - 6.0)
        bottom_right = (min(lats) - 4.0, max(lons) + 6.0)
        try:
            self.map_widget.fit_bounding_box(top_left, bottom_right)
        except Exception:
            self.world_view()

    def world_view(self):
        if self.map_widget is not None:
            try:
                self.map_widget.set_position(26.0, 28.0)
                self.map_widget.set_zoom(2)
            except Exception:
                pass
