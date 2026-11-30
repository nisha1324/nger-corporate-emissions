-- The largest direct (scope 1) emitters in the latest year, with their share of all published scope 1.
WITH c AS (
    SELECT name, id_number, scope1_t, scope2_t, energy_gj
    FROM filings
    WHERE "table" = 'corp' AND year = getvariable('latest_year') AND scope1_t IS NOT NULL
),
ranked AS (
    SELECT *,
           row_number() OVER (ORDER BY scope1_t DESC, name) AS rank,
           100 * scope1_t / sum(scope1_t) OVER ()            AS share_pct,
           100 * sum(scope1_t) OVER (ORDER BY scope1_t DESC, name ROWS UNBOUNDED PRECEDING)
               / sum(scope1_t) OVER ()                       AS cumulative_pct
    FROM c
)
SELECT rank, name,
       round(scope1_t / 1e6, 2)  AS scope1_mt,
       round(scope2_t / 1e6, 2)  AS scope2_mt,
       round(energy_gj / 1e6, 1) AS net_energy_pj,
       round(share_pct, 1)       AS share_pct,
       round(cumulative_pct, 1)  AS cumulative_pct
FROM ranked
WHERE rank <= getvariable('top_n')
ORDER BY rank;
