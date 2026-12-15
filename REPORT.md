# Həftə 3 — Ulduz sxemi və analitik SQL

**Şəbnəm Şahbazova** · Tələbə ID **2026201161** · qrup **656TR1**
AzTU · Python ilə Data Mühəndisliyi · Repo: `de-w3-M2026201161`

Mühit: **DuckDB 2.0.1** (fayl `data/warehouse.duckdb`), SQLAlchemy 2.1.10 +
`duckdb-engine` 0.17.0, Python 3.12.10. Bütün rəqəmlər `out/*.json` fayllarından
və `python src/...` skriptlərinin çıxışından götürülüb.

---

## 1. Domen və dənəvərlik

Domen **kinoteatr**-dır (generator `ID % 4 = 1` → kinoteatr), filiallar
**Xətai, Nəsimi, Səbail** (hamısı Bakı). 800 tamaşaçı, 300 film, 25 000 bilet
satışı, 61 şəxs dəyişikliyi (`changes`).

Kinoteatr şəbəkəsi bilet satır: tamaşaçı filialda film seçir, kassir bilet sayını
və qiymətini qeyd edir, gəlir `quantity × unit_price` kimi hesablanır. Tamaşaçının
filialı və abunə planı zamanla dəyişir — bu, tarixi hesabatlar üçün
`dim_person`-da SCD tip 2 kimi saxlanılır.

**Fakt dənəvərliyi:** *bir sətir = bir bilet satışı* (`fact_event.event_id`).
3 bilet bir kassir əməliyyatında satılıbsa bu **bir** sətirdir (`quantity = 3`),
üç sətir deyil. Nəticə: `SUM(quantity) = 62 863` bilet, `COUNT(*) = 25 000` satış.

---

## 2. Sxem

Əl ilə çəkilmiş sxem: [`docs/schema_handdrawn.jpg`](docs/schema_handdrawn.jpg)
(A4 vərəqdə qara qələmlə, küncündə əl yazısı ilə ad/ID/qrup/tarix) · kodla
çəkilmiş: [`docs/schema.png`](docs/schema.png) · Mermaid:
[`docs/schema.md`](docs/schema.md).

![Əl ilə çəkilmiş ulduz sxemi](docs/schema_handdrawn.jpg)

| Cədvəl | Sətir | Rolu |
|---|---|---|
| `dim_date` | **332** | təqvim (2026-01-01 … 2026-11-28) |
| `dim_branch` | **3** | filial |
| `dim_item` | **300** | film (SCD 1) |
| `dim_person` | **851** | tamaşaçı, **SCD 2** (800 şəxs, 851 versiya) |
| `fact_event` | **25 000** | bilet satışı |

`dim_date` əl ilə yazılmır: [`queries/00_dim_date_fill.sql`](queries/00_dim_date_fill.sql)
bir `INSERT … SELECT` ilə `GENERATE_SERIES` üzərindən bütün günləri yaradır;
tarix aralığı fakt cədvəlindən götürülür.

Məhdudiyyətlər (`schema.sql`): hər cədvəldə **ilkin açar**, faktda **4 xarici
açar** (`date_key`, `person_sk`, `item_sk`, `branch_sk`), bütün sütunlarda
**NOT NULL** və ən azı bir **CHECK**:

* `fact_event.quantity BETWEEN 1 AND 20`, `unit_price > 0`, `revenue >= 0`;
* `dim_item.category IN ('A','B','C','D')`, `price > 0`;
* `dim_date.year BETWEEN 2000 AND 2100`, `quarter`, `month`, `day_of_month`,
  `day_of_week` aralıqları, `length(year_month) = 7`;
* `dim_person` — interval bütövlüyü: `valid_to IS NULL OR valid_to >= valid_from`
  və `is_current` ↔ `valid_to IS NULL` uyğunluğu, `UNIQUE(person_id, valid_from)`.

---

## 3. Yükləmə

`src/load.py` — SQLAlchemy + `duckdb-engine`. **Bütün INSERT-lər parametrlidir**,
sətir birləşdirməsi yoxdur:

```sql
INSERT INTO fact_event (event_id, date_key, person_sk, item_sk, branch_sk,
                        quantity, unit_price, revenue)
VALUES (:event_id, :date_key, :person_sk, :item_sk, :branch_sk,
        :quantity, :unit_price, :revenue)
```

