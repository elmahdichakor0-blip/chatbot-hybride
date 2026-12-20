from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "structured" / "ecommerce_customer_churn_large.csv"
DB_PATH = ROOT / "data" / "structured" / "ecommerce.db"


def main() -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"CSV introuvable : {CSV_PATH}")

    df = pd.read_csv(CSV_PATH)
    df.columns = [c.strip().lower() for c in df.columns]

    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("customers", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_customer_id ON customers(customer_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_city ON customers(city)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_subscription ON customers(subscription_type)")
        conn.commit()

        count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]

    print(f"OK : {count} lignes importées dans {DB_PATH}")


if __name__ == "__main__":
    main()