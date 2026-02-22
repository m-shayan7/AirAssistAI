# AIR ASSIST

Rule-based airline customer support chatbot with React frontend, FastAPI backend, and CSV data storage.

This project supports:
- login and signup
- conversation-based chat history
- flight booking
- booking cancellation by PNR
- airline policy lookup
- customer profile updates
- journey updates (source/destination/date)
- ticket-style response card in chat

## 1. Project Purpose
AIR ASSIST simulates a real airline support chatbot without heavy NLP models or paid APIs.

Why this design:
- easy to understand for interviews and academic demos
- predictable behavior using rule-based routing
- fast local setup
- transparent data handling using CSV files

## 2. Implemented Architecture

Flow:
Passenger
-> React Web UI
-> FastAPI API Layer
-> Chat Orchestrator (intent detection + step state)
-> Tool functions
-> CSV files (database)

### Core idea
Frontend only sends requests and renders output.
Backend decides intent, runs the correct tool, updates CSV, and returns response.

## 3. Tech Stack

### Frontend
- React 18
- Vite 5
- Vanilla CSS (custom theme)

### Backend
- Python 3.12+
- FastAPI 0.116.1
- Uvicorn 0.35.0
- Pydantic 2.11.7

### Storage
- CSV files in `backend/data/`

## 4. Folder and File Guide