Yükləmə müddəti **20.53 s** (25 000 fakt + 851 versiya + 332 tarix, tək
tranzaksiya). Xam fayllar: `people` 800, `items` 300, `events` 25 000,
`changes` 61 sətir → ölçü cədvəlləri **851** sətirə çevrildi, çünki SCD 2
versiyaları ayrı-ayrı sətirdir.

Cədvəl sətir sayları `out/load_summary.json` faylında; skript onları yükləmədən
sonra **yenidən `SELECT count(*)`** ilə oxuyur (yazdığı rəqəmə kor-koranə
inanmır).

---

## 4. SCD tip 2

`src/scd2.py` — `changes` faylındakı hər səmərəli dəyişiklik yeni versiya yaradır:

```
köhnə versiya : valid_to = changed_at - 1 gün,  is_current = FALSE
yeni versiya  : valid_from = changed_at,       valid_to = NULL, is_current = TRUE
```

Interval **qapalıdır** `[valid_from, valid_to]` və kəsişmir. Fakt sətri
`merge_asof(direction="backward")` ilə **hadisə anındakı** versiyaya bağlanır —
yəni sonradan filial dəyişəndə keçmiş satışlar başqa filiala "köçmür".

Nəticə (`out/scd2_summary.json`):

| Göstərici | Dəyər |
|---|---|
| versiya sətri | **851** |
| şəxs (natural açar) | **800** |
| dəyişikliyi olan şəxs | **46** |
| bir şəxs üçün maksimum versiya | **3** |
| ən çox dəyişən şəxs | `person_id = 46` |

`person_id = 46` (3 versiya, `queries/06_scd2_most_changed_person.sql`):

| person_sk | filial | plan | valid_from | valid_to | cari? |
|---|---|---|---|---|---|
| 48 | Xətai | standart | 2026-01-01 | 2026-05-31 | xeyr |
| 49 | Səbail | premium | 2026-06-01 | 2026-06-30 | xeyr |
| 50 | Xətai | premium | 2026-07-01 | — | **bəli** |

---

## 5. Analitik sorğular (a–f)

| Sorğu | Fayl | Sətir | Müddət |
|---|---|---|---|
| a — filial üzrə aylıq hadisə və gəlir (CTE) | `01_monthly_branch_events_revenue.sql` | 33 | 0.0070 s |
| b — hər ayın top-3 filmi (DENSE_RANK) | `02_top3_items_per_month.sql` | 33 | 0.0139 s |
| c — aylıq artım faizi (LAG) | `03_monthly_growth_lag.sql` | 33 | 0.0049 s |
| d — heç satılmayan filmlər (anti-join) | `04_unused_items_antijoin.sql` | **0** | 0.0022 s |
| e — SCD 2 vs SCD 1 gəliri | `05_scd2_vs_scd1_branch_revenue.sql` | 3 | 0.0064 s |
| f — indeksdən əvvəl/sonra `EXPLAIN ANALYZE` | `src/index_demo.py` | — | — |
| əlavə — `QUALIFY` variantı | `07_top3_items_with_qualify.sql` | 33 | 0.0098 s |
| əlavə — boş olmayan anti-join | `08_inactive_items_last_7_days.sql` | 50 | 0.0057 s |

### (a) Filial üzrə aylıq hadisə sayı və gəlir — CTE

```sql
WITH monthly AS (
    SELECT b.branch_name, d.year_month,
           COUNT(*) AS events, SUM(f.quantity) AS tickets,
           ROUND(SUM(f.revenue), 2) AS revenue
    FROM fact_event f
    JOIN dim_date   d ON d.date_key  = f.date_key
    JOIN dim_branch b ON b.branch_sk = f.branch_sk
    GROUP BY b.branch_name, d.year_month
)
SELECT branch_name, year_month, events, tickets, revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (PARTITION BY year_month), 2) AS pct_of_month
FROM monthly
ORDER BY year_month, branch_name;
```

İlk sətirlər:

| filial | ay | hadisə | bilet | gəlir | ayın payı, % |
|---|---|---|---|---|---|
| Nəsimi | 2026-01 | 803 | 2 015 | 46 284.61 | 34.94 |
| Səbail | 2026-01 | 796 | 2 006 | 44 858.63 | 33.87 |
| Xətai | 2026-01 | 723 | 1 814 | 41 309.15 | 31.19 |
| Nəsimi | 2026-02 | 824 | 2 094 | 46 646.66 | 34.88 |

