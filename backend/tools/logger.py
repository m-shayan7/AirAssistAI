from __future__ import annotations

from backend.utils.csv_handler import append_csv, ensure_csv, read_csv
from backend.utils.helpers import UPDATE_HISTORY_CSV, next_prefixed_id, now_iso

UPDATE_HEADERS = [
    "update_id",
    "customer_id",
    "field_changed",
    "old_value",
    "new_value",
    "updated_by",
    "timestamp",
]


def log_customer_update(
    customer_id: str,
    field_changed: str,
    old_value: str,
    new_value: str,
    updated_by: str = "chatbot",
) -> None:
    ensure_csv(UPDATE_HISTORY_CSV, UPDATE_HEADERS)
    rows = read_csv(UPDATE_HISTORY_CSV)
    update_id = next_prefixed_id([row["update_id"] for row in rows], "UPD")

    append_csv(
        UPDATE_HISTORY_CSV,
        UPDATE_HEADERS,
        {
            "update_id": update_id,
            "customer_id": customer_id,
            "field_changed": field_changed,
            "old_value": old_value,
            "new_value": new_value,
            "updated_by": updated_by,
            "timestamp": now_iso(),
        },
    )
