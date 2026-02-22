from __future__ import annotations

import re
from typing import Any

from backend.tools.booking_tools import (
    cancel_booking,
    create_booking,
    get_booking_by_pnr,
    get_user_bookings,
    update_journey,
)
from backend.tools.customer_tools import update_customer_field
from backend.tools.policy_tools import lookup_policies
from backend.tools.validation import validate_date
from backend.utils.helpers import clean_text, title_case_city

SESSION_STATE: dict[str, dict[str, Any]] = {}


EMAIL_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_REGEX = re.compile(r"\+?[0-9\-\s]{8,20}")
DATE_REGEX = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
PNR_REGEX = re.compile(r"\b[A-Z0-9]{6,10}\b")


def detect_intent(message: str) -> str:
    text = message.lower()

    if re.search(r"\b(hi|hello|hey|namaste)\b", text):
        return "greeting"
    if any(token in text for token in ["help", "what can you do", "options"]):
        return "help"
    if any(token in text for token in ["baggage", "allowance", "policy", "luggage"]):
        return "lookup_policies"
    if "cancel" in text:
        return "cancel_booking"
    if any(token in text for token in ["my booking", "show booking", "booking status", "bookings"]):
        return "show_booking"

    update_words = ["update", "change", "modify"]
    customer_words = ["email", "phone", "contact", "address", "name"]
    journey_words = ["journey", "destination", "source", "date", "reschedule", "flight"]

    if any(w in text for w in update_words) and any(w in text for w in customer_words):
        return "update_customer"
    if any(w in text for w in update_words + ["reschedule"]) and any(w in text for w in journey_words):
        return "update_journey"
    if any(token in text for token in ["book", "ticket", "reserve", "flight"]):
        return "create_booking"

    return "fallback"


def handle_chat(customer_id: str, message: str) -> dict[str, Any]:
    message = clean_text(message)
    if not message:
        return {
            "intent": "empty",
            "reply": "Please type your request.",
            "ticket": None,
        }

    state = SESSION_STATE.get(customer_id)
    if state:
        return _handle_state(customer_id, message, state)

    intent = detect_intent(message)

    if intent == "greeting":
        return {
            "intent": intent,
            "reply": "Hello. I am AIR ASSIST. I can help with booking, cancellation, policy lookup, and profile/journey updates.",
            "ticket": None,
        }

    if intent == "help":
        return {
            "intent": intent,
            "reply": (
                "You can ask:\n"
                "1. Book a flight\n"
                "2. Cancel booking by PNR\n"
                "3. Show my bookings\n"
                "4. Baggage/policy questions\n"
                "5. Update email, phone, address, name\n"
                "6. Update journey by PNR"
            ),
            "ticket": None,
        }

    if intent == "lookup_policies":
        return {"intent": intent, "reply": lookup_policies(message), "ticket": None}

    if intent == "show_booking":
        bookings = get_user_bookings(customer_id)
        if not bookings:
            return {
                "intent": intent,
                "reply": "No bookings found for your account.",
                "ticket": None,
            }

        lines = []
        for i, booking in enumerate(bookings[:5], start=1):
            lines.append(
                f"{i}. PNR {booking['pnr']} | {booking['source']} -> {booking['destination']} | {booking['date']} {booking['time']} | {booking['status']}"
            )
        return {
            "intent": intent,
            "reply": "Your recent bookings:\n" + "\n".join(lines),
            "ticket": None,
        }

    if intent == "create_booking":
        parsed = _extract_booking_inputs(message)
        if parsed.get("source") and parsed.get("destination") and parsed.get("date"):
            ok, reply, payload = create_booking(
                customer_id,
                parsed["source"],
                parsed["destination"],
                parsed["date"],
            )
            return {
                "intent": intent,
                "reply": reply,
                "ticket": payload["ticket"] if ok and payload else None,
            }

        SESSION_STATE[customer_id] = {
            "intent": "create_booking",
            "step": "source",
            "data": {
                "source": parsed.get("source"),
                "destination": parsed.get("destination"),
                "date": parsed.get("date"),
            },
        }

        if not parsed.get("source"):
            return {"intent": intent, "reply": "Sure. Please share source city.", "ticket": None}
        if not parsed.get("destination"):
            SESSION_STATE[customer_id]["step"] = "destination"
            return {
                "intent": intent,
                "reply": "Please share destination city.",
                "ticket": None,
            }

        SESSION_STATE[customer_id]["step"] = "date"
        return {
            "intent": intent,
            "reply": "Please share travel date in YYYY-MM-DD format.",
            "ticket": None,
        }

    if intent == "cancel_booking":
        pnr = _extract_pnr(message)
        if pnr:
            ok, reply = cancel_booking(customer_id, pnr)
            return {"intent": intent, "reply": reply, "ticket": None}

        SESSION_STATE[customer_id] = {"intent": "cancel_booking", "step": "pnr"}
        return {
            "intent": intent,
            "reply": "Please share your PNR number to cancel the booking.",
            "ticket": None,
        }

    if intent == "update_customer":
        field = _extract_customer_field(message)
        value = _extract_customer_value(field, message) if field else None

        if field and value:
            ok, reply, _ = update_customer_field(customer_id, field, value)
            return {
                "intent": intent,
                "reply": reply,
                "ticket": _latest_active_ticket(customer_id) if ok else None,
            }

        SESSION_STATE[customer_id] = {
            "intent": "update_customer",
            "step": "field",
            "field": field,
        }

        if field:
            SESSION_STATE[customer_id]["step"] = "value"
            return {
                "intent": intent,
                "reply": f"Please share the new {field}.",
                "ticket": None,
            }

        return {
            "intent": intent,
            "reply": "What would you like to update: name, email, phone, or address?",
            "ticket": None,
        }

    if intent == "update_journey":
        pnr = _extract_pnr(message)
        updates = _extract_journey_updates(message)

        if pnr and any(value is not None for value in updates.values()):
            ok, reply, payload = update_journey(
                customer_id,
                pnr,
                source=updates["source"],
                destination=updates["destination"],
                date=updates["date"],
            )
            return {
                "intent": intent,
                "reply": reply,
                "ticket": payload["ticket"] if ok and payload else None,
            }

        SESSION_STATE[customer_id] = {
            "intent": "update_journey",
            "step": "pnr",
            "data": {"pnr": pnr, "source": None, "destination": None, "date": None},
        }
        if pnr:
            SESSION_STATE[customer_id]["step"] = "source"
            return {
                "intent": intent,
                "reply": "Please share new source city (or type 'skip').",
                "ticket": None,
            }

        return {
            "intent": intent,
            "reply": "Please share your PNR number first.",
            "ticket": None,
        }

    return {
        "intent": "fallback",
        "reply": "I can help with booking, cancellation, policies, and customer or journey updates. Type 'help' for examples.",
        "ticket": None,
    }


