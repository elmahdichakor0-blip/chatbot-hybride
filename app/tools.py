from pathlib import Path
import sqlite3
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "structured" / "ecommerce.db"

ALLOWED_SUBSCRIPTIONS = {"Basic", "Silver", "Gold", "Platinum"}


def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Base SQLite introuvable : {DB_PATH}. Lancez : python scripts/init_db.py"
        )
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def get_customer_by_id(customer_id: int) -> dict[str, Any] | None:
    sql = """
        SELECT
            customer_id,
            age,
            gender,
            city,
            tenure_months,
            avg_order_value,
            total_orders,
            last_purchase_days_ago,
            support_tickets,
            subscription_type,
            churn
        FROM customers
        WHERE customer_id = ?
        LIMIT 1
    """
    with _connect() as conn:
        row = conn.execute(sql, (customer_id,)).fetchone()
    return dict(row) if row is not None else None


def get_segment_stats(
    city: str | None = None,
    subscription_type: str | None = None,
) -> dict[str, Any]:
    clauses: list[str] = []
    params: list[Any] = []

    if city:
        clauses.append("LOWER(city) = LOWER(?)")
        params.append(city.strip())

    if subscription_type:
        sub_norm = subscription_type.strip().capitalize()
        if sub_norm in ALLOWED_SUBSCRIPTIONS:
            clauses.append("subscription_type = ?")
            params.append(sub_norm)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT
            COUNT(*) AS customer_count,
            ROUND(AVG(CAST(churn AS REAL)) * 100.0, 2) AS churn_rate_pct,
            ROUND(AVG(avg_order_value), 2) AS avg_order_value,
            ROUND(AVG(support_tickets), 2) AS avg_support_tickets,
            ROUND(AVG(last_purchase_days_ago), 1) AS avg_days_since_purchase
        FROM customers
        {where_sql}
    """
    with _connect() as conn:
        row = conn.execute(sql, params).fetchone()

    stats = dict(row) if row is not None else {}
    return {
        "filters": {
            "city": city,
            "subscription_type": subscription_type,
        },
        "stats": stats,
    }