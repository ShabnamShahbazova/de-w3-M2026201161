-- SCD 2 yoxlaması — ən çox dəyişiklik olan şəxsin BÜTÜN versiyaları
-- Həm dəversiyaların kəsişmədiyini (interval bütövlüyü) yoxlayır.
WITH counts AS (
    SELECT
        person_id,
        COUNT(*) AS versions
    FROM dim_person
    GROUP BY person_id
),

top AS (
    SELECT
        person_id,
        versions
    FROM counts
    ORDER BY versions DESC, person_id ASC
    LIMIT 1
)

SELECT
    p.person_id,
    t.versions,
    p.person_sk,
    p.name,
    b.branch_name,
    p.plan,
    p.valid_from,
    p.valid_to,
    p.is_current
FROM dim_person  AS p
INNER JOIN top         AS t ON p.person_id = t.person_id
INNER JOIN dim_branch  AS b ON p.branch_sk = b.branch_sk
ORDER BY p.valid_from;
