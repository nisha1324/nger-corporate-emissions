-- Latest year: which corporations are mainly direct emitters (scope 1) and which mainly buy
-- electricity (scope 2). Scope 2 is the generators' scope 1 seen from the buyer's side.
WITH c AS (
    SELECT scope1_t, scope2_t,
           CASE WHEN scope2_t = 0 THEN 1
                WHEN scope1_t >= scope2_t THEN 2
                WHEN scope1_t = 0 THEN 4
                ELSE 3 END AS grp
    FROM filings
    WHERE "table" = 'corp' AND year = getvariable('latest_year')
      AND scope1_t IS NOT NULL AND scope2_t IS NOT NULL
)
SELECT
    grp,
    CASE grp WHEN 1 THEN 'Scope 1 only (no scope 2)' WHEN 2 THEN 'Mostly scope 1'
             WHEN 3 THEN 'Mostly scope 2' ELSE 'Scope 2 only (no scope 1)' END AS mix,
    count(*)                                              AS corporations,
    round(sum(scope1_t) / 1e6, 1)                         AS scope1_mt,
    round(100 * sum(scope1_t) / sum(sum(scope1_t)) OVER (), 1) AS scope1_pct,
    round(sum(scope2_t) / 1e6, 1)                         AS scope2_mt,
    round(100 * sum(scope2_t) / sum(sum(scope2_t)) OVER (), 1) AS scope2_pct
FROM c
GROUP BY grp
ORDER BY grp;
