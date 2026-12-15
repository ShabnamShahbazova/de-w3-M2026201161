-- (a) Filial üzrə aylıq hadisə sayı və gəlir — CTE ilə
--     "hadisə" = bilet satışı (fact_event), "gəlir" = revenue (AZN)
--     Əlavə: hər ayın ümumi gəlirində filialın payı (pəncərə funksiyası)
WITH monthly AS (
    SELECT
        b.branch_name,
        d.year_month,
        COUNT(*)                 AS events,
        SUM(f.quantity)          AS tickets,
        ROUND(SUM(f.revenue), 2) AS revenue
    FROM fact_event  AS f
    INNER JOIN dim_date    AS d ON f.date_key  = d.date_key
    INNER JOIN dim_branch  AS b ON f.branch_sk = b.branch_sk
    GROUP BY b.branch_name, d.year_month
)

SELECT
    branch_name,
    year_month,
    events,
    tickets,
    revenue,
    ROUND(100.0 * revenue / SUM(revenue) OVER (PARTITION BY year_month), 2)
        AS pct_of_month
FROM monthly
ORDER BY year_month, branch_name;
