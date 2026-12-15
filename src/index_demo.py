"""6(f) — ən yavaş sorğu üçün indeksdən ƏVVƏL və SONRA `EXPLAIN ANALYZE`.

İki hissə var, çünki 25 000 sətirlik fakt cədvəlində indeksin təsiri ölçülə
bilən deyil — bunu gizlətmək əvəzinə hər iki nəticəni veririk:

  HİSSƏ 1 (tapşırığın tələbi): out/query_timings.json-dan ən yavaş analitik
      sorğu seçilir, `fact_event(item_sk)` üzərində indeks qurulur və
      plan + 40 ölçmə əvvəl/sonra tutuşdurulur. Əlavə olaraq **nəzarət
      ölçməsi** aparılır: indeks silinib yenidən ölçülür.

  HİSSƏ 2 (miqyas testi): eyni fakt cədvəlinin 20 qat böyüdülmüş surəti
      (`fact_event_big`, 500 000 sətir) yaradılır və selektiv axtarış
      (`WHERE person_sk = 48`) indekslə/indekssiz ölçülür. Burada indeksin
      həqiqətən qazandırdığı hal görünür.

Metodoloji qeydlər
------------------
* Hər fazan (cədvəlin qurulması, indeksin yaradılması, ölçmə) **ayrı
  tranzaksiyada** commit olunur: DuckDB eyni tranzaksiya daxilində
  yaradılmış indeksi səmərəli istifadə etmir (indeks qeydləri hələ
  commit olunmayıb), ona görə nəticə yanıldıcı olur.
* 1–2 ms səviyyəsində tək ölçmə səs-küylüdür: 5 isinmə + 40 ölçmə, median.
* EXPLAIN ANALYZE mətni də saxlanılır (`out/plan_*.txt`).

İstifadə:  python src/index_demo.py
"""
from __future__ import annotations

import json
import re
import sys
import time
from statistics import median

from sqlalchemy import create_engine, text

from config import QUERIES, db_url, out

WARMUP = 5
RUNS = 40

CREATE_SCALE = """
CREATE TABLE fact_event_big AS
SELECT CAST(row_number() OVER () AS INTEGER) AS event_id,
       f.date_key, f.person_sk, f.item_sk, f.branch_sk,
       f.quantity, f.unit_price, f.revenue
FROM fact_event AS f, range(20) AS r(i)
"""

SCALE_QUERY = ("SELECT count(*) AS n, round(sum(revenue), 2) AS revenue "
               "FROM fact_event_big WHERE person_sk = 48")


def measure(engine, sql: str, runs: int = RUNS) -> dict:
    """İsinmə + `runs` ölçmə; median qaytarılır (min/p90 da saxlanılır)."""
    with engine.connect() as conn:
        for _ in range(WARMUP):
            conn.execute(text(sql)).fetchall()
        times = []
        for _ in range(runs):
            t0 = time.perf_counter()
            conn.execute(text(sql)).fetchall()
            times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    return {"runs_ms": [round(t, 3) for t in times],
            "median_ms": round(median(times), 3),
            "min_ms": round(times[0], 3),
            "p90_ms": round(times[int(runs * 0.9)], 3)}


def explain(engine, sql: str) -> str:
    with engine.connect() as conn:
        rows = conn.execute(text("EXPLAIN ANALYZE " + sql)).fetchall()
    return str(rows[0][1])


def scan_types(plan: str) -> list[str]:
    """Plandakı `Type:` sətirləri — hansı skan növü seçildiyini göstərir.

    Plan iki sütunlu qutu kimi çap olunur (`│` ayırıcıları ilə), ona görə hər
    sətirdə `Type:` bir neçə dəfə görünə bilər — hamısı ayrıca yazılır.
    """
    found = []
    for line in plan.splitlines():
        for part in line.split("Type:")[1:]:
            m = re.match(r"\s*([A-Za-z][A-Za-z ]*?)\s*(?:[│┃┠┨┒┎┚┖╭╮╰╯├─┬┴]|$)", part)
            if m and m.group(1).strip().endswith("Scan"):
                found.append(m.group(1).strip())
    return found


def total_time(plan: str) -> str | None:
    for line in plan.splitlines():
        s = line.strip(" │")
        if "Total Time" in s:
            return s.rstrip(" │")
    return None


def slowest_query(engine) -> tuple[str, dict]:
    """out/query_timings.json-dan ən yavaş sorğunu seçir."""
    path = out("query_timings.json")
    if path.exists():
        timings = json.loads(path.read_text(encoding="utf-8"))
        name = max(timings, key=lambda k: timings[k]["sec"])
        return name, timings[name]
    with engine.connect() as conn:                        # ehtiyat variant
        best_name, best_sec = "", -1.0
        for p in sorted(QUERIES.glob("[0-9]*.sql")):
            if p.name.startswith("00_"):
                continue
            sql = p.read_text(encoding="utf-8")
            t0 = time.perf_counter()
            conn.execute(text(sql)).fetchall()
            sec = time.perf_counter() - t0
            if sec > best_sec:
                best_name, best_sec = p.name, sec
    return best_name, {"sec": round(best_sec, 4)}


