-- DROP TABLE IF EXISTS public.refueling_events CASCADE;
-- DROP TABLE IF EXISTS public.measurements CASCADE;
-- DROP TABLE IF EXISTS public.sensors CASCADE;
-- DROP TABLE IF EXISTS public.tanks CASCADE;
-- DROP TABLE IF EXISTS public.locations CASCADE;

BEGIN;

CREATE TABLE public.locations (
  location_id SERIAL PRIMARY KEY,
  name text NOT NULL UNIQUE,
  address text,
  latitude numeric(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
  longitude numeric(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180)
);

CREATE TABLE public.tanks (
  tank_id SERIAL PRIMARY KEY,
  tank_code text NOT NULL UNIQUE,
  capacity_liters numeric(12,2) NOT NULL CHECK (capacity_liters > 0),
  location_id integer NOT NULL REFERENCES public.locations(location_id)
);

CREATE TABLE public.sensors (
  sensor_id SERIAL PRIMARY KEY,
  tank_id integer NOT NULL REFERENCES public.tanks(tank_id),
  sensor_code text NOT NULL UNIQUE,
  sensor_type VARCHAR(50) NOT NULL,
  status VARCHAR(20)
);

CREATE TABLE public.measurements (
  measurement_id SERIAL PRIMARY KEY,
  sensor_id integer NOT NULL REFERENCES public.sensors(sensor_id),
  measured_at timestamptz NOT NULL,
  level_liters numeric(12,2) NOT NULL CHECK (level_liters >= 0),
  UNIQUE (sensor_id, measured_at)
);

CREATE TABLE public.refueling_events (
  refueling_id SERIAL PRIMARY KEY,
  tank_id integer NOT NULL REFERENCES public.tanks(tank_id),
  refueled_at timestamptz NOT NULL,
  liters_added numeric(12,2) NOT NULL CHECK (liters_added > 0),
  UNIQUE (tank_id, refueled_at)
);

-- Propuesta: nueva migracion SQL, nombre a acordar con el equipo.
CREATE TABLE IF NOT EXISTS public.quality_incidents (
batch_id text NOT NULL,
event_type text NOT NULL CHECK (event_type IN ('medicion','reposicion')),
source_row bigint NOT NULL,
source_id integer,
tank_id integer,
event_at timestamptz,
reason text NOT NULL,
PRIMARY KEY (batch_id, event_type, source_row)
);

-- Documentación
COMMENT ON TABLE public.locations IS 'Estaciones de servicio donde hay tanques instalados.';
COMMENT ON COLUMN public.locations.latitude IS 'Latitud en grados decimales (WGS84, EPSG:4326). Rango -90 a 90.';
COMMENT ON COLUMN public.locations.longitude IS 'Longitud en grados decimales (WGS84, EPSG:4326). Rango -180 a 180.';
COMMENT ON TABLE public.tanks IS 'Tanques de combustible; cada uno pertenece a una estación (locations).';

COMMIT;

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
