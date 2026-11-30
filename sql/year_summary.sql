-- One row per reporting year: how many corporations and RTC holders are published, and their totals.
-- Emissions in million tonnes CO2-e (Mt), energy in petajoules (PJ).
SELECT
    year,
    count(*) FILTER (WHERE "table" = 'corp')                      AS corporations,
    count(*) FILTER (WHERE "table" = 'rtc')                       AS rtc_holders,
    sum(scope1_t) FILTER (WHERE "table" = 'corp') / 1e6           AS corp_scope1_mt,
    sum(scope2_t) FILTER (WHERE "table" = 'corp') / 1e6           AS corp_scope2_mt,
    coalesce(sum(scope1_t) FILTER (WHERE "table" = 'rtc'), 0) / 1e6 AS rtc_scope1_mt,
    coalesce(sum(scope2_t) FILTER (WHERE "table" = 'rtc'), 0) / 1e6 AS rtc_scope2_mt,
    sum(energy_gj) FILTER (WHERE "table" = 'corp') / 1e6          AS corp_energy_pj,
    min(energy_measure) FILTER (WHERE "table" = 'corp')           AS energy_measure
FROM filings
GROUP BY year
ORDER BY year;
