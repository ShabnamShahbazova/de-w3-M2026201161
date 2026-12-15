"""3-cü addım — DDL + datanın SQLAlchemy ilə yüklənməsi.

* `schema.sql` icra olunur (birinci/xarici açarlar, NOT NULL, CHECK).
* Bütün INSERT-lər **parametrli**dir (`:ad` yer tutucuları) — sətir birləşdirmə yoxdur.
* `dim_date` data aralığına görə `queries/00_dim_date_fill.sql` ilə doldurulur.

İstifadə:  python src/load.py
"""
from __future__ import annotations

import json
import sys
import time

import pandas as pd
from sqlalchemy import create_engine, text

from config import BRANCH_CITY, DB, QUERIES, ROOT, db_url, out, raw, sid_str

SQL_INSERT_BRANCH = text(
    "INSERT INTO dim_branch (branch_sk, branch_name, city) "
    "VALUES (:sk, :name, :city)")
SQL_INSERT_ITEM = text(
    "INSERT INTO dim_item (item_sk, item_id, title, category, price) "
    "VALUES (:sk, :item_id, :title, :category, :price)")
SQL_INSERT_PERSON = text(
    "INSERT INTO dim_person (person_sk, person_id, name, branch_sk, plan, "
    "valid_from, valid_to, is_current) "
    "VALUES (:sk, :person_id, :name, :branch_sk, :plan, :valid_from, :valid_to, "
    ":is_current)")
SQL_INSERT_FACT = text(
    "INSERT INTO fact_event (event_id, date_key, person_sk, item_sk, branch_sk, "
    "quantity, unit_price, revenue) "
    "VALUES (:event_id, :date_key, :person_sk, :item_sk, :branch_sk, :quantity, "
    ":unit_price, :revenue)")


# ---------------------------------------------------------------- DDL
def split_statements(sql: str) -> list[str]:
    """Şərh sətirlərini atır və `;` ilə ayırır (bu sxemdə `;` yalnız ayırıcıdır)."""
    lines = [ln for ln in sql.splitlines() if not ln.strip().startswith("--")]
    body = "\n".join(lines)
    return [s.strip() for s in body.split(";") if s.strip()]


def reset_schema(conn) -> None:
    sql = (ROOT / "schema.sql").read_text(encoding="utf-8")
    for stmt in split_statements(sql):
        conn.exec_driver_sql(stmt)
    print("  sxem yaradıldı (5 cədvəl)")


# ---------------------------------------------------------------- loaders
def load_dim_branch(conn, branches: list[str]) -> dict[str, int]:
    mapping = {name: i for i, name in enumerate(sorted(branches), start=1)}
    rows = [{"sk": sk, "name": name, "city": BRANCH_CITY.get(name, "Bakı")}
            for name, sk in mapping.items()]
    conn.execute(SQL_INSERT_BRANCH, rows)
    return mapping


def load_dim_item(conn, items: pd.DataFrame) -> dict[int, int]:
    mapping = {int(r.item_id): i for i, r in enumerate(
        items.sort_values("item_id").itertuples(), start=1)}
    rows = [{"sk": mapping[int(r.item_id)], "item_id": int(r.item_id),
             "title": r.title, "category": r.category, "price": float(r.price)}
            for r in items.itertuples()]
    conn.execute(SQL_INSERT_ITEM, rows)
    return mapping


def load_dim_date(conn, start: str, end: str) -> int:
    conn.execute(text((QUERIES / "00_dim_date_fill.sql").read_text(encoding="utf-8")),
                 {"start": start, "end": end})
    return conn.execute(text("SELECT count(*) FROM dim_date")).scalar_one()


def load_dim_person(conn, people: pd.DataFrame, branch_sk: dict[str, int],
                    versions: pd.DataFrame) -> int:
    rows = [{"sk": int(v.person_sk), "person_id": int(v.person_id), "name": v.name,
             "branch_sk": branch_sk[v.branch], "plan": v.plan,
             "valid_from": v.valid_from, "valid_to": v.valid_to,
             "is_current": bool(v.is_current)} for v in versions.itertuples()]
    conn.execute(SQL_INSERT_PERSON, rows)
    return len(rows)


def load_fact(conn, events: pd.DataFrame, item_sk: dict[int, int],
              branch_sk: dict[str, int], prices: dict[int, float]) -> int:
    rows = [{"event_id": int(e.event_id), "date_key": e.event_date,
             "person_sk": int(e.person_sk),
             "item_sk": item_sk[int(e.item_id)],
             "branch_sk": branch_sk[e.branch],
             "quantity": int(e.quantity),
             "unit_price": prices[int(e.item_id)],
             "revenue": round(int(e.quantity) * prices[int(e.item_id)], 2)}
            for e in events.itertuples()]
    conn.execute(SQL_INSERT_FACT, rows)
    return len(rows)


def main() -> int:
    files = {n: raw(n) for n in ("people", "items", "events", "changes")}
    missing = [p.name for p in files.values() if not p.exists()]
    if missing:
        print(f"XƏTA: {missing} yoxdur. Əvvəlcə: python src/gen_w3.py {sid_str()}")
        return 1

    people = pd.read_csv(files["people"])
    items = pd.read_csv(files["items"])
    events = pd.read_csv(files["events"])
    changes = pd.read_csv(files["changes"])

    t0 = time.perf_counter()
    engine = create_engine(db_url())
    counts = {}
    with engine.begin() as conn:
        reset_schema(conn)

        branches = sorted(set(people["branch"]) | set(events["branch"]))
        branch_sk = load_dim_branch(conn, branches)

        start, end = events["event_date"].min(), events["event_date"].max()
        counts["dim_date"] = load_dim_date(conn, start, end)
        counts["dim_branch"] = len(branch_sk)
        item_sk = load_dim_item(conn, items)
        counts["dim_item"] = len(item_sk)

        # SCD 2 versiyaları (src/scd2.py) — hər şəxsin bütün tarixi
        from scd2 import build_versions, resolve_person_sk
        versions = build_versions(people, changes, start)
        counts["dim_person"] = load_dim_person(conn, people, branch_sk, versions)

        # hər event öz tarixinə düşən versiyaya bağlanır
        events = resolve_person_sk(events, versions)

        prices = dict(zip(items["item_id"].astype(int), items["price"].astype(float)))
        counts["fact_event"] = load_fact(conn, events, item_sk, branch_sk, prices)

        counts["dim_person_versions"] = counts["dim_person"]
        counts["dim_person_unique"] = int(versions["person_id"].nunique())

    elapsed = time.perf_counter() - t0

    with engine.connect() as conn:
        real = {t: conn.execute(text(f"SELECT count(*) FROM {t}")).scalar_one()
                for t in ("dim_date", "dim_branch", "dim_item", "dim_person",
                          "fact_event")}

    summary = {
        "student_id": sid_str(),
        "domain": "kinoteatr",
        "branches": branches,
        "data_range": [str(start), str(end)],
        "raw_rows": {"people": len(people), "items": len(items),
                     "events": len(events), "changes": len(changes)},
        "table_rows": real,
        "load_sec": round(elapsed, 2),
        "load_method": "SQLAlchemy + duckdb-engine, bütün INSERT-lər parametrli",
    }
    with open(out("load_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
