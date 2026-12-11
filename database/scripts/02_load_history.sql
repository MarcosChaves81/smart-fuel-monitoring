\set ON_ERROR_STOP on
\encoding UTF8
\cd /tmp/us08

BEGIN;
-- zona horaria IANA correspondiente a Corrientes.
SET LOCAL TIME ZONE 'America/Argentina/Cordoba';

LOCK TABLE public.locations, public.tanks, public.sensors,
        public.measurements, public.refueling_events,
        public.quality_incidents
    IN SHARE ROW EXCLUSIVE MODE;

-- Guardia: solo cargar sobre una base vacía
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM public.locations)
    OR EXISTS (SELECT 1 FROM public.tanks)
    OR EXISTS (SELECT 1 FROM public.sensors)
    OR EXISTS (SELECT 1 FROM public.measurements)
    OR EXISTS (SELECT 1 FROM public.refueling_events)
    OR EXISTS (SELECT 1 FROM public.quality_incidents) THEN
    RAISE EXCEPTION 'La base no está vacía; cancelar carga';
    END IF;
END $$;

-- Carga en orden de dependencias
\copy public.locations(location_id,name,address,latitude,longitude) FROM 'locations.csv' CSV HEADER
\copy public.tanks(tank_id,tank_code,capacity_liters,location_id) FROM 'tanks.csv' CSV HEADER
\copy public.sensors(sensor_id,tank_id,sensor_code,sensor_type,status) FROM 'sensors.csv' CSV HEADER
\copy public.measurements(sensor_id,measured_at,level_liters) FROM 'measurements.csv' CSV HEADER
\copy public.refueling_events(tank_id,refueled_at,liters_added) FROM 'refueling_events.csv' CSV HEADER

-- Tabla temporal para recibir las incidencias de US-10.
CREATE TEMP TABLE st_quality_incidents (
    event_type text,
    source_row bigint,
    source_id integer,
    tank_id integer,
    event_at timestamptz,
    reason text
) ON COMMIT DROP;

-- Cargar las incidencias generadas por el validador.
\copy st_quality_incidents(event_type,source_row,source_id,tank_id,event_at,reason) FROM 'incidencias_gold.csv' CSV HEADER

-- Almacenar las incidencias identificando el lote de origen.
INSERT INTO public.quality_incidents (
    batch_id,
    event_type,
    source_row,
    source_id,
    tank_id,
    event_at,
    reason
)
SELECT
    :'batch_id',
    event_type,
    source_row,
    source_id,
    tank_id,
    event_at,
    reason
FROM st_quality_incidents;


DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM public.measurements
            GROUP BY sensor_id, measured_at HAVING COUNT(*) > 1)
    OR EXISTS (SELECT 1 FROM public.refueling_events
            GROUP BY tank_id, refueled_at HAVING COUNT(*) > 1) THEN
    RAISE EXCEPTION 'Claves de evento duplicadas';
    END IF;

    IF EXISTS (SELECT 1 FROM public.measurements m
            JOIN public.sensors s ON s.sensor_id = m.sensor_id
            JOIN public.tanks t ON t.tank_id = s.tank_id
            WHERE m.level_liters IS NULL OR m.level_liters < 0
                OR m.level_liters > t.capacity_liters) THEN
    RAISE EXCEPTION 'Nivel inválido; revisar US-10';
    END IF;
END $$;

-- Ajustar secuencias de las tablas con IDs importados
SELECT setval(pg_get_serial_sequence('public.locations','location_id'),
            MAX(location_id), true) FROM public.locations HAVING COUNT(*) > 0;
SELECT setval(pg_get_serial_sequence('public.tanks','tank_id'),
            MAX(tank_id), true) FROM public.tanks HAVING COUNT(*) > 0;
SELECT setval(pg_get_serial_sequence('public.sensors','sensor_id'),
            MAX(sensor_id), true) FROM public.sensors HAVING COUNT(*) > 0;

COMMIT;