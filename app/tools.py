from pathlib import Path
import sqlite3
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "structured" / "ecommerce.db"


def _connect_readonly() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Base SQLite introuvable : {DB_PATH}")
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def get_customer_by_id(customer_id: int) -> dict[str, Any] | None:
    """Retourne la fiche complète d'un client par son customer_id."""
    with _connect_readonly() as conn:
        row = conn.execute(
            """
            SELECT customer_id, age, gender, city, tenure_months,
                   avg_order_value, total_orders, last_purchase_days_ago,
                   support_tickets, subscription_type, churn
            FROM customers
            WHERE customer_id = ?
            """,
            (customer_id,),
        ).fetchone()
    return dict(row) if row else None


def get_segment_stats(
    city: str | None = None,
    subscription_type: str | None = None,
) -> dict[str, Any]:
    """Calcule des agrégats exacts filtrés par ville et/ou abonnement."""
    clauses: list[str] = []
    params: list[Any] = []

    if city:
        clauses.append("LOWER(city) = LOWER(?)")
        params.append(city.strip())
    if subscription_type:
        clauses.append("LOWER(subscription_type) = LOWER(?)")
        params.append(subscription_type.strip())

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    with _connect_readonly() as conn:
        row = conn.execute(
            f"""
            SELECT
                COUNT(*) AS customer_count,
                ROUND(AVG(churn) * 100, 2) AS churn_rate_pct,
                ROUND(AVG(avg_order_value), 2) AS avg_order_value,
                ROUND(AVG(support_tickets), 2) AS avg_support_tickets,
                ROUND(AVG(last_purchase_days_ago), 1) AS avg_days_since_purchase
            FROM customers
            {where_sql}
            """,
            params,
        ).fetchone()

    return {
        "filters": {"city": city, "subscription_type": subscription_type},
        "stats": dict(row) if row else {},
    }