BEGIN;

INSERT INTO analytics.dim_tank VALUES
  (1, 'T-001', 10000, 1, 'Estacion demo', NULL, NULL, NULL);

INSERT INTO analytics.dim_date VALUES
  ('2026-01-01', 2026, 1, 1, 1);

INSERT INTO analytics.fact_measurements VALUES
  (1, 1, '2026-01-01', '2026-01-01 00:00:00', 6000, 60, NULL, NULL, NULL, 'FIRST_READING'),
  (2, 1, '2026-01-01', '2026-01-01 06:00:00', 7500, 75, 1500, 500, TRUE, 'OK');

INSERT INTO analytics.fact_refueling VALUES
  (1, 1, '2026-01-01', '2026-01-01 03:00:00', 2000);

SELECT t.location_name, m.measured_at, m.level_pct
FROM analytics.fact_measurements AS m
JOIN analytics.dim_tank AS t ON t.tank_id = m.tank_id
ORDER BY m.measured_at;

DO $$
BEGIN
  BEGIN
    INSERT INTO analytics.fact_refueling VALUES
      (2, 999, '2026-01-01', '2026-01-01 04:00:00', 100);
    RAISE EXCEPTION 'La FK no rechazo el tanque inexistente';
  EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE 'OK: FK rechazada';
  END;

  BEGIN
    UPDATE analytics.fact_measurements
    SET level_pct = 110
    WHERE measurement_id = 1;
    RAISE EXCEPTION 'El CHECK no rechazo 110%%';
  EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: CHECK rechazado';
  END;
END;
$$;

ROLLBACK;

SELECT 'dim_tank' AS tabla, COUNT(*) AS filas FROM analytics.dim_tank
UNION ALL SELECT 'dim_date', COUNT(*) FROM analytics.dim_date
UNION ALL SELECT 'fact_measurements', COUNT(*) FROM analytics.fact_measurements
UNION ALL SELECT 'fact_refueling', COUNT(*) FROM analytics.fact_refueling;
