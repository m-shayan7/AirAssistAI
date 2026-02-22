from __future__ import annotations

from backend.utils.csv_handler import ensure_csv, read_csv
from backend.utils.helpers import POLICY_CSV

POLICY_HEADERS = ["policy_type", "description"]


def lookup_policies(user_message: str) -> str:
    ensure_csv(POLICY_CSV, POLICY_HEADERS)
    policies = read_csv(POLICY_CSV)
    if not policies:
        return "No policy data is available right now."

    message = user_message.lower()
    matches = []

    for policy in policies:
        policy_type = policy["policy_type"].lower()
        description = policy["description"].lower()
        if policy_type in message or any(keyword in message for keyword in description.split()[:5]):
            matches.append(policy)

    selected = matches if matches else policies
    lines = [f"{item['policy_type']}: {item['description']}" for item in selected[:4]]
    return "Here are the relevant airline policies:\n" + "\n".join(lines)
