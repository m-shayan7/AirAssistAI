from __future__ import annotations

from typing import Dict

from backend.tools.customer_tools import get_customer_by_id
from backend.utils.csv_handler import append_csv, ensure_csv, read_csv, write_csv
from backend.utils.helpers import (
    BOOKING_CSV,
    FLIGHT_CSV,
    build_ticket,
    generate_pnr,
    next_prefixed_id,
    now_iso,
    title_case_city,
)

FLIGHT_HEADERS = [
    "flight_id",
    "source",
    "destination",
    "date",
    "time",
    "seats_available",
    "gate",
    "entrance",
    "airline_name",
    "source_airport",
    "destination_airport",
]

BOOKING_HEADERS = [
    "booking_id",
    "pnr",
    "customer_id",
    "flight_id",
    "status",
    "created_at",
    "last_updated",
]


def _read_flights() -> list[dict[str, str]]:
    ensure_csv(FLIGHT_CSV, FLIGHT_HEADERS)
    return read_csv(FLIGHT_CSV)


def _read_bookings() -> list[dict[str, str]]:
    ensure_csv(BOOKING_CSV, BOOKING_HEADERS)
    return read_csv(BOOKING_CSV)


def _safe_int(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _find_flight(
    flights: list[dict[str, str]],
    source: str,
    destination: str,
    date: str,
) -> tuple[int, dict[str, str]] | tuple[None, None]:
    source = title_case_city(source)
    destination = title_case_city(destination)
    for index, row in enumerate(flights):
        if (
            title_case_city(row["source"]) == source
            and title_case_city(row["destination"]) == destination
            and row["date"] == date
            and _safe_int(row["seats_available"]) > 0
        ):
            return index, row
    return None, None


def get_user_bookings(customer_id: str) -> list[dict[str, str]]:
    bookings = [b for b in _read_bookings() if b["customer_id"] == customer_id]
    flights = {f["flight_id"]: f for f in _read_flights()}

    response = []
    for booking in bookings:
        flight = flights.get(booking["flight_id"], {})
        response.append(
            {
                "booking_id": booking["booking_id"],
                "pnr": booking["pnr"],
                "status": booking["status"],
                "source": flight.get("source", ""),
                "destination": flight.get("destination", ""),
                "date": flight.get("date", ""),
                "time": flight.get("time", ""),
                "airline_name": flight.get("airline_name", "AIR ASSIST"),
                "gate": flight.get("gate", ""),
                "entrance": flight.get("entrance", ""),
                "created_at": booking.get("created_at", ""),
            }
        )

    response.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return response


def get_booking_by_pnr(customer_id: str, pnr: str) -> dict[str, str] | None:
    pnr = pnr.strip().upper()
    bookings = _read_bookings()
    booking = next(
        (
            row
            for row in bookings
            if row["customer_id"] == customer_id and row["pnr"].upper() == pnr
        ),
        None,
    )
    if not booking:
        return None

    flight = next(
        (row for row in _read_flights() if row["flight_id"] == booking["flight_id"]), None
    )
    customer = get_customer_by_id(customer_id)
    if not customer or not flight:
        return None

    return {
        "booking": booking,
        "flight": flight,
        "customer": customer,
        "ticket": build_ticket(customer, booking, flight),
    }


def create_booking(
    customer_id: str,
    source: str,
    destination: str,
    date: str,
) -> tuple[bool, str, dict[str, str] | None]:
    customer = get_customer_by_id(customer_id)
    if not customer:
        return False, "Customer profile not found.", None

    flights = _read_flights()
    flight_index, flight = _find_flight(flights, source, destination, date)
    if not flight:
        return (
            False,
            f"No seats found for {title_case_city(source)} to {title_case_city(destination)} on {date}.",
            None,
        )

    flights[flight_index]["seats_available"] = str(_safe_int(flight["seats_available"]) - 1)
    write_csv(FLIGHT_CSV, FLIGHT_HEADERS, flights)

    bookings = _read_bookings()
    booking_id = next_prefixed_id([row["booking_id"] for row in bookings], "BKG")

    existing_pnrs = {row["pnr"] for row in bookings}
    pnr = generate_pnr()
    while pnr in existing_pnrs:
        pnr = generate_pnr()

    booking = {
        "booking_id": booking_id,
        "pnr": pnr,
        "customer_id": customer_id,
        "flight_id": flight["flight_id"],
        "status": "Confirmed",
        "created_at": now_iso(),
        "last_updated": now_iso(),
    }
    append_csv(BOOKING_CSV, BOOKING_HEADERS, booking)

    payload = {
        "booking": booking,
        "flight": flight,
        "customer": customer,
        "ticket": build_ticket(customer, booking, flight),
    }
    return True, f"Booking confirmed. Your PNR is {pnr}.", payload


def cancel_booking(customer_id: str, pnr: str) -> tuple[bool, str]:
    pnr = pnr.strip().upper()
    bookings = _read_bookings()

    match_index = None
    for index, row in enumerate(bookings):
        if row["customer_id"] == customer_id and row["pnr"].upper() == pnr:
            match_index = index
            break

    if match_index is None:
        return False, "PNR not found for your account."

    booking = bookings[match_index]
    if booking["status"].lower() == "cancelled":
        return False, "This booking is already cancelled."

    bookings[match_index]["status"] = "Cancelled"
    bookings[match_index]["last_updated"] = now_iso()
    write_csv(BOOKING_CSV, BOOKING_HEADERS, bookings)

    flights = _read_flights()
    for flight in flights:
        if flight["flight_id"] == booking["flight_id"]:
            flight["seats_available"] = str(_safe_int(flight["seats_available"]) + 1)
            break
    write_csv(FLIGHT_CSV, FLIGHT_HEADERS, flights)

    return True, f"Booking with PNR {pnr} has been cancelled successfully."


def update_journey(
    customer_id: str,
    pnr: str,
    source: str | None = None,
    destination: str | None = None,
    date: str | None = None,
) -> tuple[bool, str, dict[str, str] | None]:
    pnr = pnr.strip().upper()
    bookings = _read_bookings()

    booking_index = None
    for index, row in enumerate(bookings):
        if row["customer_id"] == customer_id and row["pnr"].upper() == pnr:
            booking_index = index
            break

    if booking_index is None:
        return False, "PNR not found for your account.", None

    booking = bookings[booking_index]
    if booking["status"].lower() == "cancelled":
        return False, "Cancelled bookings cannot be updated.", None

    flights = _read_flights()
    current_flight = next(
        (flight for flight in flights if flight["flight_id"] == booking["flight_id"]), None
    )
    if not current_flight:
        return False, "Current flight details could not be found.", None

    target_source = title_case_city(source) if source else title_case_city(current_flight["source"])
    target_destination = (
        title_case_city(destination) if destination else title_case_city(current_flight["destination"])
    )
    target_date = date or current_flight["date"]

    if (
        target_source == title_case_city(current_flight["source"])
        and target_destination == title_case_city(current_flight["destination"])
        and target_date == current_flight["date"]
    ):
        return False, "No journey change detected.", None

    target_index, target_flight = _find_flight(flights, target_source, target_destination, target_date)
    if not target_flight:
        return False, "No available flight found for the requested update.", None

    if target_flight["flight_id"] != current_flight["flight_id"]:
        for row in flights:
            if row["flight_id"] == current_flight["flight_id"]:
                row["seats_available"] = str(_safe_int(row["seats_available"]) + 1)
        flights[target_index]["seats_available"] = str(_safe_int(target_flight["seats_available"]) - 1)
        write_csv(FLIGHT_CSV, FLIGHT_HEADERS, flights)

    bookings[booking_index]["flight_id"] = target_flight["flight_id"]
    bookings[booking_index]["last_updated"] = now_iso()
    write_csv(BOOKING_CSV, BOOKING_HEADERS, bookings)

    customer = get_customer_by_id(customer_id)
    payload = {
        "booking": bookings[booking_index],
        "flight": target_flight,
        "customer": customer,
        "ticket": build_ticket(customer or {}, bookings[booking_index], target_flight),
    }
    return True, "Journey updated successfully.", payload
