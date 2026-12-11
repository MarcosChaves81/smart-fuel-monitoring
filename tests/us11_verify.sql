-- Verificacion de Gold: solo lectura, util para demo e historico.
\set ON_ERROR_STOP on
-- Deben coincidir las cantidades de origen y destino.
SELECT 'tanques' AS objeto,
       (SELECT COUNT(*) FROM public.tanks) AS silver,
       (SELECT COUNT(*) FROM analytics.dim_tank) AS gold
UNION ALL SELECT 'mediciones',
       (SELECT COUNT(*) FROM public.measurements),
       (SELECT COUNT(*) FROM analytics.fact_measurements)
UNION ALL SELECT 'reposiciones',
       (SELECT COUNT(*) FROM public.refueling_events),
       (SELECT COUNT(*) FROM analytics.fact_refueling);
SELECT COUNT(*) AS dias FROM analytics.dim_date;
-- Distribucion de indicadores y consumo utilizable.
SELECT quality_flag, COUNT(*) AS filas,
       SUM(estimated_consumption_liters) AS consumo_litros
FROM analytics.fact_measurements GROUP BY quality_flag ORDER BY quality_flag;
-- Los dos controles deben dar 0.
SELECT COUNT(*) AS metricas_invalidas
FROM analytics.fact_measurements
WHERE level_pct IS NULL OR level_pct NOT BETWEEN 0 AND 100
   OR quality_flag IS NULL
   OR (quality_flag = 'OK' AND estimated_consumption_liters IS NULL)
   OR (quality_flag <> 'OK' AND estimated_consumption_liters IS NOT NULL);
SELECT COUNT(*) AS fechas_incorrectas
FROM analytics.fact_measurements
WHERE date_key <> (measured_at AT TIME ZONE 'America/Argentina/Cordoba')::date;
-- Incidencias sin tanque o fecha: requieren advertencia, no imputacion.
SELECT COUNT(*) AS incidencias_sin_atribucion
FROM public.quality_incidents WHERE tank_id IS NULL OR event_at IS NULL;
-- Muestra pequena de las metricas (9 filas en la demo).
SELECT tank_id, measured_at AT TIME ZONE 'America/Argentina/Cordoba' AS hora_local,
       date_key, level_liters, level_pct, delta_liters,
       estimated_consumption_liters, refill_detected, quality_flag
FROM analytics.fact_measurements ORDER BY tank_id, measured_at LIMIT 12;
