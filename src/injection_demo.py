"""6 — SQL injection nümayişi (yalnız lokal test bazasında).

İki funksiya eyni işi görür: filial adı ilə filialın gəlirini axtarır.

  * `search_branch_unsafe` — SQL **sətir birləşdirməsi** ilə qurulur;
  * `search_branch_safe`   — **parametrli** sorğu (`:name` yer tutucusu).

Hər ikisi eyni 4 girişlə yoxlanılır:

  1. `Nəsimi`                        — normal giriş
  2. `X' OR '1'='1`                  — bütün sətirləri qaytaran klassik injection
  3. `' UNION SELECT … FROM …`       — başqa cədvəldən məlumat sızdıran injection
  4. `X'; DROP TABLE fact_event; --` — dağıdıcı injection

Təhlükəsizlik: dağıdıcı test əsas bazaya toxunmasın deyə **iki ayrı surət**
üstdə işləyirik — `data/injection_lab_unsafe.duckdb` və
`data/injection_lab_safe.duckdb`; surətlər sonda silinir.
Əsas `data/warehouse.duckdb` faylı dəyişmir.

Nəticə: `out/injection_demo.json`.

İstifadə:  python src/injection_demo.py
"""
from __future__ import annotations

import json
import shutil
import sys

import duckdb
from sqlalchemy import create_engine, text

from config import DATA, DB, out

LAB_UNSAFE = DATA / "injection_lab_unsafe.duckdb"
LAB_SAFE = DATA / "injection_lab_safe.duckdb"

# GROUP BY yoxdur — UNION payload-u sütun sayına uyğun yazmaq mümkün olsun.
BASE_SQL = """
SELECT b.branch_name,
       b.city,
       (SELECT count(*)            FROM fact_event AS f WHERE f.branch_sk = b.branch_sk) AS events,
       (SELECT round(sum(revenue), 2) FROM fact_event AS f WHERE f.branch_sk = b.branch_sk) AS revenue
FROM dim_branch AS b
WHERE b.branch_name = '{name}'
"""

# Eyni sorğu, lakin dəyər yerində parametr (`:name`) — sətir birləşdirməsi yoxdur.
PARAM_SQL = """
SELECT b.branch_name,
       b.city,
       (SELECT count(*)            FROM fact_event AS f WHERE f.branch_sk = b.branch_sk) AS events,
       (SELECT round(sum(revenue), 2) FROM fact_event AS f WHERE f.branch_sk = b.branch_sk) AS revenue
FROM dim_branch AS b
WHERE b.branch_name = :name
"""


def search_branch_unsafe(con, name: str) -> list[tuple]:
    """TƏHLÜKƏLİ: istifadəçi mətni birbaşa SQL sətrinə yapışdırılır."""
    return con.execute(BASE_SQL.format(name=name)).fetchall()


def search_branch_safe(engine, name: str) -> list[tuple]:
    """TƏHLÜKƏSİZ: dəyər SQL-in bir hissəsi deyil, parametr kimi ötürülür."""
    with engine.connect() as conn:
        return conn.execute(text(PARAM_SQL), {"name": name}).fetchall()


def describe(rows: list[tuple]) -> str:
    if not rows:
        return "0 sətir"
    if len(rows) == 1:
        name, city, events, revenue = rows[0]
        return f"1 sətir → {name} ({city}): {events} hadisə, {revenue} AZN"
    return f"{len(rows)} sətir → " + ", ".join(str(r[0]) for r in rows[:5])


def table_exists(con, name: str) -> bool:
    row = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [name]
    ).fetchone()
    return row[0] > 0


def run_case(con, engine, payload: str) -> tuple[str, str]:
    try:
        unsafe = describe(search_branch_unsafe(con, payload))
    except Exception as exc:                     # xəta da nəticədir
        unsafe = f"XƏTA: {type(exc).__name__}"
    try:
        safe = describe(search_branch_safe(engine, payload))
    except Exception as exc:
        safe = f"XƏTA: {type(exc).__name__}"
    return unsafe, safe


def main() -> int:
    if not DB.exists():
        print(f"XƏTA: {DB} yoxdur. Əvvəlcə: python src/load.py")
        return 1

    shutil.copyfile(DB, LAB_UNSAFE)
    shutil.copyfile(DB, LAB_SAFE)

    con = duckdb.connect(str(LAB_UNSAFE))
    engine = create_engine(f"duckdb:///{LAB_SAFE.as_posix()}")

    cases = [
        ("normal", "Nəsimi"),
        ("or_tautology", "X' OR '1'='1"),
        ("union_leak", "' UNION SELECT city, city, 0, 0 FROM dim_branch --"),
        ("drop_table", "X'; DROP TABLE fact_event; --"),
    ]

    print(f"{'giriş':<14} {'sətir birləşdirmə (TƏHLÜKƏLİ)':<48} parametrli (təhlükəsiz)")
    print("-" * 126)
    results = []
    for label, payload in cases:
        unsafe, safe = run_case(con, engine, payload)
        results.append({"case": label, "payload": payload,
                        "unsafe": unsafe, "safe": safe})
        print(f"{label:<14} {unsafe:<48} {safe}")

    # dağıdıcı testdən sonra iki surətin vəziyyəti
    after_unsafe = table_exists(con, "fact_event")
    with engine.connect() as c:
        after_safe = c.execute(text(
            "SELECT count(*) FROM information_schema.tables WHERE table_name = 'fact_event'"
        )).scalar_one() > 0
    con.close()
    engine.dispose()

    print(f"\ndağıdıcı testdən sonra fact_event cədvəli:")
    print(f"  təhlükəli surət : {'MÖVCUD' if after_unsafe else 'SİLİNDİ (DROP işlədi)'}")
    print(f"  təhlükəsiz surət: {'MÖVCUD' if after_safe else 'SİLİNDİ'}")

    results.append({"case": "fact_event_after_drop_attempt",
                    "unsafe": after_unsafe, "safe": after_safe})

    LAB_UNSAFE.unlink(missing_ok=True)
    LAB_SAFE.unlink(missing_ok=True)

    with open(out("injection_demo.json"), "w", encoding="utf-8") as f:
        json.dump({"student_id": "2026201161",
                   "lab_dbs": "data/injection_lab_{unsafe,safe}.duckdb (surətlər, sonda silinir)",
                   "results": results}, f, ensure_ascii=False, indent=2)
    print(f"\n[yazıldı] {out('injection_demo.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