11 ay × 3 filial = 33 sətir. Ümumi gəlir **1 424 859.45 AZN**, 62 863 bilet.
Filiallar çox yaxındır: Nəsimi 482 293.73, Xətai 475 939.73, Səbail 466 625.99
(fərq **3.4%**) — yəni "bir filial hamını üstələyir" deyimi bu datada doğru deyil.

`pct_of_month` pəncərə funksiyası ilə hesablanır: hər ayın 3 filialının payı
**100%-ə** cəmlənir (yoxlama: 34.94 + 33.87 + 31.19 = 100.00).

### (b) Hər ayın top-3 filmi — niyə `DENSE_RANK`, `RANK` yox?

`RANK()` eyni gəlirli filmlərə eyni yeri verir, sonra növbəti yeri **atlayır**
(1, 1, 3). Bu o deməkdir ki, "top-3" sorğusu bəzən 3 yox, **2 sətir** qaytarır —
2-ci yer iki film tərəfindən tutulub, 3-cü yer isə boş qalır. `DENSE_RANK()`
(1, 1, 2) isə "ən yaxşı 3 **fərqli gəlir səviyyəsi**" deməkdir və həmişə ən azı
3 sətir verir. Hesabat üçün düzgün interpretasiya budur: bizə "3 film" yox,
"ilk 3 yer" lazımdır. Nəticə: **33 sətir** (11 ay × 3 yer).

| ay | yer | film | bilet | gəlir |
|---|---|---|---|---|
| 2026-01 | 1 | film_5 | 46 | 1 606.78 |
| 2026-01 | 2 | film_181 | 38 | 1 503.66 |
| 2026-01 | 3 | film_93 | 36 | 1 419.12 |
| 2026-02 | 1 | film_225 | 40 | 1 588.00 |

**Niyə gəlirə görə, bilet sayına görə yox?** Bilet sayı 46, 45, 40 ola bilər,
amma qiymətlər fərqlidir (8.62 – 39.50 AZN) — "ən çox gəlir gətirən film"
sualı bilet sayı ilə eyni cavabı vermir. Hesabatda hər ikisi göstərilir.

### (c) Filial üzrə aylıq artım — `LAG`

| filial | ay | gəlir | əvvəlki ay | fərq | artım, % |
|---|---|---|---|---|---|
| Nəsimi | 2026-01 | 46 284.61 | — | — | **NULL** |
| Nəsimi | 2026-02 | 46 646.66 | 46 284.61 | +362.05 | +0.78 |
| Nəsimi | 2026-03 | 42 919.71 | 46 646.66 | −3 726.95 | −7.99 |
| Nəsimi | 2026-04 | 45 918.97 | 42 919.71 | +2 999.26 | +6.99 |
| Xətai | 2026-11 | 45 530.36 | 41 455.03 | +4 075.33 | +9.83 |

İlk ay üçün `growth_pct` **NULL**-dur, 0 deyil: 0 "dəyişməyib" deməkdir, NULL isə
"müqayisə üçün baza yoxdur" deməkdir. Bu fərqi qarışdırmaq hesabatda yanlış
"0% artım" sətri yaradardı.

### (d) Heç vaxt satılmayan filmlər — anti-join (**0 sətir**)

`NOT EXISTS` ilə anti-join **0 sətir** qaytarır: 300 filmin **hamısı** 11 ay
ərzində satılıb. Bu, sorğunun səhvi deyil — datanın nəticəsidir (25 000 satış
300 filmə bərabər paylanıb; bir filmə orta hesabla 83 satış düşür).

Sorğunun düzgün işlədiyini sübut etmək üçün eyni məntiq daha dar şərtlə təkrar
olunur: [`08_inactive_items_last_7_days.sql`](queries/08_inactive_items_last_7_days.sql)
— son 7 gündə satılmayan filmlər → **50 sətir**. Yəni anti-join boş olmayan
şərtdə düzgün nəticə verir, sadəcə "heç vaxt" şərti bu datada boş çoxluqdur.

`NOT EXISTS` seçildi, `LEFT JOIN … IS NULL` yox: `item_sk` **NOT NULL** olduğu
üçün hər iki üsul eyni nəticəni verir, amma `NOT EXISTS` niyyəti açıq yazır və
gələcəkdə `NULL` sızsa belə səhv "tapılmadı" saymır.

