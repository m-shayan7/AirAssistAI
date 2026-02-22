from __future__ import annotations

import re
from datetime import datetime

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^\+?[0-9\-\s]{8,20}$")


def validate_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email.strip()))


def validate_phone(phone: str) -> bool:
    return bool(PHONE_REGEX.match(phone.strip()))


def validate_date(date_text: str) -> bool:
    try:
        parsed = datetime.strptime(date_text.strip(), "%Y-%m-%d")
        return parsed.date() >= datetime.utcnow().date()
    except ValueError:
        return False


def validate_customer_changes(field: str, value: str) -> tuple[bool, str]:
    clean_value = value.strip()
    if field == "email":
        if not validate_email(clean_value):
            return False, "Invalid email format."
    elif field == "phone":
        if not validate_phone(clean_value):
            return False, "Invalid phone format."
    elif field == "name":
        if len(clean_value) < 2:
            return False, "Name should be at least 2 characters."
    elif field == "address":
        if len(clean_value) < 5:
            return False, "Address should be at least 5 characters."
    else:
        return False, "Unsupported customer field."

    return True, ""
