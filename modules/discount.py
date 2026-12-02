
import json
import os


DEFAULT_DISCOUNTS = {
    "PK101": 320
}

DEFAULT_DISCOUNTS_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "database", "discounts.json")
)


def get_promotional_discounts(filepath=None):
    """Load promotional flight discounts from JSON, seeding defaults if absent."""
    target = filepath or DEFAULT_DISCOUNTS_FILE
    if not os.path.exists(target):
        return dict(DEFAULT_DISCOUNTS)

    try:
        with open(target, "r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            return dict(DEFAULT_DISCOUNTS)
        return {
            str(k).upper(): float(v) if float(v) % 1 != 0 else int(float(v))
            for k, v in data.items()
        }
    except (json.JSONDecodeError, OSError, TypeError, ValueError):
        return dict(DEFAULT_DISCOUNTS)


def save_promotional_discounts(discounts, filepath=None):
    """Persist promotional flight discounts to JSON."""
    target = filepath or DEFAULT_DISCOUNTS_FILE
    os.makedirs(os.path.dirname(target), exist_ok=True)
    cleaned = {
        str(k).upper(): float(v) if float(v) % 1 != 0 else int(float(v))
        for k, v in discounts.items()
        if float(v) > 0
    }
    with open(target, "w", encoding="utf-8") as file:
        json.dump(cleaned, file, indent=4)
    return cleaned


def set_promotional_discount(flight_no, amount, filepath=None):
    """Add or update a promotional discount for a flight number."""
    discounts = get_promotional_discounts(filepath)
    discounts[flight_no.strip().upper()] = amount
    return save_promotional_discounts(discounts, filepath)


def remove_promotional_discount(flight_no, filepath=None):
    """Remove a promotional discount for a flight number if present."""
    discounts = get_promotional_discounts(filepath)
    key = flight_no.strip().upper()
    if key in discounts:
        del discounts[key]
        save_promotional_discounts(discounts, filepath)
        return True
    return False
