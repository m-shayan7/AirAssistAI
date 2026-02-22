from __future__ import annotations

from backend.tools.logger import log_customer_update
from backend.tools.validation import validate_customer_changes
from backend.utils.csv_handler import ensure_csv, read_csv, write_csv
from backend.utils.helpers import CUSTOMER_CSV, normalize_email

CUSTOMER_HEADERS = [
    "customer_id",
    "name",
    "email",
    "password_hash",
    "phone",
    "address",
]


def get_all_customers() -> list[dict[str, str]]:
    ensure_csv(CUSTOMER_CSV, CUSTOMER_HEADERS)
    return read_csv(CUSTOMER_CSV)


def get_customer_by_id(customer_id: str) -> dict[str, str] | None:
    customers = get_all_customers()
    return next((c for c in customers if c["customer_id"] == customer_id), None)


def get_customer_by_email(email: str) -> dict[str, str] | None:
    normalized = normalize_email(email)
    customers = get_all_customers()
    return next((c for c in customers if normalize_email(c["email"]) == normalized), None)


def update_customer_field(
    customer_id: str,
    field: str,
    new_value: str,
    updated_by: str = "chatbot",
) -> tuple[bool, str, dict[str, str] | None]:
    allowed_fields = {"name", "email", "phone", "address"}
    field = field.strip().lower()

    if field not in allowed_fields:
        return False, "Only name, email, phone, and address can be updated.", None

    new_value = new_value.strip()
    ok, error = validate_customer_changes(field, new_value)
    if not ok:
        return False, error, None

    rows = get_all_customers()
    target = None

    if field == "email":
        normalized_new = normalize_email(new_value)
        for row in rows:
            if row["customer_id"] != customer_id and normalize_email(row["email"]) == normalized_new:
                return False, "This email is already in use by another account.", None
        new_value = normalized_new

    for row in rows:
        if row["customer_id"] == customer_id:
            target = row
            break

    if not target:
        return False, "Customer not found.", None

    old_value = target[field]
    if old_value == new_value:
        return False, f"No change detected for {field}.", None

    target[field] = new_value
    write_csv(CUSTOMER_CSV, CUSTOMER_HEADERS, rows)
    log_customer_update(customer_id, field, old_value, new_value, updated_by=updated_by)
    return True, f"{field.capitalize()} updated successfully.", target
