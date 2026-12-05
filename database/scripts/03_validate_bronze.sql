\set ON_ERROR_STOP on
\encoding UTF8

BEGIN;

-- BLOQUE A: Maestros temporales
CREATE TEMP TABLE st_tanks (
  tank_id integer PRIMARY KEY,
  tank_code text,
  capacity_liters numeric NOT NULL CHECK (capacity_liters > 0 AND capacity_liters < 'Infinity'::numeric),
  location_id integer
) ON COMMIT DROP;

CREATE TEMP TABLE st_sensors (
  sensor_id integer PRIMARY KEY,
  tank_id integer NOT NULL REFERENCES st_tanks(tank_id),
  sensor_code text,
  sensor_type text,
  status text
) ON COMMIT DROP;

\copy st_tanks FROM '/tmp/us10/in/tanks.csv' CSV HEADER
\copy st_sensors FROM '/tmp/us10/in/sensors.csv' CSV HEADER

-- BLOQUE B: Eventos temporales
CREATE TEMP TABLE st_m (
  fila bigserial PRIMARY KEY,
  sensor_id integer,
  measured_at timestamp,
  level_liters numeric
) ON COMMIT DROP;

CREATE TEMP TABLE st_r (
  fila bigserial PRIMARY KEY,
  tank_id integer,
  refueled_at timestamp,
  liters_added numeric
) ON COMMIT DROP;

\copy st_m(sensor_id, measured_at, level_liters) FROM '/tmp/us10/in/measurements.csv' CSV HEADER
\copy st_r(tank_id, refueled_at, liters_added) FROM '/tmp/us10/in/refueling_events.csv' CSV HEADER

-- BLOQUE C: Clasificar mediciones
CREATE TEMP TABLE base_m ON COMMIT DROP AS
SELECT
  x.*,
  CASE
    WHEN x.sensor_id IS NULL OR x.measured_at IS NULL OR x.level_liters IS NULL THEN 'Q01_NULO'
    WHEN NOT isfinite(x.measured_at) OR x.level_liters::text IN ('NaN', 'Infinity', '-Infinity') THEN 'Q05_NO_FINITO'
    WHEN t.tank_id IS NULL THEN 'Q06_SIN_REFERENCIA'
    WHEN x.level_liters < 0 THEN 'Q03_NEGATIVO'
    WHEN x.level_liters > t.capacity_liters THEN 'Q04_CAPACIDAD'
    ELSE NULL
  END AS motivo
FROM st_m x
LEFT JOIN st_sensors s ON s.sensor_id = x.sensor_id
LEFT JOIN st_tanks t ON t.tank_id = s.tank_id;

CREATE TEMP TABLE dup_m ON COMMIT DROP AS
SELECT
  sensor_id,
  measured_at,
  MIN(fila) AS primera,
  MIN(level_liters) AS menor,
  MAX(level_liters) AS mayor
FROM base_m
WHERE motivo IS NULL
GROUP BY sensor_id, measured_at;

CREATE TEMP TABLE resultado_m ON COMMIT DROP AS
SELECT
  b.fila,
  b.sensor_id,
  b.measured_at,
  b.level_liters,
  CASE
    WHEN b.motivo IS NOT NULL THEN b.motivo
    WHEN d.menor <> d.mayor THEN 'Q02_CONFLICTO'
    WHEN b.fila <> d.primera THEN 'Q02_REPETIDO'
    ELSE 'ACEPTADO'
  END AS estado
FROM base_m b
LEFT JOIN dup_m d USING (sensor_id, measured_at);

-- BLOQUE D: Clasificar reposiciones
CREATE TEMP TABLE base_r ON COMMIT DROP AS
SELECT
  x.*,
  CASE
    WHEN x.tank_id IS NULL OR x.refueled_at IS NULL OR x.liters_added IS NULL THEN 'Q01_NULO'
    WHEN NOT isfinite(x.refueled_at) OR x.liters_added::text IN ('NaN', 'Infinity', '-Infinity') THEN 'Q05_NO_FINITO'
    WHEN t.tank_id IS NULL THEN 'Q06_SIN_REFERENCIA'
    WHEN x.liters_added <= 0 THEN 'R01_REPOSICION_INVALIDA'
    ELSE NULL
  END AS motivo
FROM st_r x
LEFT JOIN st_tanks t ON t.tank_id = x.tank_id;

CREATE TEMP TABLE dup_r ON COMMIT DROP AS
SELECT
  tank_id,
  refueled_at,
  MIN(fila) AS primera,
  MIN(liters_added) AS menor,
  MAX(liters_added) AS mayor
FROM base_r
WHERE motivo IS NULL
GROUP BY tank_id, refueled_at;

CREATE TEMP TABLE resultado_r ON COMMIT DROP AS
SELECT
  b.fila,
  b.tank_id,
  b.refueled_at,
  b.liters_added,
  CASE
    WHEN b.motivo IS NOT NULL THEN b.motivo
    WHEN d.menor <> d.mayor THEN 'Q02_CONFLICTO'
    WHEN b.fila <> d.primera THEN 'Q02_REPETIDO'
    ELSE 'ACEPTADO'
  END AS estado
FROM base_r b
LEFT JOIN dup_r d USING (tank_id, refueled_at);

-- BLOQUE E: Exportar y contar
\copy (SELECT sensor_id, measured_at, level_liters FROM resultado_m WHERE estado = 'ACEPTADO' ORDER BY fila) TO '/tmp/us10/out/measurements.csv' CSV HEADER
\copy (SELECT tank_id, refueled_at, liters_added FROM resultado_r WHERE estado = 'ACEPTADO' ORDER BY fila) TO '/tmp/us10/out/refueling_events.csv' CSV HEADER
\copy (SELECT * FROM resultado_m WHERE estado <> 'ACEPTADO' ORDER BY fila) TO '/tmp/us10/out/rechazos_mediciones.csv' CSV HEADER
\copy (SELECT * FROM resultado_r WHERE estado <> 'ACEPTADO' ORDER BY fila) TO '/tmp/us10/out/rechazos_reposiciones.csv' CSV HEADER

SELECT 'mediciones' AS archivo, estado, COUNT(*) AS filas
FROM resultado_m
GROUP BY estado
UNION ALL
SELECT 'reposiciones' AS archivo, estado, COUNT(*) AS filas
FROM resultado_r
GROUP BY estado
ORDER BY archivo, estado;

SELECT
  (SELECT COUNT(*) FROM st_m) AS entrada_m,
  (SELECT COUNT(*) FROM resultado_m) AS salida_m,
  (SELECT COUNT(*) FROM st_r) AS entrada_r,
  (SELECT COUNT(*) FROM resultado_r) AS salida_r;

COMMIT;