```text
AirlineAI/
|-- frontend/
|   |-- index.html
|   |-- package.json
|   |-- vite.config.js
|   |-- public/assets/
|   |   |-- logo.svg
|   |   `-- logo.png
|   `-- src/
|       |-- main.jsx
|       |-- App.jsx
|       |-- api.js
|       |-- styles.css
|       `-- components/
|           `-- TicketCard.jsx
|
|-- backend/
|   |-- __init__.py
|   |-- main.py
|   |-- auth.py
|   |-- orchestrator.py
|   |-- data/
|   |   |-- customer_info.csv
|   |   |-- flight_info.csv
|   |   |-- booking_info.csv
|   |   |-- policies.csv
|   |   |-- update_history.csv
|   |   `-- chat_history.csv
|   |-- tools/
|   |   |-- booking_tools.py
|   |   |-- customer_tools.py
|   |   |-- policy_tools.py
|   |   |-- validation.py
|   |   `-- logger.py
|   `-- utils/
|       |-- csv_handler.py
|       `-- helpers.py
|
|-- diagrams/
|-- documentation/
|-- requirements.txt
|-- run_instructions.txt
`-- README.md
```

### Backend file responsibilities
- `backend/main.py`: FastAPI app, startup seed, endpoint definitions, chat history grouping by conversation.
- `backend/auth.py`: signup/login logic, password hashing (PBKDF2-SHA256).
- `backend/orchestrator.py`: intent detection, step-by-step chat state, tool routing.
- `backend/tools/booking_tools.py`: booking create/show/cancel/update journey.
- `backend/tools/customer_tools.py`: customer lookup and profile updates.
- `backend/tools/policy_tools.py`: policy retrieval from CSV.
- `backend/tools/validation.py`: email/phone/date validation.
- `backend/tools/logger.py`: append update audit logs.
- `backend/utils/csv_handler.py`: thread-safe CSV read/write/append helpers.
- `backend/utils/helpers.py`: path constants, ID generation, ticket payload builder.

### Frontend file responsibilities
- `frontend/src/App.jsx`: auth pages, home layout, conversation list, chat UI, API wiring.
- `frontend/src/api.js`: API client wrapper and endpoint calls.
- `frontend/src/components/TicketCard.jsx`: ticket-style chat card renderer.
- `frontend/src/styles.css`: complete UI styling and responsive behavior.

## 5. Frontend Behavior

## Authentication screen
- Toggle between Login and Sign Up.
- Login fields: email, password.
- Signup fields: username, email, contact number, address, password, confirm password.
- On success, customer object is saved in `localStorage` (`air_assist_customer`).

## Home screen layout
- Left panel:
  - Profile card (`Hello, {name}`)
  - Chat conversations list (session cards)
  - My bookings summary
- Right panel:
  - Chat header
  - Full message thread of selected conversation
  - Input + send button

## Conversation history model
- History is stored by conversation, not line-by-line standalone user entries.
- `New Chat` clears current `conversation_id`; next message creates a new conversation session.
- Selecting a conversation card loads that complete conversation thread.

## Ticket rendering
Ticket card appears in chat when booking or journey update returns ticket data.

## 6. Backend Behavior

## Startup bootstrap
On app startup:
- ensures all CSV files exist
- migrates `chat_history.csv` to conversation schema if needed
- seeds demo customer if no customers exist
- seeds sample flights if no flights exist
- seeds policy records if no policies exist

## Authentication
- Password format in CSV:
  - `pbkdf2_sha256$120000$salt$hash`
- Hash algorithm: PBKDF2-HMAC-SHA256
- Password compare uses `secrets.compare_digest`

## Orchestrator (chat brain)
`handle_chat(customer_id, message)`:
- cleans input text
- checks if multi-step flow is in progress for this customer
- otherwise detects intent and routes to tool

### Supported intents
- `greeting`
- `help`
- `lookup_policies`
- `show_booking`
- `create_booking`
- `cancel_booking`
- `update_customer`
- `update_journey`
- `fallback`

### Multi-step flows
State is stored in `SESSION_STATE` in memory.

Flows that can become multi-step:
- booking (ask source, destination, date)
- cancellation (ask PNR)
- customer update (ask field/value)
- journey update (ask PNR then source/destination/date with skip option)

Important:
- in-memory state resets when backend restarts
- state is per-customer ID

## Tool behavior summary

### Booking tools
- `create_booking`: checks seat availability, creates `booking_id`, generates unique PNR, decrements seats.
- `get_user_bookings`: returns enriched booking list with flight details.
- `cancel_booking`: marks booking cancelled and increments seat count.
- `update_journey`: updates booking to another available flight and adjusts seats accordingly.

### Customer tools
- `update_customer_field`: updates only `name`, `email`, `phone`, `address`.
- validates input format and duplicates (for email).
- logs changes to `update_history.csv`.

### Policy tools
- reads `policies.csv` and returns matching policy lines.

### Validation
- email regex validation
- phone regex validation
- date must be `YYYY-MM-DD` and not older than current UTC date

## 7. CSV Schemas

## `customer_info.csv`
| Column | Description |
|---|---|
| customer_id | Customer identifier (`CUST0001`, etc.) |
| name | Customer name |
| email | Unique email (lowercased) |
| password_hash | PBKDF2 password hash |
| phone | Contact number |
| address | Address |

## `flight_info.csv`
| Column | Description |
|---|---|
| flight_id | Flight identifier |
| source | Source city |
| destination | Destination city |
| date | Date (`YYYY-MM-DD`) |
| time | Departure time |
| seats_available | Current available seats |
| gate | Gate code |
| entrance | Terminal/entrance text |
| airline_name | Airline display name |
| source_airport | Full source airport name |
| destination_airport | Full destination airport name |

## `booking_info.csv`
| Column | Description |
|---|---|
| booking_id | Booking identifier (`BKG0001`) |
| pnr | Unique PNR |
| customer_id | Owner customer |
| flight_id | Linked flight |
| status | `Confirmed` or `Cancelled` |
| created_at | ISO UTC timestamp |
| last_updated | ISO UTC timestamp |

## `policies.csv`
| Column | Description |
|---|---|
| policy_type | Policy topic |
| description | Policy text |

## `update_history.csv`
| Column | Description |
|---|---|
| update_id | Update record ID (`UPD0001`) |
| customer_id | Customer whose field changed |
| field_changed | `name/email/phone/address` |
| old_value | Previous value |
| new_value | Updated value |
| updated_by | `chatbot` or `api` |
| timestamp | ISO UTC timestamp |

## `chat_history.csv`
| Column | Description |
|---|---|
| history_id | Message row ID (`HST0001`) |
| conversation_id | Conversation session ID (`CNV0001`) |
| customer_id | Conversation owner |
| role | `user` or `bot` |
| message | Message text |
| timestamp | ISO UTC timestamp |

## 8. API Reference

Base URL (local): `http://localhost:8000`

## `GET /health`
Returns API health.

Response:
```json
{
  "status": "ok",
  "service": "AIR ASSIST API"
}
```

## `POST /signup`
Create new customer.

Request body:
```json
{
  "name": "Aarav Sharma",
  "email": "aarav@example.com",
  "phone": "+1 555-1010",
  "address": "New York",
  "password": "Secret123",
  "confirm_password": "Secret123"
}
```

Success response:
```json
{
  "success": true,
  "message": "Signup successful.",
  "customer": {
    "customer_id": "CUST0002",
    "name": "Aarav Sharma",
    "email": "aarav@example.com",
    "phone": "+1 555-1010",
    "address": "New York"
  }
}
```

## `POST /login`
Authenticate customer.

Request body:
```json
{
  "email": "demo@airassist.com",
  "password": "Demo@123"
}
```

## `POST /chat`
Send message to orchestrator.

Request body:
```json
{
  "customer_id": "CUST0001",
  "message": "book flight from Delhi to Mumbai on 2026-03-05",
  "conversation_id": "CNV0001"
}
```

Notes:
- `conversation_id` optional
- if not provided, backend creates a new conversation

