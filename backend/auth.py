from __future__ import annotations

import hashlib
import secrets

from backend.tools.customer_tools import CUSTOMER_HEADERS, get_all_customers
from backend.tools.validation import validate_email, validate_phone
from backend.utils.csv_handler import append_csv
from backend.utils.helpers import CUSTOMER_CSV, next_prefixed_id, normalize_email


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    iterations = 120_000
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iteration_text, salt, digest = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        computed = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iteration_text),
        ).hex()
        return secrets.compare_digest(computed, digest)
    except Exception:
        return False


def signup_customer(
    name: str,
    email: str,
    phone: str,
    address: str,
    password: str,
    confirm_password: str,
) -> tuple[bool, str, dict[str, str] | None]:
    name = name.strip()
    email = normalize_email(email)
    phone = phone.strip()
    address = address.strip()

    if len(name) < 2:
        return False, "Name should be at least 2 characters.", None
    if not validate_email(email):
        return False, "Please enter a valid email address.", None
    if not validate_phone(phone):
        return False, "Please enter a valid contact number.", None
    if len(password) < 6:
        return False, "Password should be at least 6 characters.", None
    if password != confirm_password:
        return False, "Password and confirm password do not match.", None

    customers = get_all_customers()
    if any(normalize_email(c["email"]) == email for c in customers):
        return False, "This email is already registered.", None

    customer_id = next_prefixed_id([row["customer_id"] for row in customers], "CUST")

    new_row = {
        "customer_id": customer_id,
        "name": name,
        "email": email,
        "password_hash": hash_password(password),
        "phone": phone,
        "address": address,
    }

    append_csv(CUSTOMER_CSV, CUSTOMER_HEADERS, new_row)

    safe_customer = {
        "customer_id": customer_id,
        "name": name,
        "email": email,
        "phone": phone,
        "address": address,
    }
    return True, "Signup successful.", safe_customer


def login_customer(email: str, password: str) -> tuple[bool, str, dict[str, str] | None]:
    email = normalize_email(email)
    customers = get_all_customers()

    row = next((c for c in customers if normalize_email(c["email"]) == email), None)
    if not row:
        return False, "Invalid email or password.", None

    if not verify_password(password, row["password_hash"]):
        return False, "Invalid email or password.", None

    safe_customer = {
        "customer_id": row["customer_id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "address": row["address"],
    }
    return True, "Login successful.", safe_customer