def _handle_state(customer_id: str, message: str, state: dict[str, Any]) -> dict[str, Any]:
    intent = state["intent"]

    if intent == "create_booking":
        data = state["data"]
        if state["step"] == "source":
            data["source"] = title_case_city(message)
            state["step"] = "destination"
            return {
                "intent": intent,
                "reply": "Got it. Now share destination city.",
                "ticket": None,
            }
        if state["step"] == "destination":
            data["destination"] = title_case_city(message)
            state["step"] = "date"
            return {
                "intent": intent,
                "reply": "Now share travel date in YYYY-MM-DD format.",
                "ticket": None,
            }

        date = _extract_date(message)
        if not date or not validate_date(date):
            return {
                "intent": intent,
                "reply": "Please send a valid future date in YYYY-MM-DD format.",
                "ticket": None,
            }

        data["date"] = date
        SESSION_STATE.pop(customer_id, None)
        ok, reply, payload = create_booking(
            customer_id,
            data["source"],
            data["destination"],
            data["date"],
        )
        return {
            "intent": intent,
            "reply": reply,
            "ticket": payload["ticket"] if ok and payload else None,
        }

    if intent == "cancel_booking":
        pnr = _extract_pnr(message)
        if not pnr:
            return {
                "intent": intent,
                "reply": "PNR should be 6-10 alphanumeric characters. Please try again.",
                "ticket": None,
            }
        SESSION_STATE.pop(customer_id, None)
        ok, reply = cancel_booking(customer_id, pnr)
        return {"intent": intent, "reply": reply, "ticket": None}

    if intent == "update_customer":
        if state["step"] == "field":
            field = _extract_customer_field(message)
            if not field:
                return {
                    "intent": intent,
                    "reply": "Please choose one field: name, email, phone, or address.",
                    "ticket": None,
                }
            state["field"] = field
            state["step"] = "value"
            return {
                "intent": intent,
                "reply": f"Please share new {field}.",
                "ticket": None,
            }

        field = state.get("field")
        value = _extract_customer_value(field, message) or message.strip()
        SESSION_STATE.pop(customer_id, None)
        ok, reply, _ = update_customer_field(customer_id, field, value)
        return {
            "intent": intent,
            "reply": reply,
            "ticket": _latest_active_ticket(customer_id) if ok else None,
        }

    if intent == "update_journey":
        data = state["data"]

        if state["step"] == "pnr":
            pnr = _extract_pnr(message)
            if not pnr:
                return {
                    "intent": intent,
                    "reply": "Please share a valid PNR.",
                    "ticket": None,
                }
            data["pnr"] = pnr
            state["step"] = "source"
            return {
                "intent": intent,
                "reply": "Please share new source city (or type 'skip').",
                "ticket": None,
            }

        if state["step"] == "source":
            data["source"] = None if message.lower() == "skip" else title_case_city(message)
            state["step"] = "destination"
            return {
                "intent": intent,
                "reply": "Please share new destination city (or type 'skip').",
                "ticket": None,
            }

        if state["step"] == "destination":
            data["destination"] = None if message.lower() == "skip" else title_case_city(message)
            state["step"] = "date"
            return {
                "intent": intent,
                "reply": "Please share new travel date in YYYY-MM-DD format (or type 'skip').",
                "ticket": None,
            }

        if message.lower() != "skip":
            date = _extract_date(message)
            if not date or not validate_date(date):
                return {
                    "intent": intent,
                    "reply": "Please share a valid date in YYYY-MM-DD format, or type 'skip'.",
                    "ticket": None,
                }
            data["date"] = date

        if not any([data["source"], data["destination"], data["date"]]):
            SESSION_STATE.pop(customer_id, None)
            return {
                "intent": intent,
                "reply": "No changes provided. Journey update cancelled.",
                "ticket": None,
            }

        SESSION_STATE.pop(customer_id, None)
        ok, reply, payload = update_journey(
            customer_id,
            data["pnr"],
            source=data["source"],
            destination=data["destination"],
            date=data["date"],
        )
        return {
            "intent": intent,
            "reply": reply,
            "ticket": payload["ticket"] if ok and payload else None,
        }

    SESSION_STATE.pop(customer_id, None)
    return {
        "intent": "fallback",
        "reply": "Session reset. Please send your request again.",
        "ticket": None,
    }


