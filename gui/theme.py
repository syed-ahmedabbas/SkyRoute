"""Centralized Light/Dark theme tokens and typography for SkyRoute."""

import os


def load_tomtom_api_key():
    """Read TOMTOM_API_KEY from environment or project-root .env file."""
    env_key = os.environ.get("TOMTOM_API_KEY", "").strip()
    if env_key:
        return env_key

    env_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", ".env")
    )
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as file:
                for line in file:
                    stripped = line.strip()
                    if not stripped or stripped.startswith("#") or "=" not in stripped:
                        continue
                    k, v = stripped.split("=", 1)
                    if k.strip() == "TOMTOM_API_KEY":
                        return v.strip().strip('"').strip("'")
        except OSError:
            pass
    return ""


def get_map_tile_url(mode="light"):
    """Return TomTom raster tile URL if TOMTOM_API_KEY is set, else CartoDB fallback."""
    api_key = load_tomtom_api_key()
    if api_key:
        style = "night" if mode == "dark" else "main"
        return (
            f"https://api.tomtom.com/map/1/tile/basic/{style}/"
            f"{{z}}/{{x}}/{{y}}.png?key={api_key}"
        )
    return THEMES.get(mode, THEMES["light"])["map_tile"]

THEMES = {
    "light": {
        "mode": "light",
        "background": "#F8FAFC",
        "sidebar": "#FFFFFF",
        "card": "#FFFFFF",
        "card_alt": "#F1F5F9",
        "card_hover": "#E2E8F0",
        "input_bg": "#F8FAFC",
        "border": "#E2E8F0",
        "text": "#0F172A",
        "muted": "#64748B",
        "primary": "#1D4ED8",
        "primary_hover": "#1E40AF",
        "primary_soft": "#DBEAFE",
        "primary_text": "#FFFFFF",
        "accent": "#D97706",
        "accent_soft": "#FEF3C7",
        "success": "#059669",
        "success_soft": "#D1FAE5",
        "danger": "#DC2626",
        "danger_hover": "#B91C1C",
        "danger_soft": "#FEE2E2",
        "occupied": "#FEE2E2",
        "occupied_text": "#991B1B",
        "map_tile": "https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png",
        "map_arc_dim": "#94A3B8",
        "map_arc_active": "#1D4ED8",
        "map_arc_promo": "#059669",
        "map_bg": "#EEF2F6",
    },
    "dark": {
        "mode": "dark",
        "background": "#09090B",
        "sidebar": "#0F0F12",
        "card": "#121215",
        "card_alt": "#18181B",
        "card_hover": "#27272A",
        "input_bg": "#18181B",
        "border": "#27272A",
        "text": "#F4F4F5",
        "muted": "#A1A1AA",
        "primary": "#3B82F6",
        "primary_hover": "#2563EB",
        "primary_soft": "#172554",
        "primary_text": "#FFFFFF",
        "accent": "#F59E0B",
        "accent_soft": "#451A03",
        "success": "#10B981",
        "success_soft": "#064E3B",
        "danger": "#EF4444",
        "danger_hover": "#DC2626",
        "danger_soft": "#450A0A",
        "occupied": "#450A0A",
        "occupied_text": "#FCA5A5",
        "map_tile": "https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png",
        "map_arc_dim": "#52525B",
        "map_arc_active": "#3B82F6",
        "map_arc_promo": "#10B981",
        "map_bg": "#0F0F12",
    },
}

FONTS = {
    "title": ("Segoe UI", 22, "bold"),
    "heading": ("Segoe UI", 16, "bold"),
    "subheading": ("Segoe UI", 13, "bold"),
    "body": ("Segoe UI", 12),
    "body_bold": ("Segoe UI", 12, "bold"),
    "small": ("Segoe UI", 11),
    "small_bold": ("Segoe UI", 11, "bold"),
    "micro": ("Segoe UI", 10, "bold"),
    "iata": ("Consolas", 18, "bold"),
    "mono": ("Consolas", 12),
    "mono_bold": ("Consolas", 12, "bold"),
    "kpi": ("Consolas", 26, "bold"),
}


def get_theme(mode="light"):
    """Return theme dictionary for 'light' or 'dark'."""
    return THEMES.get(mode, THEMES["light"])
