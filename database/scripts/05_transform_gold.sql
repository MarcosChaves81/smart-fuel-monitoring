-- US-11: reconstruccion Gold por lote (referencia para revisar en equipo).
-- Requiere US-08, US-09 y US-10 integradas. Ejecutar como propietario.
\set ON_ERROR_STOP on
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL TIME ZONE 'America/Argentina/Cordoba';

-- Impedir escrituras concurrentes en Silver mientras se toma la foto.
LOCK TABLE public.locations, public.tanks, public.sensors,
    public.measurements, public.refueling_events,
    public.quality_incidents IN SHARE MODE;

-- Si Silver incumple el contrato, cancelar en vez de ocultar filas.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.measurements m
        JOIN public.sensors s USING (sensor_id)
        JOIN public.tanks t USING (tank_id)
        WHERE NOT isfinite(m.measured_at)
           OR m.level_liters::text IN ('NaN','Infinity','-Infinity')
           OR m.level_liters NOT BETWEEN 0 AND t.capacity_liters
    ) OR EXISTS (
        SELECT 1 FROM public.refueling_events r
        WHERE NOT isfinite(r.refueled_at)
           OR r.liters_added::text IN ('NaN','Infinity','-Infinity')
           OR r.liters_added <= 0
    ) OR EXISTS (
        SELECT 1 FROM public.measurements m
        JOIN public.sensors s USING (sensor_id)
        GROUP BY s.tank_id, m.measured_at HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'Silver incumple el contrato de US-11';
    END IF;
END $$;

-- Recargar las cuatro tablas juntas; sin CASCADE ni tocar public.
TRUNCATE analytics.fact_measurements, analytics.fact_refueling,
         analytics.dim_tank, analytics.dim_date;

-- Dimension: una fila por tanque, con contexto de su estacion.
INSERT INTO analytics.dim_tank
    (tank_id, tank_code, capacity_liters, location_id,
     location_name, latitude, longitude)
SELECT t.tank_id, t.tank_code, t.capacity_liters, l.location_id,
       l.name, l.latitude, l.longitude
FROM public.tanks t JOIN public.locations l USING (location_id);

-- Dimension: calendario local de todos los dias del rango de eventos.
WITH fechas AS (
    SELECT (measured_at AT TIME ZONE 'America/Argentina/Cordoba')::date AS d
    FROM public.measurements
    UNION ALL
    SELECT (refueled_at AT TIME ZONE 'America/Argentina/Cordoba')::date
    FROM public.refueling_events
), rango AS (
    SELECT MIN(d) AS inicio, MAX(d) AS fin FROM fechas
)
INSERT INTO analytics.dim_date (date_key, year, month, day, day_of_week)
SELECT d::date, EXTRACT(YEAR FROM d)::int, EXTRACT(MONTH FROM d)::int,
       EXTRACT(DAY FROM d)::int, EXTRACT(DOW FROM d)::int
FROM rango CROSS JOIN LATERAL
    generate_series(inicio::timestamp, fin::timestamp, interval '1 day') AS g(d);

-- Hecho: una fila por reposicion aceptada; no duplicarla en mediciones.
INSERT INTO analytics.fact_refueling
    (refueling_id, tank_id, date_key, refueled_at, liters_added)
SELECT refueling_id, tank_id,
       (refueled_at AT TIME ZONE 'America/Argentina/Cordoba')::date,
       refueled_at, liters_added
FROM public.refueling_events;

-- Hecho: una fila por medicion; LAG mira la anterior del mismo tanque.
WITH lecturas AS (
    SELECT m.measurement_id, s.tank_id, m.measured_at, m.level_liters,
           t.capacity_liters,
           LAG(m.measured_at) OVER w AS anterior_at,
           LAG(m.level_liters) OVER w AS anterior_litros
    FROM public.measurements m
    JOIN public.sensors s USING (sensor_id)
    JOIN public.tanks t USING (tank_id)
    WINDOW w AS (PARTITION BY s.tank_id ORDER BY m.measured_at)
), intervalos AS (
    SELECT l.*, r.repuesto, r.cantidad,
           l.anterior_litros + r.repuesto - l.level_liters AS balance,
           -- Una lectura aceptada puede quedar cuestionada por conflicto tardio.
           EXISTS (
               SELECT 1 FROM public.quality_incidents i
               WHERE i.tank_id = l.tank_id AND i.event_type = 'medicion'
                 AND i.event_at = l.measured_at
                 AND i.reason IN ('Q02_CONFLICTO','Q02_CONFLICTO_SILVER')
           ) AS conflicto_actual,
           -- Incidencias atribuibles al tanque y al intervalo.
           EXISTS (
               SELECT 1 FROM public.quality_incidents i
               WHERE i.tank_id = l.tank_id
                 AND (i.event_at IS NULL OR (
                     i.event_at <= l.measured_at AND (
                       (i.event_type = 'medicion' AND i.event_at >= l.anterior_at)
                       OR (i.event_type = 'reposicion' AND i.event_at > l.anterior_at)
                     )
                 ))
           ) AS incidencia
    FROM lecturas l
    CROSS JOIN LATERAL (
        SELECT COALESCE(SUM(f.liters_added), 0) AS repuesto,
               COUNT(*) AS cantidad
        FROM analytics.fact_refueling f
        WHERE f.tank_id = l.tank_id
          AND f.refueled_at > l.anterior_at
          AND f.refueled_at <= l.measured_at
    ) r
), clasificados AS (
    SELECT *, CASE
        WHEN conflicto_actual THEN 'READING_CONFLICT'
        WHEN anterior_at IS NULL THEN 'FIRST_READING'
        WHEN incidencia THEN 'QUALITY_INCIDENT'
        WHEN measured_at - anterior_at > interval '6 hours' THEN 'GAP'
        WHEN balance < 0 THEN 'NEGATIVE_BALANCE'
        ELSE 'OK'
    END AS flag
    FROM intervalos
)
INSERT INTO analytics.fact_measurements
    (measurement_id, tank_id, date_key, measured_at, level_liters,
     level_pct, delta_liters, estimated_consumption_liters,
     refill_detected, quality_flag)
SELECT measurement_id, tank_id,
       (measured_at AT TIME ZONE 'America/Argentina/Cordoba')::date,
       measured_at, level_liters,
       ROUND(100 * level_liters / capacity_liters, 2),
       CASE WHEN flag IN ('OK','NEGATIVE_BALANCE')
            THEN level_liters - anterior_litros END,
       CASE WHEN flag = 'OK' THEN balance END,
       CASE WHEN flag = 'OK' THEN cantidad > 0 END,
       flag
FROM clasificados;

-- COMMIT publica una foto completa; cualquier error anterior cancela la carga.
COMMIT;
