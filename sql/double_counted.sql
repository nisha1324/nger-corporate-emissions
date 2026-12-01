-- Every station-year reported in full by more than one corporation (see station_double_counts),
-- largest double count first within each year.
SELECT
    year,
    facility,
    scope1_t / 1e6               AS scope1_mt,
    reporters,
    reporters_in_table,
    reporter_names,
    reporters_not_in_table,
    double_counted_t / 1e6       AS double_counted_mt
FROM station_double_counts
ORDER BY year, double_counted_t DESC, facility;
