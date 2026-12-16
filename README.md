# de-w3-M2026201161 — Ulduz sxemi və analitik SQL

**Şəbnəm Şahbazova** · Tələbə ID **2026201161** · Qrup **656TR1**
AzTU · Python ilə Data Mühəndisliyi (magistratura) · Həftə 3 fərdi tapşırıq

Domen: **kinoteatr** (filiallar: Xətai, Nəsimi, Səbail) · DB: **DuckDB 2.0.1**

---

## Nə var bu repoda

| Yol | Nə üçündür |
|---|---|
| `schema.sql` | DDL — 5 cədvəl, PK/FK, NOT NULL, CHECK məhdudiyyətləri |
| `docs/schema.md` · `docs/schema.png` | sxem: Mermaid `erDiagram` + kodla çəkilmiş şəkil |
| `src/gen_w3.py` | Fərdi dataset generatoru (`python src/gen_w3.py 2026201161`) |
| `src/load.py` | SQLAlchemy + duckdb-engine ilə **parametrli** yükləmə |
| `src/scd2.py` | SCD tip 2 versiyaları + `merge_asof` ilə faktların bağlanması |
| `queries/00_dim_date_fill.sql` | `dim_date`-i bir `INSERT … SELECT` ilə doldurur |
| `queries/01..08_*.sql` | (a)–(f) sorğuları + `QUALIFY` və anti-join əlavələri |
| `src/run_queries.py` | bütün sorğuları işlədir → `out/q_*.csv` |
| `src/index_demo.py` | (f) indeksdən əvvəl/sonra `EXPLAIN ANALYZE` + miqyas testi |
| `src/injection_demo.py` | SQL injection: sətir birləşdirmə vs parametrli (surət bazada) |
| `src/qualify_check.py` | `QUALIFY` variantının `02` ilə eyni nəticə verdiyini yoxlayır |
| `src/capture.py` | Ekran görüntüləri: real çıxışı tutub `screenshots/*.png` yazır |
| `src/regen_screenshots.py` | Bütün görüntüləri `.log`-lardakı əmrlərlə **yenidən** çəkir |
| `docs/`, `screenshots/` | sxem sənədləri, `whoami` + `date` + ID görünən görüntülər |
| `REPORT.md` `DECISIONS.md` `AI_USAGE.md` | hesabat, qərar jurnalı, AI istifadəsi |

## Quraşdırma və işləmə

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python src/gen_w3.py 2026201161   # data/*.csv (git-ə düşmür)
python src/load.py                # data/warehouse.duckdb
python src/run_queries.py         # out/q_*.csv + out/query_timings.json
python src/scd2.py                # out/scd2_summary.json
python src/index_demo.py          # (f) indeks nümayişi
python src/injection_demo.py      # injection nümayişi
```

## Ekran görüntülərini yenidən çəkmək

```powershell
python src/regen_screenshots.py --dry-run   # yalnız plan: hansı addım, hansı əmrlər
python src/regen_screenshots.py             # hamısını yenidən çək
python src/regen_screenshots.py 02_queries  # yalnız seçilmiş addım
```

`screenshots/*.log`-dakı `PS> ...` sətirləri oxunur və `src/capture.py` eyni
adla yenidən işlədilir: banner-dəki `whoami`, `date`, `pip list`, `python
--version` **cari maşının** real nəticələri ilə yenilənir. Mətn əl ilə
dəyişdirilmir — PNG-də də həmin mətn təsvir olunub, ona görə həm log, həm
şəkil eyni icradan doğmalıdır.

> **Ardıcıllıq vacibdir:** `load.py` bazanı sıfırdan qurur; sorğular ondan sonra
> işlədilməlidir. `data/` qovluğu repoda yoxdur (`.gitignore`).

## Əsas rəqəmlər

| Göstərici | Dəyər |
|---|---|
| Cədvəllər (sətir) | `dim_date` 332 · `dim_branch` 3 · `dim_item` 300 · `dim_person` **851** · `fact_event` **25 000** |
| SCD 2 | 800 şəxs → 851 versiya; **46** şəxs dəyişib; maks. **3** versiya |
| Ümumi gəlir / bilet | **1 424 859.45 AZN** / 62 863 bilet |
| SCD 1 vs SCD 2 fərqi | Nəsimi +545.07 · Səbail −3 195.03 · Xətai +2 649.96 (cəm **0.00**) |
| İndeks (500k sətir, selektiv filtr) | 1.487 ms → **0.742 ms** = **2.00×** |
| İndeks (25k sətir, ən yavaş sorğu) | plan dəyişmir, **fayda yoxdur** (nəzarət ölçməsi ilə sübut) |
| Injection | sətir birləşdirmə: 3 filial sızır, `fact_event` **silinir**; parametrli: **0 sətir** |

Tam təfərrüat: [`REPORT.md`](REPORT.md) · qərarlar: [`DECISIONS.md`](DECISIONS.md)

## Data haqqında

`data/` repoda **yoxdur**. `python src/gen_w3.py 2026201161` eyni ID ilə
**həmişə eyni** 4 faylı yaradır (`random.Random(sid)`):
`people` 800, `items` 300, `events` 25 000, `changes` 61 sətir.
