-- (e) Filial üzrə gəlir: SCD 2 (hadisə anındaki filial) vs SCD 1 (cari filial)
--
--     SCD 2: fact_event → dim_person VERSİYASI (person_sk). Hər bilet, satıldığı
--            ANDA şəxsin hansı filialda olduğuna görə sayılır → tarixi həqiqət.
--     SCD 1: fact_event → versiya → cari versiya (is_current) → indiki filial.
--            Bütün keçmiş hadisələr şəxsin BUGÜNKÜ filialına yazılır.
--     Fərq: şəxsin filialı dəyişibsə, keçmiş gəlir "köhnə" filialdan "yeni"
--     filiala köçür — yəni SCD 1 keçmişi yenidən yazır (retroactive rewrite).
WITH scd2_branch AS (
    SELECT
        b.branch_name,
        ROUND(SUM(f.revenue), 2) AS revenue_scd2,
        COUNT(*)                 AS events_scd2
    FROM fact_event AS f
    INNER JOIN dim_person AS v ON f.person_sk  = v.person_sk     -- hadisə anındaki versiya
    INNER JOIN dim_branch AS b ON v.branch_sk  = b.branch_sk
    GROUP BY b.branch_name
),

scd1_branch AS (
    SELECT
        cur.branch_name,
        ROUND(SUM(f.revenue), 2) AS revenue_scd1,
        COUNT(*)                 AS events_scd1
    FROM fact_event AS f
    INNER JOIN dim_person AS v   ON f.person_sk = v.person_sk
    INNER JOIN dim_person AS c   ON v.person_id = c.person_id AND c.is_current
    INNER JOIN dim_branch AS cur ON c.branch_sk = cur.branch_sk
    GROUP BY cur.branch_name
)

SELECT
    COALESCE(s2.branch_name, s1.branch_name)                       AS branch_name,
    COALESCE(s2.revenue_scd2, 0)                                   AS revenue_scd2,
    COALESCE(s1.revenue_scd1, 0)                                   AS revenue_scd1,
    ROUND(COALESCE(s1.revenue_scd1, 0) - COALESCE(s2.revenue_scd2, 0), 2)
        AS diff_scd1_minus_scd2,
    COALESCE(s2.events_scd2, 0)                                    AS events_scd2,
    COALESCE(s1.events_scd1, 0)                                    AS events_scd1
FROM scd2_branch AS s2
FULL OUTER JOIN scd1_branch AS s1 ON s2.branch_name = s1.branch_name
ORDER BY branch_name;
