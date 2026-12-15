-- ============================================================================
--  Həftə 3 — Ulduz sxemi (DuckDB)
--  Domen: kinoteatr  ·  fakt dənəvərliyi: BİR SƏTİR = BİR BİLET SATIŞI (event_id)
--  Tələbə: Şəbnəm Şahbazova · ID 2026201161 · qrup 656TR1
--
--  Surroqat açarlar (person_sk, item_sk, branch_sk) yükləmə zamanı Python-da
--  deterministik verilir — natural açar (person_id, item_id, branch_name)
--  ölçü cədvəlində saxlanılır ki, mənbə ilə əlaqə itməsin.
-- ============================================================================

DROP TABLE IF EXISTS fact_event;
DROP TABLE IF EXISTS dim_person;
DROP TABLE IF EXISTS dim_item;
DROP TABLE IF EXISTS dim_branch;
DROP TABLE IF EXISTS dim_date;

-- ---------------------------------------------------------------- DIM_DATE
CREATE TABLE dim_date (
    date_key      DATE       PRIMARY KEY,
    year          SMALLINT   NOT NULL CHECK (year BETWEEN 2000 AND 2100),
    quarter       TINYINT    NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month         TINYINT    NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name    VARCHAR    NOT NULL,
    day_of_month  TINYINT    NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_week   TINYINT    NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    day_name      VARCHAR    NOT NULL,
    is_weekend    BOOLEAN    NOT NULL,
    year_month    VARCHAR    NOT NULL CHECK (length(year_month) = 7)
);

-- ---------------------------------------------------------------- DIM_BRANCH
CREATE TABLE dim_branch (
    branch_sk     INTEGER    PRIMARY KEY,
    branch_name   VARCHAR    NOT NULL UNIQUE,
    city          VARCHAR    NOT NULL
);

-- ------------------------------------------------------------- DIM_PERSON (SCD 2)
-- Hər şəxsin hər versiyası ayrı sətirdir; cari versiya: is_current = TRUE,
-- valid_to IS NULL.  valid_from/valid_to KƏSİŞMƏZ interval təşkil edir.
CREATE TABLE dim_person (
    person_sk     BIGINT     PRIMARY KEY,
    person_id     INTEGER    NOT NULL,
    name          VARCHAR    NOT NULL,
    branch_sk     INTEGER    NOT NULL REFERENCES dim_branch(branch_sk),
    plan          VARCHAR    NOT NULL CHECK (plan IN ('standart', 'premium')),
    valid_from    DATE       NOT NULL,
    valid_to      DATE,
    is_current    BOOLEAN    NOT NULL,
    CONSTRAINT uq_person_version UNIQUE (person_id, valid_from),
    CONSTRAINT ck_person_interval CHECK (valid_to IS NULL OR valid_to >= valid_from),
    CONSTRAINT ck_person_current  CHECK ((is_current AND valid_to IS NULL)
                                      OR (NOT is_current AND valid_to IS NOT NULL))
);

-- ---------------------------------------------------------------- DIM_ITEM (SCD 1)
CREATE TABLE dim_item (
    item_sk       INTEGER    PRIMARY KEY,
    item_id       INTEGER    NOT NULL UNIQUE,
    title         VARCHAR    NOT NULL,
    category      VARCHAR    NOT NULL CHECK (category IN ('A', 'B', 'C', 'D')),
    price         DECIMAL(10, 2) NOT NULL CHECK (price > 0)
);

-- ---------------------------------------------------------------- FACT_EVENT
CREATE TABLE fact_event (
    event_id      INTEGER    PRIMARY KEY,
    date_key      DATE       NOT NULL REFERENCES dim_date(date_key),
    person_sk     BIGINT     NOT NULL REFERENCES dim_person(person_sk),
    item_sk       INTEGER    NOT NULL REFERENCES dim_item(item_sk),
    branch_sk     INTEGER    NOT NULL REFERENCES dim_branch(branch_sk),
    quantity      SMALLINT   NOT NULL CHECK (quantity BETWEEN 1 AND 20),
    unit_price    DECIMAL(10, 2) NOT NULL CHECK (unit_price > 0),
    revenue       DECIMAL(12, 2) NOT NULL CHECK (revenue >= 0)
);
