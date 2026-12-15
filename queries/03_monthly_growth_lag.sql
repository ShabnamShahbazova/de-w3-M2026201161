-- (c) Filial üzrə aylıq artım faizi — LAG
--     İlk ay üçün əvvəlki dəyər yoxdur → growth_pct NULL olur (0 yazmırıq:
--     0 "dəyişməyib" deməkdir, NULL isə "müqayisə üçün baza yoxdur").
WITH monthly AS (
    SELECT
        b.branch_name,
        d.year_month,
        ROUND(SUM(f.revenue), 2) AS revenue
    FROM fact_event AS f
    INNER JOIN dim_date   AS d ON f.date_key  = d.date_key
    INNER JOIN dim_branch AS b ON f.branch_sk = b.branch_sk
    GROUP BY b.branch_name, d.year_month
),

with_prev AS (
    SELECT
        branch_name,
        year_month,
        revenue,
        LAG(revenue) OVER (PARTITION BY branch_name ORDER BY year_month) AS prev_revenue
    FROM monthly
)

SELECT
    branch_name,
    year_month,
    revenue,
    prev_revenue,
    ROUND(revenue - prev_revenue, 2)                                  AS delta,
    ROUND(100.0 * (revenue - prev_revenue) / prev_revenue, 2)         AS growth_pct
FROM with_prev
ORDER BY branch_name, year_month;