def main() -> int:
    engine = create_engine(db_url())
    result: dict = {"student_id": "2026201161", "warmup": WARMUP, "runs": RUNS}

    # ------------------------------------------------------------ HİSSƏ 1
    name, timing = slowest_query(engine)
    sql = (QUERIES / name).read_text(encoding="utf-8")

    with engine.begin() as conn:                          # təmiz vəziyyət
        conn.execute(text("DROP INDEX IF EXISTS idx_fact_item"))

    plan_before = explain(engine, sql)
    before = measure(engine, sql)

    with engine.begin() as conn:                          # indeks ayrıca commit
        conn.execute(text("CREATE INDEX idx_fact_item ON fact_event (item_sk)"))
        conn.execute(text("ANALYZE fact_event"))
        conn.execute(text("ANALYZE dim_item"))

    plan_after = explain(engine, sql)
    after = measure(engine, sql)

    # NƏZARƏT: indeksi yenidən silib ölçürük. Əgər vaxt "after" səviyyəsində
    # qalırsa, qazanc indeksdən deyil, keş/ANALYZE/checkpoint effektindən idi.
    with engine.begin() as conn:
        conn.execute(text("DROP INDEX IF EXISTS idx_fact_item"))
    plan_control = explain(engine, sql)
    control = measure(engine, sql)

    result["part1"] = {
        "query": f"queries/{name}",
        "query_sec_from_timings": timing.get("sec"),
        "index": "idx_fact_item ON fact_event(item_sk)",
        "before": before,
        "after": after,
        "control_index_dropped": control,
        "speedup_x": round(before["median_ms"] / after["median_ms"], 3),
        "control_speedup_x": round(control["median_ms"] / after["median_ms"], 3),
        "scan_before": scan_types(plan_before),
        "scan_after": scan_types(plan_after),
        "scan_control": scan_types(plan_control),
        "total_time_before": total_time(plan_before),
        "total_time_after": total_time(plan_after),
        "plan_changed": scan_types(plan_before) != scan_types(plan_after),
    }
    out("plan_before.txt").write_text(plan_before, encoding="utf-8")
    out("plan_after.txt").write_text(plan_after, encoding="utf-8")

    # ------------------------------------------------------------ HİSSƏ 2
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS fact_event_big"))
        conn.execute(text(CREATE_SCALE))

    with engine.connect() as conn:
        rows_big = conn.execute(text("SELECT count(*) FROM fact_event_big")).scalar_one()

    s_plan_before = explain(engine, SCALE_QUERY)
    s_before = measure(engine, SCALE_QUERY)

    with engine.begin() as conn:
        conn.execute(text("CREATE INDEX idx_big_person ON fact_event_big (person_sk)"))
        conn.execute(text("ANALYZE fact_event_big"))

    s_plan_after = explain(engine, SCALE_QUERY)
    s_after = measure(engine, SCALE_QUERY)

    result["part2"] = {
        "table": "fact_event_big (fact_event × 20)",
        "rows": int(rows_big),
        "query": SCALE_QUERY,
        "index": "idx_big_person ON fact_event_big(person_sk)",
        "before": s_before,
        "after": s_after,
        "speedup_x": round(s_before["median_ms"] / s_after["median_ms"], 2),
        "scan_before": scan_types(s_plan_before),
        "scan_after": scan_types(s_plan_after),
        "plan_changed": scan_types(s_plan_before) != scan_types(s_plan_after),
    }
    out("plan_scale_before.txt").write_text(s_plan_before, encoding="utf-8")
    out("plan_scale_after.txt").write_text(s_plan_after, encoding="utf-8")

    # demo artefaktlarını təmizləyirik — sxem schema.sql ilə eyni qalsın
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS fact_event_big"))
        conn.execute(text("DROP INDEX IF EXISTS idx_fact_item"))

    with open(out("index_demo.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    p1, p2 = result["part1"], result["part2"]
    print(f"Ən yavaş sorğu: {p1['query']}  ({p1['query_sec_from_timings']} s)")
    print(f"\nHİSSƏ 1 — 25 000 sətir, indeks: {p1['index']}")
    print(f"  əvvəl : median {p1['before']['median_ms']:7.3f} ms  skan {p1['scan_before']}")
    print(f"  sonra : median {p1['after']['median_ms']:7.3f} ms  skan {p1['scan_after']}")
    print(f"  nəzarət (indeks silindi): median {p1['control_index_dropped']['median_ms']:7.3f} ms")
    print(f"  sürət dəyişikliyi: {p1['speedup_x']:.2f}×   plan dəyişdi: {p1['plan_changed']}")
    print(f"\nHİSSƏ 2 — {p2['rows']:,} sətir, indeks: {p2['index']}")
    print(f"  əvvəl: median {p2['before']['median_ms']:7.3f} ms  skan {p2['scan_before']}")
    print(f"  sonra: median {p2['after']['median_ms']:7.3f} ms  skan {p2['scan_after']}")
    print(f"  sürət: {p2['speedup_x']:.2f}×   plan dəyişdi: {p2['plan_changed']}")
    print(f"\n[yazıldı] {out('index_demo.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
