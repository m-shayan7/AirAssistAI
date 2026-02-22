from __future__ import annotations

import random
import re
import string
from datetime import datetime
from pathlib import Path
from typing import Dict

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"

CUSTOMER_CSV = DATA_DIR / "customer_info.csv"
FLIGHT_CSV = DATA_DIR / "flight_info.csv"
BOOKING_CSV = DATA_DIR / "booking_info.csv"
POLICY_CSV = DATA_DIR / "policies.csv"
UPDATE_HISTORY_CSV = DATA_DIR / "update_history.csv"
CHAT_HISTORY_CSV = DATA_DIR / "chat_history.csv"


def now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def normalize_email(email: str) -> str:
    return email.strip().lower()


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def title_case_city(value: str) -> str:
    return " ".join(word.capitalize() for word in clean_text(value).split(" "))


def generate_pnr(length: int = 8) -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(random.choice(alphabet) for _ in range(length))


def build_ticket(customer: Dict[str, str], booking: Dict[str, str], flight: Dict[str, str]) -> Dict[str, str]:
    return {
        "passenger_name": customer.get("name", "Passenger"),
        "email": customer.get("email", ""),
        "contact_number": customer.get("phone", ""),
        "pnr": booking.get("pnr", ""),
        "source": flight.get("source", ""),
        "destination": flight.get("destination", ""),
        "source_airport": flight.get("source_airport", ""),
        "destination_airport": flight.get("destination_airport", ""),
        "date": flight.get("date", ""),
        "time": flight.get("time", ""),
        "airline_name": flight.get("airline_name", "AIR ASSIST"),
        "gate": flight.get("gate", "A1"),
        "entrance": flight.get("entrance", "Terminal 1, Gate A"),
    }


def next_prefixed_id(existing_ids: list[str], prefix: str, width: int = 4) -> str:
    max_value = 0
    for value in existing_ids:
        if not value.startswith(prefix):
            continue
        number = value[len(prefix) :]
        if number.isdigit():
            max_value = max(max_value, int(number))
    return f"{prefix}{max_value + 1:0{width}d}"
