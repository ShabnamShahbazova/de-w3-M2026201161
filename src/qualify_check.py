"""Maraqlı məsləhət №1 — `QUALIFY` ilə `02` sorğusunun ekvivalentliyi.

`queries/02_top3_items_per_month.sql` (alt sorğu + `WHERE place <= 3`) və
`queries/07_top3_items_with_qualify.sql` (`QUALIFY`) eyni nəticəni verməlidir.
Skript hər ikisini işlədir, sətirləri tutuşdurur və fərq olarsa **dayanır**.

Nəticə: `out/qualify_check.json`.

İstifadə:  python src/qualify_check.py
"""
from __future__ import annotations

import json
import sys
import time

import pandas as pd
from sqlalchemy import create_engine, text

from config import QUERIES, db_url, out


def run(conn, name: str) -> tuple[pd.DataFrame, float]:
    sql = (QUERIES / name).read_text(encoding="utf-8")
    t0 = time.perf_counter()
    result = conn.execute(text(sql))
    cols = list(result.keys())
    df = pd.DataFrame(result.fetchall(), columns=cols)
    return df, time.perf_counter() - t0


def main() -> int:
    engine = create_engine(db_url())
    with engine.connect() as conn:
        base, t_base = run(conn, "02_top3_items_per_month.sql")
        qual, t_qual = run(conn, "07_top3_items_with_qualify.sql")

    base = base.sort_values(["year_month", "place", "item_id"]).reset_index(drop=True)
    qual = qual[base.columns]                      # eyni sütun sırası
    qual = qual.sort_values(["year_month", "place", "item_id"]).reset_index(drop=True)

    # Decimal/float təqdimatı fərqli ola bilər — ədədləri float-a çevirib tutuşdururuq
    num = ["place", "item_id", "tickets", "revenue"]
    b = base.copy()
    q = qual.copy()
    for c in num:
        b[c] = pd.to_numeric(b[c]).astype(float)
        q[c] = pd.to_numeric(q[c]).astype(float)

    same_shape = base.shape == qual.shape
    same_values = same_shape and b.equals(q)
    info = {
        "rows_base": int(len(base)),
        "rows_qualify": int(len(qual)),
        "cols": list(base.columns),
        "same_shape": bool(same_shape),
        "same_values": bool(same_values),
        "sec_base": round(t_base, 4),
        "sec_qualify": round(t_qual, 4),
    }
    with open(out("qualify_check.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)

    print(f"02 (alt sorğu)     : {len(base)} sətir, {t_base * 1000:.2f} ms")
    print(f"07 (QUALIFY)       : {len(qual)} sətir, {t_qual * 1000:.2f} ms")
    print(f"eyni ölçü          : {same_shape}")
    print(f"eyni dəyərlər      : {same_values}")
    if not same_values:
        print("FƏRQ VAR — skript dayanır")
        return 1
    print("\nQUALIFY ilə nəticə dəyişmir, sadəcə bir alt sorğu (CTE) azalır.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
