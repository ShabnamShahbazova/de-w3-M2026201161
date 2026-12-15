-- (b) Hər ayın top-3 filmi (gəlirə görə)
--
--     NİYƏ DENSE_RANK, RANK YOX:
--     RANK eyni gəlirli filmlərə eyni rəqəmi verir, amma növbəti rəqəmi ATLAYIR
--     (1, 1, 3 …). Belə olduqda "top-3" sorğusu bəzi hallarda 3 yox, 2 sətir
--     qaytarır — çünki ikinci yer iki film tərəfindən tutulub və 3-cü yer boş
--     qalır. DENSE_RANK (1, 1, 2 …) isə "ən yaxşı 3 FƏRQLİ gəlir səviyyəsi"
--     deməkdir və həmişə ən azı 3 sətir qaytarır. Bu hesabat üçün düzgün
--     interpretasiya budur: biz "3 film" yox, "ilk 3 yer" istəyirik.
WITH item_month AS (
    SELECT
        d.year_month,
        i.item_id,
        i.title,
        SUM(f.quantity)          AS tickets,
        ROUND(SUM(f.revenue), 2) AS revenue
    FROM fact_event AS f
    INNER JOIN dim_date   AS d ON f.date_key = d.date_key
    INNER JOIN dim_item   AS i ON f.item_sk  = i.item_sk
    GROUP BY d.year_month, i.item_id, i.title
),

ranked AS (
    SELECT
        year_month,
        item_id,
        title,
        tickets,
        revenue,
        DENSE_RANK() OVER (PARTITION BY year_month ORDER BY revenue DESC) AS place
    FROM item_month
)

SELECT
    year_month,
    place,
    item_id,
    title,
    tickets,
    revenue
FROM ranked
WHERE place <= 3
ORDER BY year_month, place, item_id;
