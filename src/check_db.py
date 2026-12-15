"""Yükləmədən sonra bazanın yoxlanması.

Nə göstərir:
  * hər cədvəlin sətir sayı;
  * `duckdb_constraints()` — hansı PK/FK/UNIQUE/CHECK məhdudiyyətləri var;
  * **referensial bütövlük** — faktda ölçüyə düşməyən açar varmı (olmalı: 0);
  * **SCD 2 interval bütövlüyü** — kəsişən versiya, `valid_to < valid_from`,
    `is_current` uyğunsuzluğu varmı (olmalı: 0).

İstifadə:  python src/check_db.py
"""
from __future__ import annotations

import sys

from sqlalchemy import create_engine, text

from config import db_url

TABLES = ("dim_date", "dim_branch", "dim_item", "dim_person", "fact_event")


def main() -> int:
    engine = create_engine(db_url())
    with engine.connect() as conn:
        print("Cədvəl sətir sayları")
        for t in TABLES:
            n = conn.execute(text(f"SELECT count(*) FROM {t}")).scalar_one()
            print(f"  {t:<12} {n:>7,}")

        print("\nMəhdudiyyətlər (duckdb_constraints)")
        rows = conn.execute(text("""
            SELECT table_name, constraint_type, constraint_text
            FROM duckdb_constraints()
            WHERE constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY', 'UNIQUE', 'CHECK')
            ORDER BY table_name, constraint_type, constraint_text
        """)).fetchall()
        for table, kind, txt in rows:
            print(f"  {table:<12} {kind:<12} {txt}")

        print("\nReferensial bütövlük (hər biri 0 olmalıdır)")
        checks = {
            "fakt → dim_date": "SELECT count(*) FROM fact_event f WHERE NOT EXISTS "
                               "(SELECT 1 FROM dim_date d WHERE d.date_key = f.date_key)",
            "fakt → dim_person": "SELECT count(*) FROM fact_event f WHERE NOT EXISTS "
                                 "(SELECT 1 FROM dim_person p WHERE p.person_sk = f.person_sk)",
            "fakt → dim_item": "SELECT count(*) FROM fact_event f WHERE NOT EXISTS "
                               "(SELECT 1 FROM dim_item i WHERE i.item_sk = f.item_sk)",
            "fakt → dim_branch": "SELECT count(*) FROM fact_event f WHERE NOT EXISTS "
                                 "(SELECT 1 FROM dim_branch b WHERE b.branch_sk = f.branch_sk)",
        }
        for label, sql in checks.items():
            print(f"  {label:<20} {conn.execute(text(sql)).scalar_one()}")

        print("\nSCD 2 interval bütövlüyü (hər biri 0 olmalıdır)")
        scd = {
            "valid_to < valid_from": "SELECT count(*) FROM dim_person "
                                     "WHERE valid_to IS NOT NULL AND valid_to < valid_from",
            "is_current uyğunsuzluğu": "SELECT count(*) FROM dim_person "
                                       "WHERE (is_current AND valid_to IS NOT NULL) "
                                       "OR (NOT is_current AND valid_to IS NULL)",
            "kəsişən versiyalar": """
                SELECT count(*) FROM dim_person a JOIN dim_person b
                  ON a.person_id = b.person_id AND a.person_sk < b.person_sk
                WHERE a.valid_from <= COALESCE(b.valid_to, DATE '9999-12-31')
                  AND b.valid_from <= COALESCE(a.valid_to, DATE '9999-12-31')
            """,
            "cari versiyası olmayan şəxs": """
                SELECT count(*) FROM (
                    SELECT person_id FROM dim_person GROUP BY person_id
                    HAVING sum(CASE WHEN is_current THEN 1 ELSE 0 END) <> 1
                )
            """,
        }
        for label, sql in scd.items():
            print(f"  {label:<28} {conn.execute(text(sql)).scalar_one()}")

        lo, hi, n = conn.execute(text(
            "SELECT min(date_key), max(date_key), count(*) FROM dim_date")).one()
        print(f"\ndim_date: {lo} … {hi}  ({n} gün)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
