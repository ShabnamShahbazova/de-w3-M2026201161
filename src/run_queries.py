"""5-ci addım — bütün analitik sorğuları işə salır.

`queries/NN_*.sql` fayllarını sıra ilə oxuyur, nəticənin ilk sətirlərini ekrana
verir, tam nəticəni `out/q_NN.csv` faylına yazır və müddətləri toplayır.

İstifadə:  python src/run_queries.py            # hamısı
           python src/run_queries.py 01 02      # yalnız seçilmişlər
"""
from __future__ import annotations

import json
import sys
import time

import pandas as pd
from sqlalchemy import create_engine, text

from config import QUERIES, db_url, out

SKIP = {"00_dim_date_fill.sql"}
PREVIEW = 6


def main(argv: list[str]) -> int:
    files = sorted(p for p in QUERIES.glob("*.sql")
                   if p.name not in SKIP and not p.name.startswith("99_"))
    if argv:
        files = [p for p in files if any(p.name.startswith(a) for a in argv)]
    if not files:
        print("sorğu tapılmadı")
        return 1

    engine = create_engine(db_url())
    timings = {}
    with engine.connect() as conn:
        for path in files:
            sql = path.read_text(encoding="utf-8")
            t0 = time.perf_counter()
            result = conn.execute(text(sql))
            cols = list(result.keys())
            rows = result.fetchall()
            elapsed = time.perf_counter() - t0

            df = pd.DataFrame(rows, columns=cols)
            df.to_csv(out(f"q_{path.name[:2]}.csv"), index=False, encoding="utf-8")
            timings[path.name] = {"rows": len(rows), "sec": round(elapsed, 4)}

            print(f"\n{'=' * 78}\n{path.name}   ({len(rows)} sətir, {elapsed:.4f} s)")
            print("-" * 78)
            with pd.option_context("display.width", 200, "display.max_columns", 20,
                                   "display.max_colwidth", 28):
                print(df.head(PREVIEW).to_string(index=False))

    with open(out("query_timings.json"), "w", encoding="utf-8") as f:
        json.dump(timings, f, ensure_ascii=False, indent=2)
    print(f"\n[yazıldı] {out('query_timings.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
