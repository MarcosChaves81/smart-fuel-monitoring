-- US-20: Detección de anomalías operativas (solo lectura sobre analytics)
-- Combina reglas deterministas (NIVEL_CRITICO, CAIDA_BRUSCA) y perfilado estadístico
-- individualizado por tanque (DESVIO_ESTADISTICO: Z-score >= 3.0 sobre intervalos OK).

WITH ultima_lectura AS (
    SELECT DISTINCT ON (tank_id)
        tank_id,
        measured_at,
        level_pct
    FROM analytics.fact_measurements
    WHERE quality_flag IS DISTINCT FROM 'READING_CONFLICT'
    ORDER BY tank_id, measured_at DESC
),
estadisticas_tanque AS (
    SELECT
        t.location_name AS estacion,
        t.tank_code AS tanque,
        m.measured_at AS fecha,
        m.quality_flag,
        m.refill_detected,
        (-100.0 * m.delta_liters / t.capacity_liters) AS caida_pp,
        AVG(-100.0 * m.delta_liters / t.capacity_liters) FILTER (
            WHERE m.quality_flag = 'OK' AND m.refill_detected IS FALSE
        ) OVER (PARTITION BY m.tank_id) AS media_pp,
        STDDEV_SAMP(-100.0 * m.delta_liters / t.capacity_liters) FILTER (
            WHERE m.quality_flag = 'OK' AND m.refill_detected IS FALSE
        ) OVER (PARTITION BY m.tank_id) AS desvio_pp,
        COUNT(*) FILTER (
            WHERE m.quality_flag = 'OK' AND m.refill_detected IS FALSE
        ) OVER (PARTITION BY m.tank_id) AS muestras_ok
    FROM analytics.fact_measurements m
    JOIN analytics.dim_tank t USING (tank_id)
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
    estacion,
    tanque,
    fecha,
    'CAIDA_BRUSCA'::text AS alerta,
    ROUND(caida_pp, 2) AS valor_pct
FROM estadisticas_tanque
WHERE quality_flag = 'OK'
  AND refill_detected IS FALSE
  AND caida_pp >= 20

UNION ALL

SELECT
    estacion,
    tanque,
    fecha,
    'DESVIO_ESTADISTICO'::text AS alerta,
    ROUND(caida_pp, 2) AS valor_pct
FROM estadisticas_tanque
WHERE quality_flag = 'OK'
  AND refill_detected IS FALSE
  AND muestras_ok >= 30
  AND desvio_pp > 0
  AND ((caida_pp - media_pp) / desvio_pp) >= 3.0

ORDER BY fecha DESC, tanque, alerta;