Success response:
```json
{
  "success": true,
  "intent": "create_booking",
  "reply": "Booking confirmed. Your PNR is ABCD1234.",
  "ticket": {
    "passenger_name": "Demo User",
    "email": "demo@airassist.com",
    "contact_number": "+1 555-0123",
    "pnr": "ABCD1234",
    "source": "Delhi",
    "destination": "Mumbai",
    "source_airport": "Indira Gandhi International Airport",
    "destination_airport": "Chhatrapati Shivaji Maharaj International Airport",
    "date": "2026-03-05",
    "time": "11:20",
    "airline_name": "AIR ASSIST",
    "gate": "D01",
    "entrance": "Terminal 3, Gate D"
  },
  "conversation_id": "CNV0001"
}
```

## `GET /history/{customer_id}`
Returns both flat history and grouped conversations.

Response contains:
- `history`: flat chronological messages
- `conversations`: grouped sessions with metadata and full messages
- `active_conversation_id`: latest conversation id

## `GET /bookings/{customer_id}`
Returns booking list for customer.

## `POST /update-customer`
Direct profile update endpoint.

Request body:
```json
{
  "customer_id": "CUST0001",
  "field": "phone",
  "new_value": "+1 555-9999"
}
```

## `GET /customer/{email}`
Fetch customer profile by email.

## 9. Chat Examples You Can Try

After login, send these in chat:

1. Booking (single message):
`book flight from Delhi to Mumbai on 2026-03-05`

2. Booking (guided):
- `book a flight`
- `Delhi`
- `Mumbai`
- `2026-03-06`

3. Show bookings:
`show my bookings`

4. Cancel:
`cancel booking ABCD1234`

5. Baggage:
`what is baggage allowance`

6. Update customer info:
`update my phone to +1 555 222 9090`

7. Update journey:
- `update my journey`
- `<PNR>`
- `skip` or new source
- `skip` or new destination
- `skip` or new date (`YYYY-MM-DD`)

## 10. Setup and Run

## Prerequisites
- Python 3.12+
- Node.js 18+
- npm

## Backend
From project root (`/Users/zaid/AirlineAI`):

```bash
python3 -m pip install -r requirements.txt
python3 -m uvicorn backend.main:app --reload --port 8000
```

If running from `backend/` folder:

```bash
python3 -m uvicorn backend.main:app --reload --port 8000 --app-dir ..
```

## Frontend
```bash
cd frontend
npm install
npm run dev
```

Open URL from Vite output (normally `http://localhost:5173`).

## Environment option
Default API base is `http://localhost:8000`.

To override:
```bash
cd frontend
VITE_API_BASE_URL=http://localhost:8000 npm run dev
```

## Demo account
- Email: `demo@airassist.com`
- Password: `Demo@123`

## 11. Interview / Viva Framing

Use this structure:

1. Problem statement:
Customer support operations are repetitive; chatbot can automate standard requests.

2. Why rule-based:
- deterministic outputs
- easy debugging
- no external AI cost

3. Architecture split:
- UI for interaction
- backend for logic
- tools for modular operations
- CSV for persistence

4. Main highlight:
Conversation-based chat history plus booking/cancel/update flows with auditable customer updates.

5. Engineering decisions:
- modular tools
- hash-based password storage
- conversation session IDs
- thread-safe CSV handlers

## 12. Troubleshooting

## `pip: command not found`
Use:
```bash
python3 -m pip install -r requirements.txt
```

## `ModuleNotFoundError: No module named 'backend'`
You started server from wrong folder. Use project root command or `--app-dir ..`.

## `Address already in use`
Port occupied.

Find process:
```bash
lsof -i :8000 -sTCP:LISTEN -n -P
```
Kill process:
```bash
kill -9 <PID>
```

## Old chat history schema
App auto-migrates old `chat_history.csv` rows to include `conversation_id` during startup.

## 13. Validation and Current Constraints

Current validations:
- signup email/phone/password checks
- unique email checks
- booking date must be present in `flight_info.csv` and have seats
- journey update blocked for cancelled bookings

Current constraints:
- no JWT/session token auth (demo-friendly)
- session step state is in-memory (resets on restart)
- CSV works for small scale, not high concurrency at production scale
- policy matching is keyword-based, not semantic NLP

## 14. Verification Commands Used

Backend syntax check:
```bash
python3 -m compileall backend
```

Frontend production build:
```bash
cd frontend
npm run build
```

## 15. Future Improvements

- add JWT auth + refresh tokens
- move CSV storage to PostgreSQL
- add role-based admin panel
- add booking payment simulation
- persist in-progress multi-step chat state in DB/Redis
- add automated tests (pytest + React Testing Library)
- support multilingual intents

---

Project Name: **AIR ASSIST**
