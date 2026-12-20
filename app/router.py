import re
from typing import Literal

CITIES = ("mumbai", "delhi", "bangalore", "chennai", "hyderabad", "pune", "kolkata")
SUBSCRIPTIONS = ("basic", "silver", "gold", "platinum")

POLICY_KEYWORDS = (
    "politique",
    "remboursement",
    "rétention",
    "retention",
    "sla",
    "escalade",
    "litige",
    "geste commercial",
    "délai",
    "delai",
    "validation humaine",
)

DATA_KEYWORDS = (
    "fiche",
    "churn",
    "taux",
    "statistiques",
    "stats",
    "moyenne",
    "panier",
    "commandes",
    "tickets",
)


def extract_customer_id(query: str) -> int | None:
    match = re.search(r"\b(?:client|id)\s*[:#-]?\s*(\d{5,9})\b", query.lower())
    if not match:
        match = re.search(r"\b(\d{6})\b", query)
    return int(match.group(1)) if match else None


def extract_city(query: str) -> str | None:
    q_low = query.lower()
    for city in CITIES:
        if re.search(rf"\b{re.escape(city)}\b", q_low):
            return city.capitalize()
    return None


def extract_subscription(query: str) -> str | None:
    q_low = query.lower()
    for sub in SUBSCRIPTIONS:
        if re.search(rf"\b{re.escape(sub)}\b", q_low):
            return sub.capitalize()
    return None


def route_query(query: str) -> tuple[Literal["rag", "tool", "hybrid"], dict]:
    q_low = query.lower()
    customer_id = extract_customer_id(query)
    city = extract_city(query)
    subscription = extract_subscription(query)

    wants_policy = any(kw in q_low for kw in POLICY_KEYWORDS)
    wants_data = (
        customer_id is not None
        or city is not None
        or any(kw in q_low for kw in DATA_KEYWORDS)
    )

    params = {
        "customer_id": customer_id,
        "city": city,
        "subscription_type": subscription,
        "wants_data": wants_data,
        "wants_policy": wants_policy,
    }

    if wants_policy and wants_data:
        return "hybrid", params
    if wants_data and not wants_policy:
        return "tool", params
    return "rag", params