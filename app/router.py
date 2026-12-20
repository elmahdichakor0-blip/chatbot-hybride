import re
from typing import Literal

KNOWN_CITIES = [
    "mumbai",
    "delhi",
    "bangalore",
    "hyderabad",
    "chennai",
    "kolkata",
    "pune",
]

SUBSCRIPTIONS = ["basic", "silver", "gold", "platinum"]

POLICY_KEYWORDS = [
    "politique",
    "policy",
    "remboursement",
    "refund",
    "rétention",
    "retention",
    "sla",
    "délai",
    "delai",
    "escalade",
    "priorité",
    "priorite",
    "remise",
    "bon d'achat",
    "avoir",
    "éligible",
    "eligible",
    "litige",
    "règle",
    "regle",
]

DATA_KEYWORDS = [
    "client",
    "customer",
    "stat",
    "taux",
    "churn",
    "moyenne",
    "combien",
    "nombre",
    "ticket",
    "commande",
    "panier",
    "segment",
]


def extract_customer_id(query: str) -> int | None:
    match = re.search(r"\b(\d{5,7})\b", query)
    return int(match.group(1)) if match else None


def extract_city(query: str) -> str | None:
    q_low = query.lower()
    for city in KNOWN_CITIES:
        if city in q_low:
            return city.capitalize()
    return None


def extract_subscription(query: str) -> str | None:
    q_low = query.lower()
    for sub in SUBSCRIPTIONS:
        if sub in q_low:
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
        or subscription is not None
        or any(kw in q_low for kw in DATA_KEYWORDS)
    )

    params = {
        "customer_id": customer_id,
        "city": city,
        "subscription_type": subscription,
    }

    if wants_policy and wants_data:
        return "hybrid", params
    if wants_data and not wants_policy:
        return "tool", params
    return "rag", params