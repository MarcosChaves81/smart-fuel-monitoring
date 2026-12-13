\set ON_ERROR_STOP on
\encoding UTF8

-- 1. Conteo de filas cargadas en Silver (public)
SELECT 'locations' AS tabla, COUNT(*) AS filas FROM public.locations
UNION ALL
SELECT 'tanks' AS tabla, COUNT(*) AS filas FROM public.tanks
UNION ALL
SELECT 'sensors' AS tabla, COUNT(*) AS filas FROM public.sensors
UNION ALL
SELECT 'measurements' AS tabla, COUNT(*) AS filas FROM public.measurements
UNION ALL
SELECT 'refueling_events' AS tabla, COUNT(*) AS filas FROM public.refueling_events
ORDER BY tabla;

-- 2. Auditoria de duplicados, rangos y referencias (todos deben dar 0)
SELECT 'duplicados_measurements' AS control, COUNT(*) AS incidencias
FROM (
  SELECT sensor_id, measured_at
  FROM public.measurements
  GROUP BY sensor_id, measured_at
  HAVING COUNT(*) > 1
) d
UNION ALL
SELECT 'duplicados_refueling_events' AS control, COUNT(*) AS incidencias
FROM (
  SELECT tank_id, refueled_at
  FROM public.refueling_events
  GROUP BY tank_id, refueled_at
  HAVING COUNT(*) > 1
) d
UNION ALL
SELECT 'mediciones_negativas_o_nulas' AS control, COUNT(*) AS incidencias
FROM public.measurements
WHERE sensor_id IS NULL OR measured_at IS NULL OR level_liters IS NULL OR level_liters < 0
UNION ALL
SELECT 'mediciones_sobre_capacidad' AS control, COUNT(*) AS incidencias
FROM public.measurements m
JOIN public.sensors s ON s.sensor_id = m.sensor_id
JOIN public.tanks t ON t.tank_id = s.tank_id
WHERE m.level_liters > t.capacity_liters
UNION ALL
SELECT 'reposiciones_invalidas_o_nulas' AS control, COUNT(*) AS incidencias
FROM public.refueling_events
WHERE tank_id IS NULL OR refueled_at IS NULL OR liters_added IS NULL OR liters_added <= 0
UNION ALL
SELECT 'mediciones_huerfanas' AS control, COUNT(*) AS incidencias
FROM public.measurements m
LEFT JOIN public.sensors s ON s.sensor_id = m.sensor_id
WHERE s.sensor_id IS NULL
UNION ALL
SELECT 'reposiciones_huerfanas' AS control, COUNT(*) AS incidencias
FROM public.refueling_events r
LEFT JOIN public.tanks t ON t.tank_id = r.tank_id
WHERE t.tank_id IS NULL
ORDER BY control;