### (e) SCD 2 vs SCD 1 — fərq rəqəmlə

| filial | gəlir — SCD 2 (hadisə anındakı filial) | gəlir — SCD 1 (cari filial) | fərq (SCD1 − SCD2) |
|---|---|---|---|
| Nəsimi | 441 312.26 | 441 857.33 | **+545.07** |
| Səbail | 469 648.66 | 466 453.63 | **−3 195.03** |
| Xətai | 513 898.53 | 516 548.49 | **+2 649.96** |

Fərqlərin cəmi **0.00**-dır (+545.07 − 3 195.03 + 2 649.96) — yəni SCD 1 gəliri
**yenidən bölüşdürür**, yeni gəlir yaratmır. Plan üzrə də eyni mənzərə:
SCD 2 ilə `standart` 689 721.93 / `premium` 735 137.52; SCD 1 ilə
**681 307.93 / 743 551.52** — yəni **8 414.00 AZN** keçmiş satış `standart`-dan
`premium`-a keçir, çünki həmin şəxslər sonradan planı yüksəldib.

**Hansı rəhbər üçün hansı düzgündür?** Keçmiş ayların hesabatı (bonus, filial
müqayisəsi) üçün **SCD 2**: "o ay pul hansı filialda qazanıldı" sualına cavab
verir. Cari vəziyyət üzrə komanda məsuliyyəti üçün (indi kim hansı filialdadır)
**SCD 1** rahatdır, lakin o, keçmişi **yenidən yazır** — buna görə tarixi
hesabatda istifadə olunmamalıdır.

### (f) İndeksdən əvvəl/sonra `EXPLAIN ANALYZE`

`src/index_demo.py` iki hissə işlədir (5 isinmə + 40 ölçmə, median).

**Hissə 1 — ən yavaş sorğu, 25 000 sətir.** `out/query_timings.json`-da ən yavaş
sorğu `02_top3_items_per_month.sql` (0.0139 s) — ikinci yer `07`-dir (0.0098 s,
`02`-nin `QUALIFY` variantı). `fact_event(item_sk)` üzərində indeks quruldu:

| | median | min | p90 | plan |
|---|---|---|---|---|
| indeksdən əvvəl | 13.54 ms | 8.33 ms | 16.94 ms | Sequential Scan |
| indeksdən sonra | **10.83 ms** | 8.24 ms | 13.61 ms | Sequential Scan |
| **nəzarət** (indeks yenidən silindi) | 10.39 ms | 8.24 ms | 13.28 ms | Sequential Scan |

Plan **dəyişmədi** (hər üç halda tam skan) və "1.25× sürət" indeksdən deyil:
**nəzarət ölçməsi** göstərir ki, indeks silindikdən sonra da vaxt **10.39 ms**-dir,
yəni indeksli haldan (10.83 ms) hətta **aşağıdır**. Fərq keşin istiləşməsi və
`ANALYZE` statistikasıdır, indeksin töhfəsi **sıfırdır** — bu sorğuda filtr yoxdur,
yalnız hash join var və DuckDB join üçün indeksdən istifadə etmir.

**Hissə 2 — miqyas testi, 500 000 sətir.** Fakt cədvəlinin 20 qat surəti
(`fact_event_big`) yaradıldı, selektiv axtarış `WHERE person_sk = 48`:

| | median | min | p90 | plan |
|---|---|---|---|---|
| indekssiz | **1.487 ms** | 1.199 ms | 2.875 ms | Sequential Scan |
| `idx_big_person` | **0.742 ms** | 0.708 ms | 1.023 ms | **Index Scan** |

**2.00× sürətli.** Yəni indeks DuckDB-də **selektiv filtrlərdə** işləyir, geniş
sxan/hash join sorğularında isə optimallaşdırıcı onu düzgün şəkildə rədd edir.
25 000 sətirlik real cədvəlimiz 1 row group-dadır və tam skan ~1 ms-dir — buna
görə indeks **qəsdən əlavə edilmədi** (faydasız olardı, `ANALYZE`-a əlavə yük).

> Metodoloji qeyd: `sqlfluff fix`-dən sonra bütün sorğular yenidən işə salındı və
> nəticələr dəyişmədi (sətir sayları və `q_*.csv` faylları eyni).

