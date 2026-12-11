-- US-20: Detección de anomalías operativas (solo lectura sobre analytics)
-- Genera alertas de NIVEL_CRITICO (estado actual) y CAIDA_BRUSCA (histórico OK sin reposición).
-- No modifica tablas ni infiere causas operativas.

WITH ultima_lectura AS (
    SELECT DISTINCT ON (tank_id)
        tank_id,
        measured_at,
        level_pct
    FROM analytics.fact_measurements
    WHERE quality_flag IS DISTINCT FROM 'READING_CONFLICT'
    ORDER BY tank_id, measured_at DESC
)
SELECT
    t.location_name AS estacion,
    t.tank_code AS tanque,
    u.measured_at AS fecha,
    'NIVEL_CRITICO'::text AS alerta,
    u.level_pct AS valor_pct
FROM ultima_lectura u
JOIN analytics.dim_tank t USING (tank_id)
WHERE u.level_pct < 20

UNION ALL

SELECT
    t.location_name AS estacion,
    t.tank_code AS tanque,
    m.measured_at AS fecha,
    'CAIDA_BRUSCA'::text AS alerta,
    ROUND(-100.0 * m.delta_liters / t.capacity_liters, 2) AS valor_pct
FROM analytics.fact_measurements m
JOIN analytics.dim_tank t USING (tank_id)
WHERE m.quality_flag = 'OK'
  AND m.refill_detected IS FALSE
  AND (-100.0 * m.delta_liters / t.capacity_liters) >= 20

ORDER BY fecha DESC, tanque;
