-- (d) Heç vaxt satılmayan filmlər — anti-join
--     NOT EXISTS seçildi: LEFT JOIN … IS NULL ilə eyni nəticəni verir, amma
--     optimallaşdırıcı üçün niyyət daha aydındır və item_sk NULL ola bilməyəndə
--     (NOT NULL) səhvən "tapılmadı" sayma riski yoxdur.
SELECT
    i.item_id,
    i.title,
    i.category,
    i.price
FROM dim_item AS i
WHERE
    NOT EXISTS (
        SELECT 1
        FROM fact_event AS f
        WHERE f.item_sk = i.item_sk
    )
ORDER BY i.item_id;
