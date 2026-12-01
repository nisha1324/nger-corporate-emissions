-- The parsed tables against the scheme totals the CER states in its 2024-25 data insights (as at 1 April 2026).
-- Facility counts are distinct facilities (a facility that changed hands during the year has two rows).
WITH s AS (
    SELECT
        year,
        count(DISTINCT facility_key)::DOUBLE                                     AS covered_facilities,
        sum(covered_t) / 1e6                                                     AS covered_emissions,
        sum(net_t) / 1e6                                                         AS net_emissions,
        sum(baseline_t) / 1e6                                                    AS baselines,
        count(DISTINCT facility_key) FILTER (WHERE gap_t > 0)::DOUBLE            AS facilities_above_baseline,
        sum(shortfall_t) / 1e6                                                   AS total_excess,
        sum(accus_t) / 1e6                                                       AS accus_surrendered,
        sum(smcs_surrendered_t) / 1e6                                            AS smcs_surrendered,
        sum(units_surrendered_t) / 1e6                                           AS units_surrendered,
        count(DISTINCT facility_key) FILTER (WHERE units_surrendered_t > 0)::DOUBLE AS facilities_surrendering,
        sum(smcs_issued_t) / 1e6                                                 AS smcs_issued
    FROM safeguard_facilities
    WHERE in_scheme
    GROUP BY year
),
long AS (
    UNPIVOT s ON COLUMNS(* EXCLUDE (year)) INTO NAME metric VALUE table_value
)
SELECT
    h.year,
    h.metric,
    h.unit,
    h.value                                                                       AS cer_stated,
    round(l.table_value, CASE WHEN h.unit = 'facilities' THEN 0 ELSE 2 END)       AS this_table,
    round(l.table_value - h.value, CASE WHEN h.unit = 'facilities' THEN 0 ELSE 2 END) AS difference,
    -- the CER rounds to one decimal place, so a difference within 0.05 is a match
    CASE WHEN h.unit = 'facilities' THEN l.table_value = h.value
         ELSE abs(l.table_value - h.value) <= 0.05 END                            AS matches
FROM safeguard_headlines h
JOIN long l USING (year, metric)
ORDER BY h.year, h.metric;
