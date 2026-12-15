# Ulduz sxemi — kinoteatr domeni

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**

## Əl ilə çəkilmiş sxem (əsas tələb)

![Əl ilə çəkilmiş ulduz sxemi](schema_handdrawn.jpg)

A4 vərəqdə qara qələmlə çəkilib, telefonla fotoşəkil çəkilib. Vərəqin yuxarı sağ
küncündə **əl yazısı** ilə ad, ID, qrup və tarix var:
*Şəbnəm Şahbazova · M2026201161 · qrup 656TR1 · 15.12.2026*.

Kodla çəkilmiş variant: [`schema.png`](schema.png) (`python src/draw_schema.py`).
Aşağıdakı Mermaid və PNG variantları əl ilə çəkilmiş sxemin **kodla saxlanılan
surətidir** (git-də diff kimi izlənə bilsin deyə).

## Biznes prosesi

Kinoteatr şəbəkəsi (Xətai, Nəsimi, Səbail filialları) bilet satır. Şəxs filialda
filmi seçir, kassir bilet sayı və qiyməti qeyd edir; gəlir = `quantity × price`.
Tamaşaçının **filialı və abunə planı** zamanla dəyişir (köçür, planı yüksəldir) —
tarixi hesabatlar üçün bu dəyişiklik `dim_person`-da **SCD tip 2** kimi saxlanılır.

**Dənəvərlik:** *bir sətir = bir bilet satışı* (`fact_event.event_id`).
Bilet sayı (`quantity`) faktın **ölçüsüdür**, ayrı sətir deyil — 3 bilet bir
kassir əməliyyatında satılıbsa, bu bir sətirdir (`quantity = 3`).

## Mermaid `erDiagram`

```mermaid
erDiagram
    dim_date   ||--o{ fact_event : "date_key"
    dim_branch ||--o{ fact_event : "branch_sk"
    dim_item   ||--o{ fact_event : "item_sk"
    dim_person ||--o{ fact_event : "person_sk"
    dim_branch ||--o{ dim_person : "branch_sk (versiya)"

    dim_date {
        DATE     date_key    PK
        SMALLINT year
        TINYINT  quarter
        TINYINT  month
        VARCHAR  month_name
        TINYINT  day_of_month
        TINYINT  day_of_week
        VARCHAR  day_name
        BOOLEAN  is_weekend
        VARCHAR  year_month
    }

    dim_branch {
        INTEGER branch_sk   PK
        VARCHAR branch_name UK
        VARCHAR city
    }

    dim_item {
        INTEGER item_sk     PK
        INTEGER item_id     UK
        VARCHAR title
        VARCHAR category
        DECIMAL price
    }

    dim_person {
        BIGINT  person_sk   PK
        INTEGER person_id   "natural key"
        VARCHAR name
        INTEGER branch_sk   FK
        VARCHAR plan
        DATE    valid_from
        DATE    valid_to
        BOOLEAN is_current
    }

    fact_event {
        INTEGER event_id    PK
        DATE    date_key    FK
        BIGINT  person_sk   FK
        INTEGER item_sk     FK
        INTEGER branch_sk   FK
        SMALLINT quantity
        DECIMAL unit_price
        DECIMAL revenue
    }
```

## Açarlar və məhdudiyyətlər

| Cədvəl | PK | Xarici açarlar | CHECK / UNIQUE |
|---|---|---|---|
| `dim_date` | `date_key` | — | `year`, `quarter`, `month`, `day_of_month`, `day_of_week` aralıqları, `length(year_month) = 7` |
| `dim_branch` | `branch_sk` | — | `UNIQUE(branch_name)` |
| `dim_item` | `item_sk` | — | `UNIQUE(item_id)`, `category IN ('A','B','C','D')`, `price > 0` |
| `dim_person` | `person_sk` | `branch_sk → dim_branch` | `UNIQUE(person_id, valid_from)`, interval kəsişməzliyi, `is_current` ↔ `valid_to IS NULL` uyğunluğu |
| `fact_event` | `event_id` | `date_key`, `person_sk`, `item_sk`, `branch_sk` | `quantity BETWEEN 1 AND 20`, `unit_price > 0`, `revenue >= 0` |

## Niyə surroqat açarlar?

* `dim_person`-da **bir natural açar bir neçə sətrə** uyğun gəlir (SCD 2), ona görə
  fakt cədvəli natural açarla `person_id`-yə bağlana bilməz — `person_sk` lazımdır.
* Surroqat açar mənbə sistemin ID-si dəyişəndə faktları yenidən yazmağa ehtiyac
  qoymur; natural açar (`person_id`, `item_id`, `branch_name`) ölçüdə **saxlanılır**
  ki, mənbə ilə əlaqə itməsin və yoxlama mümkün olsun.

## `dim_date`-in doldurulması

Bir `INSERT … SELECT` ilə, `generate_series` üzərindən —
[`queries/00_dim_date_fill.sql`](../queries/00_dim_date_fill.sql). Tarix aralığı
fakt cədvəlindən götürülür (`2026-01-01 … 2026-11-28` → **332 sətir**), əl ilə
tarix siyahısı yazılmır.
