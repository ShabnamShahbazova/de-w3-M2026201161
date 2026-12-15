-- dim_date cədvəlini bir INSERT … SELECT ilə doldurur (generate_series).
-- Parametrlər: :start, :end  (data aralığına görə verilir)
INSERT INTO dim_date
SELECT
    CAST(d AS DATE)                                    AS date_key,
    CAST(EXTRACT(YEAR    FROM d) AS SMALLINT)          AS year,
    CAST(EXTRACT(QUARTER FROM d) AS TINYINT)           AS quarter,
    CAST(EXTRACT(MONTH   FROM d) AS TINYINT)           AS month,
    CASE EXTRACT(MONTH FROM d)
        WHEN 1  THEN 'yanvar'   WHEN 2  THEN 'fevral'  WHEN 3  THEN 'mart'
        WHEN 4  THEN 'aprel'    WHEN 5  THEN 'may'     WHEN 6  THEN 'iyun'
        WHEN 7  THEN 'iyul'     WHEN 8  THEN 'avqust'  WHEN 9  THEN 'sentyabr'
        WHEN 10 THEN 'oktyabr'  WHEN 11 THEN 'noyabr'  WHEN 12 THEN 'dekabr'
    END                                                AS month_name,
    CAST(EXTRACT(DAY     FROM d) AS TINYINT)           AS day_of_month,
    CAST(EXTRACT(ISODOW  FROM d) AS TINYINT)           AS day_of_week,
    CASE EXTRACT(ISODOW FROM d)
        WHEN 1 THEN 'bazar ertəsi'  WHEN 2 THEN 'çərşənbə axşamı'
        WHEN 3 THEN 'çərşənbə'      WHEN 4 THEN 'cümə axşamı'
        WHEN 5 THEN 'cümə'          WHEN 6 THEN 'şənbə'
        WHEN 7 THEN 'bazar'
    END                                                AS day_name,
    CAST(EXTRACT(ISODOW FROM d) IN (6, 7) AS BOOLEAN)  AS is_weekend,
    STRFTIME(d, '%Y-%m')                               AS year_month
FROM GENERATE_SERIES(CAST(:start AS DATE), CAST(:end AS DATE), INTERVAL 1 DAY) AS t(d);
