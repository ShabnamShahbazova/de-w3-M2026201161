-- (b) həmin nəticə, lakin DuckDB-nin QUALIFY qısa yolu ilə
--
--     `QUALIFY` pəncərə funksiyasının nəticəsini ALT SORĞU yazmadan filtrələyir:
--     `02_top3_items_per_month.sql`-də `ranked` CTE-si yalnız `place <= 3`
--     filtri üçün lazımdır, QUALIFY ilə o addım yox olur.
--
--     Nəticə `02` ilə EYNİ olmalıdır — `src/qualify_check.py` bunu yoxlayır.
--     `place` sütunu nəticəyə düşmür, ona görə DENSE_RANK ifadəsi iki yerdə
--     təkrarlanır (QUALIFY DuckDB-də həmin `SELECT` siyahısındakı alias-ı
--     görmür).
SELECT
    d.year_month,
    i.item_id,
    i.title,
    SUM(f.quantity)          AS tickets,
    ROUND(SUM(f.revenue), 2) AS revenue,
    DENSE_RANK() OVER (
        PARTITION BY d.year_month
        ORDER BY SUM(f.revenue) DESC
    ) AS place
FROM fact_event AS f
INNER JOIN dim_date   AS d ON f.date_key = d.date_key
INNER JOIN dim_item   AS i ON f.item_sk  = i.item_sk
GROUP BY d.year_month, i.item_id, i.title
QUALIFY
    DENSE_RANK() OVER (
        PARTITION BY d.year_month
        ORDER BY SUM(f.revenue) DESC
    ) <= 3
ORDER BY d.year_month, place, i.item_id;