---

## 6. SQL injection nümayişi

`src/injection_demo.py` — eyni axtarış funksiyası iki variantda; test **lokal
surətlərdə** aparılır (`data/injection_lab_*.duckdb`, sonda silinir), əsas baza
toxunulmaz qalır.

```python
# TƏHLÜKƏLİ — istifadəçi mətni SQL-in bir hissəsi olur
sql = f"... WHERE b.branch_name = '{name}'"
con.execute(sql)

# TƏHLÜKƏSİZ — dəyər parametr kimi ötürülür
conn.execute(text("... WHERE b.branch_name = :name"), {"name": name})
```

| giriş | sətir birləşdirmə (təhlükəli) | parametrli (təhlükəsiz) |
|---|---|---|
| `Nəsimi` | 1 sətir → Nəsimi (Bakı): 8 434 hadisə, 482 293.73 AZN | eyni nəticə |
| `X' OR '1'='1` | **3 sətir** → Nəsimi, Səbail, Xətai (bütün filiallar) | **0 sətir** |
| `' UNION SELECT city, city, 0, 0 FROM dim_branch --` | **1 sətir** → `dim_branch` cədvəlindən sızdırılmış data | **0 sətir** |
| `X'; DROP TABLE fact_event; --` | **`fact_event` SİLİNDİ** | 0 sətir, cədvəl **MÖVCUD** |

Dağıdıcı testdən sonra yoxlama: təhlükəli surətdə `fact_event` **yoxdur**,
təhlükəsiz surətdə **25 000 sətir yerindədir**. Səbəb sadədir: parametrli
sorğuda `X'; DROP TABLE ...` sadəcə **axtarılan mətn** olur, SQL kodu deyil.

---

## 7. "Maraqlı məsləhətlər" — iki alət sınandı

**1) DuckDB `QUALIFY`.** `02` sorğusundakı `ranked` CTE-si yalnız filtr üçün
lazım idi; `QUALIFY` onu ləğv edir. `src/qualify_check.py` iki variantı
tutuşduru: **eyni 33 sətir, eyni dəyərlər** (`same_values: true`), müddət
**21.0 ms → 9.7 ms** (`out/qualify_check.json`). Öyrəndim: `QUALIFY` yalnız
oxunaqlığı yox, bir alt sorğu keçidini də azaldır — amma DuckDB `SELECT`
siyahısındakı alias-ı görmədiyi üçün `DENSE_RANK` ifadəsi iki yerdə
təkrarlanmalıdır.

**2) `sqlfluff`.** `sqlfluff lint queries/` əvvəlcə **70 pozuntu** göstərdi
(`AM05` "JOIN → INNER JOIN", `LT02` indent, `AM03` ORDER BY istiqaməti və s.),
`sqlfluff fix` **66**-nı avtomatik düzəltdi; qalan 4-ü (`RF04` — `year_month`
kimi açar sözə bənzər adlar) `.sqlfluff` konfiqurasiyasında `ignore_words` ilə
həll olundu → indi `lint` **təmizdir**. Öyrəndim: formatlaşdırmanı əl ilə
"gözlə" düzəltmək əvəzinə konfiqurasiya ilə komandaya vahid üslub vermək daha
etibarlıdır — `sqlfluff fix`-dən sonra bütün sorğular yenidən işlədildi və
nəticələr **dəyişmədi**.

---

## 8. Yekun

* Sxem: 5 cədvəl, 4 xarici açar, NOT NULL + CHECK məhdudiyyətləri, `dim_date`
  generatorla doldurulur.
* SCD 2: 800 şəxs → 851 versiya, 46 şəxs dəyişib; fakt hadisə anındakı versiyaya
  bağlanır, nəticədə SCD 1 ilə müqayisədə 3 filial üzrə ±3 195.03 AZN-ə qədər
  fərq yaranır, cəmi isə 0-dır (gəlir yenidən bölüşdürülür).
* İndeks: real 25 000 sətirdə **heç bir fayda vermir** (plan dəyişmir, nəzarət
  ölçməsi bunu təsdiqləyir); 500 000 sətirdə selektiv axtarışda **2.00×**
  qazandırır.
* Injection: sətir birləşdirməsi ilə bütün filiallar sızır və `fact_event`
  silinir; parametrli sorğuda eyni giriş **0 sətir** qaytarır.
