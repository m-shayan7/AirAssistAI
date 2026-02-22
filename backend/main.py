from __future__ import annotations

import csv
from collections import defaultdict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.auth import hash_password, login_customer, signup_customer
from backend.orchestrator import handle_chat
from backend.tools.booking_tools import get_user_bookings
from backend.tools.customer_tools import (
    CUSTOMER_HEADERS,
    get_customer_by_id,
    get_customer_by_email,
    update_customer_field,
)
from backend.tools.logger import UPDATE_HEADERS
from backend.utils.csv_handler import append_csv, ensure_csv, read_csv, write_csv
from backend.utils.helpers import (
    BOOKING_CSV,
    CHAT_HISTORY_CSV,
    CUSTOMER_CSV,
    FLIGHT_CSV,
    POLICY_CSV,
    UPDATE_HISTORY_CSV,
    next_prefixed_id,
    now_iso,
)

app = FastAPI(title="AIR ASSIST API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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

POLICY_HEADERS = ["policy_type", "description"]

CHAT_HEADERS = [
    "history_id",
    "conversation_id",
    "customer_id",
    "role",
    "message",
    "timestamp",
]


class SignupRequest(BaseModel):
    name: str
    email: str
    phone: str
    address: str = ""
    password: str
    confirm_password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class ChatRequest(BaseModel):
    customer_id: str
    message: str
    conversation_id: str | None = None


class UpdateCustomerRequest(BaseModel):
    customer_id: str
    field: str
    new_value: str


@app.on_event("startup")
def startup_event() -> None:
    _bootstrap_data()


def _bootstrap_data() -> None:
    ensure_csv(CUSTOMER_CSV, CUSTOMER_HEADERS)
    ensure_csv(FLIGHT_CSV, FLIGHT_HEADERS)
    ensure_csv(BOOKING_CSV, BOOKING_HEADERS)
    ensure_csv(POLICY_CSV, POLICY_HEADERS)
    ensure_csv(UPDATE_HISTORY_CSV, UPDATE_HEADERS)
    _ensure_chat_history_schema()

    customers = read_csv(CUSTOMER_CSV)
    if not customers:
        append_csv(
            CUSTOMER_CSV,
            CUSTOMER_HEADERS,
            {
                "customer_id": "CUST0001",
                "name": "Demo User",
                "email": "demo@airassist.com",
                "password_hash": hash_password("Demo@123"),
                "phone": "+1 555-0123",
                "address": "221B Demo Street, New York",
            },
        )

    flights = read_csv(FLIGHT_CSV)
    if not flights:
        seed_flights = [
            {
                "flight_id": "FLT1001",
                "source": "Delhi",
                "destination": "New York",
                "date": "2026-03-10",
                "time": "23:30",
                "seats_available": "45",
                "gate": "A14",
                "entrance": "Terminal 3, Gate A",
                "airline_name": "AIR ASSIST",
                "source_airport": "Indira Gandhi International Airport",
                "destination_airport": "John F. Kennedy International Airport",
            },
            {
                "flight_id": "FLT1002",
                "source": "Mumbai",
                "destination": "Dubai",
                "date": "2026-03-08",
                "time": "09:10",
                "seats_available": "20",
                "gate": "B06",
                "entrance": "Terminal 2, Gate B",
                "airline_name": "AIR ASSIST",
                "source_airport": "Chhatrapati Shivaji Maharaj International Airport",
                "destination_airport": "Dubai International Airport",
            },
            {
                "flight_id": "FLT1003",
                "source": "Bengaluru",
                "destination": "Singapore",
                "date": "2026-03-12",
                "time": "06:45",
                "seats_available": "18",
                "gate": "C03",
                "entrance": "Terminal 1, Gate C",
                "airline_name": "AIR ASSIST",
                "source_airport": "Kempegowda International Airport",
                "destination_airport": "Changi Airport",
            },
            {
                "flight_id": "FLT1004",
                "source": "Delhi",
                "destination": "Mumbai",
                "date": "2026-03-05",
                "time": "11:20",
                "seats_available": "60",
                "gate": "D01",
                "entrance": "Terminal 3, Gate D",
                "airline_name": "AIR ASSIST",
                "source_airport": "Indira Gandhi International Airport",
                "destination_airport": "Chhatrapati Shivaji Maharaj International Airport",
            },
            {
                "flight_id": "FLT1005",
                "source": "Delhi",
                "destination": "Mumbai",
                "date": "2026-03-06",
                "time": "15:40",
                "seats_available": "40",
                "gate": "D04",
                "entrance": "Terminal 3, Gate D",
                "airline_name": "AIR ASSIST",
                "source_airport": "Indira Gandhi International Airport",
                "destination_airport": "Chhatrapati Shivaji Maharaj International Airport",
            },
        ]
        for flight in seed_flights:
            append_csv(FLIGHT_CSV, FLIGHT_HEADERS, flight)

    policies = read_csv(POLICY_CSV)
    if not policies:
        seed_policies = [
            {
                "policy_type": "Baggage Allowance",
                "description": "Economy: 15kg check-in + 7kg cabin. Business: 30kg check-in + 10kg cabin.",
            },
            {
                "policy_type": "Cancellation",
                "description": "Cancellation allowed up to 24 hours before departure with applicable airline charges.",
            },
            {
                "policy_type": "Web Check-in",
                "description": "Web check-in opens 48 hours and closes 2 hours before departure.",
            },
            {
                "policy_type": "Reschedule",
                "description": "Journey updates are allowed based on seat availability and fare difference.",
            },
        ]
        for policy in seed_policies:
            append_csv(POLICY_CSV, POLICY_HEADERS, policy)


def _ensure_chat_history_schema() -> None:
    ensure_csv(CHAT_HISTORY_CSV, CHAT_HEADERS)

    with CHAT_HISTORY_CSV.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        existing_headers = reader.fieldnames or []
        rows = [dict(row) for row in reader]

    if existing_headers == CHAT_HEADERS:
        return

    legacy_conversation_map: dict[str, str] = {}
    normalized_rows: list[dict[str, str]] = []

    for index, row in enumerate(rows, start=1):
        customer_id = row.get("customer_id", "")
        if customer_id not in legacy_conversation_map:
            legacy_conversation_map[customer_id] = f"CNVLEGACY{len(legacy_conversation_map) + 1:04d}"

        conversation_id = row.get("conversation_id") or legacy_conversation_map[customer_id]
        normalized_rows.append(
            {
                "history_id": row.get("history_id") or f"HST{index:04d}",
                "conversation_id": conversation_id,
                "customer_id": customer_id,
                "role": row.get("role", "user"),
                "message": row.get("message", ""),
                "timestamp": row.get("timestamp", now_iso()),
            }
        )

    write_csv(CHAT_HISTORY_CSV, CHAT_HEADERS, normalized_rows)


def _next_conversation_id() -> str:
    rows = read_csv(CHAT_HISTORY_CSV)
    numeric_ids = []
    for row in rows:
        conversation_id = row.get("conversation_id", "")
        if conversation_id.startswith("CNV") and conversation_id[3:].isdigit():
            numeric_ids.append(conversation_id)
    return next_prefixed_id(numeric_ids, "CNV")


def _append_chat_history(
    customer_id: str,
    conversation_id: str,
    role: str,
    message: str,
) -> None:
    rows = read_csv(CHAT_HISTORY_CSV)
    history_id = next_prefixed_id([row["history_id"] for row in rows], "HST")
    append_csv(
        CHAT_HISTORY_CSV,
        CHAT_HEADERS,
        {
            "history_id": history_id,
            "conversation_id": conversation_id,
            "customer_id": customer_id,
            "role": role,
            "message": message,
            "timestamp": now_iso(),
        },
    )


def _short_text(value: str, max_len: int = 56) -> str:
    text = " ".join(value.split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def _conversation_title(messages: list[dict[str, str]], conversation_id: str) -> str:
    first_user = next((item for item in messages if item["role"] == "user"), None)
    if first_user and first_user["message"].strip():
        return _short_text(first_user["message"], 36)
    return f"Conversation {conversation_id}"


def _conversation_preview(messages: list[dict[str, str]]) -> str:
    if not messages:
        return "No messages"
    last_message = messages[-1]["message"]
    return _short_text(last_message, 64)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "AIR ASSIST API"}


@app.post("/signup")
def signup(payload: SignupRequest) -> dict:
    ok, message, customer = signup_customer(
        payload.name,
        payload.email,
        payload.phone,
        payload.address,
        payload.password,
        payload.confirm_password,
    )
    if not ok:
        raise HTTPException(status_code=400, detail=message)

    return {
        "success": True,
        "message": message,
        "customer": customer,
    }


@app.post("/login")
def login(payload: LoginRequest) -> dict:
    ok, message, customer = login_customer(payload.email, payload.password)
    if not ok:
        raise HTTPException(status_code=401, detail=message)

    return {
        "success": True,
        "message": message,
        "customer": customer,
    }


@app.post("/chat")
def chat(payload: ChatRequest) -> dict:
    customer = get_customer_by_id(payload.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    conversation_id = payload.conversation_id or _next_conversation_id()

    _append_chat_history(payload.customer_id, conversation_id, "user", payload.message)
    response = handle_chat(payload.customer_id, payload.message)
    _append_chat_history(payload.customer_id, conversation_id, "bot", response["reply"])

    return {
        "success": True,
        "intent": response.get("intent"),
        "reply": response.get("reply"),
        "ticket": response.get("ticket"),
        "conversation_id": conversation_id,
    }


@app.get("/history/{customer_id}")
def get_history(customer_id: str) -> dict:
    customer = get_customer_by_id(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    rows = [row for row in read_csv(CHAT_HISTORY_CSV) if row["customer_id"] == customer_id]
    rows.sort(key=lambda item: item["timestamp"])

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        conversation_id = row.get("conversation_id") or f"CNVLEGACY-{customer_id}"
        grouped[conversation_id].append(
            {
                "role": row["role"],
                "message": row["message"],
                "timestamp": row["timestamp"],
            }
        )

    conversations = []
    for conversation_id, messages in grouped.items():
        conversations.append(
            {
                "conversation_id": conversation_id,
                "title": _conversation_title(messages, conversation_id),
                "preview": _conversation_preview(messages),
                "message_count": len(messages),
                "started_at": messages[0]["timestamp"],
                "updated_at": messages[-1]["timestamp"],
                "messages": messages,
            }
        )

    conversations.sort(key=lambda item: item["updated_at"], reverse=True)

    return {
        "success": True,
        "history": [
            {
                "role": row["role"],
                "message": row["message"],
                "timestamp": row["timestamp"],
            }
            for row in rows
        ],
        "conversations": conversations,
        "active_conversation_id": conversations[0]["conversation_id"] if conversations else None,
    }


@app.get("/bookings/{customer_id}")
def bookings(customer_id: str) -> dict:
    customer = get_customer_by_id(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    return {
        "success": True,
        "bookings": get_user_bookings(customer_id),
    }


@app.post("/update-customer")
def update_customer(payload: UpdateCustomerRequest) -> dict:
    customer = get_customer_by_id(payload.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    ok, message, updated_customer = update_customer_field(
        payload.customer_id,
        payload.field,
        payload.new_value,
        updated_by="api",
    )

    if not ok:
        raise HTTPException(status_code=400, detail=message)

    return {
        "success": True,
        "message": message,
        "customer": {
            "customer_id": updated_customer["customer_id"],
            "name": updated_customer["name"],
            "email": updated_customer["email"],
            "phone": updated_customer["phone"],
            "address": updated_customer["address"],
        },
    }


@app.get("/customer/{email}")
def get_customer(email: str) -> dict:
    customer = get_customer_by_email(email)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    return {
        "success": True,
        "customer": {
            "customer_id": customer["customer_id"],
            "name": customer["name"],
            "email": customer["email"],
            "phone": customer["phone"],
            "address": customer["address"],
        },
    }
