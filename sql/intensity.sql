-- Scope 1 per unit of net energy consumed, all corporations, from the first year the energy
-- column means net energy (getvariable('first_net_year')). kt CO2-e per PJ (= t per TJ).
SELECT
    year,
    sum(scope1_t) / 1e6                         AS scope1_mt,
    sum(energy_gj) / 1e6                        AS net_energy_pj,
    1e3 * sum(scope1_t) / sum(energy_gj)        AS scope1_kt_per_pj
FROM entity_years
WHERE year >= getvariable('first_net_year')
GROUP BY year
ORDER BY year;