def _extract_date(message: str) -> str | None:
    match = DATE_REGEX.search(message)
    return match.group(1) if match else None


def _extract_pnr(message: str) -> str | None:
    candidates = PNR_REGEX.findall(message.upper())
    for candidate in candidates:
        if any(char.isdigit() for char in candidate):
            return candidate
    return None


def _extract_booking_inputs(message: str) -> dict[str, str | None]:
    lowered = message.lower()
    source = None
    destination = None

    match = re.search(r"from\s+([a-zA-Z\s]+?)\s+to\s+([a-zA-Z\s]+?)(?:\s+on\s+|$)", lowered)
    if match:
        source = title_case_city(match.group(1))
        destination = title_case_city(match.group(2))

    if not source:
        source_match = re.search(r"source\s*[:=]\s*([a-zA-Z\s]+)", message, re.IGNORECASE)
        if source_match:
            source = title_case_city(source_match.group(1))

    if not destination:
        destination_match = re.search(
            r"destination\s*[:=]\s*([a-zA-Z\s]+)", message, re.IGNORECASE
        )
        if destination_match:
            destination = title_case_city(destination_match.group(1))

    return {
        "source": source,
        "destination": destination,
        "date": _extract_date(message),
    }


def _extract_customer_field(message: str) -> str | None:
    text = message.lower()
    if "email" in text:
        return "email"
    if "phone" in text or "contact" in text:
        return "phone"
    if "address" in text:
        return "address"
    if "name" in text:
        return "name"
    return None


def _extract_customer_value(field: str | None, message: str) -> str | None:
    if not field:
        return None

    if field == "email":
        match = EMAIL_REGEX.search(message)
        return match.group(0) if match else None
    if field == "phone":
        match = PHONE_REGEX.search(message)
        return match.group(0).strip() if match else None

    to_match = re.search(r"\bto\b\s+(.+)$", message, re.IGNORECASE)
    if to_match:
        return to_match.group(1).strip()
    return None


def _extract_journey_updates(message: str) -> dict[str, str | None]:
    source = None
    destination = None
    date = _extract_date(message)

    source_match = re.search(r"source\s*[:=]\s*([a-zA-Z\s]+)", message, re.IGNORECASE)
    if source_match:
        source = title_case_city(source_match.group(1))

    destination_match = re.search(
        r"destination\s*[:=]\s*([a-zA-Z\s]+)", message, re.IGNORECASE
    )
    if destination_match:
        destination = title_case_city(destination_match.group(1))

    natural_dest = re.search(r"destination\s+to\s+([a-zA-Z\s]+)", message, re.IGNORECASE)
    if natural_dest and not destination:
        destination = title_case_city(natural_dest.group(1))

    natural_source = re.search(r"source\s+to\s+([a-zA-Z\s]+)", message, re.IGNORECASE)
    if natural_source and not source:
        source = title_case_city(natural_source.group(1))

    return {"source": source, "destination": destination, "date": date}


def _latest_active_ticket(customer_id: str) -> dict[str, str] | None:
    bookings = get_user_bookings(customer_id)
    for booking in bookings:
        if booking["status"].lower() == "confirmed":
            details = get_booking_by_pnr(customer_id, booking["pnr"])
            if details:
                return details["ticket"]
    return None
