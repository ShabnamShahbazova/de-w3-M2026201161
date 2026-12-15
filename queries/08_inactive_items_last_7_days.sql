-- (d) əlavə — anti-join-un BOŞ OLMAYAN nümunəsi
--
--     `04_unused_items_antijoin.sql` 0 sətir qaytarır: 300 filmin hamısı
--     11 ay ərzində ən azı bir dəfə satılıb (25 000 bilet). Sorğunun düzgün
--     işlədiyini göstərmək üçün eyni anti-join məntiqini daha dar şərtlə
--     təkrar edirik: son 7 gündə satılmayan ("rəfdən düşmüş") filmlər.
--     Bu pəncərədə 50 film var.
WITH last_day AS (
    SELECT MAX(date_key) AS d
    FROM fact_event
)

SELECT
    i.item_id,
    i.title,
    i.category,
    i.price
FROM dim_item AS i
CROSS JOIN last_day AS l
WHERE
    NOT EXISTS (
        SELECT 1
        FROM fact_event AS f
        WHERE
            f.item_sk = i.item_sk
            AND f.date_key > l.d - INTERVAL 7 DAY
    )
ORDER BY i.item_id;
